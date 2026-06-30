# claude.md — CodeLume Project Context

This file gives AI coding assistants the context needed to work effectively
on this codebase. Read it before making any changes.

## What This Project Is

CodeLume is a full-stack interactive code learning platform. It combines:
- A step-by-step code visualizer (AST-based, no eval/exec)
- A structured learning curriculum (59 topics across Python and Java)
- A sandboxed code compiler (Piston API proxy)
- An AI-powered code explainer (concept detection, Phase 14)

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy 2.0, SQLite, Alembic, Python 3.11+
- **Frontend**: Vue 3 (Composition API, `<script setup>`), Vite, Monaco Editor
- **AI**: LLM providers via httpx — OpenAI, Anthropic, xAI, Groq, Ollama
- **Visualizer**: Python AST simulator + javalang Java simulator
- **Compiler**: Piston API (sandboxed real execution)
- **Auth**: JWT (python-jose), bcrypt

## Project Root Structure

```
backend/
    app/
        api/            HTTP + WebSocket route handlers
        core/           Config, database, security
        languages/      BaseLanguageAdapter + Python/Java engines
        llm/            BaseLLMProvider + factory + 5 providers
        models/         SQLAlchemy ORM models
        repositories/   Database access layer
        schemas/        Pydantic request/response models
        services/       Business logic orchestration
    alembic/            Database migrations
    tests/              pytest test suite
    seed_curriculum.py  Populate DB with 59 learning topics
    seed_data.py        Raw curriculum content
    pytest.ini          asyncio_mode = auto
frontend/
    src/
        api.js          Axios client (JWT injection, 401 handling)
        router/         Vue Router + auth guards
        views/          Page-level components
        components/     Reusable UI components
        composables/    Reactive logic (useWebSocketAnalyzer.js)
claude.md               This file (project root)
ARCHITECTURE_OVERVIEW.md  System architecture (project root)
```

## Code Style Rules

- Python 3.11+: `X | Y` unions — never `Optional[X]` or `Union[X, Y]`
- `from __future__ import annotations` on every Python file
- SQLAlchemy 2.0: `Mapped[type] = mapped_column(...)` — no legacy `Column()`
- No `eval()`, `exec()`, or `subprocess` inside language engine files
- No LLM vendor SDKs — use `httpx` directly for all provider HTTP calls
- Every SQLAlchemy model has `__repr__`
- Every repository function has a docstring
- No inline comments in production code
- Vue 3: `<script setup>` only — never Options API

## Key Architectural Rules

1. `code.py`, `ws.py`, `learn.py`, `compiler.py` never import from `app/languages/` or `app/llm/` directly. They use `get_adapter()` and `get_provider()`.
2. `ai_service.py` never names a specific provider. It only uses `get_provider()`.
3. All AI provider calls go through `BaseLLMProvider.generate_explanation()`. Use `prompt_override` for non-default prompts.
4. All SQLAlchemy queries live in repositories. Services and routes never write raw queries.
5. `analysis_service.perform_analysis()` calls `create_analysis()` before AI so `analysis_id` exists for the foreign key.
6. Compiler endpoints are public — Piston handles sandboxing. No auth required.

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

## Environment Variables (.env)

```
PISTON_URL=https://emkc.org/api/v2/piston

LLM_PROVIDER=          # openai | anthropic | xai | groq | ollama
LLM_MODEL=
LLM_TEMPERATURE=0.7
LLM_TIMEOUT_SECONDS=30

OPENAI_API_KEY=
ANTHROPIC_API_KEY=
XAI_API_KEY=
GROQ_API_KEY=
OLLAMA_BASE_URL=http://localhost:11434
```

## Completed Phases

- **Phases 1–8**: Core visualizer — Python AST simulator, WebSocket streaming, interactive `input()`, breakpoints, Vue 3 frontend, Monaco editor, analysis history.
- **Phase 9**: Multi-language architecture — `BaseLanguageAdapter`, registry, Python + Java adapters.
- **Phase 10**: AI integration — `BaseLLMProvider` factory, 5 providers, prompt templates, step-level AI enrichment with batching and 429 protection.
- **Phase 11**: Learning data foundation — 4 new models, 4 new repositories, 59 seeded topics, Alembic migrations.
- **Phase 12**: Learning backend API — 8 `/learn/*` endpoints, `get_optional_user`, `_pct()` helper, full test suite.
- **Phase 13**: Compiler backend — Piston API proxy, `/compiler/run`, `/compiler/check`, `/compiler/languages`, mocked test suite, `pytest.ini`.
- **Phase 14**: Code explainer backend — `POST /explainer/analyze` (LLM concept detection with curriculum cross-referencing), `GET /explainer/concept/{name}` (concept detail). Graceful degradation when LLM unconfigured.
- **Phase 15**: Learning frontend — HomeView (module cards), ModuleView, PhaseView, TopicView (theory + live visualizer + quiz + challenge), CompilerView (Run/Visualize/Explain), ExplainerView (concept chips + ConceptPanel), ProgressView. New composables: useLearning, useCompiler, useExplainer. New component: ConceptPanel.

## Database Schema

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

## Compiler Runtime Map

```python
PISTON_RUNTIMES = {
    "python": {"language": "python", "version": "3.10.0", "file": "code.py"},
    "java":   {"language": "java",   "version": "15.0.2", "file": "Main.java"},
}
```

Java programs submitted to the compiler must use `public class Main` — the filename Piston receives is `Main.java`.
