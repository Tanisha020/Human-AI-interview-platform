"""Serve the locally trained TF-IDF/Ridge DSA answer grader."""
import os
import re
from pathlib import Path
from typing import Any

import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = Path(os.getenv("DOMAIN_GRADER_MODEL_DIR", str(ROOT / "ml" / "models" / "local-dsa-grader")))
MODEL_PATH = MODEL_DIR / "model.joblib"
model = None

app = FastAPI(title="IntervueAI Local DSA Grader", version="1.0.0")


class GradeRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    reference_answer: str = Field(default="", max_length=10000)
    answer: str = Field(min_length=1, max_length=10000)
    key_points: list[str] = Field(default_factory=list, max_length=30)


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z0-9+#]+", text.lower()))


@app.on_event("startup")
def load_model() -> None:
    global model
    if not MODEL_PATH.exists():
        raise RuntimeError(f"Trained local DSA model not found: {MODEL_PATH}. Run ml/local_grader/train.py first.")
    model = joblib.load(MODEL_PATH)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ready" if model is not None else "not_ready",
        "model_loaded": model is not None,
        "model_type": "tfidf-ridge-regressor",
        "domain": "data-structures-and-algorithms",
    }


@app.post("/grade")
def grade(request: GradeRequest) -> dict[str, Any]:
    if model is None:
        raise HTTPException(status_code=503, detail="The local DSA grader is not loaded.")
    candidate = request.answer.strip()
    if not candidate:
        raise HTTPException(status_code=422, detail="Answer cannot be empty.")

    text = (
        f"question: {request.question} reference: {request.reference_answer} "
        f"key points: {' '.join(request.key_points)} candidate answer: {candidate}"
    )
    predicted = float(model.predict([text])[0])
    score = round(max(0.0, min(1.0, predicted)) * 10, 1)

    candidate_tokens = tokens(candidate)
    covered = []
    missing = []
    for point in request.key_points:
        point_tokens = tokens(point)
        ratio = len(point_tokens & candidate_tokens) / max(1, len(point_tokens))
        (covered if ratio >= 0.35 else missing).append(point)

    strengths = [f"Addresses: {point}" for point in covered[:3]]
    weaknesses = [f"Could explain: {point}" for point in missing[:3]]
    feedback = (
        f"The local DSA model estimated {score}/10. "
        f"{len(covered)} of {len(request.key_points)} rubric points have noticeable wording overlap."
        if request.key_points
        else f"The local DSA model estimated {score}/10 from the question, reference answer and candidate response."
    )
    return {
        "score_0_10": score,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "feedback": feedback,
        "model": "local-dsa-tfidf-ridge",
        "rubric_points_matched": len(covered),
        "rubric_points_total": len(request.key_points),
    }
