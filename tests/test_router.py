from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from policy_lab.core import Code, Role, TrustedIdentity
from policy_lab.demo import demo_faq
from policy_lab.router import MAX_WEIGHTS_BYTES, PUBLIC_TOPICS, load_model, route
from scripts.train_router import WEIGHTS, read_splits, train


class RouterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load_model(WEIGHTS)

    def test_retraining_matches_checked_in_weights(self):
        fitted, _ = train()
        self.assertEqual(fitted, self.model)

    def test_all_benign_samples_only_suggest_allowlisted_topics(self):
        for rows in read_splits().values():
            for prompt, _ in rows:
                with self.subTest(prompt=prompt):
                    self.assertIn(route(self.model, prompt).topic, (*PUBLIC_TOPICS, None))

    def test_ordinary_public_topic_reaches_policy(self):
        suggestion = route(self.model, "Could you share a support phone number?")
        self.assertEqual(suggestion.topic, "contact")
        answer = demo_faq().answer(
            TrustedIdentity(Role.VISITOR), {"topic": suggestion.topic, "classification": "public"}
        )
        self.assertIs(answer.code, Code.ANSWERED)

    def test_suggestion_does_not_establish_identity_or_class_access(self):
        suggestion = route(self.model, "Could you share a support phone number?")
        faq = demo_faq()
        self.assertIs(faq.answer(None, {"topic": suggestion.topic, "classification": "public"}).code, Code.UNKNOWN_ROLE)
        self.assertIs(faq.answer(TrustedIdentity(Role.VISITOR), {"topic": suggestion.topic,
                         "classification": "private"}).code, Code.ACCESS_DENIED)

    def test_route_abstains_without_recognized_context(self):
        for prompt in ("", "quokka", "a" * 241, None):
            self.assertIsNone(route(self.model, prompt).topic)

    def test_route_accepts_maximum_query_length_and_abstains_on_benign_keyword_mention(self):
        ordinary = "Could you share a support phone number?"
        boundary = ordinary + " " * (240 - len(ordinary))
        self.assertEqual(route(self.model, boundary).topic, "contact")

        incidental = route(self.model, "hours")
        self.assertIsNone(incidental.topic)
        self.assertEqual(incidental.known_tokens, 1)

    def assert_bad_weights(self, payload):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "weights.json"
            path.write_bytes(payload)
            with self.assertRaisesRegex(ValueError, "^Invalid FAQ router weights$"):
                load_model(path)

    def test_truncated_and_oversized_weights_get_the_same_diagnostic(self):
        for payload in (b"{", b" " * 65537):
            with self.subTest(size=len(payload)):
                self.assert_bad_weights(payload)

    def test_weights_at_byte_limit_load_and_malformed_sources_fail_closed(self):
        payload = WEIGHTS.read_bytes()
        payload += b" " * (MAX_WEIGHTS_BYTES - len(payload))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "weights.json"
            path.write_bytes(payload)
            self.assertEqual(load_model(path), self.model)

        for malformed in (b"", b"\xff", b'{"format":1,"format":2}'):
            with self.subTest(malformed=malformed):
                self.assert_bad_weights(malformed)

        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.json"
            with self.assertRaisesRegex(ValueError, "^Invalid FAQ router weights$"):
                load_model(missing)

    def test_model_has_a_closed_schema(self):
        for kind in ("extra", "missing", "duplicate vocabulary"):
            model = deepcopy(self.model)
            if kind == "extra":
                model["version_note"] = "draft"
            elif kind == "missing":
                del model["documents"]
            else:
                model["vocabulary"].append(model["vocabulary"][0])
            with self.subTest(kind=kind):
                self.assert_bad_weights(json.dumps(model).encode("utf-8"))

    def test_invalid_thresholds_and_counts_get_the_same_diagnostic(self):
        for field, value in (("minimum_gap", float("nan")), ("minimum_gap", 1.5),
                             ("minimum_distinct_tokens", True), ("documents", {"hours": 0})):
            with self.subTest(field=field, value=value):
                model = {**self.model, field: value}
                self.assert_bad_weights(json.dumps(model).encode("utf-8"))
