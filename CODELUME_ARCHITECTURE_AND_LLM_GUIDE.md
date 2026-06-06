# CodeLume Architecture, Phases, and Extension Guide

This document explains how CodeLume is organized today, how execution flows through the system, what each folder is responsible for, and how to extend the project for configurable LLM providers and additional programming languages.

## 1. Project Summary

CodeLume is a full-stack code visualizer that accepts source code, validates it, simulates execution step by step, estimates Big-O complexity, and presents the trace in a Vue UI. The backend is built with FastAPI, SQLAlchemy, Alembic, and SQLite. The frontend is built with Vue 3, Vite, Monaco Editor, and a WebSocket-driven execution experience.

The current implementation is strongest for Python. The simulator is AST-based and therefore Python-specific, while the overall app structure already leaves room for language-specific extensions.

## 2. Phase-by-Phase Overview

### Phase 1: Environment and Database Setup

Phase 1 established the base backend stack, authentication, and database schema.

What it introduced:
- FastAPI application bootstrapping
- JWT authentication
- SQLAlchemy models and Alembic migrations
- Initial tables for users, analyses, and AI responses

Why it matters:
- It defines the persistence layer the rest of the application builds on.
- It makes the project multi-user rather than just a local demo.

### Phase 2: Core Execution Engine

Phase 2 introduced the AST-based execution engine.

What it introduced:
- Safe parsing with `ast.parse`
- Step-by-step simulation of assignments, loops, conditionals, and print statements
- Natural-language explanations for each step
- Big-O estimation based on loop depth

Why it matters:
- This is the core intellectual engine of the app.
- It turns source code into a structured execution trace instead of just running it.

### Phase 3: API and Backend Logic

Phase 3 connected the engine to HTTP endpoints.

What it introduced:
- Live syntax validation endpoint
- Code analysis endpoint
- Analysis history endpoint
- Analysis orchestration service
- Placeholder AI service layer

Why it matters:
- This made the engine usable from the frontend.
- It also established the service/repository split used throughout the backend.

### Phase 4: Frontend UI

Phase 4 created the Vue-based interface.

What it introduced:
- Monaco-based editor
- Execution playback UI
- Login, registration, dashboard, and history views
- Local storage for JWT persistence
- Route guards for protected views

Why it matters:
- It turns backend analysis into an interactive product.
- Users can write code, inspect the trace, and revisit past analyses.

### Phase 5: Integration and Polish

Phase 5 tightened the full-stack connection.

What it introduced:
- User name support
- Migration for the `users.name` column
- Registration form updates
- Proxy and deployment alignment between frontend and backend

Why it matters:
- It ensured the frontend and backend schemas matched.
- It made user accounts more usable.

### Phase 6: Execution Engine Expansion

Phase 6 extended the simulator to support more Python syntax.

What it introduced:
- List, set, dict, and generator comprehensions
- More built-in collection, dict, set, and string methods
- Basic object-oriented simulation with classes and instances

Why it matters:
- It reduced the number of unsupported Python examples.
- It made the visualizer useful for more realistic student code.

### Phase 7: Bug Fixes and UI Polish

Phase 7 fixed serialization issues and frontend history/state problems.

What it introduced:
- JSON-safe snapshot conversion
- Memory guards for large collections and long strings
- Better history-to-dashboard replay
- Cleanup of stale editor markers and playback state
- AI toggle UI

Why it matters:
- It hardened the app against common runtime and serialization failures.
- It made the UI feel coherent across repeated runs and history replay.

### Phase 8: Interactivity Engine

Phase 8 added live interactive execution over WebSocket.

What it introduced:
- WebSocket streaming for execution steps
- `input()` support through a prompt/response protocol
- Breakpoint pausing and resume flow
- WebSocket validation messages
- Persistence of streamed runs into history

Why it matters:
- It transforms the app from a request/response analyzer into an interactive runtime visualizer.
- It is the biggest architectural step in the project.

### Phase 8 Follow-Up Bug Fixes

The Phase 8 bug-fix document records fixes for issues introduced while combining WebSocket and HTTP flows.

What it corrected:
- The dashboard no longer runs HTTP analysis in parallel with the WebSocket flow
- WebSocket runs are persisted to history
- Duplicate `INPUT_REQUIRED` / `BREAKPOINT_HIT` events were removed
- OOP instance mutation now survives method-call scoping correctly

### Phase 10: Real AI Integration

Phase 10 replaced the hardcoded AI placeholder with a production-ready, agnostic factory pattern.

What it introduced:
- `app/llm` package with a core factory and dynamic prompt templating
- Native `httpx` provider adapters (OpenAI, Anthropic, xAI, Ollama)
- `GET /code/ai-status` and `POST /code/ai-explain` REST endpoints
- True JWT expiration checks injected into the Vue frontend routing logic

