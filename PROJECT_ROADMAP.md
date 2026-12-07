# Human + AI Interview Platform — Current Delivery Roadmap

This roadmap distinguishes code present in the repository, model artifacts that must be supplied locally, and browser/database behavior that still requires runtime verification.

## Existing platform

- Login, role-based candidate/interviewer/admin dashboards, interview scheduling and assignment: implemented in code.
- Live room, WebRTC, chat, browser speech recognition, AI voice and interviewer controls: implemented in code; two-browser/device regression remains.
- AI evaluation persistence, independent human evaluation and report page: implemented in code; live database verification remains.
- Admin monitoring, health endpoint and signed Socket.IO room tickets: implemented in code; runtime security regression remains.

## Project-owned question and grading pipeline

- Offline DSA bank: 315 questions (125 easy, 125 medium, 65 hard), with reference answers and rubric points.
- Answer-grading dataset: 4,039 examples; 2,929 train, 468 validation and 642 test. Splits are grouped by question to reduce question leakage.
- Dataset sources: human-graded Mohler answers, DSA rubric-derived template answers, optional LLM-generated examples, and a human-review workflow.
- Fine-tuning code: DistilRoBERTa sequence regression, validation/seed selection, five-group cross-validation and a Colab round-two notebook.
- Round-one validation results are checked in. Round-two results/checkpoint are not checked in; the checkpoint is stored outside Git because of its size.
- FastAPI/Transformers serving code: `ml/grading/model_service.py`; expects a fine-tuned checkpoint under `ml/models/grader-round2` or `MODEL_DIR`.
- Live TypeScript scoring path now calls the project-trained model service on port 8000. Ollama is not required for the current question or scoring path.
- Model output is one technical answer-quality score. It must not be copied into communication, confidence, behavioral or job-skill scores.
- Adaptive difficulty uses recent technical answer scores and avoids repeating question IDs within the live process.
- The app uses the offline question bank rather than a hosted generative question provider.

## Scoring and fairness design

- AI grading is limited to technical answer quality for technical/problem-solving questions.
- Human interviewer evaluation is independent and covers the human-rated competency dimensions.
- Combined score = 50% average AI technical answer quality + 50% average applicable human competency scores. Human technical/problem-solving ratings remain visible but are not counted a second time.
- A combined score is withheld if either component is missing.
- Introduction questions are not technical assessments; unanswered questions are not zero-scored.
- Reports identify AI and human evidence separately.

These are fairness-oriented design safeguards, not proof of demographic fairness, calibration or hiring validity. The model should remain decision support with human review, not an automated hiring decision.

## Remaining work

1. Confirm the locally trained round-two checkpoint exists and its validation/CV results correspond to the selected model; do not silently substitute the TF-IDF baseline.
2. Start the fine-tuned model service and verify `/health` and a representative `/grade` request.
3. Verify the training/inference input format and preserve the held-out test set for a single final evaluation.
4. Review the human-scored sample and calculate model-versus-human agreement using the checked-in agreement script; report source-specific metrics separately.
5. Run a complete two-browser interview: login, schedule, join, audio/video, speech transcript, candidate answer, AI score, human takeover, reset, next question, end, persisted evaluation and report.
6. Verify report API, report page and candidate dashboard show identical combined scores and treat non-applicable/missing dimensions consistently.
7. Add tests for score aggregation, empty evaluations, introduction exclusion and behavioral-dimension applicability.
8. Complete operational hardening: rate limiting, stale-room cleanup, privacy/deployment documentation and production deployment.

## Local model environment

```env
AI_PROVIDER=custom
QUESTION_SOURCE=bank
CUSTOM_MODEL_URL=http://127.0.0.1:8000
CUSTOM_MODEL_TIMEOUT_MS=20000
MODEL_DIR=ml/models/grader-round2
MODEL_MAX_LENGTH=512
```

The model fine-tunes a pretrained DistilRoBERTa encoder; it is project-trained, not trained from random initialization. Keep model checkpoints and credentials out of Git. Never claim bias-free or validated hiring-grade scoring without representative human-reviewed evidence.
