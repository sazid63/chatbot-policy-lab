"""Train and evaluate the synthetic FAQ router using Python's standard library."""
import argparse
from collections import Counter
import json
from pathlib import Path

from policy_lab.router import MAX_QUERY, PUBLIC_TOPICS, route, tokens

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "router_prompts.json"
WEIGHTS = ROOT / "model" / "weights.json"
EVAL = ROOT / "results" / "router_evaluation.json"


def read_splits():
    splits = json.loads(DATA.read_text(encoding="utf-8"))
    if set(splits) != {"train", "validation", "test"}:
        raise ValueError("Expected train, validation and test splits")
    seen = set()
    for name, rows in splits.items():
        for prompt, label in rows:
            if not (1 <= len(prompt) <= MAX_QUERY and (label in PUBLIC_TOPICS or (label is None and name != "train"))):
                raise ValueError("Unexpected prompt or label")
            key = tuple(tokens(prompt))
            if not key or key in seen:
                raise ValueError("Repeated normalized prompt across data")
            seen.add(key)
    return splits


def fit(rows):
    counts = {topic: Counter() for topic in PUBLIC_TOPICS}
    prior = Counter()
    for prompt, label in rows:
        counts[label].update(tokens(prompt))
        prior[label] += 1
    return {
        "format": "faq-router-nb-v1",
        "counts": {topic: dict(value) for topic, value in counts.items()},
        "vocabulary": sorted(set().union(*(set(value) for value in counts.values()))),
        "documents": dict(prior),
    }


def metrics(model, rows):
    labels = (*PUBLIC_TOPICS, "abstain")
    matrix = {true: {pred: 0 for pred in labels} for true in labels}
    errors = []
    routed = correct = known = correct_routed = 0
    for prompt, label in rows:
        prediction = route(model, prompt).topic
        matrix[label or "abstain"][prediction or "abstain"] += 1
        known += label is not None
        routed += prediction is not None
        correct += label == prediction
        correct_routed += label == prediction and prediction is not None
        if label != prediction:
            errors.append({"prompt": prompt, "expected": label, "predicted": prediction})
    return {
        "examples": len(rows), "in_scope": known, "routed": routed,
        "correct_including_abstentions": correct, "correct_routed": correct_routed,
        "out_of_scope_routed": sum(matrix["abstain"][topic] for topic in PUBLIC_TOPICS),
        "coverage": round(routed / len(rows), 4),
        "routed_accuracy": round(correct_routed / routed, 4) if routed else None,
        "confusion_actual_by_predicted": matrix, "errors": errors,
    }


def train():
    splits = read_splits()
    fitted = fit(splits["train"])
    candidates = []
    for minimum_tokens in (1, 2, 3):
        for gap in (0.15, 0.30, 0.45, 0.60):
            model = {**fitted, "minimum_distinct_tokens": minimum_tokens, "minimum_gap": gap}
            result = metrics(model, splits["validation"])
            # No reward for returning wrong public topics. Prefer fewer bad suggestions,
            # then higher correct coverage, then the more conservative threshold.
            wrong_routed = result["routed"] - result["correct_routed"]
            key = (-wrong_routed, result["correct_routed"], minimum_tokens, gap)
            candidates.append((key, model, result))
    _, chosen, validation = max(candidates, key=lambda item: item[0])
    evaluation = {
        "suite": "synthetic_faq_router_v1",
        "split_sizes": {name: len(rows) for name, rows in splits.items()},
        "validation_selection": {
            "minimum_gap": chosen["minimum_gap"],
            "minimum_distinct_tokens": chosen["minimum_distinct_tokens"],
        },
        "validation": validation,
        "held_out_test": metrics(chosen, splits["test"]),
    }
    return chosen, evaluation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="write weights and evaluation JSON")
    group.add_argument("--check", action="store_true", help="retrain and compare both artifacts")
    args = parser.parse_args()
    for path, result in zip((WEIGHTS, EVAL), train()):
        output = json.dumps(result, sort_keys=True, indent=2) + "\n"
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(output, encoding="utf-8", newline="\n")
        elif path.read_text(encoding="utf-8") != output:
            parser.exit(1, f"Artifact differs: {path.name}\n")
    print("Verified router artifacts." if args.check else "Wrote router artifacts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
