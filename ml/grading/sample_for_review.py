"""Writes a blind sample of generated answers to a CSV for a person to score from 0 to 5.

The intended score is hidden, so the reviewer is not influenced. After scoring, run agreement.py.

Run: ml/.venv/bin/python ml/grading/sample_for_review.py [--size 200] [--force]
"""
import argparse
import csv
import hashlib
import random

from common import REVIEW_DIR, ROOT, SOURCES_DIR, read_jsonl

OUTPUT = REVIEW_DIR / "human_review.csv"
SYNTHETIC_SOURCES = ("synthetic_template.jsonl", "synthetic_llm.jsonl")
COLUMNS = [
    "review_id",
    "answer_code",
    "question",
    "reference_answer",
    "key_points",
    "student_answer",
    "your_score_0_5",
    "notes",
]


# Half the sheet comes from the test split, because human-scored test answers matter most.
SPLIT_SHARE = {"test": 0.5, "val": 0.25, "train": 0.25}


def answer_code(example_id: str) -> str:
    """Hides ids such as 'tmpl-...-wrong-1', which would give the score away."""
    return hashlib.md5(example_id.encode("utf-8")).hexdigest()[:12]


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

    # Equal correct / partial / wrong inside each split.
    rng = random.Random(args.seed)
    cells = {}
    for row in rows:
        cells.setdefault((row["split"], row["label"]), []).append(row)
    sample = []
    labels = sorted({row["label"] for row in rows})
    for split, share in SPLIT_SHARE.items():
        target = round(args.size * share)
        for position, label in enumerate(labels):
            wanted = target // len(labels) + (1 if position < target % len(labels) else 0)
            group = cells.get((split, label), [])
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
                    "answer_code": answer_code(row["example_id"]),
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
