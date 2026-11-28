"""Uses a local Ollama model to write realistic candidate answers (correct, partial, wrong) for our questions.

Each generated answer says which key points it covers; its score is covered / total key points,
so the label comes from the key points, not from the model's opinion. Progress is saved after every
question, so the script can be stopped and re-run; questions already done are skipped.

Run: ml/.venv/bin/python ml/grading/generate_answers.py [--limit 20] [--model qwen2.5:3b]
"""
import argparse
import json
import os
import urllib.error
import urllib.request

from common import ROOT, SOURCES_DIR, load_questions, make_example, read_jsonl

OUTPUT = SOURCES_DIR / "synthetic_llm.jsonl"
KINDS = ("correct", "partial", "partial", "wrong")


def call_ollama(base_url, model, prompt, timeout):
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "format": "json",
            "keep_alive": "10m",
            "options": {"temperature": 0.8, "num_predict": 1500},
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url}/api/chat", data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())["message"]["content"]


def build_prompt(question):
    points = "\n".join(f"{i}. {point}" for i, point in enumerate(question["key_points"]))
    return f"""You are simulating candidates answering a spoken DSA interview question.

Question: {question["question"]}
Reference answer: {question["reference_answer"]}
Key points (numbered from 0):
{points}

Write 4 different candidate answers, spoken style, 1-5 sentences each, no code:
1. a correct answer that covers every key point in the candidate's own words
2. a partial answer that covers only some key points
3. a different partial answer that covers fewer key points or has a small mistake
4. a wrong answer that sounds confident but uses an incorrect approach

Return ONLY JSON: {{"answers": [{{"kind": "correct|partial|wrong", "answer": "...", "covered": [key point numbers]}}]}}"""


def parse(content, total):
    answers = json.loads(content).get("answers", [])
    cleaned = []
    for item in answers:
        text = str(item.get("answer", "")).strip()
        kind = item.get("kind")
        covered = sorted({int(i) for i in item.get("covered", []) if str(i).isdigit() and int(i) < total})
        if len(text) < 15 or kind not in ("correct", "partial", "wrong"):
            continue
        if kind == "wrong":
            covered = []
        cleaned.append((kind, text, covered))
    if len(cleaned) < 3:
        raise ValueError(f"only {len(cleaned)} usable answers")
    return cleaned


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--model", default=os.environ.get("OLLAMA_MODEL", "qwen2.5:3b"))
    parser.add_argument("--base-url", default=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"))
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()

    try:
        urllib.request.urlopen(f"{args.base_url}/api/tags", timeout=5).read()
    except (urllib.error.URLError, OSError):
        raise SystemExit(f"Cannot reach Ollama at {args.base_url}. Start it and try again.")

    existing = read_jsonl(OUTPUT)
    done = {row["question_id"] for row in existing}
    todo = [q for q in load_questions() if len(q.get("key_points", [])) >= 2 and q["id"] not in done]
    todo = todo[: args.limit]
    print(f"{len(done)} questions already have LLM answers; generating for {len(todo)} more with {args.model}.")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    failed = []
    with OUTPUT.open("a", encoding="utf-8") as handle:
        for position, question in enumerate(todo, start=1):
            total = len(question["key_points"])
            print(f"  [{position}/{len(todo)}] {question['id']} ... ", end="", flush=True)
            result = None
            for _ in range(2):
                try:
                    result = parse(call_ollama(args.base_url, args.model, build_prompt(question), args.timeout), total)
                    break
                except Exception as error:  # noqa: BLE001 - retry once, then report
                    last_error = error
            if result is None:
                failed.append(question["id"])
                print(f"failed: {last_error}")
                continue
            for number, (kind, text, covered) in enumerate(result, start=1):
                row = make_example(
                    example_id=f"llm-{question['id']}-{number}",
                    source="synthetic_llm",
                    domain=question["domain"],
                    question_id=question["id"],
                    question=question["question"],
                    reference_answer=question["reference_answer"],
                    key_points=question["key_points"],
                    student_answer=text,
                    score=len(covered) / total,
                    key_points_covered=covered,
                    topic=question["topic"],
                    difficulty=question["difficulty"],
                    meta={"kind": kind, "generated_by": f"ollama:{args.model}"},
                )
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()
            print(f"{len(result)} answers")

    print(f"Done. Failed: {len(failed)}" + (f" ({', '.join(failed)})" if failed else ""))
    print(f"Output: {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
