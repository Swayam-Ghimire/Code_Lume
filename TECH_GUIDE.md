# CodeLume — Technology Guide

A detailed breakdown of every technology, library, and pattern used in CodeLume — what it is, why it was chosen, and exactly where in the codebase it appears.

---

## Backend Technologies

### FastAPI

**What:** Python web framework for building HTTP and WebSocket APIs.  
**Why:** Automatic request validation via Pydantic, built-in async support (required for WebSocket streaming), auto-generated OpenAPI docs at `/docs`, and zero-boilerplate route definitions.  
**Where:**

- `app/main.py` — creates the `FastAPI()` app, registers all routers, configures CORS and lifespan
- `app/api/auth.py`, `code.py`, `ws.py`, `learn.py`, `compiler.py`, `explainer.py` — all route handlers
- Every `@router.get`, `@router.post`, `@router.websocket` decorator

---

### Uvicorn

**What:** ASGI server that runs the FastAPI application.  
**Why:** FastAPI is an ASGI app and requires an ASGI server. Uvicorn is the standard choice; it supports WebSockets and async I/O natively. `--reload` flag restarts on code changes during development.  
**Where:** Run command: `uvicorn app.main:app --reload`

---

### SQLAlchemy 2.0

**What:** Python ORM (Object-Relational Mapper) for database access.  
**Why:** Maps Python classes to database tables. Version 2.0 uses the modern `Mapped[type] = mapped_column(...)` syntax with full type hints. Keeps all SQL out of services and routes.  
**Where:**

- `app/models/` — all 7 ORM model classes (`User`, `Analysis`, `AiResponse`, `Language`, `Phase`, `Topic`, `UserProgress`)
- `app/repositories/` — all database queries use `session.execute(select(...))`, `session.add()`, `session.commit()`
- `app/core/database.py` — creates the engine, `SessionLocal`, and `Base`

---

### SQLite

**What:** File-based relational database, stored as `codelume.db`.  
**Why:** Zero-configuration, no separate database server needed. Perfect for a single-developer or small-scale application. Can be swapped to PostgreSQL/MySQL by changing `DATABASE_URL` in `.env`.  
**Where:** `backend/codelume.db` (auto-created by Alembic on first migration)

---

### Alembic

**What:** Database migration tool for SQLAlchemy.  
**Why:** Tracks schema changes in version-controlled migration scripts. `alembic upgrade head` applies all pending migrations to create or update tables without losing data.  
**Where:**

- `backend/alembic/` — migration environment and scripts
- `backend/alembic/versions/` — individual migration files (e.g., adding the `name` column to `users`, adding the four learning tables)
- `backend/alembic.ini` — configuration pointing to the SQLAlchemy URL

---

### Pydantic v2 + pydantic-settings

**What:** Data validation library; `pydantic-settings` reads config from environment variables.  
**Why:** FastAPI uses Pydantic models as request/response schemas — invalid data is automatically rejected with a 422 response. `pydantic-settings` loads `.env` into a typed `Settings` class.  
**Where:**

- `app/schemas/` — all request/response models (`UserCreate`, `AnalyzeRequest`, `RunInput`, `CheckOutput`, `ExplainerInput`, etc.)
- `app/core/config.py` — `Settings(BaseSettings)` reads from `.env`

---

### python-jose

**What:** Python library for JSON Web Tokens (JWT).  
**Why:** JWT is the stateless auth mechanism. The server signs a token at login; the client sends it in the `Authorization: Bearer ...` header. No session state is stored server-side.  
**Where:**

