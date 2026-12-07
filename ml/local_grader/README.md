# Local DSA-domain answer grader

This offline grader is intentionally small enough to train locally. It does not call Ollama
or a hosted inference API.

## Training method

The trainer reads the checked-in DSA question bank at `ml/dataset/dsa/questions.json`.
For every question with a reference answer and key points, it creates weakly supervised
examples representing full, partial and missing rubric coverage. It then trains a
word-unigram/bigram TF-IDF vectorizer with a Ridge regression score head (0..1).

These labels are derived from authored rubric coverage, not a human-graded candidate dataset.
The model is a genuine fitted local model, but should be treated as a demo baseline until
it is validated against independently human-scored DSA candidate answers.

## Setup and train

From the repository root:

```bash
python -m pip install -r ml/local_grader/requirements.txt
python ml/local_grader/train.py
```

This creates `ml/models/local-dsa-grader/model.joblib` and `metadata.json`.

## Start the model service

In a second terminal:

```bash
python -m uvicorn ml.local_grader.service:app --host 127.0.0.1 --port 8001
```

Check `http://127.0.0.1:8001/health` and use `POST /grade` for scoring.

## App settings

In `.env.local`:

```env
AI_PROVIDER=custom
QUESTION_SOURCE=bank
DOMAIN_GRADER_URL=http://127.0.0.1:8001
DOMAIN_GRADER_MODEL_DIR=ml/models/local-dsa-grader
```

The first introduction is acknowledged but not graded against a DSA rubric. Subsequent
technical questions come from the 315-question bank and are scored by this local model.
