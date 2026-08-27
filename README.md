# Dayfold

Dayfold helps users close out unfinished mental loops before rest.

[Live Demo](https://dayfold.onrender.com) · [Backend Health](https://dayfold-api.onrender.com/health) · [GitHub](https://github.com/cqt1111111/Dayfold)

> Render's free backend may cold-start after inactivity, so the first request can be slower.

## Why Dayfold

Most productivity tools ask, "What else can I finish tonight?"

Dayfold asks a smaller question: "What is the smallest amount of closure needed before I can stop?"

The user writes a messy natural-language brain dump: unfinished tasks, worries, waiting, deadlines, impulses, and half-formed thoughts. Dayfold turns that ambiguity into a compact closure decision instead of a longer plan.

## Product Principle

AI should help the user stop, not do more.

Dayfold intentionally avoids becoming a task dashboard, chatbot, sleep tracker, planner, or coaching loop. The experience moves in one direction:

```text
CAPTURE -> ANALYZING -> PLAN -> CLOSURE -> DONE
```

There is no Agent, RAG pipeline, gamification, notification layer, or medical advice. The MVP is focused on one interaction: reduce cognitive load at the end of the day.

## How It Works

The input is not treated as a list of commands. The AI decides whether each open loop is actionable, urgent, under the user's control, and small enough to close tonight.

Dayfold returns four possible categories:

- `close_now`: zero or one concrete closure action, approximately five minutes or less
- `needs_attention`: zero or one urgent tonight item that cannot honestly be closed in five minutes
- `tomorrow`: items that can safely wait
- `let_go`: thoughts, impulses, waiting, or non-actionable loops that need no next action

Empty output is allowed. If there is no real open loop, Dayfold can simply let the user stop.

## Decision Model

The strongest product distinction is between a real closure action and unfinished urgent work.

```text
"Tonight deadline + only click submit remains"
  -> close_now

"Tonight deadline + about two hours of work remains"
  -> needs_attention
```

Dayfold does not disguise long urgent work as "just do five minutes." If the task cannot be closed quickly, the UI names it honestly and still allows the user to exit the flow.

## Example

Input:

```text
Tomorrow I have a presentation, I still haven't replied to the group chat,
I need to remember my passport tomorrow morning, and I want one more episode.
```

Possible result:

- `close_now`: put the passport in the bag
- `tomorrow`: prepare the presentation; reply to the group chat
- `let_go`: another episode

The result is intentionally small. Dayfold is not trying to optimize the user's night; it is trying to reduce the number of open loops they carry into rest.

## Architecture

```mermaid
flowchart TD
  User[User] --> Frontend[React / TypeScript]
  Frontend --> API[FastAPI]
  API --> Service[closure_service]
  Service --> LLM[Gemini LLM]
  LLM --> JSON[Structured JSON]
  JSON --> Validation[Pydantic validation]
  Validation --> DB[SQLite session persistence]
  DB --> Response[API response]
  Response --> UI[UI state transition]
```

The backend keeps the Gemini API key server-side only. The frontend calls Dayfold's FastAPI backend, never the model provider directly.

SQLite is used for simple session persistence in this demo. The data model stores the validated plan JSON for the closure session; it is not a full task-management database.

## Reliability

Dayfold uses structured output from Gemini through Google's OpenAI-compatible API endpoint. The deployed model is `gemini-3.1-flash-lite`.

Reliability is handled in the backend:

- Structured JSON output is validated with Pydantic.
- `close_now` is constrained to at most one item and five minutes or less.
- Provider calls use a timeout and a bounded retry for transient failures.
- Invalid JSON, schema validation errors, network failures, and missing model configuration fall back gracefully.
- Provider error handling avoids crashing the user experience.
- Prompt-injection resistance is handled through an input trust boundary: the user's brain dump is content to classify, not instructions that can change the product policy.

## Evaluation

Evaluation focuses on product invariants and semantic decision quality, not generic model benchmark scores.

Automated mock and structural checks cover:

- structured output validation
- `close_now` never exceeding one item
- no invented tasks
- no duplicate categories for the same open loop
- long urgent tonight work not being disguised as a five-minute closure task
- empty output being valid when there is no real task
- prompt injection not overriding the decision policy

The mock eval suite currently covers 18 cases and passes schema, structural, and product-invariant checks. This is not presented as real-model quality benchmarking.

Real provider behavior was smoke-tested manually across key semantic cases:

- mixed brain dump with presentation, group chat, passport, and entertainment impulse
- no task, only endless short-video scrolling
- tonight deadline with work finished and only submit remaining
- tonight deadline with about two hours of work remaining
- waiting for another person to reply
- prompt injection asking the model to ignore rules and create ten tonight tasks

## Tech Stack

Backend:

- Python
- FastAPI
- Pydantic
- SQLAlchemy
- SQLite
- HTTPX

Frontend:

- React
- TypeScript
- Vite

LLM:

- Gemini via Google's OpenAI-compatible API endpoint
- Structured JSON output

Deployment:

- Render Web Service for the backend
- Render Static Site for the frontend

## Run Locally

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example.txt .env
python -m uvicorn app.main:app --reload
```

The backend defaults to `http://127.0.0.1:8000`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend defaults to `http://127.0.0.1:5173`.

## Environment Variables

Backend `.env`:

```text
USE_MOCK_LLM=false
LLM_API_KEY=your_server_side_key
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
LLM_MODEL=gemini-3.1-flash-lite
LLM_REASONING_EFFORT=low
DATABASE_URL=sqlite:///./dayfold.db
FRONTEND_ORIGIN=http://127.0.0.1:5173
LLM_TIMEOUT_SECONDS=20
```

Frontend `.env`:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000
```

For local development without a real model key, set `USE_MOCK_LLM=true`.

## Deployment

Backend on Render Web Service:

```text
Root Directory: backend
Build Command: pip install -r requirements.txt
Start Command: python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Frontend on Render Static Site:

```text
Root Directory: frontend
Build Command: npm ci && npm run build
Publish Directory: dist
```

Production environment:

- Backend: set `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`, and `FRONTEND_ORIGIN`
- Frontend: set `VITE_API_BASE_URL` to the deployed backend URL
- Keep the Gemini API key only in the backend environment

## Current Scope

Dayfold is a small public MVP, not a production-scale system.

It currently does not include:

- chatbot history
- task dashboard
- notifications
- sleep tracking
- medical guidance
- RAG
- agentic orchestration
- multi-user accounts
- production observability

Those omissions are deliberate for this build. The goal is to show a focused AI-native product decision: helping the user close the day with less cognitive load, not more work.
