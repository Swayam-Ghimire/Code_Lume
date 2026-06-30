# CodeLume — Complete Setup & Run Guide

Everything you need to go from a fresh clone to a fully running CodeLume instance.

---

## Prerequisites

| Tool           | Minimum Version | Check command            |
| -------------- | --------------- | ------------------------ |
| Python         | 3.11+           | `python3 --version`      |
| pip            | latest          | `pip --version`          |
| Node.js        | 18+             | `node --version`         |
| npm            | 9+              | `npm --version`          |
| Docker         | 24+             | `docker --version`       |
| Docker Compose | v2+             | `docker compose version` |

---

## Step 1 — Clone the repository

```bash
git clone <repo-url>
cd "Code-Lume-Fast Api"
```

---

## Step 2 — Backend setup

### 2a. Create and activate a virtual environment

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate.bat     # Windows CMD
# .\venv\Scripts\Activate.ps1   # Windows PowerShell
```

You should see `(venv)` in your prompt.

### 2b. Install Python dependencies

```bash
pip install -r requirements.txt
```

Key packages installed: `fastapi`, `uvicorn`, `sqlalchemy`, `alembic`, `httpx`, `python-jose`, `bcrypt`, `javalang`, `pydantic-settings`, `websockets`, `pytest`.

### 2c. Create the `.env` file

```bash
cp .env.example .env   # if .env.example exists, otherwise create manually
```

Minimum required `.env`:

```env
SECRET_KEY="your-secret-key-here"   # generate: python -c "import secrets; print(secrets.token_hex(32))"
PISTON_URL=http://localhost:2000/api/v2
# Optional — pick ONE LLM provider for AI features
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
LLM_MODEL=llama-3.3-70b-versatile
LLM_TEMPERATURE=0.7
LLM_TIMEOUT_SECONDS=30
```

> **Note:** The public Piston API (`emkc.org`) became whitelist-only in February 2026. You must run Piston locally (see Step 3).

### 2d. Run database migrations

```bash
alembic upgrade head
```

This creates `codelume.db` (SQLite) with all tables: `users`, `analyses`, `ai_responses`, `languages`, `phases`, `topics`, `user_progress`.

### 2e. Seed the curriculum

```bash
python seed_curriculum.py
```

Inserts 2 languages (Python, Java), 5 learning phases, and 59 topics into the database. **Must be re-run after any changes to `seed_data.py`.**

### 2f. Start the backend server

```bash
uvicorn app.main:app --reload
```

- API: `http://localhost:8000`
- Interactive docs (Swagger): `http://localhost:8000/docs`
- WebSocket endpoint: `ws://localhost:8000/ws/analyze`

---

## Step 3 — Piston (local code execution engine)

The compiler feature uses Piston to safely execute Python and Java code in a sandbox. Piston runs via Docker Compose and is managed separately from the main app.

> **Note:** The public Piston API (`emkc.org`) became whitelist-only in February 2026. You must self-host Piston.

### Start Piston

From the **project root** (where `docker-compose.yaml` lives):

```bash
docker compose up -d
```

This starts Piston on port 2000. On **first run**, a setup container automatically installs Python 3.10.0 and Java 15.0.2 runtimes (takes 2–5 minutes while it downloads them).

Watch progress:

```bash
docker logs codelume_piston_setup -f
```

You'll see `All runtimes installed successfully.` when done.

### Stop Piston

```bash
docker compose down
```

### Runtimes persist across restarts

Runtime packages are stored in a named Docker volume (`piston_packages`). You only need to wait for the first-time download — subsequent `docker compose up -d` starts instantly.

### Verify Piston is working

```bash
curl -X POST http://localhost:2000/api/v2/piston/execute \
  -H "Content-Type: application/json" \
  -d '{"language":"python","version":"3.10.0","files":[{"name":"code.py","content":"print(\"hello\")"}]}'
# Expected: {"run":{"stdout":"hello\n","stderr":"","code":0,...}}
```

---

## Step 4 — Frontend setup

```bash
# From project root
cd frontend
npm install
npm run dev
```

- App: `http://localhost:5173`

Vite automatically proxies API calls from the frontend to the backend during development — no manual proxy configuration needed (configured in `vite.config.js`).

---

## Step 5 — Verify everything is running

Open three terminals:

| Terminal | Command                                                                   | Port |
| -------- | ------------------------------------------------------------------------- | ---- |
| Piston   | `docker compose up -d` (from project root)                                | 2000 |
| Backend  | `cd backend && source venv/bin/activate && uvicorn app.main:app --reload` | 8000 |
| Frontend | `cd frontend && npm run dev`                                              | 5173 |

Open `http://localhost:5173` — you should see the CodeLume landing page.

### Quick smoke test

1. Click **Register** → create an account
2. Log in → you are redirected to `/home`
3. Click **Learn** → **Python** → open any topic
4. Click **Visualizer** → paste Python code → click **Visualize**
5. Click **Compiler** (inside a topic's Challenge section or the Compiler view) → run Python code
6. Click **Explainer** → paste code → **Analyze Code**

---

## Running tests

```bash
cd backend
source venv/bin/activate
pytest tests/ -v
```

Expected: all 51 tests pass. Tests use mocked dependencies — Piston and LLM are not needed.

---

## Common issues

| Symptom                         | Cause                                | Fix                                                                                                 |
| ------------------------------- | ------------------------------------ | --------------------------------------------------------------------------------------------------- |
| `Execution engine error (401)`  | Using the public emkc.org Piston API | Set `PISTON_URL=http://localhost:2000/api/v2` in `.env` and start Piston via `docker compose up -d` |
| WebSocket won't connect         | Backend not running                  | Start `uvicorn app.main:app --reload`                                                               |
| `401 Unauthorized` on API calls | JWT token expired or missing         | Log out and log back in                                                                             |
| Topics/phases missing           | Database not seeded                  | Run `python seed_curriculum.py`                                                                     |
| AI features show nothing        | No LLM provider configured           | Add `LLM_PROVIDER` + API key to `.env`, restart uvicorn                                             |
| CORS error in browser           | Frontend URL not in CORS list        | Add your frontend URL to `CORS_ORIGINS` in `config.py`                                              |

---

## Environment variables reference

| Variable                      | Default                        | Description                                        |
| ----------------------------- | ------------------------------ | -------------------------------------------------- |
| `SECRET_KEY`                  | `"random string"`              | JWT signing key — **change in production**         |
| `DATABASE_URL`                | `sqlite:///./codelume.db`      | SQLAlchemy DB URL                                  |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60`                           | JWT lifetime                                       |
| `PISTON_URL`                  | `http://localhost:2000/api/v2` | Code execution engine base URL (self-hosted)       |
| `LLM_PROVIDER`                | `""`                           | `openai` / `anthropic` / `xai` / `groq` / `ollama` |
| `LLM_MODEL`                   | `""`                           | Model name for chosen provider                     |
| `LLM_TEMPERATURE`             | `0.7`                          | LLM sampling temperature                           |
| `LLM_TIMEOUT_SECONDS`         | `30`                           | Per-request LLM timeout                            |
| `OPENAI_API_KEY`              | `""`                           | OpenAI or OpenRouter key                           |
| `OPENAI_BASE_URL`             | `""`                           | Override for Azure / OpenRouter                    |
| `ANTHROPIC_API_KEY`           | `""`                           | Anthropic key                                      |
| `XAI_API_KEY`                 | `""`                           | xAI (Grok) key                                     |
| `GROQ_API_KEY`                | `""`                           | Groq key                                           |
| `OLLAMA_BASE_URL`             | `http://localhost:11434`       | Local Ollama server                                |
