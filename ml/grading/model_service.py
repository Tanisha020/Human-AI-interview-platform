"""FastAPI serving endpoint for the project's fine-tuned regression grader."""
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
app = FastAPI(title="Human AI Interview Custom Grader", version="1.0.0")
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
        raise RuntimeError(f"Model checkpoint not found: {MODEL_DIR}")
    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
    model = AutoModelForSequenceClassification.from_pretrained(str(MODEL_DIR))
    model.to(DEVICE)
    model.eval()

@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ready" if model is not None else "not_ready", "model_loaded": model is not None, "device": DEVICE}

@app.post("/grade")
@torch.inference_mode()
def grade(request: GradeRequest) -> dict[str, Any]:
    if model is None or tokenizer is None:
        raise HTTPException(status_code=503, detail="Model is not loaded.")
    # This matches train_grader.py: question + reference in the first sequence,
    # candidate response in the second sequence.
    reference = request.reference_answer
    if request.key_points:
        reference = f"{reference} Key points: {'; '.join(request.key_points)}"
    first = f"Question: {request.question} Reference: {reference}"
    inputs = tokenizer(first, request.answer, truncation="longest_first", max_length=MAX_LENGTH, return_tensors="pt").to(DEVICE)
    prediction = torch.sigmoid(model(**inputs).logits.reshape(-1)[0]).item()
    score = round(max(0.0, min(1.0, prediction)) * 10, 1)
    return {
        "score_0_10": score,
        "strengths": [],
        "weaknesses": [],
        "feedback": "Score predicted by the fine-tuned answer grader. Use human review for qualitative feedback.",
        "dimensions": {key: score for key in ("technicalKnowledge","problemSolving","communication","relevance","confidence","behavioral","jobSkills")},
        "shouldFollowUp": False,
    }
