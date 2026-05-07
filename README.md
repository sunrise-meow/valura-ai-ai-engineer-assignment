# Valura AI — Assignment

## Overview

A minimal **multi-agent backend spine**:

**Safety guard → LLM intent classifier → router → agent → SSE API**

* Only **intent classification** uses an LLM (Gemini).
* **Portfolio health agent** is fully implemented (Python + yfinance).
* Other agents return **structured stubs**.
* Always returns a result (LLM failure → keyword fallback).

---

## Architecture

```text
POST /v1/chat
→ Safety Guard (blocks harmful input)
→ Intent Classifier (Gemini JSON | keyword fallback)
→ Router (agent dispatch)
→ Agent
├─ Portfolio Health (real)
└─ Others (stub)
→ SSE Stream (meta → agent/error → done)
```

---

## Key Design Choices

* **Single LLM call** per request (classification only)
* **Deterministic portfolio logic** (no hallucinated numbers)
* **Fail-safe fallback** (no API key or LLM error → keyword routing)
* **SSE-only responses** for streaming UX
* **Session memory** (last 12 turns)

---

## Running

### Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

(Optional) add:

```bash
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-2.5-flash
```

### Start server

```bash
python -m uvicorn valura.main:app --reload
```

### Test request

```bash
curl -N http://127.0.0.1:8000/v1/chat \
-H "Content-Type: application/json" \
-d '{"session_id":"demo","message":"How is my portfolio doing?","user":{"holdings":[{"ticker":"NVDA","weight_pct":100}]}}'
```

---

## Response (SSE)

```
event: meta (started, safety, classified)
event: agent (portfolio or stub)
event: done
```

---

## Tests

```bash
pytest tests/ -v
```

* No API key required (uses keyword routing)
* Covers safety, routing, SSE, portfolio logic, conversations

---

## Environment Variables

| Variable | Purpose |
| ------------------------ | ----------------------- |
| GEMINI_API_KEY | Enable LLM classifier |
| GEMINI_MODEL | Fixed: gemini-2.5-flash |
| CLASSIFIER_MAX_TOKENS | Limit output size |
| PIPELINE_TIMEOUT_SECONDS | Request timeout |

---

## Safety

* Runs **before LLM**
* Blocks harmful finance queries (fraud, manipulation, etc.)
* Cannot be overridden downstream

---

## Cost & Performance

* **Free tier (Gemini Flash)** → usually $0
* **1 LLM call per request**
* Target:

* p95 latency: < 2s first token
* < 6s total

---

## Extending

1. Add agent in `src/valura/agents/`
2. Register in router
3. Update classifier taxonomy

---

## Notes

* Portfolio data uses **yfinance** (no hardcoded prices)
* LLM is **not used** for financial calculations
* Designed for **testability, safety, and low cost**

---

## Demo Video

Replace:

```
https://www.youtube.com/watch?v=REPLACE_ME
```




[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/SHM9MYZJ)
# Valura AI — Team Lead Project Assignment

You have been given access to this repository as part of the Valura AI team lead hiring process.

**Read [`ASSIGNMENT.md`](ASSIGNMENT.md) in full before writing a single line of code.**

---

## What you're building

An AI agent ecosystem that helps a novice investor **build, monitor, grow, and protect** their portfolio. See [`ASSIGNMENT.md`](ASSIGNMENT.md) for the full mission, scope, and constraints.

---

## Setup

**Requirements:** Python 3.11+, an OpenAI API key.

**Persistence is your choice.** Postgres, SQLite, or in-memory — pick one and defend it in your README. `DATABASE_URL` in `.env.example` is optional.

**Streaming is required.** SSE only. Use `sse-starlette`, FastAPI's `StreamingResponse`, or roll your own — your call.

```bash
git clone <your-classroom-repo-url>
cd <repo-name>

python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

pip install -r requirements.txt

cp .env.example .env
# Fill in OPENAI_API_KEY
```

Use `gpt-4o-mini` while developing to keep costs down. Evaluation runs against `gpt-4.1`.

---

## Running Tests

```bash
pytest tests/ -v
```

Tests must pass without an `OPENAI_API_KEY` set — mock the LLM. We will run `pytest tests/ -v` on your repo.

---

## Repository Structure

When you submit, your repository must contain:

```
README.md   ← overwrite this with your own (setup, decisions, library choices, video link)
src/        ← all code
tests/      ← all tests, must pass with pytest
```

`fixtures/`, `pytest.ini`, `requirements.txt`, `.env.example`, and `.github/` are part of the scaffold — leave them in place. Do not delete `ASSIGNMENT.md`.

---

## Submission

- Push commits **throughout** your work — we read the git log
- Your `README.md` must:
  - Explain how to run your code
  - List every required environment variable
  - Document the non-obvious decisions you made
  - Link your defence video (≤ 10 min — see `ASSIGNMENT.md`)
- Deadline: **3 days** from the date you accepted this assignment
- Defence video: due within **24 hours** of your final commit

---

## Environment

You self-host everything. We do not provide credentials. See `.env.example` for the variables you'll need.
