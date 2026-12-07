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
- Active grader: TF-IDF + Ridge Regression in `ml/local_grader/`, using rubric-derived examples from the offline DSA bank.
- The existing local model artifact is `ml/models/local-dsa-grader/model.joblib`; it is not tracked in Git and must be preserved locally.
- FastAPI serving code: `ml/local_grader/service.py`; loads the saved artifact and serves on port 8001. It does not train on startup.
- The service combines the learned regressor prediction with key-point coverage to produce score and rubric feedback.
- The separate DistilRoBERTa work under `ml/grading/` and `ml/training/` is experimental/archived and is not the active application grader.
- Live TypeScript scoring path calls the local DSA service on port 8001. Ollama is not required for the current question or scoring path.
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

1. Confirm the existing local model artifact `ml/models/local-dsa-grader/model.joblib` remains present.
2. Start the local DSA grader service and verify `/health` and a representative `/grade` request without retraining.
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
DOMAIN_GRADER_URL=http://127.0.0.1:8001
DOMAIN_GRADER_TIMEOUT_MS=10000
DOMAIN_GRADER_MODEL_DIR=ml/models/local-dsa-grader
```

The active grader is a lightweight TF-IDF + Ridge model trained from rubric-derived examples, not a transformer. Keep the saved model artifact and credentials out of Git. Never claim bias-free or validated hiring-grade scoring without representative human-reviewed evidence.
