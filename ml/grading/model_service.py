"""FastAPI service for the project's fine-tuned answer-grading model."""
import os
from pathlib import Path
from typing import Any

import torch
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODEL_DIR = Path(os.getenv("MODEL_DIR", "ml/models/grader-round2"))
MAX_LENGTH = int(os.getenv("MODEL_MAX_LENGTH", "512"))
DEVICE = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
app = FastAPI(title="IntervueAI Project-Trained Answer Grader", version="1.1.0")
model = None
tokenizer = None


class GradeRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    reference_answer: str = Field(default="", max_length=10000)
    answer: str = Field(min_length=1, max_length=10000)
    key_points: list[str] = Field(default_factory=list, max_length=30)


@app.on_event("startup")
def load_model() -> None:
    global model, tokenizer
    if not MODEL_DIR.exists():
        raise RuntimeError(f"Fine-tuned model checkpoint not found: {MODEL_DIR}")
    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
    model = AutoModelForSequenceClassification.from_pretrained(str(MODEL_DIR))
    model.to(DEVICE)
    model.eval()


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ready" if model is not None else "not_ready",
        "model_loaded": model is not None,
        "model_type": "fine-tuned-distilroberta-regressor",
        "device": DEVICE,
    }


@app.post("/grade")
@torch.inference_mode()
def grade(request: GradeRequest) -> dict[str, Any]:
    if model is None or tokenizer is None:
        raise HTTPException(status_code=503, detail="Fine-tuned model is not loaded.")

    # Keep inference formatting identical to train_grader.py: the training
    # tokenizer receives only question + reference as sequence one and the
    # candidate response as sequence two. Rubric metadata is not injected.
    inputs = tokenizer(
        first,
        request.answer,
        truncation="longest_first",
        max_length=MAX_LENGTH,
        return_tensors="pt",
    ).to(DEVICE)

    prediction = torch.sigmoid(model(**inputs).logits.reshape(-1)[0]).item()
    score = round(max(0.0, min(1.0, prediction)) * 10, 1)

    return {
        "score_0_10": score,
        "strengths": [],
        "weaknesses": [],
        "feedback": "Technical answer quality predicted by the project-trained fine-tuned model. Human assessment remains separate.",
        "model": "fine-tuned-distilroberta-regressor",
        "shouldFollowUp": False,
    }
