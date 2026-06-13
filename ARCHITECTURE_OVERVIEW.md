# Architecture: CodeLume Learning Platform

## System Overview

CodeLume is layered into four tiers:

```
Browser (Vue 3)
    ↓ HTTP + WebSocket
FastAPI (API layer)
    ↓
Services + Repositories (business logic + DB access)
    ↓
SQLite (via SQLAlchemy 2.0 + Alembic)
```

## Backend Layers

### API Layer (`app/api/`)

Receives HTTP and WebSocket messages. Validates request shape.
Delegates to services or repositories. Never contains business logic.
Never imports from `app/languages/` or `app/llm/` directly.

Files: `auth.py`, `code.py`, `ws.py`, `learn.py`

### Service Layer (`app/services/`)

Contains orchestration logic. Coordinates between the engine layer,
repository layer, and LLM layer.

- `analysis_service.py` — validates, simulates, enriches, persists
- `ai_service.py` — delegates to LLM factory, persists to ai_responses
- `step_ai_service.py` — per-step LLM enrichment with batching and rate limit handling

### Engine Layer (`app/languages/`)

Contains all language-specific execution logic.
Accessed only through the `BaseLanguageAdapter` interface and registry.

```
languages/
    base.py         BaseLanguageAdapter ABC
    registry.py     {slug → adapter} mapping
    python/         PythonAdapter + AST simulator + explainer + complexity
    java/           JavaAdapter + javalang simulator + complexity
```

### LLM Layer (`app/llm/`)

Handles all AI provider communication. Accessed only through `BaseLLMProvider`
and `get_provider()` factory. No vendor SDKs — pure httpx.

```
llm/
    base.py                 BaseLLMProvider ABC + ProviderError
    factory.py              get_provider() — reads LLM_PROVIDER env var
    prompt_templates.py     All prompts in one place
    providers/
        openai_provider.py
        anthropic_provider.py
        xai_provider.py
        groq_provider.py
        ollama_provider.py
```

### Repository Layer (`app/repositories/`)

All SQLAlchemy queries live here. Services and API routes never write raw queries.

- `user_repo.py` — User CRUD
- `analysis_repo.py` — Analysis CRUD + latest-by-code lookup
- `language_repo.py` — Language lookup by slug/id
- `phase_repo.py` — Phase lookup by language, by slug pair
- `topic_repo.py` — Topic lookup, navigation, slug enumeration for AI
- `progress_repo.py` — Mark/unmark complete, completion stats

## Key Data Flow: Code Visualization

```
POST /code/analyze
    → analysis_service.perform_analysis()
        → adapter.validate() — syntax check
        → adapter.simulate() — build step trace
        → adapter.estimate_complexity() — Big-O
        → step_ai_service.build_step_ai_map() — enrich steps with LLM (optional)
        → analysis_repo.create_analysis() — persist enriched trace
        → ai_service.generate_ai_explanation() — overall explanation (optional)
    ← AnalyzeResult{complexity, steps, ai_explanation}
```

## Key Data Flow: WebSocket Visualization

```
WS /ws/analyze
    → authenticate via JWT in START message
    → adapter.simulate_stream(code, breakpoints, on_step, get_input, wait_resume)
        → yields STEP messages in real time
        → pauses on INPUT_REQUIRED (input()) and BREAKPOINT_HIT
    → adapter.estimate_complexity()
    → analysis_repo.create_analysis()
    → send DONE{complexity}
```

## Key Data Flow: Learning Progress

```
GET /learn/modules → language_repo + progress_repo (completion stats)
GET /learn/topics/:slug → topic_repo + progress_repo (is_completed + nav)
POST /learn/topics/:slug/complete → progress_repo.mark_complete()
GET /learn/progress → full stats across all languages and phases
```

## Authentication

JWT in Authorization header (Bearer token) for protected endpoints.
Optional JWT for public endpoints that include per-user data when authenticated.
WebSocket authentication: JWT included in the START message body (not header).

## Database Migrations

Use Alembic for all schema changes:
```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

Never use `Base.metadata.create_all()` for production schema changes.
`main.py` calls it only as a development convenience.

## Adding a New Language

1. Create `app/languages/{lang}/adapter.py` extending `BaseLanguageAdapter`
2. Implement: `validate`, `estimate_complexity`, `simulate`, `simulate_stream`
3. Add one line to `app/languages/registry.py`: `_register(NewAdapter())`
4. Add seed data topics for the new language in `seed_data.py`
5. Run `python seed_curriculum.py`

No other files need to change.

## Adding a New LLM Provider

1. Create `app/llm/providers/{name}_provider.py` extending `BaseLLMProvider`
2. Implement: `generate_explanation(prompt_override supported)`, `health_check`
3. Add one case to `app/llm/factory.py`
4. Add env vars to `config.py` and `.env.example`

No other files need to change.
