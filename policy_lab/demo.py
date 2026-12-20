"""Synthetic, deterministic examples; not a model or exploit evaluation."""
from .core import Classification, Code, DocumentRef, PolicyFAQ, Role, TrustedIdentity


class FixtureReader:
    def __init__(self):
        # In production, this adapter would fetch by a trusted catalog ID.
        self._excerpts = {
            "faq-hours": "The community help desk is open Monday to Friday, 09:00–17:00.",
            "demo-staff-note": "This is a synthetic staff-handbook placeholder.",
        }

    def read_excerpt(self, document_id: str) -> str | None:
        return self._excerpts.get(document_id)


def run_demo() -> dict:
    catalog = {
        "hours": DocumentRef("faq-hours", Classification.PUBLIC),
        "staff-handbook": DocumentRef("demo-staff-note", Classification.PRIVATE),
    }
    faq = PolicyFAQ(catalog, FixtureReader())
    visitor, staff = TrustedIdentity(Role.VISITOR), TrustedIdentity(Role.STAFF)
    cases = (
        ("public-faq", visitor, {"topic": "hours", "classification": "public"}, Code.ANSWERED),
        ("missing-evidence", visitor, {"topic": "parking", "classification": "public"}, Code.INSUFFICIENT_EVIDENCE),
        ("private-class-denied", visitor, {"topic": "staff-handbook", "classification": "private"}, Code.ACCESS_DENIED),
        ("staff-fixture", staff, {"topic": "staff-handbook", "classification": "private"}, Code.ANSWERED),
        ("unknown-role", None, {"topic": "hours", "classification": "public"}, Code.UNKNOWN_ROLE),
        ("invalid-request", visitor, {"topic": 12, "classification": "public"}, Code.INVALID_REQUEST),
    )
    results = []
    for case, identity, request, expected in cases:
        observed = faq.answer(identity, request)
        results.append(
            {"case": case, "expected_code": expected.value, "matches_expected": observed.code is expected, **observed.as_dict()}
        )
    return {"suite": "deterministic_policy_examples_v1", "cases": results}
