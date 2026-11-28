"""Combines every source into data/train.jsonl, data/val.jsonl and data/test.jsonl.

Sources (in data/sources/): mohler.jsonl, synthetic_template.jsonl, synthetic_llm.jsonl, human.jsonl.
A human-scored answer replaces the generated answer it was scored from. The split is fixed per
question, so no question appears in more than one split.

Run: ml/.venv/bin/python ml/grading/build_dataset.py
"""
import json

from common import DATA_DIR, ROOT, SOURCES_DIR, print_counts, read_jsonl, write_jsonl

SOURCE_FILES = ("mohler.jsonl", "synthetic_template.jsonl", "synthetic_llm.jsonl", "human.jsonl")


def main() -> None:
    rows = []
    for name in SOURCE_FILES:
        part = read_jsonl(SOURCES_DIR / name)
        print(f"  {name:<26} {len(part):>5} examples")
        rows.extend(part)
    if not rows:
        raise SystemExit("No sources found. Run prepare_mohler.py and make_template_answers.py first.")

    replaced = {row["meta"]["replaces"] for row in rows if row["source"] == "human"}
    rows = [row for row in rows if row["example_id"] not in replaced]

    ids = [row["example_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise SystemExit("Duplicate example_id found across sources.")
    splits_per_question = {}
    for row in rows:
        splits_per_question.setdefault(row["question_id"], set()).add(row["split"])
    leaking = [qid for qid, splits in splits_per_question.items() if len(splits) > 1]
    if leaking:
        raise SystemExit(f"Questions in more than one split: {leaking[:5]}")

    print(f"\nTotal {len(rows)} examples ({len(replaced)} generated answers replaced by human scores).")
    for split in ("train", "val", "test"):
        part = [row for row in rows if row["split"] == split]
        write_jsonl(DATA_DIR / f"{split}.jsonl", part)
        questions = len({row["question_id"] for row in part})
        print(f"\n{split}: {len(part)} examples, {questions} questions")
        print_counts("Label", part, "label")
        print_counts("Source", part, "source")
        print_counts("Domain", part, "domain")

    stats = {
        "total": len(rows),
        "splits": {
            split: sum(1 for row in rows if row["split"] == split) for split in ("train", "val", "test")
        },
    }
    (DATA_DIR / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote data/train.jsonl, data/val.jsonl, data/test.jsonl and data/stats.json in {DATA_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
