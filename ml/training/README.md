# Training the answer grader (Phase 4)

| File | Purpose |
|---|---|
| `metrics.py` | Metrics shared by every grader |
| `baselines.py` | Simple graders the trained model must beat |
| `train_grader.py` | Fine-tunes DistilRoBERTa to predict a score from 0 to 1 |
| `make_folds.py`, `folds.json` | Fixed groups of Mohler questions for a fairer check |
| `cross_validate.py` | Compares six training setups and picks a winner |
| `train_grader.ipynb` | Runs round 2 on a free Google Colab GPU |
| `results/` | Saved results |

## Baselines

```bash
ml/.venv/bin/pip install -r ml/training/requirements-baselines.txt
```

```bash
ml/.venv/bin/python ml/training/baselines.py --semantic
```

## Round 1

DistilRoBERTa on all the training data. Results are in `results/round1-validation.json`; the code is in
commit `48f8489`. It beat the simple methods on error and label accuracy for real answers, but not on
correlation, and the check used only 7 Mohler questions.

## Round 2 on Colab

1. Open `train_grader.ipynb` at https://colab.research.google.com (File > Upload notebook).
2. Choose Runtime > Change runtime type > T4 GPU, and run the cells in order.
3. Upload the seven files it asks for. Do not upload `test.jsonl`.
4. Unzip the downloaded `grader-round2.zip` into `ml/models/` (not in git).

Winner rule, fixed before any round 2 result (see `cross_validate.py`): highest mean QWK over the five
groups of Mohler questions, and better than every simple method on both correlation and average error,
and a correlation of at least 0.85 on generated validation answers. Setups within 0.02 QWK count as tied,
and the simpler one wins. If none passes, that is the result.

The round 2 check questions include the training questions of round 1, so compare the two rounds only
through setup `plain/all`. Report the mean and spread over seeds, and use the test data once, at the end.

The grader is an existing language model fine-tuned on our data. It is not trained from scratch.

## Serving the trained checkpoint

After the Colab notebook completes and you extract `grader-round2.zip` into `ml/models/grader-round2`, run:

```powershell
pip install -r ml/grading/requirements-service.txt
$env:MODEL_DIR="ml/models/grader-round2"
python -m uvicorn ml.grading.model_service:app --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/health`. The model predicts a score on its training scale (0..1), returned as 0..10 for the interview platform. It does not independently predict dimension scores or qualitative strengths and weaknesses.
