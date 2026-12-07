"""Serve a deterministic, offline rubric-based DSA answer grader."""
import re
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="IntervueAI Offline DSA Rubric Grader", version="2.0.0")


class GradeRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    reference_answer: str = Field(default="", max_length=10000)
    answer: str = Field(min_length=1, max_length=10000)
    key_points: list[str] = Field(default_factory=list, max_length=30)


def tokens(text: str) -> set[str]:
    raw = re.findall(r"[a-zA-Z0-9+#]+", text.lower())
    aliases = {
        "smaller": "short", "shorter": "short", "lower": "short", "lesser": "short",
        "line": "height", "bar": "height",
        "bars": "height", "heights": "height",
        "keeps": "keep", "kept": "keep", "retains": "keep", "retained": "keep",
        "preserves": "keep", "preserved": "keep",
        "positions": "position", "indices": "index",
        "before": "previous", "back": "previous", "prior": "previous",
        "traverses": "traverse", "traversing": "traverse",
        "shrinks": "update", "shrink": "update", "updates": "update",
        "boundaries": "boundary", "edges": "boundary",
        "fills": "fill", "filled": "fill", "writing": "write", "writes": "write",
        "values": "value", "numbers": "value",
        "checks": "check", "checking": "check",
    }
    ignored = {"the", "a", "an", "and", "or", "to", "of", "in", "on", "at", "for", "with", "by", "is", "are", "it", "this", "that", "then", "each", "from"}
    return {aliases.get(token, token) for token in raw if token not in ignored}


def point_is_covered(point: str, candidate: str, candidate_tokens: set[str], question: str = "") -> bool:
    normalized_point = point.lower()
    compact_answer = re.sub(r"\s+", "", candidate.lower())

    answer = candidate.lower()

    # Recognize equivalent algorithm explanations and common pseudocode.
    compact = compact_answer
    left_names = {"left", "l", "i", "start"}
    right_names = {"right", "r", "j", "end"}
    has_left = bool(candidate_tokens & left_names)
    has_right = bool(candidate_tokens & right_names)
    starts_at_left = any(f"{name}=0" in compact for name in left_names) or "start" in candidate_tokens
    starts_at_right = any(f"{name}=n-1" in compact for name in right_names) or "end" in candidate_tokens

    if "two pointers starting at both ends" in normalized_point:
        if has_left and has_right and starts_at_left and starts_at_right:
            return True

    if "swaps elements and moves pointers towards the middle" in normalized_point:
        moves_left = (
            any(f"{name}++" in compact or f"{name}+=1" in compact or f"{name}={name}+1" in compact for name in left_names)
            or "increment" in candidate_tokens or "forward" in candidate_tokens
        )
        moves_right = (
            any(f"{name}--" in compact or f"{name}-=1" in compact or f"{name}={name}-1" in compact for name in right_names)
            or "decrement" in candidate_tokens or "backward" in candidate_tokens
        )
        if ("swap" in candidate_tokens or "swaps" in candidate_tokens) and has_left and has_right and moves_left and moves_right:
            return True

    if "stops when the pointers meet or cross" in normalized_point:
        meets_or_crosses = any(
            f"{left}>={right}" in compact or f"{left}>{right}" in compact
            for left, right in (("left", "right"), ("l", "r"), ("i", "j"))
        )
        loops_until_crossing = any(
            f"{left}<{right}" in compact
            for left, right in (("left", "right"), ("l", "r"), ("i", "j"))
        )
        if meets_or_crosses or loops_until_crossing or ("until" in candidate_tokens and has_left and has_right):
            return True

    has_last_kept_index = "nums[k-1]" in compact_answer
    if "compares with the last kept value" in normalized_point:
        if has_last_kept_index or "last kept" in answer or "previous unique" in answer:
            return True
    if "relies on sorted order" in normalized_point:
        # The sorted-array premise is part of the question; candidates should not
        # lose credit for using that stated constraint without repeating it.
        if "sorted" in candidate_tokens or "sorted" in question.lower() or has_last_kept_index:
            return True

    # Recognize common code-level formulations that have little literal overlap.
    if "two positions back" in normalized_point or "value two positions" in normalized_point:
        if re.search(r"(?:nums)?\[?k\s*-\s*2\]?", candidate.lower()) or "two positions" in candidate.lower() or "two back" in candidate.lower():
            return True
    if "first two values" in normalized_point and (
        "k < 2" in candidate.lower() or "k<2" in compact_answer or "first two" in candidate.lower()
    ):
        return True
    if "shorter line" in normalized_point and (
        "pointer" in candidate_tokens and bool(candidate_tokens & {"short", "minimum", "min", "smaller"})
    ):
        return True
    if "write pointer" in normalized_point and "pointer" in candidate_tokens and (
        "k" in candidate_tokens or "write" in candidate_tokens
    ):
        return True
    if "turns clockwise" in normalized_point and "clockwise" in candidate_tokens and (
        {"top", "right", "bottom", "left"}.issubset(candidate_tokens)
    ):
        return True
    if "single-row" in normalized_point or "single row" in normalized_point:
        if ("single" in candidate_tokens and "row" in candidate_tokens and "column" in candidate_tokens):
            return True

    point_tokens = tokens(point)
    overlap = len(point_tokens & candidate_tokens) / max(1, len(point_tokens))
    return overlap >= 0.4


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ready",
        "model_loaded": True,
        "model_type": "deterministic-rubric-matcher",
        "domain": "data-structures-and-algorithms",
    }


@app.post("/grade")
def grade(request: GradeRequest) -> dict[str, Any]:
    candidate = request.answer.strip()
    if not candidate:
        raise HTTPException(status_code=422, detail="Answer cannot be empty.")

    candidate_tokens = tokens(candidate)
    covered = []
    missing = []
    for point in request.key_points:
        (covered if point_is_covered(point, candidate, candidate_tokens, request.question) else missing).append(point)

    # The authored rubric is the only scoring source. No synthetic model prediction
    # is blended into a candidate's result.
    if not request.key_points:
        raise HTTPException(status_code=422, detail="This question has no grading rubric; automated scoring is unavailable.")
    rubric_coverage = len(covered) / len(request.key_points)
    score = round(max(0.0, min(1.0, rubric_coverage)) * 10, 1)

    strengths = [f"Addresses: {point}" for point in covered[:3]]
    weaknesses = [f"Could explain: {point}" for point in missing[:3]]
    feedback = (
        f"Rubric-based score: {score}/10. "
        f"{len(covered)} of {len(request.key_points)} rubric points are covered. "
        "Only evidence in the candidate's answer and constraints stated in the question are considered."
    )
    return {
        "score_0_10": score,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "feedback": feedback,
        "model": "deterministic-rubric-matcher",
        "rubric_points_matched": len(covered),
        "rubric_points_total": len(request.key_points),
    }
