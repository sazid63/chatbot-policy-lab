"""Print evidence for the fixed demo or check it against a committed snapshot."""
import argparse
import json
from pathlib import Path

from .core import Role, TrustedIdentity
from .demo import demo_faq, run_demo
from .router import load_model, route


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", type=Path, metavar="JSON", help="verify the demo against JSON")
    group.add_argument("--ask", metavar="TEXT", help="try the optional public FAQ router")
    parser.add_argument("--weights", type=Path, default=Path("model/weights.json"))
    args = parser.parse_args()
    if args.ask is not None:
        try:
            suggestion = route(load_model(args.weights), args.ask)
        except (OSError, ValueError, KeyError, TypeError):
            parser.exit(1, "Could not load or use the router weights.\n")
        payload = {"suggested_public_topic": suggestion.topic, "answer": None}
        if suggestion.topic is not None:
            request = {"topic": suggestion.topic, "classification": "public"}
            result = demo_faq().answer(TrustedIdentity(Role.VISITOR), request)
            payload["answer"] = result.as_dict()
        else:
            payload["message"] = "No public FAQ topic matched. Try a more specific question."
        print(json.dumps(payload, indent=2, ensure_ascii=True))
        return 0
    result = run_demo()
    if not all(case["matches_expected"] for case in result["cases"]):
        parser.exit(1, "A policy example did not produce its expected decision.\n")
    if args.check is not None:
        try:
            expected = json.loads(args.check.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            parser.exit(1, "Could not read the reference JSON.\n")
        if expected != result:
            parser.exit(1, "Reference JSON differs from the demo results.\n")
        print(f"Verified {len(result['cases'])} deterministic policy cases.")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
