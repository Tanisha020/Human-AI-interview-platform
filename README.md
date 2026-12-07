# Human + AI Interview Platform

IntervueAI is a real-time interview platform where a human interviewer and an AI-assisted interview flow work in the same room. The current project path is self-contained: an offline DSA question bank, the project's fine-tuned answer-grading model served locally, and independent human evaluation. Runtime does not require Ollama or a hosted LLM API.

## Main features

- Role-aware candidate, interviewer and admin dashboards.
- Interview creation, candidate assignment, scheduling and live interview rooms.
- WebRTC audio/video and screen sharing.
- Offline introduction and technical question flow using the project's 315-question DSA bank.
- Interviewer-controlled AI voice and browser speech recognition with speaker-labelled transcript segments.
- Human takeover, return-to-AI, next-question, reset-question and end-interview controls.
- Adaptive DSA difficulty based on recent answer scores.
- Project-trained answer grading through a local FastAPI/Transformers service.
- Separate human interviewer assessment and a transparent combined report.
- Signed, expiring Socket.IO room tickets and database-backed room authorization.

## Model and training data

The project includes its own answer-grading training pipeline. It fine-tunes a DistilRoBERTa sequence-regression model to estimate answer quality on a 0–1 scale, then exposes the prediction as a 0–10 technical answer-quality score.

The checked-in dataset contains 4,039 examples with question-grouped splits: 2,929 train, 468 validation and 642 test. Sources include the Mohler short-answer grading dataset (human-graded answers) and DSA rubric-derived generated examples. The repository also contains round-one validation results, a cross-validation procedure, and a Colab notebook for round two. The trained checkpoint is kept outside Git because of its size and must be available locally at `ml/models/grader-round2` (or configured through `MODEL_DIR`).

The serving input format intentionally matches training: question + reference answer as the first sequence, candidate answer as the second sequence. The model returns one technical answer-quality estimate; it does not independently measure confidence, communication, behavioral ability or job skills.

See [ml/grading/README.md](./ml/grading/README.md) and [ml/training/README.md](./ml/training/README.md) for dataset, training and validation details.

## Scoring and fairness safeguards

- The model score is used for technical answer quality only.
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
- The project-trained model checkpoint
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
   python -m pip install -r ml/grading/requirements-service.txt
   ```

5. Ensure the trained checkpoint is present at `ml/models/grader-round2`. If stored elsewhere, set `MODEL_DIR` in `.env.local` to its path.

6. Start the custom model service in terminal 1:

   ```powershell
   $env:MODEL_DIR="ml/models/grader-round2"
   python -m uvicorn ml.grading.model_service:app --host 127.0.0.1 --port 8000
   ```

   Verify `http://127.0.0.1:8000/health` reports `"status":"ready"` and `"model_loaded":true`.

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
| `CUSTOM_MODEL_URL` | Local fine-tuned grader URL | `http://127.0.0.1:8000` |
| `CUSTOM_MODEL_TIMEOUT_MS` | Grader request timeout | `20000` |
| `MODEL_DIR` | Fine-tuned checkpoint directory | `ml/models/grader-round2` |
| `NEXT_PUBLIC_APP_URL` | Allowed browser origin for Socket.IO | `http://localhost:3000` |
| `NEXT_PUBLIC_SOCKET_URL` | Browser-visible Socket.IO URL | `http://localhost:3001` |

The Socket.IO bootstrap loads `.env.local` and `.env` before importing the server.

## Interview flow

1. The interviewer starts the session.
2. The system asks an introductory question; it is not graded by the DSA model.
3. Technical questions are selected from the project's DSA bank.
4. The candidate answers by voice or text; the local fine-tuned model evaluates technical answer quality.
5. The interviewer can take over, reset the active question, or continue to the next question.
6. Ending the interview persists completion and creates a report.
7. The interviewer submits an independent human assessment; the report then calculates the combined score when both components are available.

Resetting the active question clears the current question panel and short-term context from that question onward. Historical transcript/database records are retained for auditability.

## Health and validation

- App health: [http://localhost:3000/api/health](http://localhost:3000/api/health) checks PostgreSQL and the local fine-tuned model service.
- Model health: [http://localhost:8000/health](http://localhost:8000/health).
- Static checks: `npm test`, `npm run dataset:validate`, `npm run typecheck`, `npm run lint`, and `npm run build`.

A successful CI run does not replace a real two-browser regression for microphone permissions, WebRTC, transcript synchronization, question reset/takeover, database writes, model availability and final reports. See [PROJECT_ROADMAP.md](./PROJECT_ROADMAP.md) for remaining checks.
