# Human + AI Interview Platform — Current Delivery Roadmap

Updated for the custom-model integration branch. A feature is complete only after it is connected and runtime-tested.

## Existing platform
- Login, roles, candidate/interviewer/admin dashboards, interview scheduling and assignment: implemented.
- Live room, WebRTC, chat, browser speech recognition, AI voice and human controls: implemented in code; real browser/device regression remains.
- AI evaluation persistence, human evaluation and report page: implemented in code; DB/runtime verification remains.
- Admin monitoring and health endpoint: implemented; account editing remains future work.

## Custom model and question bank
- Question schema and 315-question DSA bank: present.
- Grading dataset with question-group split and round-one training result: present.
- Round-two Colab notebook and cross-validation procedure: present; training run and winner artifact must be produced in Colab.
- Custom FastAPI grader serving code: added; it requires a downloaded trained checkpoint in `ml/models/grader-round2`.
- TypeScript custom-grader client and provider switch: added. Set `AI_PROVIDER=hybrid` to use custom scoring and Ollama for question wording.
- Adaptive DSA question-bank selector: added to Socket.IO. Set `QUESTION_SOURCE=bank` to source technical questions from the DSA bank. It starts at the configured interview difficulty, then adjusts after two recent scores (>=8 raises one level; <5 lowers one level) and avoids repeated IDs.
- The selector supports optional `INTERVIEW_QUESTION_TOPIC`; the current interview creation page does not yet expose a topic dropdown.
- The regression grader predicts one overall score. It does not independently produce real dimension scores, strength/weakness text or adaptive follow-ups; use human evaluation for those.

## Not yet independently completed
1. Run round-two notebook on Colab and download/extract the checkpoint to `ml/models/grader-round2`.
2. Run the service and verify `/health` and `/grade` with that checkpoint.
3. Evaluate held-out `test.jsonl` once after selecting the training setup; save metrics and a model card.
4. Complete human scoring for the review CSV and report actual model/human agreement.
5. Add a topic selector and sandboxed coding test execution; arbitrary candidate code execution is not enabled by this branch.
6. Run local npm tests, dataset validation, typecheck, lint, Next build, two-browser/WebRTC/microphone regression and DB persistence checks.
7. Finish rate limiting, stale-room cleanup, admin account editing, privacy/deployment documentation and production deployment.

## Custom model environment
```env
AI_PROVIDER=hybrid
CUSTOM_MODEL_URL=http://127.0.0.1:8000
CUSTOM_MODEL_FALLBACK=ollama
QUESTION_SOURCE=bank
INTERVIEW_QUESTION_TOPIC=
MODEL_DIR=ml/models/grader-round2
```

The custom model is a fine-tuned pretrained encoder, not a model trained from scratch. Keep the held-out test set out of training and validation. Do not report custom scoring or final test evaluation as complete until the checkpoint and evaluation run exist.