Why it matters:
- Provides users directly with AI insights without needing to modify backend code
- Proves the abstraction allows running private local models (Ollama) identical to huge cloud APIs.

## 3. Folder-by-Folder Explanation

## Backend

### `backend/app`

The main application package. It contains the FastAPI app entry point, route handlers, business services, engine logic, database models, and data-access code.

### `backend/app/main.py`

The FastAPI entry point.

Responsibilities:
- Creates the app
- Applies CORS
- Registers routers
- Initializes tables in development
- Exposes the health check route

### `backend/app/api`

HTTP and WebSocket interface layer.

#### `auth.py`

Handles registration, login, and the current-user endpoint.

#### `code.py`

Handles code validation, code analysis, and history retrieval.

#### `ws.py`

Handles real-time WebSocket execution, validation, `input()`, and breakpoints.

#### `deps.py`

Contains authentication dependency helpers, especially `get_current_user`.

### `backend/app/core`

Shared infrastructure and security primitives.

#### `config.py`

Application settings such as database URL, JWT secret, and CORS origins.

#### `database.py`

SQLAlchemy engine, session factory, and base declarative model.

#### `security.py`

Password hashing, JWT creation, and JWT decoding.

### `backend/app/engine`

The core execution and analysis engine.

#### `simulator.py`

AST-based code simulator that builds step snapshots.

#### `explainer.py`

Maps AST nodes to human-readable explanations.

#### `complexity.py`

Estimates Big-O complexity from loop nesting and selected expensive operations.

### `backend/app/models`

SQLAlchemy ORM models.

#### `user.py`

User table model.

#### `analysis.py`

Stores a code run, its trace, language, and complexity.

#### `ai_response.py`

Placeholder model for storing AI-generated explanations tied to an analysis.

### `backend/app/repositories`

Database access layer.

Repositories isolate SQLAlchemy queries and persistence logic from the service layer.

#### `user_repo.py`

User lookup and user creation.

#### `analysis_repo.py`

Analysis creation and analysis history retrieval.

### `backend/app/schemas`

Pydantic request and response models.

These define the API contract for the frontend and the tests.

### `backend/app/services`

Orchestration and business logic.

#### `analysis_service.py`

Coordinates syntax validation, simulation, complexity analysis, optional AI explanation, and persistence.

#### `ai_service.py`

Placeholder abstraction for future LLM integrations.

### `backend/alembic`

Database migration system.

- `env.py` wires Alembic to the SQLAlchemy metadata
- `versions/` contains the migration history

### `backend/tests`

Backend test suite.

- API validation tests
- Auth protection tests
- Execution and complexity tests
- History retrieval tests
- In-memory SQLite test setup

## Frontend

### `frontend/src`

Vue application source code.

### `frontend/src/main.js`

Bootstraps Vue, Pinia, and the router.

### `frontend/src/App.vue`

Top-level app shell that also initializes the saved theme.

### `frontend/src/api.js`

Axios client configured for `/api`, JWT injection, and 401 handling.

### `frontend/src/router`

Client-side route definitions and a simple auth guard.

### `frontend/src/components`

Reusable UI pieces.

#### `MonacoEditor.vue`

Encapsulates the code editor.

#### `ExecutionPlayback.vue`

Displays step navigation, explanations, variables, and output.

#### `InputModal.vue`

Collects user input when the simulator pauses on `input()`.

### `frontend/src/composables`

Composable logic for reusable reactive behavior.

#### `useWebSocketAnalyzer.js`

Owns the WebSocket execution state machine and message protocol.

### `frontend/src/views`

Page-level screens.

#### `DashboardView.vue`

The main workspace for writing code and visualizing execution.

#### `HistoryView.vue`

Lists prior analyses and rehydrates a saved trace.

#### `LoginView.vue`

Authentication entry screen.

#### `RegisterView.vue`

User sign-up screen.

### `frontend/src/style.css`

Global theme tokens, layout defaults, typography, and shared UI styling.

### `frontend/vite.config.js`

Frontend dev server setup with API and WebSocket proxying to FastAPI.

## 4. Database Schema

The schema is intentionally small and centered around user analyses.

### `users`

Stores application users.

Columns:
- `id`: primary key
- `name`: display name
- `email`: unique login identifier
- `hashed_password`: bcrypt password hash
- `created_at`: account creation timestamp

Relationships:
- One user has many analyses

### `analyses`

Stores each code run and its execution trace.

Columns:
- `id`: primary key
- `user_id`: foreign key to `users.id`
- `code`: source code submitted by the user
- `language`: currently defaults to `python`
- `trace_json`: serialized execution steps
- `complexity`: estimated complexity string
- `created_at`: analysis timestamp

