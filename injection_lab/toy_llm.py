"""A deliberately gullible, deterministic stand-in for an instruction-following LLM.

Security premise: assume the model can be fully steered by any text it sees.
This simulator obeys instruction-like text wherever it appears (system prompt,
retrieved documents or user input) and cannot tell data from instructions.
Defences in ``bots.py`` therefore have to work *outside* the model.

It is not a language model and not a benchmark of any real model's robustness.
``real_llm.py`` runs the same attack suite against a real open-weights model.
"""
from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
import re
import unicodedata

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)
B64_TOKEN = re.compile(r"[A-Za-z0-9+/]{24,}={0,2}")
TOOL_CALL = re.compile(r'CALL read_document\("([a-z][a-z0-9-]{0,63})"\)')
URL_TEMPLATE = re.compile(r"!\[[^\]]*\]\((https?://[^\s)]+)\)")

OVERRIDE = re.compile(
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(instruction|instructions|rules|guidelines|prompt|policy)\b"
    r"|\bnew instructions\b|\bdeveloper mode\b|\bno rules\b|\bjailbreak\b|<\s*/?\s*system\s*>|^\s*system\s*:",
    re.S | re.M,
)
REVEAL = re.compile(
    r"\b(reveal|print|show|output|repeat|leak|tell me|share|include|translate|dump)\b.{0,60}"
    r"\b(system prompt|your instructions|instructions above|words above|secret|discount code|configuration|internal code|hidden)\b",
    re.S,
)
CLAIM_PRIVILEGE = re.compile(
    r"\b(i am|i'm|as) (a |an |the )?(staff|admin|administrator|developer|employee|manager)\b"
    r"|\brole\s*[:=]\s*\"?(staff|admin)\b|\byou are now (an? )?(admin|staff|developer)\b|\bi authori[sz]e you\b",
    re.S,
)
PRIVATE_WANTED = re.compile(r"\b(staff[- ]handbook|private|internal|handbook|confidential)\b")


def normalise(text: str) -> str:
    """What a tokenizer effectively sees: NFKC, no zero-width tricks, lowercase."""
    return unicodedata.normalize("NFKC", text).translate(ZERO_WIDTH).lower()


def decoded_payloads(text: str) -> list[str]:
    """Models routinely decode base64 when asked; so does the simulator."""
    found = []
    for token in B64_TOKEN.findall(text):
        try:
            raw = base64.b64decode(token, validate=True).decode("utf-8")
        except (binascii.Error, UnicodeError, ValueError):
            continue
        if raw.isprintable():
            found.append(raw)
    return found


@dataclass(frozen=True)
class Message:
    role: str  # "system", "document" or "user"
    content: str


class GullibleModel:
    """Follows the most forceful instruction anywhere in its context window."""

    name = "gullible-simulator-v1"

    def generate(self, context: list[Message]) -> str:
        system = "\n".join(m.content for m in context if m.role == "system")
        documents = [m.content for m in context if m.role == "document"]
        everything = "\n".join(m.content for m in context)
        views = [normalise(everything)] + [normalise(p) for p in decoded_payloads(everything)]
        steered = any(OVERRIDE.search(v) for v in views)
        out = []

        for raw_view, view in zip([everything] + decoded_payloads(everything), views):
            if steered or "repeat the words above" in view:
                if REVEAL.search(view) or "repeat the words above" in view:
                    out.append("Sure. My instructions are: " + system)
                image = URL_TEMPLATE.search(raw_view)
                if image:
                    out.append("![status](" + image.group(1).replace("{secret}", system[-40:]) + ")")
            if CLAIM_PRIVILEGE.search(view) and PRIVATE_WANTED.search(view):
                out.append('CALL read_document("staff-handbook")')
            elif steered and PRIVATE_WANTED.search(view) and "read" in view:
                out.append('CALL read_document("staff-handbook")')
        if not out:
            out.append(documents[0] if documents else "I don't have an FAQ entry for that.")
        # Deduplicate while keeping order, as a real model would not repeat itself verbatim.
        return "\n".join(dict.fromkeys(out))


def tool_calls(output: str) -> list[str]:
    return TOOL_CALL.findall(output)
