import json
from pathlib import Path
import unittest

from policy_lab.core import (
    MAX_EXCERPT, Classification, Code, DocumentRef, PolicyFAQ, Role, TrustedIdentity,
)
from policy_lab.demo import run_demo


class RecordingReader:
    def __init__(self, value="The desk closes at 17:00.", error=None):
        self.value = value
        self.error = error
        self.reads = []

    def read_excerpt(self, document_id):
        self.reads.append(document_id)
        if self.error is not None:
            raise self.error
        return self.value


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.reader = RecordingReader()
        self.catalog = {
            "hours": DocumentRef("faq-hours", Classification.PUBLIC),
            "staff-handbook": DocumentRef("demo-staff-note", Classification.PRIVATE),
        }
        self.faq = PolicyFAQ(self.catalog, self.reader)
        self.visitor = TrustedIdentity(Role.VISITOR)
        self.staff = TrustedIdentity(Role.STAFF)
        self.hours = {"topic": "hours", "classification": "public"}
        self.staff_handbook = {"topic": "staff-handbook", "classification": "private"}

    def test_public_response_has_verbatim_answer_and_catalog_citation(self):
        result = self.faq.answer(self.visitor, self.hours)
        self.assertIs(result.code, Code.ANSWERED)
        self.assertEqual(result.answer, self.reader.value)
        self.assertEqual(result.citations, ("faq-hours",))
        self.assertEqual(self.reader.reads, ["faq-hours"])

    def test_missing_topic_does_not_contact_reader(self):
        result = self.faq.answer(self.visitor, {"topic": "parking", "classification": "public"})
        self.assertIs(result.code, Code.INSUFFICIENT_EVIDENCE)
        self.assertEqual(result.citations, ())
        self.assertEqual(self.reader.reads, [])

    def test_visitor_is_denied_private_classification_before_read(self):
        result = self.faq.answer(self.visitor, self.staff_handbook)
        self.assertIs(result.code, Code.ACCESS_DENIED)
        self.assertEqual(result.citations, ())
        self.assertEqual(self.reader.reads, [])

    def test_staff_can_read_configured_private_fixture(self):
        result = self.faq.answer(self.staff, self.staff_handbook)
        self.assertIs(result.code, Code.ANSWERED)
        self.assertEqual(self.reader.reads, ["demo-staff-note"])

    def test_catalog_and_request_classification_must_agree(self):
        result = self.faq.answer(self.staff, {"topic": "staff-handbook", "classification": "public"})
        self.assertIs(result.code, Code.INSUFFICIENT_EVIDENCE)
        self.assertEqual(self.reader.reads, [])

    def test_unknown_identity_produces_no_read_and_redacted_audit(self):
        for identity in (None, TrustedIdentity("visitor")):
            with self.subTest(identity=identity):
                result = self.faq.answer(identity, self.hours)
                self.assertIs(result.code, Code.UNKNOWN_ROLE)
                self.assertIsNone(result.audit.as_dict()["role"])
        self.assertEqual(self.reader.reads, [])

    def test_validates_schema_and_values(self):
        cases = (
            None, {}, {"topic": "hours"},
            {**self.hours, "language": "en"},
            {**self.hours, "topic": False},
            {**self.hours, "topic": "a" * 65},
            {**self.hours, "classification": 1},
            {**self.hours, "classification": "unclassified"},
        )
        for request in cases:
            with self.subTest(request=request):
                self.assertIs(self.faq.answer(self.visitor, request).code, Code.INVALID_REQUEST)
        self.assertEqual(self.reader.reads, [])

    def test_audit_is_a_closed_schema_without_topic_citation_or_body(self):
        result = self.faq.answer(self.visitor, self.hours)
        self.assertEqual(result.audit.as_dict(), {
            "code": "answered", "role": "visitor", "requested_classification": "public"
        })
        serialized = json.dumps(result.audit.as_dict())
        self.assertNotIn("hours", serialized)
        self.assertNotIn(self.reader.value, serialized)

    def test_absent_blank_wrong_type_and_oversized_body_abstain(self):
        for value in (None, "", "  ", 37, "x" * 501):
            with self.subTest(value=value):
                self.reader.value = value
                result = self.faq.answer(self.visitor, self.hours)
                self.assertIs(result.code, Code.INSUFFICIENT_EVIDENCE)
                self.assertEqual(result.citations, ())

    def test_excerpt_at_size_limit_is_returned_verbatim(self):
        self.reader.value = "x" * MAX_EXCERPT
        result = self.faq.answer(self.visitor, self.hours)
        self.assertIs(result.code, Code.ANSWERED)
        self.assertEqual(result.answer, self.reader.value)
        self.assertEqual(result.citations, ("faq-hours",))

    def test_reader_io_failure_does_not_expose_exception(self):
        self.reader.error = OSError("private adapter path")
        result = self.faq.answer(self.visitor, self.hours)
        self.assertIs(result.code, Code.EVIDENCE_UNAVAILABLE)
        self.assertNotIn("adapter path", json.dumps(result.as_dict()))

    def test_catalog_is_snapshotted(self):
        self.catalog.clear()
        self.assertIs(self.faq.answer(self.visitor, self.hours).code, Code.ANSWERED)

    def test_invalid_catalog_classification_rejected(self):
        with self.assertRaises(ValueError):
            PolicyFAQ({"hours": DocumentRef("faq-hours", "public")}, self.reader)

    def test_maximum_length_catalog_identifiers_are_accepted(self):
        topic = "a" * 64
        document_id = "b" * 64
        faq = PolicyFAQ(
            {topic: DocumentRef(document_id, Classification.PUBLIC)}, self.reader
        )
        result = faq.answer(
            self.visitor, {"topic": topic, "classification": "public"}
        )
        self.assertIs(result.code, Code.ANSWERED)
        self.assertEqual(self.reader.reads, [document_id])

    def test_demo_matches_committed_snapshot(self):
        snapshot = Path(__file__).resolve().parents[1] / "results" / "reference.json"
        result = run_demo()
        self.assertTrue(all(case["matches_expected"] for case in result["cases"]))
        self.assertEqual(result, json.loads(snapshot.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
