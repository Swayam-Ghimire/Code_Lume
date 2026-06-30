# Architecture: CodeLume Learning Platform

## System Overview

```
Browser (Vue 3)
    ↓ HTTP + WebSocket
FastAPI (API Layer)
    ↓                    ↓
Services + Repos     Piston API (external)
    ↓
SQLite
```

## Frontend Layer (`frontend/src/`)

| View | Route | Auth |
|------|-------|------|
| HomeView | `/` | Public |
| ModuleView | `/learn/:language` | Public |
| PhaseView | `/learn/:language/:phase` | Public |
| TopicView | `/learn/:language/:phase/:slug` | Public |
| CompilerView | `/compiler` | Public |
| ExplainerView | `/explainer` | Public |
| ProgressView | `/progress` | Required |
| DashboardView (Visualizer) | `/visualizer` | Public |
| HistoryView | `/history` | Required |

Composables:
- `useWebSocketAnalyzer` — WebSocket execution state machine
- `useLearning` — fetch modules/phases/topics/progress from `/learn/*`
- `useCompiler` — POST to `/compiler/run` and `/compiler/check`
- `useExplainer` — POST to `/explainer/analyze`, GET `/explainer/concept/{name}`

Key reused components: `MonacoEditor`, `ExecutionPlayback`, `InputModal`
New components: `ConceptPanel` (slide-in concept detail)

## API Layer (`app/api/`)

Receives HTTP and WebSocket messages. Validates request shape.
Delegates to services or repositories. Never contains business logic.
Never imports directly from `app/languages/` or `app/llm/`.

| File | Prefix | Auth |
|------|--------|------|
| `auth.py` | `/auth` | Public |
| `code.py` | `/code` | Mixed |
| `ws.py` | `/ws` | JWT in START message |
| `learn.py` | `/learn` | Mixed (`get_optional_user`) |
| `compiler.py` | `/compiler` | Public |

## Service Layer (`app/services/`)

| Service | Responsibility |
|---------|---------------|
| `analysis_service.py` | Validate → simulate → enrich → persist |
| `ai_service.py` | Delegate to LLM factory, persist to ai_responses |
| `step_ai_service.py` | Per-step LLM enrichment, batching, 429 handling |
| `compiler_service.py` | Proxy to Piston API, parse response, normalize output |
| `explainer_service.py` | Concept detection + detail explanation via LLM, cross-references topic slugs |

## Engine Layer (`app/languages/`)

AST-based simulation. No code execution. No subprocess.

```
languages/
    base.py      BaseLanguageAdapter ABC
    registry.py  {slug → adapter} — add one line to register a new language
    python/      PythonAdapter + simulator + explainer + complexity
    java/        JavaAdapter + javalang simulator + complexity
```

## LLM Layer (`app/llm/`)

All AI calls go through `BaseLLMProvider`. No vendor SDKs.

```
llm/
    base.py               BaseLLMProvider ABC + ProviderError
    factory.py            get_provider() reads LLM_PROVIDER env var
    prompt_templates.py   build_explanation_prompt, build_step_explanations_prompt,
                          build_concept_detection_prompt, build_concept_detail_prompt
    providers/
        openai_provider.py
        anthropic_provider.py
        xai_provider.py
        groq_provider.py
        ollama_provider.py
```

## Repository Layer (`app/repositories/`)

All SQLAlchemy queries live here. Services and routes never write raw queries.

```
user_repo.py       User CRUD
analysis_repo.py   Analysis CRUD + latest-by-code lookup
language_repo.py   get_all, get_by_slug, get_by_id
phase_repo.py      get_by_language_id, get_by_id, get_by_slugs
topic_repo.py      get_by_phase_id, get_by_slug, get_all_slugs_for_language, counts
progress_repo.py   mark_complete, unmark_complete, reset_phase, completion stats
```

## Data Flows

### Visualizer — HTTP

```
POST /code/analyze
    → adapter.validate()
    → adapter.simulate() → step trace
    → adapter.estimate_complexity()
    → step_ai_service.build_step_ai_map() [if LLM configured]
    → analysis_repo.create_analysis()
    → ai_service.generate_ai_explanation() [if ai_mode=True]
    ← AnalyzeResult{complexity, steps, ai_explanation}
```

### Visualizer — WebSocket

```
WS /ws/analyze
    → JWT auth via START.token
    → adapter.simulate_stream(on_step, get_input, wait_resume)
    → STEP / INPUT_REQUIRED / BREAKPOINT_HIT / RESUME messages
    → analysis_repo.create_analysis() on completion
    → DONE{complexity}
```

### Learning Progress

```
GET  /learn/modules                 → language_repo + progress_repo
GET  /learn/modules/{slug}/phases   → language_repo + phase_repo + progress_repo
GET  /learn/phases/{id}/topics      → phase_repo + topic_repo + progress_repo
GET  /learn/topics/{slug}           → topic_repo + progress_repo + sibling nav
POST /learn/topics/{slug}/complete  → progress_repo.mark_complete()
GET  /learn/progress                → full per-language, per-phase aggregation
```

### Compiler

```
POST /compiler/run
    → compiler_service.run_code(code, language, stdin)
        → POST {PISTON_URL}/execute
        → parse compile block (Java) + run block
        → check signal == SIGKILL for timeout
    ← RunOutput{stdout, stderr, exit_code, timed_out, compile_error}

POST /compiler/check
    → compiler_service.check_output(code, language, expected_output)
        → run_code()
        → stdout.strip() == expected_output.strip()
    ← CheckOutput{passed, actual_output, expected_output, ...}
```

### Explainer

```
POST /explainer/analyze
    → explainer_service.analyze_code(code, language, db)
        → topic_repo.get_all_slugs_for_language()
        → provider.generate_explanation(prompt_override=build_concept_detection_prompt())
        → _parse_llm_json() → ExplainerOutput{explanation, concepts, error}

GET /explainer/concept/{name}?language=python
    → explainer_service.explain_concept(name, language, db)
        → provider.generate_explanation(prompt_override=build_concept_detail_prompt())
        → _parse_llm_json() → ConceptDetailOutput{name, description, syntax_example, code_example, topic_slug}
```

## Authentication Model

| Dependency | Behaviour |
|------------|-----------|
| `get_current_user` | Requires valid JWT — raises 401 if missing or invalid |
| `get_optional_user` | Returns `User` if valid JWT present, `None` otherwise — never raises |

WebSocket auth: JWT sent in the `START` message body, not in HTTP headers.
Compiler and explainer: no auth — fully public.

## Adding a Language

1. `app/languages/{lang}/adapter.py` — extend `BaseLanguageAdapter`
2. Implement `validate`, `estimate_complexity`, `simulate`, `simulate_stream`
3. One line in `registry.py`: `_register(MyAdapter())`
4. One entry in `compiler_service.PISTON_RUNTIMES` (for real execution)
5. Add seed topics to `seed_data.py`, run `seed_curriculum.py`

Nothing else changes.

## Adding an LLM Provider

1. `app/llm/providers/{name}_provider.py` — extend `BaseLLMProvider`
2. Implement `generate_explanation(prompt_override=...)` and `health_check()`
3. One case in `llm/factory.py`
4. One or two fields in `config.py`

Nothing else changes.
