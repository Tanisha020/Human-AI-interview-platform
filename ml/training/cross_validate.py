"""Compares six training setups on real (Mohler) answers, using 5 rotating question groups.

Trains on 4 groups and checks on the 5th, so every Mohler train/validation question is checked once.
Each run trains for a fixed number of epochs and is saved at once; re-running skips finished runs.
It never reads test.jsonl.

Run: python cross_validate.py --data DIR --out DIR
"""
import argparse
import gc
import json
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

MODELS = {"plain": "distilroberta-base", "stsb": "cross-encoder/stsb-distilroberta-base"}
MIXES = ("none", "quarter", "all")
SEMANTIC_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
FOLDS = 5
EPOCHS = 4  # fixed before seeing any round 2 result
# The winner rule, also fixed in advance.
MIN_GENERATED_PEARSON = 0.85
TIE_QWK = 0.02


def pick_winner(setups, baselines):
    """setups/baselines: name -> mean metrics. Returns (winner or None, setups that pass)."""
    best_pearson = max(b["pearson"] for b in baselines.values())
    best_mae = min(b["mae"] for b in baselines.values())
    passing = {
        name: m
        for name, m in setups.items()
        if m["pearson"] > best_pearson and m["mae"] < best_mae and m["generated_pearson"] >= MIN_GENERATED_PEARSON
    }
    if not passing:
        return None, []
    top = max(m["qwk"] for m in passing.values())
    tied = [name for name, m in passing.items() if top - m["qwk"] <= TIE_QWK + 1e-9]

    def simplicity(name):  # no blend first, then fewer generated answers, then the plain model
        base = name.replace("+meaning", "")
        model, mix = base.split("/")
        return (name.endswith("+meaning"), MIXES.index(mix), list(MODELS).index(model))

    return min(tied, key=simplicity), list(passing)


def overall(fold_metrics):
    """Plain mean over folds. An undefined correlation (constant scores) counts as 0."""
    keys = ("pearson", "qwk", "mae", "accuracy", "macro_f1")
    values = {k: np.nan_to_num([m[k] for m in fold_metrics]) for k in keys}
    return {**{k: float(v.mean()) for k, v in values.items()}, "qwk_spread": float(values["qwk"].std())}


