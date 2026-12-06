"""Fine-tunes a small language model to predict an answer's score (0-1).

Uses train.jsonl to learn and val.jsonl to choose the best epoch and seed. It never reads test.jsonl.

Run: python train_grader.py --data DIR --out DIR [--seeds 1 2 3] [--epochs 5]
"""
import argparse
import json
import math
import random
import shutil
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

from metrics import evaluate


def load(path, limit=None, seed=0):
    with Path(path).open(encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle]
    if limit:
        random.Random(seed).shuffle(rows)
        rows = rows[:limit]
    return rows


def select_mix(rows, mix):
    """Keeps every real answer and a share of the generated ones: none, quarter or all."""
    real = [r for r in rows if not r["source"].startswith("synthetic")]
    generated = sorted((r for r in rows if r["source"].startswith("synthetic")), key=lambda r: r["example_id"])
    if mix == "none":
        generated = []
    elif mix == "quarter":
        generated = random.Random(0).sample(generated, len(generated) // 4)
    return real + generated


def encode(tokenizer, rows, max_length):
    first = [f"Question: {r['question']} Reference: {r['reference_answer']}" for r in rows]
    second = [r["student_answer"] for r in rows]
    return tokenizer(first, second, truncation="longest_first", max_length=max_length, padding=True, return_tensors="pt")


def pick_device():
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


@torch.no_grad()
def predict(model, tokenizer, rows, args, device):
    model.eval()
    output = []
    for start in range(0, len(rows), 64):
        batch = encode(tokenizer, rows[start : start + 64], args.max_length).to(device)
        output.append(torch.sigmoid(model(**batch).logits.squeeze(-1)).float().cpu().numpy())
    return np.concatenate(output)


def score_by_source(rows, predicted):
    truth = np.array([r["score"] for r in rows])
    sources = np.array([r["source"] for r in rows])
    return {s: evaluate(truth[sources == s], predicted[sources == s]) for s in sorted(set(sources))}


def selection_score(results):
    """Mean QWK over sources, so the easier generated answers cannot hide weak results on real ones."""
    values = [r["qwk"] for r in results.values()]
    return float(np.mean([0.0 if math.isnan(v) else v for v in values]))


def fit(seed, train, args, device, after_epoch=None):
    """Trains one model for args.epochs epochs and returns it with its tokenizer."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForSequenceClassification.from_pretrained(args.model, num_labels=1).to(device)
    loader = DataLoader(
        train,
        batch_size=args.batch_size,
        shuffle=True,
        generator=torch.Generator().manual_seed(seed),
        collate_fn=lambda rows: (
            encode(tokenizer, rows, args.max_length),
            torch.tensor([r["score"] for r in rows], dtype=torch.float32),
        ),
    )
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps = len(loader) * args.epochs
    scheduler = get_linear_schedule_with_warmup(optimizer, int(steps * 0.1), steps)
    for epoch in range(1, args.epochs + 1):
        model.train()
        started, total = time.time(), 0.0
        for batch, scores in loader:
            logits = model(**batch.to(device)).logits.squeeze(-1)
            loss = torch.nn.functional.mse_loss(torch.sigmoid(logits), scores.to(device))
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            total += loss.item()
        if after_epoch:
            after_epoch(epoch, total / len(loader), time.time() - started, model, tokenizer)
    return model, tokenizer


def train_one(seed, train, val, args, device):
    folder = Path(args.out) / f"seed-{seed}"
    state = {"best": None, "predictions": None}
    history = []

    def after_epoch(epoch, loss, seconds, model, tokenizer):
        predicted = predict(model, tokenizer, val, args, device)
        results = score_by_source(val, predicted)
        score = selection_score(results)
        history.append({"epoch": epoch, "loss": loss, "val": results, "selection": score})
        print(f"seed {seed} epoch {epoch}: loss {loss:.4f}, {seconds:.0f}s", flush=True)
        for source, m in results.items():
            print(f"    {source:<20} pearson {m['pearson']:.3f}  qwk {m['qwk']:.3f}  mae {m['mae']:.2f}  acc {m['accuracy']:.1%}")
        # --fixed-epochs keeps the last epoch, as cross-validation does.
        keep = epoch == args.epochs if args.fixed_epochs else state["best"] is None or score > state["best"]["selection"]
        if keep:
            state["best"] = {"seed": seed, "epoch": epoch, "selection": score, "val": results}
            state["predictions"] = predicted
            model.save_pretrained(folder)
            tokenizer.save_pretrained(folder)

    fit(seed, train, args, device, after_epoch)
    return {**state["best"], "history": history, "folder": str(folder)}, state["predictions"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(Path(__file__).resolve().parent.parent / "grading" / "data"))
    parser.add_argument("--out", default="grader-output")
    parser.add_argument("--model", default="distilroberta-base")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--mix", choices=("none", "quarter", "all"), default="all", help="generated answers to train on")
    parser.add_argument("--fixed-epochs", action="store_true", help="keep the last epoch instead of the best one")
    parser.add_argument("--limit", type=int, help="use a few rows only, for a quick check")
    args = parser.parse_args()

    device = pick_device()
    train = select_mix(load(Path(args.data) / "train.jsonl", args.limit), args.mix)
    val = load(Path(args.data) / "val.jsonl", args.limit)
    print(f"{len(train)} train and {len(val)} val examples, {args.model} on {device}")

    runs, saved_predictions = [], {}
    for seed in args.seeds:
        run, predictions = train_one(seed, train, val, args, device)
        runs.append(run)
        saved_predictions[seed] = predictions
        if device == "cuda":
            torch.cuda.empty_cache()
    best = max(runs, key=lambda run: run["selection"])

    out = Path(args.out)
    final = out / "grader"
    if final.exists():
        shutil.rmtree(final)
    shutil.copytree(best["folder"], final)
    (final / "grader_config.json").write_text(
        json.dumps({"base_model": args.model, "max_length": args.max_length, "seed": best["seed"], "epoch": best["epoch"]}, indent=2)
        + "\n"
    )

    # Reload the saved model and confirm it gives the same scores.
    model = AutoModelForSequenceClassification.from_pretrained(final).to(device)
    tokenizer = AutoTokenizer.from_pretrained(final)
    again = predict(model, tokenizer, val, args, device)
    gap = float(np.abs(again - saved_predictions[best["seed"]]).max())
    if gap > 0.01:
        raise SystemExit(f"Saved model gives different scores after reloading (largest gap {gap:.4f}).")

    summary = {}
    for source in best["val"]:
        summary[source] = {}
        for metric in ("pearson", "qwk", "mae", "accuracy", "macro_f1"):
            values = [run["val"][source][metric] for run in runs]
            summary[source][metric] = {"mean": float(np.mean(values)), "std": float(np.std(values))}
    report = {"settings": vars(args), "device": device, "best_seed": best["seed"], "best_epoch": best["epoch"], "val_mean_over_seeds": summary, "runs": runs}
    (out / "training-results.json").write_text(json.dumps(report, indent=2) + "\n")

    print(f"\nBest: seed {best['seed']}, epoch {best['epoch']}. Saved and reloaded correctly (largest gap {gap:.5f}): {final}")
    print(f"Validation, mean over {len(runs)} seed(s) (+/- spread):")
    for source, metrics in summary.items():
        print("  " + f"{source:<20}" + "  ".join(f"{k} {v['mean']:.3f}±{v['std']:.3f}" for k, v in metrics.items()))


if __name__ == "__main__":
    main()
