# Dayfold

Dayfold 是一个面向年轻用户的睡前 AI Web MVP。它解决的不是“如何睡得更好”，而是用户已经知道该休息，却还被未完成、未决定、未放下的事情拽在线上的那一分钟。

核心体验很小：倾倒脑内事项，AI 判断最多一件今晚值得收尾的事，其余留给明天、直接放下，或诚实标出今晚无法被五分钟闭环的事项，然后结束今天。

## Why It Is Not A Sleep Reminder

普通睡眠提醒器只会告诉用户“该睡了”。Dayfold 处理的是提醒之后的阻力：用户脑子里仍有未闭合的想法。它不监测睡眠、不提供医学建议、不做睡眠评分，只帮助用户把今天关掉。

## Why LLM

睡前脑内输入往往混杂了任务、担心、娱乐冲动、等待别人回复和含糊情绪。LLM 适合把这类非结构化内容压缩成很少的 closure decision：现在做一件、明天再说、今晚放下。这里使用 LLM 是为了降低认知负担，而不是生成更大的计划。

## Core Demo Flow

1. 输入今天还放不下的事。
2. `POST /api/v1/closure/analyze` 返回 closure plan。
3. 如果有 `close_now`，用户完成这唯一一件事。
4. 如果有 `needs_attention`，Dayfold 只诚实标出这个无法假装收好的 open loop，不生成计划。
5. 其余内容逐渐减少，只留下“今天到这里就好。”
6. 用户点击“今天收工”，进入极简结束页。

## Architecture

```text
frontend React/Vite
  -> FastAPI router
  -> closure_service
  -> llm_service
  -> OpenAI-compatible API or mock LLM
  -> SQLite closure_sessions
```

Backend keeps the model call outside the router. `closure_service` owns validation, truncation, fallback, and persistence. `llm_service` owns timeout, retry, structured JSON parsing, and mock mode.

## Local Run

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If Windows blocks SQLite file creation in the project folder, override the database path:

```powershell
$db=(Join-Path $env:TEMP 'dayfold_demo.db').Replace('\','/')
$env:DATABASE_URL="sqlite:///$db"
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

## Environment Variables

Backend:

```text
LLM_API_KEY=
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=
USE_MOCK_LLM=true
DATABASE_URL=sqlite:///./dayfold.db
FRONTEND_ORIGIN=http://localhost:5173
```

Frontend:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000
```

`USE_MOCK_LLM=true` is for development and tests. For a real demo, set it to `false` and provide `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL`.

## Eval

```bash
cd backend
python evals/run_eval.py
```

The eval uses mock mode by default and reports structural reliability, product invariants, heuristic semantic quality, metamorphic pairs, and latency.

Real-model eval is separate:

```bash
cd backend
python evals/run_eval.py --real
```

If `LLM_API_KEY` and `LLM_MODEL` are not set, real-model eval reports `NOT VERIFIED AGAINST REAL MODEL`.

## Tests

```bash
cd backend
pytest
```

Frontend:

```bash
cd frontend
npm run build
```

## Failure / Fallback Strategy

The LLM call has a timeout and at most one retry. Missing API keys, network failures, invalid JSON, and schema validation failures return a safe fallback plan with no `close_now`. The frontend catches API failures and shows: “刚刚没有整理成功。你写下来的这些事情仍然可以留到明天。”

## Design Decisions

The UI is mobile-first, centered on a single route, and intentionally quiet. Interaction density decreases through the flow: textarea and main action, then a short plan, then one closure sentence, then the final goodnight screen.

The data model stores the full plan JSON in one SQLite row because this MVP is testing a closure experience, not a task management system. `needs_attention` exists only for urgent tonight work that cannot honestly be closed in five minutes; it is not a planning surface.

## What I Intentionally Didn't Build

- Chatbot
- RAG
- Multi-Agent
- Sleep tracking
- Medical advice
- Full Todo system
- Gamification

These capabilities do not directly improve the MVP's core experience, so they were not added for technical complexity's sake.