def save_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value))
    temporary.replace(path)  # a half-written file is never mistaken for a finished run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=".")
    parser.add_argument("--out", default="cv-output")
    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--smoke-model", help="testing only: use this model everywhere")
    parser.add_argument("--smoke-limit", type=int, help="testing only: rows per training set")
    args = parser.parse_args()

    import torch

    from baselines import fit_line, overlap
    from metrics import evaluate
    from train_grader import fit, load, pick_device, predict, select_mix

    data, out = Path(args.data), Path(args.out)
    runs = out / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    settings = {"epochs": args.epochs, "batch_size": args.batch_size, "lr": args.lr, "smoke_model": args.smoke_model, "smoke_limit": args.smoke_limit}
    settings_file = out / "settings.json"
    if settings_file.exists() and json.loads(settings_file.read_text()) != settings:
        raise SystemExit(f"{out} holds runs made with other settings. Use a new --out folder.")
    save_json(settings_file, settings)

    folds = json.loads((data / "folds.json").read_text())
    train_rows, val_rows = load(data / "train.jsonl"), load(data / "val.jsonl")
    mohler = [r for r in train_rows + val_rows if r["source"] == "mohler"]
    generated = [r for r in train_rows if r["source"] == "synthetic_template"]
    generated_val = [r for r in val_rows if r["source"] == "synthetic_template"]
    missing = {r["question_id"] for r in mohler} ^ set(folds)
    if missing:
        raise SystemExit(f"folds.json does not match the data: {sorted(missing)[:5]}. Re-run make_folds.py.")
    fold_of = np.array([folds[r["question_id"]] for r in mohler])
    truth = np.array([r["score"] for r in mohler])
    generated_truth = np.array([r["score"] for r in generated_val])

    def by_fold(predictions):
        return [evaluate(truth[fold_of == f], predictions[fold_of == f]) for f in range(FOLDS)]

    # ---- Simple methods, fitted on the same training groups ----
    from sentence_transformers import SentenceTransformer

    encoder = SentenceTransformer(SEMANTIC_MODEL)

    def meaning(rows):
        a = encoder.encode([r["reference_answer"] for r in rows], normalize_embeddings=True, show_progress_bar=False)
        b = encoder.encode([r["student_answer"] for r in rows], normalize_embeddings=True, show_progress_bar=False)
        return (a * b).sum(axis=1)

    generated_scores = np.array([r["score"] for r in generated])
    features = {
        "shared words": (overlap(mohler), overlap(generated), overlap(generated_val)),
        "sentence meaning": (meaning(mohler), meaning(generated), meaning(generated_val)),
    }
    baseline_predictions = {"always average": np.array([truth[fold_of != f].mean() for f in fold_of])}
    meaning_generated = []
    for name, (real, extra, _) in features.items():
        for variant in ("real", "all"):  # fitted on real answers only, or on everything
            result = np.zeros(len(mohler))
            for f in range(FOLDS):
                keep = fold_of != f
                x, y = real[keep], truth[keep]
                if variant == "all":
                    x, y = np.concatenate([x, extra]), np.concatenate([y, generated_scores])
                line = fit_line(x, y)
                result[~keep] = line(real[~keep])
                if name == "sentence meaning" and variant == "real":
                    meaning_generated.append(np.clip(line(features[name][2]), 0, 1))
            baseline_predictions[f"{name} ({variant})"] = np.clip(result, 0, 1)
    baselines = {name: overall(by_fold(p)) for name, p in baseline_predictions.items()}
    del encoder

    # ---- The 30 training runs ----
    device = pick_device()
    plan = [(m, x, f) for m in MODELS for x in MIXES for f in range(FOLDS)]
    done_before = sum((runs / f"{m}-{x}-{f}.json").exists() for m, x, f in plan)
    print(f"{done_before} of {len(plan)} runs already finished. Using {device}.", flush=True)

    def training_rows(mix, fold):
        rows = [r for r, g in zip(mohler, fold_of) if g != fold] + select_mix(generated, mix)
        return rows[: args.smoke_limit] if args.smoke_limit else rows

    spent = trained = 0
    for number, (model_name, mix, fold) in enumerate(plan, start=1):
        path = runs / f"{model_name}-{mix}-{fold}.json"
        if path.exists():
            continue
        rows = training_rows(mix, fold)
        options = SimpleNamespace(
            model=args.smoke_model or MODELS[model_name], batch_size=args.batch_size, lr=args.lr, epochs=args.epochs, max_length=512
        )
        started = time.time()
        model, tokenizer = fit(1, rows, options, device)
        held_out = [r for r, g in zip(mohler, fold_of) if g == fold]
        save_json(
            path,
            {
                "mohler": predict(model, tokenizer, held_out, options, device).tolist(),
                "generated": predict(model, tokenizer, generated_val, options, device).tolist(),
            },
        )
        del model
        gc.collect()
        if device == "cuda":
            torch.cuda.empty_cache()
        spent += time.time() - started
        trained += len(rows)
        left = sum(len(training_rows(x, f)) for m, x, f in plan if not (runs / f"{m}-{x}-{f}.json").exists())
        print(f"[{number}/{len(plan)}] {model_name}/{mix} group {fold + 1} done. About {spent / trained * left / 60:.0f} min left.", flush=True)

    # ---- Compare ----
    setups, predictions = {}, {}
    for model_name in MODELS:
        for mix in MIXES:
            full, gen = np.zeros(len(mohler)), []
            for f in range(FOLDS):
                run = json.loads((runs / f"{model_name}-{mix}-{f}.json").read_text())
                full[fold_of == f] = run["mohler"]
                gen.append(np.array(run["generated"]))
            name = f"{model_name}/{mix}"
            predictions[name] = (full, gen)
            setups[name] = overall(by_fold(full))
            setups[name]["generated_pearson"] = float(np.mean(np.nan_to_num([evaluate(generated_truth, g)["pearson"] for g in gen])))
    best = max(setups, key=lambda n: setups[n]["qwk"])
    full, gen = predictions[best]
    blend = (full + baseline_predictions["sentence meaning (real)"]) / 2
    setups[f"{best}+meaning"] = overall(by_fold(blend))
    setups[f"{best}+meaning"]["generated_pearson"] = float(
        np.mean(np.nan_to_num([evaluate(generated_truth, (g + m) / 2)["pearson"] for g, m in zip(gen, meaning_generated)]))
    )
    winner, passing = pick_winner(setups, baselines)

    print(f"\n{'':<26}{'pearson':>8}{'qwk':>7}{'+/-':>6}{'mae/5':>7}{'acc':>7}{'f1':>7}{'generated':>11}")
    for name, m in {**baselines, **setups}.items():
        extra = f"{m['generated_pearson']:>11.3f}" if "generated_pearson" in m else ""
        print(f"{name:<26}{m['pearson']:>8.3f}{m['qwk']:>7.3f}{m['qwk_spread']:>6.2f}{m['mae']:>7.2f}{m['accuracy']:>7.1%}{m['macro_f1']:>7.3f}{extra}")
    print(f"\nPassed the rule: {', '.join(passing) or 'none'}\nWinner: {winner or 'none'}")

    result = {"settings": settings, "baselines": baselines, "setups": setups, "passing": passing, "winner": winner}
    if winner:
        base = winner.replace("+meaning", "")
        model_name, mix = base.split("/")
        result["train"] = {"model": MODELS[model_name], "mix": mix, "epochs": args.epochs, "blend_with_meaning": winner.endswith("+meaning")}
    (out / "cv-results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
