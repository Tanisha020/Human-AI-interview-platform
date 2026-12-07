# Human + AI Interview Platform

IntervueAI is a real-time interview platform where a human interviewer and an AI-assisted interview flow work in the same room. The current project path is self-contained: an offline DSA question bank, the locally trained TF-IDF + Ridge DSA answer grader served locally, and independent human evaluation. Runtime does not require Ollama or a hosted LLM API.

## Main features

- Role-aware candidate, interviewer and admin dashboards.
- Interview creation, candidate assignment, scheduling and live interview rooms.
- WebRTC audio/video and screen sharing.
- Offline introduction and technical question flow using the project's 315-question DSA bank.
- Interviewer-controlled AI voice and browser speech recognition with speaker-labelled transcript segments.
- Human takeover, return-to-AI, next-question, reset-question and end-interview controls.
- Adaptive DSA difficulty based on recent answer scores.
- Local DSA answer grading through a FastAPI/scikit-learn service.
- Separate human interviewer assessment and a transparent combined report.
- Signed, expiring Socket.IO room tickets and database-backed room authorization.

## Model and training data

The active application uses explicit rubric-point coverage from the offline question bank as its DSA score. The locally trained TF-IDF + Ridge Regression model in `ml/local_grader/` remains available as a diagnostic estimate only and cannot lower a rubric-based score. Its saved model file is intentionally kept outside Git. Normal application startup only loads the saved model and does not retrain it.

This lightweight grader was selected for local/offline runtime after the heavier transformer approach was not practical in the available runtime. Its synthetic rubric-derived training examples are weak supervision, not a substitute for evaluation on a representative, independently human-scored candidate-answer test set. The grader estimates technical answer quality only; it does not independently measure confidence, communication, behavioral ability or job skills. The separate `ml/grading/` transformer experiments are not used by the active application.

See [ml/local_grader/README.md](./ml/local_grader/README.md) for the active service setup and [ml/grading/README.md](./ml/grading/README.md) for archived transformer experiments.

## Scoring and fairness safeguards

- Explicit question-specific rubric evidence is used for technical answer quality; the experimental model estimate is diagnostic only.
- Human interviewers independently assess competencies such as communication, relevance, confidence, behavioral evidence and job skills.
- The combined score is available only when both a technical AI assessment and a human competency assessment exist. It weights those two components equally; human technical/problem-solving ratings remain visible but are not counted twice.
- Introduction prompts and unanswered questions are not treated as technical failures or zero scores.
- Reports distinguish AI evidence from human assessment and show when an assessment is missing.
- Public registration creates candidate accounts; interviewer/admin access is provisioned separately.

These safeguards improve transparency and reduce inappropriate reuse of a technical score, but they do not prove the system is bias-free or validated for hiring decisions. See [docs/FAIRNESS_AND_MODEL_CARD.md](./docs/FAIRNESS_AND_MODEL_CARD.md).

## Requirements

- Node.js 20 or newer
- PostgreSQL
- Python 3.10+
- The saved local DSA grader model file
- Microsoft Edge or Google Chrome recommended for browser speech recognition

## Local setup (Windows PowerShell)

Run commands from the repository root.

1. Install JavaScript dependencies:

   ```powershell
   npm install
   ```

2. Create `.env.local` from `.env.example`, then add your PostgreSQL credentials and strong secrets. Do not commit `.env.local`.

   ```powershell
   Copy-Item .env.example .env.local
   ```

   Set `AUTH_SECRET` and `SOCKET_AUTH_SECRET` to the same strong random value. Preserve existing local credentials if `.env.local` already exists.

3. Prepare the database:

   ```powershell
   npx prisma generate
   npx prisma migrate deploy
   ```

4. Install the model-service dependencies:

   ```powershell
   python -m pip install -r ml/local_grader/requirements.txt
   ```

5. Ensure your existing model file is present at `ml/models/local-dsa-grader/model.joblib`. Do not retrain it.

6. Start the local DSA grader in terminal 1:

   ```powershell
   python -m uvicorn ml.local_grader.service:app --host 127.0.0.1 --port 8001
   ```

   Verify `http://127.0.0.1:8001/health` reports `"status":"ready"` and `"model_loaded":true`.

7. Start Next.js in terminal 2:

   ```powershell
   npm run dev
   ```

8. Start Socket.IO in terminal 3:

   ```powershell
   npm run socket
   ```

9. Open [http://localhost:3000](http://localhost:3000), sign in with an interviewer account, create an interview and open the room.

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection | Required |
| `AUTH_SECRET` | Auth.js session signing/encryption | Required |
| `SOCKET_AUTH_SECRET` | Signs Socket.IO room tickets | Falls back to auth secret |
| `AI_PROVIDER` | Project-owned scoring path | `custom` |
| `QUESTION_SOURCE` | Offline technical question source | `bank` |
| `DOMAIN_GRADER_URL` | Local DSA grader URL | `http://127.0.0.1:8001` |
| `DOMAIN_GRADER_TIMEOUT_MS` | Grader request timeout | `10000` |
| `DOMAIN_GRADER_MODEL_DIR` | Saved local model directory | `ml/models/local-dsa-grader` |
| `NEXT_PUBLIC_APP_URL` | Allowed browser origin for Socket.IO | `http://localhost:3000` |
| `NEXT_PUBLIC_SOCKET_URL` | Browser-visible Socket.IO URL | `http://localhost:3001` |

The Socket.IO bootstrap loads `.env.local` and `.env` before importing the server.

## Interview flow

1. The interviewer starts the session.
2. The system asks an introductory question; it is not graded by the DSA model.
3. Technical questions are selected from the project's DSA bank.
4. The candidate answers by voice or text; the local DSA grader evaluates technical answer quality.
5. The interviewer can take over, reset the active question, or continue to the next question.
6. Ending the interview persists completion and creates a report.
7. The interviewer submits an independent human assessment; the report then calculates the combined score when both components are available.

Resetting the active question clears the current question panel and short-term context from that question onward. Historical transcript/database records are retained for auditability.

## Health and validation

- App health: [http://localhost:3000/api/health](http://localhost:3000/api/health) checks PostgreSQL and the local DSA grader service.
- Model health: [http://localhost:8001/health](http://localhost:8000/health).
- Static checks: `npm test`, `npm run dataset:validate`, `npm run typecheck`, `npm run lint`, and `npm run build`.

A successful CI run does not replace a real two-browser regression for microphone permissions, WebRTC, transcript synchronization, question reset/takeover, database writes, model availability and final reports. See [PROJECT_ROADMAP.md](./PROJECT_ROADMAP.md) for remaining checks.
