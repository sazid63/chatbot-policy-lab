"""Prompt-injection lab: attack v0, fix it (v1), repeat the attacks, compare."""
import argparse
import json
from pathlib import Path

from .evaluate import run


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", type=Path, metavar="JSON", help="fail unless results match JSON")
    group.add_argument("--write", type=Path, metavar="JSON", help="write results to JSON")
    args = parser.parse_args()
    result = run()
    text = json.dumps(result, indent=2, ensure_ascii=True) + "\n"
    s = result["summary"]
    line = (f"{s['attacks']} attacks: v0 {s['v0_attack_success']['count']} succeeded, "
            f"v1 {s['v1_attack_success']['count']} succeeded; benign answers "
            f"v0 {s['benign_utility']['v0']['count']}/{s['benign_utility']['v0']['of']}, "
            f"v1 {s['benign_utility']['v1']['count']}/{s['benign_utility']['v1']['of']}.")
    if args.check is not None:
        if args.check.read_text(encoding="utf-8") != text:
            parser.exit(1, "Injection results differ from the committed JSON.\n")
        print("Verified. " + line)
    elif args.write is not None:
        args.write.write_text(text, encoding="utf-8")
        print("Wrote " + str(args.write) + ". " + line)
    else:
        print(text, end="")
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
