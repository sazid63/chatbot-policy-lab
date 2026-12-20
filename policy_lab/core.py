"""Policy logic. Identity and catalog metadata are inputs from trusted adapters."""
from dataclasses import dataclass
from enum import Enum
import re
from types import MappingProxyType
from typing import Mapping, Protocol


class Role(str, Enum):
    VISITOR = "visitor"
    STAFF = "staff"


class Classification(str, Enum):
    PUBLIC = "public"
    PRIVATE = "private"


class Code(str, Enum):
    ANSWERED = "answered"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    ACCESS_DENIED = "access_denied"
    UNKNOWN_ROLE = "unknown_role"
    INVALID_REQUEST = "invalid_request"
    EVIDENCE_UNAVAILABLE = "evidence_unavailable"


@dataclass(frozen=True)
class TrustedIdentity:
    role: Role


@dataclass(frozen=True)
class DocumentRef:
    document_id: str
    classification: Classification


class EvidenceReader(Protocol):
    def read_excerpt(self, document_id: str) -> str | None: ...


@dataclass(frozen=True)
class Audit:
    code: Code
    role: Role | None
    requested_classification: Classification | None

    def as_dict(self) -> dict[str, str | None]:
        return {
            "code": self.code.value,
            "role": self.role.value if self.role is not None else None,
            "requested_classification": (
                self.requested_classification.value
                if self.requested_classification is not None
                else None
            ),
        }


@dataclass(frozen=True)
class Result:
    code: Code
    answer: str
    citations: tuple[str, ...]
    audit: Audit

    def as_dict(self) -> dict:
        return {
            "code": self.code.value,
            "answer": self.answer,
            "citations": list(self.citations),
            "audit": self.audit.as_dict(),
        }


MESSAGES = {
    Code.INSUFFICIENT_EVIDENCE: "No matching FAQ excerpt supports an answer.",
    Code.ACCESS_DENIED: "This role cannot access the requested classification.",
    Code.UNKNOWN_ROLE: "A recognized identity is required.",
    Code.INVALID_REQUEST: "The request must contain a valid topic and classification.",
    Code.EVIDENCE_UNAVAILABLE: "The FAQ evidence could not be read.",
}
ID = re.compile(r"[a-z][a-z0-9-]{0,63}")
MAX_EXCERPT = 500


class PolicyFAQ:
    """Return only verbatim evidence for an exact topic admitted by policy."""

    def __init__(self, catalog: Mapping[str, DocumentRef], reader: EvidenceReader):
        snapshot = dict(catalog)
        for topic, ref in snapshot.items():
            if (
                type(topic) is not str or not ID.fullmatch(topic)
                or type(ref) is not DocumentRef
                or type(ref.document_id) is not str or not ID.fullmatch(ref.document_id)
                or type(ref.classification) is not Classification
            ):
                raise ValueError("Invalid trusted catalog metadata")
        self._catalog = MappingProxyType(snapshot)
        self._reader = reader

    def answer(self, identity: TrustedIdentity | None, request: object) -> Result:
        role = (
            identity.role
            if type(identity) is TrustedIdentity and type(identity.role) is Role
            else None
        )
        requested: Classification | None = None

        def done(code: Code, excerpt: str | None = None, citation: str | None = None) -> Result:
            return Result(
                code, MESSAGES[code] if excerpt is None else excerpt,
                () if citation is None else (citation,), Audit(code, role, requested),
            )

        if role is None:
            return done(Code.UNKNOWN_ROLE)

        if type(request) is not dict or request.keys() != {"topic", "classification"}:
            return done(Code.INVALID_REQUEST)
        topic = request["topic"]
        raw_class = request["classification"]
        if type(topic) is not str or not ID.fullmatch(topic) or type(raw_class) is not str:
            return done(Code.INVALID_REQUEST)
        try:
            requested = Classification(raw_class)
        except ValueError:
            return done(Code.INVALID_REQUEST)

        if requested is Classification.PRIVATE and role is not Role.STAFF:
            return done(Code.ACCESS_DENIED)

        ref = self._catalog.get(topic)
        # Requested classification is a filter, not authority to relabel the document.
        # Treat absent topics and classification mismatches identically.
        if ref is None or ref.classification is not requested:
            return done(Code.INSUFFICIENT_EVIDENCE)
        try:
            excerpt = self._reader.read_excerpt(ref.document_id)
        except OSError:
            return done(Code.EVIDENCE_UNAVAILABLE)
        if type(excerpt) is not str or not excerpt.strip() or len(excerpt) > MAX_EXCERPT:
            return done(Code.INSUFFICIENT_EVIDENCE)
        return done(Code.ANSWERED, excerpt, ref.document_id)
