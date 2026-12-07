"""Train a compact DSA-domain answer scorer from the checked-in question bank.

The question bank supplies reference answers/key points. We generate controlled
partial and incorrect response variants, then fit a TF-IDF + Ridge regressor.
This is a lightweight supervised baseline for local demos, not a transformer.
"""
import argparse
import json
import random
import re
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.pipeline import FeatureUnion
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[2]
BANK = ROOT / "ml" / "dataset" / "dsa" / "questions.json"


def words(text):
    return re.findall(r"[a-zA-Z0-9+#]+", text.lower())


def make_examples(question):
    reference = question["reference_answer"]
    points = question.get("key_points") or []
    if not reference.strip() or not points:
        return []
    examples = [(reference, 1.0)]
    # Point-coverage variants provide weak supervision from the authored rubric.
    for fraction, score in ((0.25, 0.25), (0.5, 0.5), (0.75, 0.75)):
        count = max(1, round(len(points) * fraction))
        selected = points[:count]
        examples.append((" ".join(selected), score))
    examples.append(("I am not sure about this question.", 0.0))
    examples.append(("I do not know the answer.", 0.0))
    # A short response based on one key point is a partial answer.
    examples.append((points[0], min(0.45, 1.0 / len(points))))
    return examples


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "ml" / "models" / "local-dsa-grader"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    random.seed(args.seed)
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    rows = []
    for item in bank:
        for answer, score in make_examples(item):
            rows.append({
                "question": item["question"],
                "reference": item["reference_answer"],
                "key_points": " ".join(item.get("key_points") or []),
                "answer": answer,
                "score": score,
                "question_id": item["id"],
            })
    if len(rows) < 20:
        raise SystemExit("Not enough bank-derived examples to train the demo scorer.")
    texts = [
        "question: " + r["question"] + " reference: " + r["reference"]
        + " key points: " + r["key_points"] + " candidate answer: " + r["answer"]
        for r in rows
    ]
    y = np.asarray([r["score"] for r in rows], dtype=float)
    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_features=50000)),
        ("regressor", Ridge(alpha=2.0)),
    ])
    model.fit(texts, y)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out / "model.joblib")
    metadata = {
        "model_type": "tfidf-ridge-regressor",
        "domain": "data-structures-and-algorithms",
        "examples": len(rows),
        "questions": len(bank),
        "supervision": "rubric-derived synthetic coverage variants; not human-graded responses",
        "seed": args.seed,
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))
    print(f"Saved model: {out / 'model.joblib'}")


if __name__ == "__main__":
    main()
