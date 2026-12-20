"""Print evidence for the fixed demo or check it against a committed snapshot."""
import argparse
import json
from pathlib import Path

from .demo import run_demo


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path, metavar="JSON", help="verify the demo against JSON")
    args = parser.parse_args()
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
