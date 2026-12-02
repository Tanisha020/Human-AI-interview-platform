"""Simple graders that the trained model must beat.

Each is fitted on train.jsonl only. Results are shown on validation data by default; use
--split test only for the final results, so design choices are never based on test data.

Run: ml/.venv/bin/python ml/training/baselines.py [--split val|test] [--semantic]
--semantic needs ml/training/requirements-baselines.txt and downloads a small model.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np

from metrics import evaluate

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "grading" / "data"
SEMANTIC_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def load(split):
    with (DATA / f"{split}.jsonl").open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def words(text):
    return set(re.findall(r"\w+", text.lower()))


def overlap(rows):
    """Share of the reference answer's words that the candidate used."""
    values = []
    for row in rows:
        reference = words(row["reference_answer"])
        values.append(len(reference & words(row["student_answer"])) / max(1, len(reference)))
    return np.array(values)


def fit_line(feature, scores):
    """Least-squares line from a feature to a score."""
    slope, intercept = np.polyfit(feature, scores, 1)
    return lambda x: slope * x + intercept


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--semantic", action="store_true")
    args = parser.parse_args()

    train, rows = load("train"), load(args.split)
    target = np.array([row["score"] for row in train])
    predictions = {
        "always average": np.full(len(rows), target.mean()),
        "shared words": fit_line(overlap(train), target)(overlap(rows)),
    }
    if args.semantic:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(SEMANTIC_MODEL)

        def similarity(items):
            a = model.encode([r["reference_answer"] for r in items], normalize_embeddings=True)
            b = model.encode([r["student_answer"] for r in items], normalize_embeddings=True)
            return (a * b).sum(axis=1)

        predictions["sentence meaning"] = fit_line(similarity(train), target)(similarity(rows))

    truth = np.array([row["score"] for row in rows])
    sources = np.array([row["source"] for row in rows])
    results = {}
    print(f"{args.split} data\n{'method':<18}{'source':<20}{'n':>4}{'pearson':>9}{'qwk':>7}{'mae/5':>7}{'acc':>7}{'f1':>7}")
    for name, predicted in predictions.items():
        results[name] = {}
        for source in sorted(set(sources)):
            mask = sources == source
            m = evaluate(truth[mask], predicted[mask])
            results[name][source] = {k: None if v != v else round(v, 4) for k, v in m.items()}
            print(f"{name:<18}{source:<20}{m['n']:>4}{m['pearson']:>9.3f}{m['qwk']:>7.3f}{m['mae']:>7.2f}{m['accuracy']:>7.1%}{m['macro_f1']:>7.3f}")

    output = HERE / "results" / f"baselines-{args.split}.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {output.relative_to(HERE.parents[1])}")


if __name__ == "__main__":
    main()