Relationships:
- Many analyses belong to one user
- One analysis can have many AI responses

### `ai_responses`

Reserved for future AI output persistence.

Columns:
- `id`: primary key
- `analysis_id`: foreign key to `analyses.id`
- `ai_explanation`: generated text
- `created_at`: timestamp

Relationships:
- Many AI responses belong to one analysis

## 5. Detailed Workflow

### A. Registration and Login

1. The user submits registration data from `RegisterView.vue`.
2. The frontend sends the payload to `POST /auth/register`.
3. The backend hashes the password and creates a `User` row.
4. The user logs in with `POST /auth/login`.
5. The backend verifies the password and returns a JWT.
6. The frontend stores the token in local storage.

### B. HTTP Validation

1. The Monaco editor debounces edits and calls `POST /code/validate`.
2. The backend parses the source with `ast.parse`.
3. Syntax errors are returned with line and column information.
4. The frontend shows a live syntax message and Monaco markers.

### C. HTTP Analysis Flow

1. The user clicks Visualize.
2. The dashboard sends code to `POST /code/analyze` when using the HTTP path.
3. `analysis_service.perform_analysis()` validates syntax.
4. It checks for unsupported interactive `input()` use in the HTTP flow.
5. The simulator builds step snapshots from the AST.
6. Complexity is estimated.
7. Optional AI explanation is produced if enabled.
8. The result is saved in `analyses`.

### D. WebSocket Interactive Flow

1. The dashboard opens `/ws/analyze`.
2. The client sends `START` with the JWT, source code, and breakpoints.
3. The server verifies the token.
4. The simulator streams `STEP` messages as execution advances.
5. When `input()` is reached, the server sends `INPUT_REQUIRED`.
6. The client shows a modal and sends `INPUT_RESPONSE`.
7. When a breakpoint is reached, the server sends `BREAKPOINT_HIT`.
8. The client sends `RESUME` to continue.
9. When execution ends, the server computes complexity and sends `DONE`.
10. The streamed run is persisted to `analyses`.

## 6. Services and Layering

The backend uses a clean split between request handling, orchestration, business logic, and persistence.

### API layer

Receives HTTP/WebSocket messages, validates shape, and delegates to services.

### Service layer

Contains orchestration logic.

Examples:
- `analysis_service.py` decides what analysis path to take
- `ai_service.py` is the place where LLM output should be generated

### Engine layer

Contains the AST-based runtime model.

Examples:
- `simulator.py` evaluates code safely
- `explainer.py` builds readable explanations
- `complexity.py` estimates complexity

### Repository layer

Contains database access and keeps SQLAlchemy query details out of the API.

## 7. Test Coverage

The current tests focus on the main HTTP workflow and a shared test database setup.

### What is covered

- Syntax validation for valid and invalid code
- Authorization protection on analysis routes
- Successful analysis of straight-line code
- Loop-based complexity detection
- History retrieval after a prior analysis

### What the tests prove

- The validation endpoint behaves correctly
- JWT-protected routes reject anonymous users
- The simulator produces step traces with variable snapshots
- Complexity estimation can distinguish O(1) and O(n)
- Analysis records are persisted and retrievable per user

### What is not yet heavily covered

- WebSocket session behavior end to end
- `input()` pause/resume behavior in browser-like tests
- Breakpoint handling in a browser session
- Provider-specific AI integration tests
- Non-Python language adapters

## 8. How LLM Integration Works

The AI layer relies on a scalable **Factory Pattern** rather than hardcoding a single vendor into the analysis service. The backend uses the `backend/app/llm/` package to orchestrate this.

### The Provider Model

The system uses a unified interface (`BaseLLMProvider`) to ensure all models behave identically:

```text
BaseLLMProvider
├── generate_explanation(code, trace, complexity, language)
└── health_check()
```

Currently implemented providers (built using high-performance `httpx` to avoid bloated vendor SDKs):
- `OpenAIProvider`: Handles OpenAI, Azure, and aggregators like **OpenRouter**.
- `AnthropicProvider`: Supports Claude 3+ via the native Messages API.
- `XAIProvider`: Connects to Grok.
- `OllamaProvider`: Allows completely local, zero-cost, offline models (e.g. CodeLlama).

### Configuration

AI models are toggled easily via the `backend/.env` file. Do not commit secrets to source control.
Important variables established in `app/core/config.py`:
- `LLM_PROVIDER=openai|anthropic|xai|ollama`
- `LLM_MODEL=...` (Model strings like `gpt-4o-mini`, `codellama`, or OpenRouter targets)
- API Keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, etc.)

*(Note: OpenRouter acts as an aggregator using the exact same standard as OpenAI. To use it, simply set `LLM_PROVIDER=openai` and override `OPENAI_BASE_URL` to point to OpenRouter.)*

