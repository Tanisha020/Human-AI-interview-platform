# Training the answer grader (Phase 4)

| File | Purpose |
|---|---|
| `metrics.py` | Metrics shared by every grader |
| `baselines.py` | Simple graders the trained model must beat |
| `train_grader.py` | Fine-tunes DistilRoBERTa to predict a score from 0 to 1 |
| `train_grader.ipynb` | Runs `train_grader.py` on a free Google Colab GPU |
| `results/` | Saved results |

## Baselines

```bash
ml/.venv/bin/pip install -r ml/training/requirements-baselines.txt
```

```bash
ml/.venv/bin/python ml/training/baselines.py --semantic
```

## Train on Colab

1. Open `train_grader.ipynb` at https://colab.research.google.com (File > Upload notebook).
2. Choose Runtime > Change runtime type > T4 GPU, and run the cells in order.
3. Upload the four files it asks for. Do not upload `test.jsonl`.
4. Unzip the downloaded `grader-package.zip` into `ml/models/` (not in git).

The best epoch and seed are chosen by the mean QWK over the validation sources. The report should give
the mean and spread over the three seeds, not only the best one. The test data is used once, at the end.

The grader is an existing language model fine-tuned on our data. It is not trained from scratch.
