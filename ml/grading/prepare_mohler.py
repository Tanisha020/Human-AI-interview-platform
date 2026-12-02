"""Converts the Mohler ASAG dataset into our grading format.

Source: nkazi/MohlerASAG on Hugging Face (CC-BY-4.0), open-ended answers.
Cite: Mohler, Bunescu and Mihalcea (2011), "Learning to Grade Short Answer Questions using
Semantic Similarity Measures and Dependency Graph Alignments", ACL 2011.

Run: ml/.venv/bin/python ml/grading/prepare_mohler.py
"""
import html
import re
import sys

import pandas as pd

from common import ROOT, SOURCES_DIR, make_example, print_counts, write_jsonl

RAW_FILE = ROOT / "ml" / "raw" / "mohler" / "raw-oe-00001.parquet"
OUTPUT = SOURCES_DIR / "mohler.jsonl"


def clean(text) -> str:
    text = html.unescape(str(text or ""))
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def main() -> None:
    if not RAW_FILE.exists():
        sys.exit(f"Missing {RAW_FILE}. See ml/grading/README.md for the download command.")

    frame = pd.read_parquet(RAW_FILE)
    rows = []
    skipped = 0
    for record in frame.itertuples(index=False):
        answer = clean(record.student_answer)
        # "Not answered" is a blank, not an answer to grade.
        if not answer or answer.lower().strip(" .") == "not answered":
            skipped += 1
            continue
        # E01.Q01.A00 -> question group E01.Q01. score_avg is already on 0-5 for every exercise.
        question_key = record.id.rsplit(".", 1)[0]
        rows.append(
            make_example(
                example_id=f"mohler-{record.id}",
                source="mohler",
                domain="cs-general",
                question_id=f"mohler-{question_key}",
                question=clean(record.question),
                reference_answer=clean(record.instructor_answer),
                student_answer=answer,
                score=float(record.score_avg) / 5.0,
                meta={
                    "score_0_5": float(record.score_avg),
                    "grader_1": float(record.score_grader_1),
                    "grader_2": float(record.score_grader_2),
                    "exercise": record.id.split(".")[0],
                },
            )
        )

    count = write_jsonl(OUTPUT, rows)
    print(f"Wrote {count} Mohler examples to {OUTPUT.relative_to(ROOT)} (skipped {skipped} blank).")
    print(f"  Questions: {len({row['question_id'] for row in rows})}")
    print_counts("Label", rows, "label")
    print_counts("Split", rows, "split")


if __name__ == "__main__":
    main()
