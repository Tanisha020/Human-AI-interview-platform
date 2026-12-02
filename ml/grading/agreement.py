"""Compares your scores in review/human_review.csv with the generated (intended) scores.

Prints Pearson correlation, Quadratic Weighted Kappa (QWK) and label agreement - numbers for the
project report - and saves your scores as sources/human.jsonl. When building the final dataset,
a human-scored answer replaces its generated copy.

Run: ml/.venv/bin/python ml/grading/agreement.py
"""
import csv

import numpy as np

from sample_for_review import answer_code

from common import REVIEW_DIR, ROOT, SOURCES_DIR, label_for, make_example, read_jsonl, write_jsonl

SHEET = REVIEW_DIR / "human_review.csv"
OUTPUT = SOURCES_DIR / "human.jsonl"
SYNTHETIC_SOURCES = ("synthetic_template.jsonl", "synthetic_llm.jsonl")


def quadratic_weighted_kappa(a, b, levels=6):
    observed = np.zeros((levels, levels))
    for x, y in zip(a, b):
        observed[x, y] += 1
    expected = np.outer(np.bincount(a, minlength=levels), np.bincount(b, minlength=levels)) / len(a)
    weights = np.array([[(i - j) ** 2 for j in range(levels)] for i in range(levels)]) / (levels - 1) ** 2
    denominator = (weights * expected).sum()
    return 1.0 if denominator == 0 else 1.0 - (weights * observed).sum() / denominator


def main() -> None:
    if not SHEET.exists():
        raise SystemExit(f"No review sheet at {SHEET.relative_to(ROOT)}. Run sample_for_review.py first.")

    generated = {answer_code(row["example_id"]): row for name in SYNTHETIC_SOURCES for row in read_jsonl(SOURCES_DIR / name)}
    pairs, human_rows, problems = [], [], []
    with SHEET.open(encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            value = row.get("your_score_0_5", "").strip()
            if not value:
                continue
            try:
                human = float(value)
                if not 0 <= human <= 5:
                    raise ValueError
            except ValueError:
                problems.append(f"review_id {row['review_id']}: score must be 0-5, got {value!r}")
                continue
            original = generated.get(row["answer_code"])
            if original is None:
                problems.append(f"review_id {row['review_id']}: unknown answer_code {row['answer_code']}")
                continue
            pairs.append((original["score"] * 5, human, original["label"]))
            human_rows.append(
                make_example(
                    example_id=f"human-{original['example_id']}",
                    source="human",
                    domain=original["domain"],
                    question_id=original["question_id"],
                    question=original["question"],
                    reference_answer=original["reference_answer"],
                    key_points=original["key_points"],
                    student_answer=original["student_answer"],
                    score=human / 5,
                    topic=original["topic"],
                    difficulty=original["difficulty"],
                    meta={
                        "replaces": original["example_id"],
                        "score_0_5": human,
                        "intended_score_0_5": round(original["score"] * 5, 2),
                        "notes": row.get("notes", "").strip(),
                    },
                )
            )

    for problem in problems:
        print(f"  ! {problem}")
    if len(pairs) < 2:
        raise SystemExit(f"Only {len(pairs)} scored row(s) - fill in more of your_score_0_5 first.")

    intended = np.array([p[0] for p in pairs])
    human = np.array([p[1] for p in pairs])
    pearson = float(np.corrcoef(intended, human)[0, 1]) if intended.std() and human.std() else float("nan")
    qwk = quadratic_weighted_kappa(np.rint(intended).astype(int), np.rint(human).astype(int))
    label_match = np.mean([label == label_for(h / 5) for _, h, label in pairs])
    mae = float(np.mean(np.abs(intended - human)))

    print(f"Scored answers:           {len(pairs)}")
    print(f"Pearson correlation:      {pearson:.3f}")
    print(f"Quadratic weighted kappa: {qwk:.3f}")
    print(f"Label agreement:          {label_match:.1%} (correct / partial / wrong)")
    print(f"Mean absolute difference: {mae:.2f} points on 0-5")
    print("Rule of thumb: QWK above 0.6 is good agreement, above 0.8 is very good.")

    write_jsonl(OUTPUT, human_rows)
    print(f"Saved {len(human_rows)} human-scored examples to {OUTPUT.relative_to(ROOT)}.")


if __name__ == "__main__":
    main()
