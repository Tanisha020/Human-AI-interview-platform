# Local DSA answer grader

This is the active offline DSA answer-grading service used by the application. It uses the question bank's authored key points and deterministic evidence matching. It does not load a model file, train at startup, call Ollama, or require a paid API.

The score is the proportion of authored rubric points supported by the candidate's answer. Equivalent explanations and constraints stated in the question are recognized for common DSA patterns. A question with no rubric returns an explicit unavailable-scoring response rather than inventing a score. This is transparent practice feedback, not a validated hiring assessment.

## Run the service

From the repository root, activate your Python environment and install the service dependencies if needed:

```bash
python -m pip install -r ml/local_grader/requirements.txt
npm run ml:service
```

The health endpoint is `http://127.0.0.1:8001/health`.

## Scoring examples

- Array reversal: two pointers, swapping, moving inward, and complexity are credited when explained equivalently. If empty/single-element inputs are not discussed, that edge-case point is not credited.
- Remove duplicates from a sorted array: the question's sorted-array premise counts; comparing against `nums[k - 1]`, writing at `nums[k]`, incrementing `k`, and the stated complexity are recognized.
- No-rubric question: scoring is unavailable rather than assigning a fabricated default score.
