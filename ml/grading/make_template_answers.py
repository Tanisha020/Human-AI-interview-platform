"""Builds labelled answers for our own question bank from each question's key points (no LLM needed).

For every question it writes 6 answers whose score is known exactly from the key points they contain:
  2 correct  - the reference answer, and all key points in a shuffled order       (score 1.0)
  2 partial  - about 60% of the key points, and 1-2 key points with a vague line (score = covered / total)
  2 wrong    - another question's key points, and a non-answer                    (score 0.0)
The text is less natural than a real candidate's, so these are mixed with Mohler and LLM-written answers.

Run: ml/.venv/bin/python ml/grading/make_template_answers.py
"""
import math
import random

from common import ROOT, SOURCES_DIR, load_questions, make_example, print_counts, write_jsonl

OUTPUT = SOURCES_DIR / "synthetic_template.jsonl"

VAGUE_LINES = [
    "I am not fully sure about the rest.",
    "I think that is the main idea, but I would need to check the details.",
    "That is roughly how I would start.",
]
NON_ANSWERS = [
    "I don't know this one, sorry.",
    "I have not studied this topic yet.",
    "I would store everything in a database table and run a query on it.",
    "We can just print the input, that should be enough.",
    "I would ask a senior developer how to do it.",
]


def as_sentences(points):
    return " ".join(point.rstrip(".") + "." for point in points)


def build(question, others_in_topic, rng):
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

    rows = [example("correct", 1, question["reference_answer"], indices)]

    shuffled = indices[:]
    rng.shuffle(shuffled)
    rows.append(example("correct", 2, as_sentences(points[i] for i in shuffled), indices))

    half = sorted(rng.sample(indices, min(total - 1, math.ceil(total * 0.6))))
    rows.append(example("partial", 1, as_sentences(points[i] for i in half), half))

    one = sorted(rng.sample(indices, 2 if total >= 4 else 1))
    rows.append(
        example("partial", 2, f"{as_sentences(points[i] for i in one)} {rng.choice(VAGUE_LINES)}", one)
    )

    if others_in_topic:
        other = rng.choice(others_in_topic)
        rows.append(
            example(
                "wrong", 1, as_sentences(other["key_points"][:3]), [], {"answers_question": other["id"]}
            )
        )
    rows.append(example("wrong", 2, rng.choice(NON_ANSWERS), []))
    return rows


def main() -> None:
    questions = [q for q in load_questions() if len(q.get("key_points", [])) >= 2]
    by_topic = {}
    for question in questions:
        by_topic.setdefault((question["domain"], question["topic"]), []).append(question)

    rows = []
    for question in questions:
        rng = random.Random(question["id"])  # same output on every run
        others = [q for q in by_topic[(question["domain"], question["topic"])] if q["id"] != question["id"]]
        rows.extend(build(question, others, rng))

    count = write_jsonl(OUTPUT, rows)
    print(f"Wrote {count} template answers for {len(questions)} questions to {OUTPUT.relative_to(ROOT)}.")
    print_counts("Label", rows, "label")
    print_counts("Split", rows, "split")


if __name__ == "__main__":
    main()
