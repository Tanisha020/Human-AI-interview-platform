# Answer Grading Dataset (Phase 3)

Training data for our own answer-grading model (Phase 4). Each example is a question, its reference
answer, a candidate's answer, and the score that answer deserves. The model learns to predict the score.

```
ml/
├── requirements.txt            ← Python packages (pandas, pyarrow)
├── .venv/                      ← Python environment (not in git)
├── raw/mohler/                 ← downloaded Mohler data (not in git)
└── grading/
    ├── common.py               ← shared format, labels, split rule
    ├── prepare_mohler.py       ← Mohler → data/sources/mohler.jsonl
    ├── make_template_answers.py← our questions → data/sources/synthetic_template.jsonl
    ├── generate_answers.py     ← our questions + Ollama → data/sources/synthetic_llm.jsonl
    ├── sample_for_review.py    ← blind sample → review/human_review.csv
    ├── agreement.py            ← your scores → agreement numbers + data/sources/human.jsonl
    ├── build_dataset.py        ← all sources → data/train.jsonl, val.jsonl, test.jsonl
    ├── review/human_review.csv ← the sheet you score
    └── data/
        ├── sources/*.jsonl     ← one file per source
        ├── train.jsonl  val.jsonl  test.jsonl
        └── stats.json
```

## Setup (once)

```bash
python3 -m venv ml/.venv
```

```bash
ml/.venv/bin/pip install -r ml/requirements.txt
```

```bash
mkdir -p ml/raw/mohler && curl -L -o ml/raw/mohler/raw-oe-00001.parquet "https://huggingface.co/datasets/nkazi/MohlerASAG/resolve/main/data/raw-oe-00001.parquet"
```

## Example format (one JSON object per line)

| Field | Description |
|---|---|
| `example_id` | Unique id, e.g. `mohler-E01.Q01.A00`, `tmpl-dsa-arr-001-partial-1`, `human-…` |
| `source` | `mohler`, `synthetic_template`, `synthetic_llm` or `human` |
| `domain` | `dsa` for our questions, `cs-general` for Mohler (C++/data-structures course) |
| `question_id` | Question the answer belongs to (`dsa-arr-001`, `mohler-E01.Q01`) |
| `topic`, `difficulty` | From our question bank; `null` for Mohler |
| `question`, `reference_answer` | The question and the model answer |
| `key_points` | Our key points (empty for Mohler) |
| `student_answer` | The answer being graded |
| `score` | **0 to 1** — what the model learns to predict |
| `label` | `correct` (score ≥ 0.8), `partial` (≥ 0.4) or `wrong` |
| `key_points_covered` | Indices of key points the answer covers (synthetic only) |
| `split` | `train`, `val` or `test` |
| `meta` | Source details (original 0–5 scores, kind of answer, generator, notes) |

## Sources

| Source | Examples | How the score is set |
|---|---|---|
| **Mohler** | 2,260 (13 "not answered" rows removed) | Average of two human graders, 0–5, divided by 5 |
| **Template** | 1,779 (5–6 per question) | Set by rule: key points covered ÷ total. Not checked by a person yet |
| **LLM** (optional) | 4 per question | Ollama writes natural answers and says which key points they cover |
| **Human** | your sample | Your own 0–5 score, divided by 5 |

**Mohler** — Mohler, Bunescu and Mihalcea (2011), *Learning to Grade Short Answer Questions using
Semantic Similarity Measures and Dependency Graph Alignments*, ACL 2011
([paper](https://aclanthology.org/P11-1076)); data from
[nkazi/MohlerASAG](https://huggingface.co/datasets/nkazi/MohlerASAG) (CC-BY-4.0). Cite both in the report.
Answers are from a University of North Texas data-structures/C++ course; scores lean high
(about 72% of answers are "correct"), which the synthetic answers balance out.

**Template answers** — for every question: all key points, plus the reference answer in training only (correct), about
60% of the key points and 1–2 key points with a vague line (partial), another question's approach from the same split and a
non-answer (wrong). The text is less natural than a real candidate's, which is why LLM-written and
Mohler answers are mixed in.

## Pipeline

```bash
ml/.venv/bin/python ml/grading/prepare_mohler.py
```

```bash
ml/.venv/bin/python ml/grading/make_template_answers.py
```

Optional, needs Ollama running (resumes where it stopped):

```bash
ml/.venv/bin/python ml/grading/generate_answers.py --limit 20
```

```bash
ml/.venv/bin/python ml/grading/build_dataset.py
```

Re-run `build_dataset.py` whenever a source changes.

## Human check (for the report)

1. Create a blind sample (200 generated answers, half from the test split, equal correct/partial/wrong; scores and ids are hidden):

   ```bash
   ml/.venv/bin/python ml/grading/sample_for_review.py
   ```

2. Open `ml/grading/review/human_review.csv` in Excel or Google Sheets, fill `your_score_0_5`
   (0 = wrong … 5 = fully correct; halves are fine), add `notes` if useful, and save as CSV.
   You can score part of it and continue later.
3. Measure agreement and save your scores:

   ```bash
   ml/.venv/bin/python ml/grading/agreement.py
   ```

   It prints Pearson correlation, Quadratic Weighted Kappa (QWK), label agreement and mean
   difference between your scores and the generated ones. QWK above 0.6 is good, above 0.8 very good.
   Your scores become `human` examples that replace the generated copies.
4. Re-run `build_dataset.py`.

## Train / validation / test split

The split is decided **per question** (a fixed hash of `question_id`: 70% train, 15% val, 15% test), so
every answer to a question lands in the same split. This stops the model from seeing a test question
during training, which would make its accuracy look better than it really is. Reworded repeats (for example "What is a queue?" in two Mohler exams) are listed in
`REPEATED_QUESTIONS` in `common.py` and share a split.

`build_dataset.py` refuses to write the files if the same question text or the same generated answer
appears in more than one split. It cannot detect new reworded repeats: add those to the list by hand.
Short human answers such as "push and pop" can still appear in more than one split.

## Known limits

- Template answers reuse key-point wording, so counting shared words already predicts their scores
  fairly well. Always report Mohler, template and human-scored results separately.
- A "wrong" template answer borrows another question's approach and may occasionally be partly right.
- Mohler has very few wrong answers in the test split, so its wrong-answer accuracy is unreliable.
- If you add or regroup questions, re-run every script that writes to `data/sources/`.
