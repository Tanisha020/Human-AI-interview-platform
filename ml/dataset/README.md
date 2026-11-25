# Interview Question Dataset

This folder holds the question bank used by our own interview model (Option C).
Phase 1 defines the format and ships a small DSA sample. Later phases grow the
DSA set to 150–300 questions and add other tech stacks using the same format.

```
ml/dataset/
├── README.md          ← this guide
├── validate.ts        ← format checker (npm run dataset:validate)
└── dsa/
    └── questions.json ← DSA questions (domain = "dsa")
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

## Checking the dataset

```bash
npm run dataset:validate
```

It checks every field, unique IDs, that the domain matches the folder, that coding
questions have a signature and test cases, and prints counts by difficulty, type and topic.
