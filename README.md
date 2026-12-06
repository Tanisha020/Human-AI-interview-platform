# Human + AI Interview Platform

A real-time interview application where a human interviewer and an AI interviewer work in the same interview room. The project uses Next.js/React, TypeScript, Socket.IO, WebRTC, Prisma/PostgreSQL, Auth.js, a local Ollama interviewer, and an optional fine-tuned custom answer grader.

## Main features

- Role-aware candidate, interviewer, and admin dashboards.
- Interview creation, candidate assignment, scheduling, and a live room.
- WebRTC audio/video and screen sharing.
- AI-led introduction followed by technical interview questions, with limited adaptive follow-ups.
- Interviewer-controlled AI voice; candidates do not control AI voice playback.
- Browser speech recognition with speaker-labelled interim and final transcript segments.
- Human takeover, return-to-AI, next-question, reset-question, and end-interview controls.
- Persisted AI evaluation, human interviewer evaluation, and final report.
- Signed, expiring Socket.IO room tickets and database-backed room authorization.
- Health endpoint for PostgreSQL, Ollama, and the optional custom grader.

## Requirements

- Node.js 20 or newer
- PostgreSQL
- Ollama installed locally for question generation / fallback
- Python 3.10+ and the custom grader checkpoint for custom scoring
- Microsoft Edge or Google Chrome recommended for browser speech recognition

## Local setup (Windows PowerShell)

Open PowerShell in the repository root.

1. Install packages:

   ```powershell
   npm install
   ```

2. Create your environment file. Copy `.env.example` to `.env.local` and fill in your PostgreSQL credentials and strong secrets. Do not commit `.env.local`.

   ```powershell
   Copy-Item .env.example .env.local
   ```

   Generate a random secret if needed:

   ```powershell
   node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"
   ```

   Set `AUTH_SECRET` and `SOCKET_AUTH_SECRET` to the same strong value in `.env.local`. The Next.js app and Socket.IO server must share this value.

3. Prepare the database:

   ```powershell
   npx prisma generate
   npx prisma migrate deploy
   ```

   For a new local development database where you are creating migrations, use `npx prisma migrate dev` instead of `migrate deploy`.

4. Start Ollama and download the configured model:

   ```powershell
   ollama pull qwen2.5:3b
   ollama serve
   ```

   If Ollama is already running as a background service, you do not need to start it twice.

5. Start the Next.js app in terminal 1:

   ```powershell
   npm run dev
   ```

6. Start Socket.IO in terminal 2, from the same repository root:

   ```powershell
   npm run socket
   ```

7. Open [http://localhost:3000](http://localhost:3000). Sign in with an interviewer account, create an interview, and open the room from the dashboard.

## Useful commands

```powershell
npm run typecheck
npm run lint
npm run build
npm run dev
npm run socket
npx prisma studio
```

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL connection | Required |
| `AUTH_SECRET` | Auth.js session signing/encryption | Required for production |
| `SOCKET_AUTH_SECRET` | Signs Socket.IO room tickets; use the same value in both processes | Falls back to `AUTH_SECRET` / `NEXTAUTH_SECRET` |
| `OLLAMA_BASE_URL` | Ollama service URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Model name | `qwen2.5:3b` |
| `AI_PROVIDER` | AI provider selector | `ollama` |
| `NEXT_PUBLIC_APP_URL` | Allowed browser origin for Socket.IO | `http://localhost:3000` |
| `NEXT_PUBLIC_SOCKET_URL` | Browser-visible Socket.IO URL | `http://localhost:3001` |

The Socket.IO bootstrap loads both `.env.local` and `.env` before loading the AI provider, so environment values are available to the standalone process.

## Interview flow

1. The interviewer starts the session.
2. The AI asks one short introduction question.
3. The candidate answers by voice or text.
4. The AI moves into technical fundamentals, DSA, DBMS, OS, networking, projects, and engineering scenarios.
5. The interviewer can take over, reset the active question to a blank state, or continue to the next question.
6. Ending the interview persists completion and creates a final report.
7. The interviewer can submit a human evaluation; the final report is refreshed with that assessment.

Resetting the active question clears the question panel and short-term context from that question onward. Historical transcript/database records are retained for auditability.

## Health check

Open [http://localhost:3000/api/health](http://localhost:3000/api/health). It reports whether PostgreSQL and Ollama are reachable. A degraded response means one of those dependencies needs attention.

## Validation status

GitHub Actions runs on pushes to `main` and `feature/**`, pull requests targeting `main`, or manually from **Actions → Quality checks → Run workflow**. It validates state-machine and question-bank tests, the question dataset, TypeScript, and ESLint. The application still needs a real local regression using two browser windows to verify microphone permissions, transcript synchronization, WebRTC, AI responses, database writes, and final report behavior. The application still needs a real local regression using two browser windows to verify microphone permissions, transcript synchronization, WebRTC, Ollama responses, database writes, and final report behavior. Do not treat a successful static check as proof of the full real-time flow.

See [PROJECT_ROADMAP.md](./PROJECT_ROADMAP.md) for phase status and the remaining work.

## Custom model mode

The custom answer grader is served by FastAPI and loaded from `ml/models/grader-round2`. The checkpoint is produced by the round-two Colab notebook and is not committed to Git.

After extracting the downloaded grader package, run:

```powershell
pip install -r ml/grading/requirements-service.txt
$env:MODEL_DIR="ml/models/grader-round2"
python -m uvicorn ml.grading.model_service:app --host 127.0.0.1 --port 8000
```

Set `AI_PROVIDER=hybrid` to use the custom grader for answer scores while Ollama generates question wording and remains the fallback. Set `CUSTOM_MODEL_FALLBACK=off` only after verifying the custom service. Set `QUESTION_SOURCE=bank` to ask technical questions from the 315-question DSA bank; the existing spoken introduction remains unchanged.

The model predicts one overall score. The service currently returns that score in each displayed dimension and neutral qualitative feedback; these are not separately trained dimension predictions. See `PROJECT_ROADMAP.md` for remaining training and runtime checks.
