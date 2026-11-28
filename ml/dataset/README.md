# Interview Question Dataset

This folder holds the question bank used by our own interview model (Option C).
Phase 1 defines the format and ships a small DSA sample. Later phases grow the
DSA set to 150–300 questions and add other tech stacks using the same format.

```
ml/
├── raw/                    ← downloaded source data (not in git)
└── dataset/
    ├── README.md           ← this guide
    ├── question-schema.ts  ← the question format, shared by the scripts below
    ├── validate.ts         ← format checker (npm run dataset:validate)
    ├── import-leetcode.ts  ← builds candidates from LeetCodeDataset (npm run dataset:import)
    ├── draft-candidates.ts ← drafts missing fields with Ollama (npm run dataset:draft)
    ├── promote-candidates.ts ← moves reviewed candidates into questions.json (npm run dataset:promote)
    ├── export-csv.ts       ← writes CSV copies for Excel / Google Sheets (npm run dataset:csv)
    └── dsa/
        ├── questions.json  ← reviewed DSA questions (domain = "dsa") — the real question bank
        ├── questions.csv   ← CSV copy of questions.json (generated)
        ├── candidates.json ← imported questions waiting for review (not in git)
        └── candidates.csv  ← CSV copy of candidates.json (generated, not in git)
```

Each domain gets its own folder with a `questions.json` file, e.g. `react/questions.json`,
`dbms/questions.json`. The validator automatically checks every domain folder.

## Question fields

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Unique ID: `<domain>-<topic-code>-<number>`, e.g. `dsa-arr-001`. Never reuse or renumber. |
| `domain` | string | yes | Tech stack. Must match the folder name (`dsa`, later `react`, `dbms`, …). |
| `topic` | string | yes | Sub-area inside the domain (see DSA topics below). |
| `difficulty` | `"EASY"` \| `"MEDIUM"` \| `"HARD"` | yes | Same values as `InterviewDifficulty` in `prisma/schema.prisma`. |
| `type` | `"CONCEPTUAL"` \| `"CODING"` | yes | Conceptual = explain verbally. Coding = write code that is tested. |
| `question` | string | yes | Exactly what the interviewer asks the candidate. |
| `reference_answer` | string | yes | A model answer a strong candidate would give. Used to grade answers. |
| `key_points` | string[] | yes (≥ 2) | Separate, checkable ideas a good answer must mention. The grading model marks each one covered or missed. |
| `time_complexity` | string | yes | Optimal time complexity, e.g. `O(n)`. Use `"N/A"` for purely conceptual questions. |
| `space_complexity` | string | yes | Optimal extra space, e.g. `O(1)`. Use `"N/A"` if not applicable. |
| `follow_ups` | string[] | yes (may be empty) | Questions to ask when the answer is partial or to go deeper. |
| `function_signature` | string | coding only | Signature the candidate implements, e.g. `def two_sum(nums: list[int], target: int) -> list[int]`. |
| `test_cases` | `{ input, expected }[]` | coding only (≥ 2) | `input` is an object of named arguments; `expected` is the return value. Include at least one edge case. |
| `tags` | string[] | no | Extra labels, e.g. `["two-pointers", "classic"]`. |
| `source` | string | no | Where the question came from, e.g. `original`, `adapted:leetcode-1`. |

## How to label difficulty

Label by how hard it is for a typical final-year student in an interview, not by how
long the solution is.

**EASY**
- One concept, direct approach, no optimisation trick needed.
- A brute-force or textbook solution is the expected answer.
- Examples: reverse an array, binary search, difference between a stack and a queue.

**MEDIUM**
- Combines two ideas, or the naive solution is too slow and needs a known optimisation
  (hash map, two pointers, sliding window, BFS/DFS).
- Edge cases matter but are standard.
- Examples: two-sum with a hash map, longest substring without repeating characters,
  detect a cycle in a linked list.

**HARD**
- Needs an advanced technique (dynamic programming, Dijkstra, monotonic stack, binary search
  on the answer) or a non-obvious insight.
- Several tricky edge cases, or the optimal complexity is hard to reach.
- Examples: edit distance, longest increasing subsequence in O(n log n), trapping rain water.

If two labellers disagree, discuss it and pick the higher level only if the optimisation is
required to pass. Keep a rough balance per topic: about **40% easy, 40% medium, 20% hard**.

## DSA topics

Use exactly these values for `topic` in the DSA domain:

| Topic | ID code |
|---|---|
| `arrays` | `arr` |
| `strings` | `str` |
| `linked-lists` | `ll` |
| `stacks-queues` | `sq` |
| `hashing` | `hash` |
| `searching-sorting` | `ss` |
| `recursion` | `rec` |
| `trees` | `tree` |
| `graphs` | `graph` |
| `dynamic-programming` | `dp` |

To add a topic, add it to this table and to `DOMAIN_TOPICS` in `validate.ts`.

## Writing good key points

- One idea per key point, short enough to check against an answer.
- Include the approach, the complexity, and the important edge case.
- Bad: `"Explains the solution well"`. Good: `"Uses a hash map from value to index"`.

## Adding a new tech stack

1. Create a folder named after the domain, e.g. `ml/dataset/react/`.
2. Add its topics to `DOMAIN_TOPICS` in `validate.ts` and a topic table to this README.
3. Write `questions.json` with the same fields. `CONCEPTUAL` questions do not need test cases.
4. Run `npm run dataset:validate`.

