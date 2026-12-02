"""Builds labelled answers for our own question bank from each question's key points (no LLM needed).

For every question it writes up to 6 answers whose score is known exactly from the key points they contain:
  1-2 correct - the reference answer (training only), and all key points in a shuffled order       (score 1.0)
  2 partial  - about 60% of the key points, and 1-2 key points with a vague line (score = covered / total)
  2 wrong    - another question's approach (same split), and a non-answer                    (score 0.0)
The text is less natural than a real candidate's, so these are mixed with Mohler and LLM-written answers.

Run: ml/.venv/bin/python ml/grading/make_template_answers.py
"""
import math
import random

from common import (
    ROOT,
    SOURCES_DIR,
    load_questions,
    make_example,
    normalise,
    print_counts,
    same_group,
    split_for,
    write_jsonl,
)

OUTPUT = SOURCES_DIR / "synthetic_template.jsonl"

# Each split has its own lines, so no stock sentence seen in training appears in val or test.
VAGUE_LINES = {
    "train": [
        "I am not fully sure about the rest.",
        "I think that is the main idea, but I would need to check the details.",
        "That is roughly how I would start.",
    ],
    "val": ["Beyond that I would have to think more.", "I can't remember the remaining part."],
    "test": ["The other details escape me right now.", "Past this point I would be guessing."],
}
NON_ANSWERS = {
    "train": [
        "I don't know this one, sorry.",
        "I have not studied this topic yet.",
        "I would store everything in a database table and run a query on it.",
        "We can just print the input, that should be enough.",
        "I would ask a senior developer how to do it.",
    ],
    "val": [
        "No idea, can we move to another question?",
        "I would return the first value every time.",
        "I'd look for a ready-made library and call it.",
    ],
    "test": [
        "Honestly, nothing comes to mind here.",
        "I would pick an output at random.",
        "I'd search online for a finished solution.",
    ],
}


def as_sentences(points):
    return " ".join(point.rstrip(".") + "." for point in points)


def approach_points(question):
    """Key points without complexity statements, which are often true of other questions too."""
    return [point for point in question["key_points"] if "O(" not in point]


def usable_donor(donor, question):
    """Same split, not a repeat of the question, and sharing no key point with it."""
    own = {normalise(point) for point in question["key_points"]}
    return (
        donor["id"] != question["id"]
        and split_for(donor["id"]) == split_for(question["id"])
        and not same_group(donor["id"], question["id"])
        and bool(approach_points(donor))
        and not own & {normalise(point) for point in donor["key_points"]}
    )


def build(question, donors, rng):
    split = split_for(question["id"])
    points = question["key_points"]
    total = len(points)
    indices = list(range(total))
    base = dict(
        source="synthetic_template",
        domain=question["domain"],
        question_id=question["id"],
        question=question["question"],
        reference_answer=question["reference_answer"],
        key_points=points,
        topic=question["topic"],
        difficulty=question["difficulty"],
    )

    def example(kind, number, answer, covered, meta=None):
        return make_example(
            example_id=f"tmpl-{question['id']}-{kind}-{number}",
            student_answer=answer,
            score=len(covered) / total if total else 0.0,
            key_points_covered=sorted(covered),
            meta={"kind": kind, **(meta or {})},
            **base,
        )

    rows = []
    # Copying the reference answer is too easy, so it is never used to judge the model.
    if split == "train":
        rows.append(example("correct", 1, question["reference_answer"], indices))

    shuffled = indices[:]
    rng.shuffle(shuffled)
    rows.append(example("correct", 2, as_sentences(points[i] for i in shuffled), indices))

    half = sorted(rng.sample(indices, min(total - 1, math.ceil(total * 0.6))))
    rows.append(example("partial", 1, as_sentences(points[i] for i in half), half))

    one = sorted(rng.sample(indices, 2 if total >= 4 else 1))
    rows.append(
        example("partial", 2, f"{as_sentences(points[i] for i in one)} {rng.choice(VAGUE_LINES[split])}", one)
    )

    if donors:
        other = rng.choice(donors)
        rows.append(
            example(
                "wrong", 1, as_sentences(approach_points(other)[:3]), [], {"answers_question": other["id"]}
            )
        )
    rows.append(example("wrong", 2, rng.choice(NON_ANSWERS[split]), []))
    return rows


def main() -> None:
    questions = [q for q in load_questions() if len(q.get("key_points", [])) >= 2]
    by_topic = {}
    for question in questions:
        by_topic.setdefault((question["domain"], question["topic"]), []).append(question)

    rows = []
    for question in questions:
        rng = random.Random(question["id"])  # same output on every run
        others = [q for q in by_topic[(question["domain"], question["topic"])] if usable_donor(q, question)]
        rows.extend(build(question, others, rng))

    count = write_jsonl(OUTPUT, rows)
    print(f"Wrote {count} template answers for {len(questions)} questions to {OUTPUT.relative_to(ROOT)}.")
    print_counts("Label", rows, "label")
    print_counts("Split", rows, "split")


if __name__ == "__main__":
    main()