- `app/core/security.py` — `create_access_token()`, `decode_token()`
- `app/api/deps.py` — `get_current_user()` dependency validates the JWT on every protected route
- `app/api/ws.py` — JWT is validated from the WebSocket `START` message body (not HTTP headers, since WebSocket handshakes can't carry custom headers easily)

---

### bcrypt (via passlib)

**What:** Password hashing algorithm.  
**Why:** Passwords must never be stored in plain text. bcrypt is deliberately slow (work factor), making brute-force attacks computationally expensive.  
**Where:**

- `app/core/security.py` — `hash_password()`, `verify_password()`
- `app/api/auth.py` — used at registration and login

---

### httpx

**What:** Async HTTP client for Python.  
**Why:** Used for all outbound HTTP calls — to the Piston API (compiler) and to all LLM provider APIs. Async-native so it doesn't block the FastAPI event loop. No vendor SDKs are used; all AI providers are called directly over HTTP.  
**Where:**

- `app/services/compiler_service.py` — `async with httpx.AsyncClient() as client: client.post(PISTON_URL/execute, ...)`
- `app/llm/providers/openai_provider.py`, `anthropic_provider.py`, `xai_provider.py`, `groq_provider.py`, `ollama_provider.py` — every LLM HTTP call

---

### WebSockets (via Starlette / websockets library)

**What:** Full-duplex persistent connection between browser and server.  
**Why:** Code execution is a streaming process — variables change line by line. WebSocket lets the server push each execution step to the frontend in real time as it happens, rather than waiting for the whole trace to complete.  
**Where:**

- `app/api/ws.py` — `@router.websocket("/analyze")` handles the connection lifecycle
- `app/languages/python/simulator.py`, `app/languages/java/simulator.py` — `simulate_stream()` calls `on_step(step)` callback after each line
- `frontend/src/composables/useWebSocketAnalyzer.js` — client-side WebSocket state machine

---

### javalang

**What:** Pure-Python Java source code parser that produces an AST.  
**Why:** To visualize Java code execution without running it (no JVM needed). Parses Java source into an AST that the simulator walks to produce execution steps.  
**Where:**

- `app/languages/java/simulator.py` — `javalang.parse.parse(code)` to get the AST tree

---

### Python `ast` module (stdlib)

**What:** Built-in Python module for parsing Python source into an AST.  
**Why:** Same reason as javalang — safe, no-execution code analysis. Walks the AST to simulate variable state at each line.  
**Where:**

- `app/languages/python/simulator.py` — `ast.parse(code)`, `ast.walk(tree)`, `ast.NodeVisitor`

---

### pytest + pytest-asyncio

**What:** Python testing framework; `pytest-asyncio` adds async test support.  
**Why:** All service and API tests are written as async functions (matching FastAPI's async nature). `pytest.ini` sets `asyncio_mode = auto` so every `async def test_*` runs automatically.  
**Where:**

- `backend/tests/` — 51 tests across `test_ai_service.py`, `test_code_api.py`, `test_compiler_api.py`, `test_explainer_api.py`, `test_learn_api.py`
- `backend/pytest.ini` — `asyncio_mode = auto`

---

## Frontend Technologies

### Vue 3 (Composition API, `<script setup>`)

**What:** JavaScript UI framework.  
**Why:** Reactive component model. `<script setup>` (Composition API) gives co-located logic with no `this` keyword, better TypeScript support, and smaller bundle size vs Options API.  
**Where:** Every file in `frontend/src/views/` and `frontend/src/components/`

---

### Vue Router 4

**What:** Official client-side router for Vue.  
**Why:** Maps URLs to view components, supports route guards (auth), and lazy-loads views as code-split chunks for faster initial load.  
**Where:**

- `frontend/src/router/index.js` — 12 routes, `meta: { requiresAuth: true }` guard, lazy imports for every view

---

### Vite

**What:** Frontend build tool and dev server.  
**Why:** Extremely fast HMR (Hot Module Replacement) using native ES modules. No bundling during development — changes reflect instantly. Also proxies `/api` calls to the FastAPI backend during development.  
**Where:**

- `frontend/vite.config.js` — configures the Vue plugin and dev server proxy
- `frontend/package.json` — `"dev": "vite"`, `"build": "vite build"`

---

### Monaco Editor

**What:** The code editor that powers VS Code, packaged as a library.  
**Why:** Gives users a professional editor experience — syntax highlighting, error markers (red squiggles), language-aware autocomplete, line numbers, and theme support (light/dark).  
**Where:**

- `frontend/src/components/MonacoEditor.vue` — wraps the Monaco instance
- Used in `DashboardView.vue` (main visualizer), `CompilerView.vue`, `TopicView.vue` (challenge section), `ExplainerView.vue`

---

### Axios

**What:** HTTP client for the browser.  
**Why:** Simpler API than `fetch`, automatic JSON parsing, request/response interceptors for injecting the JWT and handling 401 errors globally.  
**Where:**

- `frontend/src/api.js` — creates the Axios instance, adds `Authorization: Bearer <token>` to every request, redirects to `/login` on 401

---

### marked

**What:** Markdown-to-HTML parser.  
**Why:** Topic theory content is stored as Markdown in the database (easier to author). `marked.parse()` converts it to safe HTML for display.  
**Where:**

- `frontend/src/views/TopicView.vue` — `const renderedContent = computed(() => marked.parse(topic.value.content))`
- `frontend/src/views/DashboardView.vue` — renders AI explanation Markdown

---

### Pinia

**What:** Official Vue state management library.  
**Why:** Installed as a dependency but the project primarily uses composables (`useLearning`, `useCompiler`, etc.) for local reactive state, keeping things simple. Pinia is available if global shared state is needed later.  
**Where:** `frontend/src/main.js` — `app.use(createPinia())`

---

## External Services

### Piston API

**What:** Sandboxed multi-language code execution engine.  
**Why:** Running untrusted user code directly on the server is dangerous. Piston executes code inside isolated containers with CPU/memory/time limits, preventing any harm to the host system.  
**Where:**

- `backend/app/services/compiler_service.py` — all `POST /execute` calls
- `PISTON_URL` env variable → `http://localhost:2000/api/v2`
- Supported runtimes: `python 3.10.0`, `java 15.0.2`
- `docker-compose.yaml` (project root) — starts Piston + auto-installs runtimes on first run

**How to run:** `docker compose up -d` from the project root. Piston listens on port 2000.

> **Note:** The public emkc.org Piston API became whitelist-only in February 2026. The project uses a self-hosted Piston instance via Docker Compose.

---

### LLM Providers (5 supported)

**What:** Large Language Model APIs for AI-powered features.  
**Why:** AI explains code concepts, enriches execution steps, and detects programming concepts from code snippets. Multiple providers are supported so users can pick what they have access to.

| Provider       | Why use it                             | Config key          |
| -------------- | -------------------------------------- | ------------------- |
| **Groq**       | Free tier, extremely fast inference    | `GROQ_API_KEY`      |
| **OpenAI**     | GPT-4o — high quality                  | `OPENAI_API_KEY`    |
| **Anthropic**  | Claude — excellent at code explanation | `ANTHROPIC_API_KEY` |
| **xAI (Grok)** | Grok models                            | `XAI_API_KEY`       |
| **Ollama**     | Fully local, free, private             | `OLLAMA_BASE_URL`   |

**Where:**

- `app/llm/factory.py` — `get_provider()` reads `LLM_PROVIDER` and returns the right instance
- `app/llm/providers/` — one file per provider, all implement `BaseLLMProvider`
- `app/llm/prompt_templates.py` — prompt strings for 4 use cases: step explanation, concept detection, concept detail, code explanation

---

## Architectural Patterns

### Repository Pattern

**What:** All database queries are isolated in repository files. Services and routes never write raw SQL.  
**Why:** Separates data access from business logic. Easy to test, easy to swap the DB.  
**Where:** `app/repositories/` — `user_repo.py`, `analysis_repo.py`, `language_repo.py`, `phase_repo.py`, `topic_repo.py`, `progress_repo.py`

---

### Service Layer

**What:** Business logic lives in services, not in routes.  
**Why:** Routes handle HTTP (parse request, return response). Services handle logic (orchestrate repos + external calls). This keeps routes thin and logic testable.  
**Where:** `app/services/` — `analysis_service.py`, `ai_service.py`, `step_ai_service.py`, `compiler_service.py`, `explainer_service.py`

---

### Factory Pattern (LLM)

**What:** `get_provider()` returns the correct LLM provider instance based on environment config.  
**Why:** Services never hardcode a provider. Switching from Groq to OpenAI is a one-line `.env` change.  
**Where:** `app/llm/factory.py`, called by `app/services/ai_service.py` and `explainer_service.py`

---

### Abstract Base Classes (Language Adapters + LLM Providers)

**What:** `BaseLanguageAdapter` and `BaseLLMProvider` define the interface. Concrete implementations must implement all methods.  
**Why:** Adding a new language or LLM provider requires only one new file + one registration line. Nothing else changes.  
**Where:**

- `app/languages/base.py` — `BaseLanguageAdapter` ABC
- `app/languages/registry.py` — `{slug: adapter}` registry
- `app/llm/base.py` — `BaseLLMProvider` ABC

---

### Composables (Vue)

**What:** Functions that encapsulate reactive state + async logic, reusable across components.  
**Why:** Avoids prop-drilling and keeps views clean. Each composable owns one domain (learning API, compiler, explainer, WebSocket).  
**Where:** `frontend/src/composables/` — `useLearning.js`, `useCompiler.js`, `useExplainer.js`, `useWebSocketAnalyzer.js`

---

### JWT Auth (Stateless)

**What:** Signed tokens issued at login, verified on every request.  
**Why:** No server-side session storage. Any server instance can verify any token (scales horizontally). Expiry is enforced.  
**Where:**

- Issued: `POST /auth/login` → `create_access_token()`
- Verified: `get_current_user()` dependency injected into protected routes
- WebSocket: token sent in the `START` message payload
- Frontend: `api.js` interceptor injects `Authorization: Bearer <token>` on every Axios request

---

### Optional Auth (`get_optional_user`)

**What:** A FastAPI dependency that returns `User | None` — never raises 401.  
**Why:** Learning endpoints (`/learn/modules`, `/learn/progress`) work for both guests (anonymous) and logged-in users. Guests see content without progress data; logged-in users see their completion state.  
**Where:** `app/api/deps.py`, used in `app/api/learn.py`
