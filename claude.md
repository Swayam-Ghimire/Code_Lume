# claude.md — CodeLume Project Context

This file gives AI coding assistants the context needed to work effectively
on this codebase. Read it before making any changes.

## What This Project Is

CodeLume is a full-stack interactive code learning platform.
It combines a step-by-step code visualizer (AST-based, no eval/exec)
with a structured learning curriculum, a real-code compiler, and an
AI-powered code explainer.

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy 2.0, SQLite (Alembic migrations), Python 3.11+
- **Frontend**: Vue 3 (Composition API, script setup), Vite, Monaco Editor
- **AI**: LLM providers via httpx (no vendor SDKs) — OpenAI, Anthropic, xAI, Groq, Ollama
- **Code execution**: Python AST simulator + javalang Java simulator + Piston API
- **Auth**: JWT (python-jose), bcrypt password hashing

## Project Root Structure

```
backend/
    app/
        api/         HTTP + WebSocket route handlers
        core/        Config, database, security
        languages/   BaseLanguageAdapter + Python/Java engines
        llm/         BaseLLMProvider + factory + 5 providers
        models/      SQLAlchemy ORM models
        repositories/  Database access layer
        schemas/     Pydantic request/response models
        services/    Business logic orchestration
    alembic/         Database migrations
    tests/           pytest test suite
    seed_curriculum.py  Populate DB with learning content
    seed_data.py        Raw curriculum data (59 topics)
frontend/
    src/
        api.js          Axios client (JWT injection, 401 handling)
        router/         Vue Router with auth guards
        views/          Page-level components
        components/     Reusable UI components
        composables/    Reactive logic (useWebSocketAnalyzer.js)
```

## Code Style Rules

- Python 3.11+: use `X | Y` unions, not `Optional[X]`
- `from __future__ import annotations` on every Python file
- SQLAlchemy 2.0: `Mapped[type] = mapped_column(...)` syntax only
- No `eval()`, `exec()`, or `subprocess` in the language engines
- No LLM vendor SDKs — use `httpx` directly for all provider calls
- Every model has `__repr__`
- Every repository function has a docstring
- Vue 3: `<script setup>` only — no Options API

## Key Architectural Rules

1. `code.py`, `ws.py`, and `learn.py` never import language-specific code.
   They use `get_adapter(language)` from `languages/registry.py`.
2. `ai_service.py` never imports a specific provider.
   It uses `get_provider()` from `llm/factory.py`.
3. All AI provider calls go through `BaseLLMProvider.generate_explanation()`.
   The `prompt_override` parameter allows custom prompts without changing the interface.
4. Repositories contain all SQLAlchemy queries.
   Services and API routes never write raw SQLAlchemy queries.
5. `analysis_service.perform_analysis()` persists before calling AI,
   so the `analysis_id` is available for the `ai_responses` foreign key.

## Running the Project

```bash
cd backend
source venv/bin/activate
alembic upgrade head
python seed_curriculum.py
uvicorn app.main:app --reload

cd frontend
npm run dev
```

## Environment Variables

Copy `backend/.env.example` to `backend/.env`.
Set `LLM_PROVIDER` to one of: `openai`, `anthropic`, `xai`, `groq`, `ollama`.
Set the corresponding API key environment variable.
Leave `LLM_PROVIDER` empty to disable AI features.

## Completed Phases

- **Phases 1–8**: Environment setup, core execution engine (Python AST simulator),
  API routes, Vue 3 frontend with Monaco Editor, integration & polish,
  advanced Python features (OOP, comprehensions), bug fixes & UI polish,
  WebSocket interactive execution with breakpoints and user input.
- **Phase 9**: Multi-language architecture — `BaseLanguageAdapter` interface,
  language registry, Python/Java adapters, Java AST simulator via javalang.
- **Phase 10**: AI integration — `BaseLLMProvider` factory pattern, 5 providers
  (OpenAI, Anthropic, xAI, Groq, Ollama), prompt templates, step-level AI
  enrichment with batching and rate-limit handling.
- **Phase 11**: Learning curriculum data foundation — `Language`, `Phase`, `Topic`,
  `UserProgress` SQLAlchemy models, 4 repositories, `seed_curriculum.py` with
  59 interactive topics across Python and Java, Alembic migrations.
- **Phase 12**: Learning backend API — 8 REST endpoints under `/learn/` for
  modules, phases, topics, completion tracking, and progress dashboard.
  `get_optional_user` dependency for public-with-optional-auth endpoints.
  `_pct()` helper for consistent percentage calculation. Full test suite.

## In Progress

- Phase 13: Compiler backend (Piston API proxy)
- Phase 14: Code explainer backend (concept detection)
- Phase 15: Learning frontend (HomeView, TopicView, ProgressView)

## Database Schema (Current)

```
users            id, name, email, hashed_password, created_at
analyses         id, user_id, code, language, trace_json, complexity, created_at
ai_responses     id, analysis_id, ai_explanation, prompt_type, created_at
languages        id, name, slug, description, icon, order_index
phases           id, language_id, name, slug, level_order, description
topics           id, phase_id, title, slug, content, syntax_example,
                 live_example, challenge_desc, challenge_start, challenge_out,
                 quiz_code, quiz_answer, difficulty, order_index
user_progress    id, user_id, topic_id, completed_at
```
