"""Metrics shared by the baselines and the trained grader. Scores are 0-1."""
import numpy as np

LABELS = ("correct", "partial", "wrong")


def to_label(score):
    return "correct" if score >= 0.8 else "partial" if score >= 0.4 else "wrong"


def to_grade(scores):
    """0-1 scores to whole grades 0-5, rounding halves up."""
    return np.floor(np.clip(scores, 0, 1) * 5 + 0.5 + 1e-9).astype(int)


def qwk(a, b, levels=6):
    observed = np.zeros((levels, levels))
    np.add.at(observed, (a, b), 1)
    expected = np.outer(observed.sum(1), observed.sum(0)) / len(a)
    grid = np.arange(levels)
    weights = (grid[:, None] - grid[None, :]) ** 2
    denominator = (weights * expected).sum()
    return float("nan") if denominator == 0 else 1 - (weights * observed).sum() / denominator


def evaluate(true, predicted):
    true = np.asarray(true, float)
    predicted = np.clip(np.asarray(predicted, float), 0, 1)
    constant = np.ptp(true) < 1e-12 or np.ptp(predicted) < 1e-12
    true_labels = np.array([to_label(x) for x in true])
    labels = np.array([to_label(x) for x in predicted])
    f1 = []
    for label in LABELS:
        hit = ((true_labels == label) & (labels == label)).sum()
        total = (true_labels == label).sum() + (labels == label).sum()
        f1.append(2 * hit / total if total else 0.0)
    return {
        "n": len(true),
        "pearson": float("nan") if constant else float(np.corrcoef(true, predicted)[0, 1]),
        "qwk": float(qwk(to_grade(true), to_grade(predicted))),
        "mae": float(np.abs(true - predicted).mean() * 5),  # points out of 5
        "accuracy": float((true_labels == labels).mean()),
        "macro_f1": float(np.mean(f1)),
    }
