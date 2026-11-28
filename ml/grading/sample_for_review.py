"""Writes a blind sample of generated answers to a CSV for a person to score from 0 to 5.

The intended score is hidden, so the reviewer is not influenced. After scoring, run agreement.py.

Run: ml/.venv/bin/python ml/grading/sample_for_review.py [--size 200] [--force]
"""
import argparse
import csv
import random

from common import REVIEW_DIR, ROOT, SOURCES_DIR, read_jsonl

OUTPUT = REVIEW_DIR / "human_review.csv"
SYNTHETIC_SOURCES = ("synthetic_template.jsonl", "synthetic_llm.jsonl")
COLUMNS = [
    "review_id",
    "example_id",
    "question",
    "reference_answer",
    "key_points",
    "student_answer",
    "your_score_0_5",
    "notes",
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--force", action="store_true", help="overwrite a sheet that already has scores")
    args = parser.parse_args()

    if OUTPUT.exists() and not args.force:
        with OUTPUT.open(encoding="utf-8-sig") as handle:
            if any(row.get("your_score_0_5", "").strip() for row in csv.DictReader(handle)):
                raise SystemExit(f"{OUTPUT.relative_to(ROOT)} already has scores. Use --force to replace it.")

    rows = [row for name in SYNTHETIC_SOURCES for row in read_jsonl(SOURCES_DIR / name)]
    if not rows:
        raise SystemExit("No generated answers yet. Run make_template_answers.py first.")

    # Same number of correct / partial / wrong answers, so every kind gets checked.
    rng = random.Random(args.seed)
    by_label = {}
    for row in rows:
        by_label.setdefault(row["label"], []).append(row)
    sample = []
    for position, label in enumerate(sorted(by_label)):
        wanted = args.size // len(by_label) + (1 if position < args.size % len(by_label) else 0)
        group = by_label[label]
        sample.extend(rng.sample(group, min(wanted, len(group))))
    rng.shuffle(sample)

    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        for number, row in enumerate(sample, start=1):
            writer.writerow(
                {
                    "review_id": number,
                    "example_id": row["example_id"],
                    "question": row["question"],
                    "reference_answer": row["reference_answer"],
                    "key_points": "\n".join(f"{i + 1}. {p}" for i, p in enumerate(row["key_points"])),
                    "student_answer": row["student_answer"],
                    "your_score_0_5": "",
                    "notes": "",
                }
            )
    print(f"Wrote {len(sample)} answers to {OUTPUT.relative_to(ROOT)}.")
    print("Open it in Excel or Google Sheets, fill your_score_0_5 (0 = wrong ... 5 = fully correct),")
    print("save as CSV, then run: ml/.venv/bin/python ml/grading/agreement.py")


if __name__ == "__main__":
    main()
