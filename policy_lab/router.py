"""Optional local FAQ topic suggestion, with no identity or policy authority."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re

PUBLIC_TOPICS = ("contact", "hours", "parking")
TOKEN = re.compile("[a-z]+")
MAX_QUERY = 240


def tokens(text):
    return TOKEN.findall(text.lower())


@dataclass(frozen=True)
class Suggestion:
    topic: str | None
    known_tokens: int
    posterior_gap: float


MAX_WEIGHTS_BYTES = 65536
MODEL_FIELDS = {
    "format", "counts", "vocabulary", "documents",
    "minimum_distinct_tokens", "minimum_gap",
}
INVALID_WEIGHTS = "Invalid FAQ router weights"


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(INVALID_WEIGHTS)
        result[key] = value
    return result


def _count(value, limit):
    return type(value) is int and 1 <= value <= limit


def _valid_model(model):
    if type(model) is not dict or model.keys() != MODEL_FIELDS:
        return False
    if model["format"] != "faq-router-nb-v1":
        return False
    vocabulary = model["vocabulary"]
    if type(vocabulary) is not list or not 1 <= len(vocabulary) <= 512:
        return False
    if any(type(word) is not str or not 1 <= len(word) <= 40 or not TOKEN.fullmatch(word)
           for word in vocabulary):
        return False
    words = set(vocabulary)
    if len(words) != len(vocabulary):
        return False
    counts, documents = model["counts"], model["documents"]
    if any(type(mapping) is not dict or mapping.keys() != set(PUBLIC_TOPICS)
           for mapping in (counts, documents)):
        return False
    observed = set()
    for topic in PUBLIC_TOPICS:
        counts_for_topic = counts[topic]
        if type(counts_for_topic) is not dict or not counts_for_topic.keys() <= words:
            return False
        if not counts_for_topic or not _count(documents[topic], 10000):
            return False
        if not all(_count(value, 1000000) for value in counts_for_topic.values()):
            return False
        observed.update(counts_for_topic)
    gap = model["minimum_gap"]
    return (
        observed == words
        and _count(model["minimum_distinct_tokens"], min(32, len(words)))
        and type(gap) in (int, float) and 0 <= gap <= 1 and math.isfinite(gap)
    )


def load_model(path: Path) -> dict:
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_WEIGHTS_BYTES + 1)
        if len(raw) > MAX_WEIGHTS_BYTES:
            raise ValueError(INVALID_WEIGHTS)
        model = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
        if not _valid_model(model):
            raise ValueError(INVALID_WEIGHTS)
    except (OSError, ValueError, RecursionError):
        raise ValueError(INVALID_WEIGHTS) from None
    return model


def route(model: dict, question: str) -> Suggestion:
    if type(question) is not str or not 1 <= len(question) <= MAX_QUERY:
        return Suggestion(None, 0, 0.0)
    vocabulary = set(model["vocabulary"])
    known = [word for word in tokens(question) if word in vocabulary]
    if not known:
        return Suggestion(None, 0, 0.0)
    scores = {}
    for topic in PUBLIC_TOPICS:
        counts = model["counts"][topic]
        total = sum(counts.values()) + len(vocabulary)
        scores[topic] = math.log(model["documents"][topic]) + sum(
            math.log((counts.get(word, 0) + 1) / total) for word in known
        )
    ranked = sorted(scores, key=lambda topic: (-scores[topic], topic))
    weights = {topic: math.exp(scores[topic] - scores[ranked[0]]) for topic in ranked}
    gap = (weights[ranked[0]] - weights[ranked[1]]) / sum(weights.values())
    topic = ranked[0] if len(set(known)) >= model["minimum_distinct_tokens"] and gap >= model["minimum_gap"] else None
    return Suggestion(topic, len(known), gap)