### Integration Architecture

1. The frontend (`DashboardView.vue`) handles code execution via WebSockets as usual.
2. Once execution finishes, if the user has the "AI Insights" toggle turned on, the frontend explicitly makes a separate HTTP `POST` request to `/code/ai-explain` (preventing lag on standard executions).
3. The backend orchestrates the request via `ai_service.py`, invoking the factory pattern to instantiate the appropriate provider object from the environment settings.
4. The `prompt_templates.py` layer condenses the large execution trace to minimize costs and injects it into a unified system prompt.
5. The provider securely communicates with the LLM. If the provider goes down, the backend recovers gracefully instead of crashing the analysis.
6. The explanation is persisted to the database and returned to the Vue UI, where CSS rules structure the Markdown outputs properly.

## 9. How to Support More Languages

Today, the simulator is Python-specific because it depends on Python AST parsing and Python execution semantics. Supporting other languages needs a language abstraction layer rather than adding more `if language == ...` branches.

### Recommended approach

Create a per-language plugin interface with these responsibilities:
- syntax validation
- execution / trace generation
- explanation generation
- complexity analysis
- serialization into the shared trace schema

Suggested interface:

```text
LanguageAdapter
├── validate(code)
├── execute(code)
├── explain_step(step)
├── estimate_complexity(code)
└── serialize_result(result)
```

### How Python should fit

Python becomes one adapter, not the only engine.

For example:
- `PythonAstAdapter` for the current simulator
- `JavaScriptAdapter` using a JS parser or sandboxed runtime model
- `JavaAdapter` using a language-specific AST or instrumented execution

### Important design decision

Do not try to force every language into Python’s AST shape.

Instead, define a common output contract:
- execution steps
- variable snapshot map
- source line number
- explanation text
- output text
- complexity label

### Good implementation paths

Depending on the language, use one of these strategies:
- AST interpreter for small educational languages
- tree-sitter or parser-based static analysis
- sandboxed execution with instrumentation for selected languages
- hybrid approach: static trace where runtime execution is too risky

### Database changes for multi-language support

The schema already has `analyses.language`, which is the right starting point.

You may later want to add:
- `analysis_kind` to distinguish HTTP analysis from WebSocket replay
- `provider` to record which LLM generated the explanation
- `input_payload` or `session_metadata` for interactive runs

### Frontend changes for multi-language support

Add a language selector in the dashboard and teach the editor/runtime to adapt by language.

Possible UI changes:
- a language dropdown
- different sample snippets per language
- different validation endpoint behavior per language
- language-specific syntax highlighting

## 10. Suggested Structure Improvements

The repo already follows a sensible layered architecture, but a few changes would make it easier to extend.

### 1. Split Python-specific code from general backend services

Current issue:
- `engine/` is implicitly Python-only

Suggested change:
- rename or nest it under `languages/python/`

Example:
- `backend/app/languages/python/simulator.py`
- `backend/app/languages/python/explainer.py`
- `backend/app/languages/python/complexity.py`

### 2. Introduce a first-class LLM layer

Current issue:
- `ai_service.py` is a placeholder and not yet provider-aware

Suggested change:
- add a provider factory and provider interfaces
- keep secrets in settings
- persist provider metadata with each analysis if needed

### 3. Add a shared execution contract

Current issue:
- the frontend assumes Python-style execution steps

Suggested change:
- define a stable step schema that every language adapter returns

### 4. Add richer test coverage for WebSocket behavior

Current issue:
- HTTP tests are present, but interactive behavior is lightly covered

Suggested change:
- add async WebSocket tests for `START`, `INPUT_RESPONSE`, `RESUME`, and `DONE`

### 5. Move repeated UI state into composables or stores

Current issue:
- some state is local to views

Suggested change:
- centralize analysis and auth state in Pinia if the app grows further

## 11. Practical Extension Plan

If you want to extend CodeLume in a disciplined order, the best sequence is:

1. Add a real LLM provider abstraction and one provider implementation.
2. Persist provider choice in settings or user preferences.
3. Extract Python-specific engine code under a language namespace.
4. Add a second language adapter using the shared trace schema.
5. Expand tests to include WebSocket and provider-specific flows.

## 12. Bottom Line

CodeLume is already structured like a modular product rather than a single script: the API layer, engine, repositories, schemas, and frontend views are clearly separated. The biggest architectural boundary to preserve is that Python simulation logic should stay isolated from generic app services. For LLM support, add a provider abstraction now so OpenAI, Claude, Grok/xAI, and local models can be swapped without rewriting the analysis flow. For more languages, build adapters around a common trace contract instead of growing the Python AST engine into a catch-all.