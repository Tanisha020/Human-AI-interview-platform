"""Divides the Mohler train and validation questions into 5 fixed groups (folds.json).

Repeated questions stay together. Test questions are never included.
Run: ml/.venv/bin/python ml/training/make_folds.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "grading"))
from common import DATA_DIR, group_of, read_jsonl  # noqa: E402

FOLDS = 5


def main():
    rows = read_jsonl(DATA_DIR / "train.jsonl") + read_jsonl(DATA_DIR / "val.jsonl")
    rows = [row for row in rows if row["source"] == "mohler"]
    sizes, members = {}, {}
    for row in rows:
        group = group_of(row["question_id"])
        sizes[group] = sizes.get(group, 0) + 1
        members.setdefault(group, set()).add(row["question_id"])
    totals, folds = [0] * FOLDS, {}
    for group in sorted(sizes, key=lambda g: (-sizes[g], g)):  # largest first, into the smallest fold
        fold = totals.index(min(totals))
        totals[fold] += sizes[group]
        for question in sorted(members[group]):
            folds[question] = fold
    (HERE / "folds.json").write_text(json.dumps(folds, indent=1) + "\n")
    print(f"{len(folds)} questions, answers per fold: {totals}")


if __name__ == "__main__":
    main()