## Importing DSA questions from LeetCodeDataset

We seed the DSA bank from [newfacade/LeetCodeDataset](https://huggingface.co/datasets/newfacade/LeetCodeDataset)
(Apache-2.0, 2,869 Python problems labelled Easy/Medium/Hard).

1. Download the two files into `ml/raw/` (about 101 MB, ignored by git):

   ```bash
   mkdir -p ml/raw
   curl -L -o ml/raw/LeetCodeDataset-train.jsonl "https://huggingface.co/datasets/newfacade/LeetCodeDataset/resolve/main/LeetCodeDataset-train.jsonl?download=true"
   curl -L -o ml/raw/LeetCodeDataset-test.jsonl "https://huggingface.co/datasets/newfacade/LeetCodeDataset/resolve/main/LeetCodeDataset-test.jsonl?download=true"
   ```

2. Build the shortlist:

   ```bash
   npm run dataset:import
   ```

   This writes `ml/dataset/dsa/candidates.json` with **300 problems: 120 easy, 120 medium, 60 hard**,
   about 30 per topic. Re-running it gives the same result, so do your review edits only after
   you are happy with the shortlist. Once any candidate is drafted or reviewed, the import refuses
   to overwrite the file unless you pass `--force`.

What the import does:
- `Easy/Medium/Hard` → `EASY/MEDIUM/HARD`.
- LeetCode tags → one of our topics (first match wins, most specific first: dynamic programming,
  linked lists, trees, graphs, stacks/queues, recursion, BFS/DFS → graphs, searching/sorting,
  hashing, strings, arrays). Problems with no DSA topic (pure maths, bit tricks, etc.) are skipped.
- Starter code → `function_signature`; up to 5 sample inputs/outputs → `test_cases`
  (cases with no answer, errors, or numbers too large for JSON are dropped).
- Older (lower-numbered) LeetCode problems are picked first, as they are the classic interview ones.
- LeetCode problems already in `questions.json` are skipped. Candidate IDs start at `101` per topic
  (e.g. `dsa-dp-101`) so they never clash with hand-written questions (`001`–`100`).
- Each candidate has a `review` block with the original title, the reference solution code and a
  to-do list. `reference_answer`, `key_points` and the complexities start empty.

### Review workflow

Each candidate moves through `review.status`:

```
needs_review  ──(npm run dataset:draft)──►  drafted  ──(you check and fix)──►  reviewed  ──(npm run dataset:promote)──►  questions.json
```

**1. Draft the missing fields with Ollama** (needs Ollama running with the model pulled,
e.g. `docker compose up -d ollama` then `docker exec human-ai-ollama ollama pull qwen2.5:3b`):

```bash
npm run dataset:draft -- --limit 10
```

For each candidate it writes: the question rewritten in our own words, an explanation-style
`reference_answer`, 3–5 `key_points`, both complexities and `follow_ups`. The original statement is
kept in `review.original_question` so you can compare. Progress is saved after every candidate, so you
can stop and re-run at any time. Options:

| Option | Meaning |
|---|---|
| `--limit N` | Draft at most N candidates (default 10). |
| `--id dsa-dp-101` | Draft (or redraft) one specific candidate. |
| `--redraft` | Also redraft candidates already marked `drafted`. Reviewed ones are never touched. |
| `--model name` | Use another Ollama model (default `OLLAMA_MODEL` or `qwen2.5:3b`). |

A small local model makes mistakes, so drafts are only a starting point.

**2. Review each drafted candidate** in `candidates.json`:

- The rewritten `question` asks the same task as `review.original_question`, in our own words.
- `reference_answer`, `key_points` and the complexities are correct (compare with `review.solution_code`).
- The difficulty label and test cases make sense.
- Then set `review.status` to `"reviewed"`.

**3. Promote reviewed candidates** into the real question bank:

```bash
npm run dataset:promote -- --dry-run
```

```bash
npm run dataset:promote
```

Only candidates that are `reviewed` **and** pass every format check are moved (without the `review`
block). Anything incomplete stays in `candidates.json` with the reason printed.

See progress at any time with:

```bash
npm run dataset:validate -- --candidates
```

It shows the count per review status, how many are ready to promote, and which fields are still missing.

In the project report, describe this as LLM-assisted dataset creation with human verification: Ollama
only drafts training data, every item is checked by a person, and the interview itself uses our own model.

## Viewing the dataset in Excel or Google Sheets

```bash
npm run dataset:csv
```

This writes `questions.csv` and `candidates.csv` next to the JSON files (add `-- --domain <name>` for
another domain). Each row is one question with its review status, original and rewritten question,
reference answer, numbered key points and follow-ups, complexities, test cases and source.

The CSV files are a **read-only view**: always edit the JSON files, then export again. `questions.csv` is
committed, so re-run `npm run dataset:csv` after every `dataset:promote` to keep it in step with
`questions.json`. `candidates.csv` is not committed because it contains the original LeetCode text.

## Checking the dataset

```bash
npm run dataset:validate
```

It checks every field, unique IDs, that the domain matches the folder, that coding
questions have a signature and test cases, and prints counts by difficulty, type and topic.
