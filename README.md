# CodeLume — Interactive Code Learning Platform

CodeLume is a full-stack interactive code learning platform. It combines a step-by-step AST-based code visualizer, a structured 59-topic curriculum for Python and Java, a sandboxed compiler, and an AI-powered code explainer — all accessible through a polished Vue 3 frontend.

## Technology Stack

- **Backend**: FastAPI, SQLAlchemy 2.0, SQLite, Alembic, Python 3.11+
- **Frontend**: Vue 3 (Composition API, `<script setup>`), Vite, Monaco Editor
- **AI**: LLM providers via httpx — OpenAI, Anthropic, xAI, Groq, Ollama
- **Visualizer**: Python AST simulator + javalang Java simulator (no `eval`/`exec`)
- **Compiler**: Piston API (sandboxed real execution)
- **Auth**: JWT (python-jose), bcrypt

---

## Local Setup Instructions

### Prerequisites

- Python 3.10+
- Node.js 18+ & npm

### Backend Setup

#### 1. Create and Activate Virtual Environment

**Linux / macOS:**

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
```

**Windows (PowerShell):**

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (CMD):**

```cmd
cd backend
python -m venv venv
venv\Scripts\activate.bat
```

> [!TIP]
> If `python` doesn't work on Windows, try using the Python launcher: `py -m venv venv`.

#### 2. Install Dependencies (All Platforms)

_Ensure your virtual environment is activated first._

```bash
pip install -r requirements.txt
```

#### 3. Database Migrations (All Platforms)

```bash
alembic upgrade head
```

#### 4. Configure AI Provider (Optional)

The visualizer includes AI-powered code insights. Copy `.env.example` to `.env` inside the `backend` folder and uncomment the provider you want to use:

- **Ollama**: Free, local, private inference (`codellama`).
- **OpenRouter**: Access to 100+ models (Claude, Gemini, etc.) using the OpenAI template.
- **OpenAI**: Direct integration.

#### 5. Seed the Curriculum (All Platforms)

```bash
python seed_curriculum.py
```

Populates the database with 59 topics across Python and Java phases.

#### 6. Run the Server (All Platforms)

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`. API docs: `http://localhost:8000/docs`.

---

### Frontend Setup (All Platforms)

#### 1. Install Dependencies

```bash
cd frontend
npm install
```

#### 2. Run Development Server

```bash
npm run dev
```

The application will be available at `http://localhost:5173`.

---

## Application Routes

| Route                           | View                                           | Auth     |
| ------------------------------- | ---------------------------------------------- | -------- |
| `/`                             | Landing page                                   | Public   |
| `/home`                         | User dashboard (progress + quick links)        | Required |
| `/learn/:language`              | Module phases                                  | Required |
| `/learn/:language/:phase`       | Phase topics                                   | Required |
| `/learn/:language/:phase/:slug` | Topic (theory + visualizer + quiz + challenge) | Required |
| `/visualizer`                   | Code visualizer (WebSocket, Monaco)            | Required |
| `/explainer`                    | AI concept detector                            | Required |
| `/compiler`                     | Run / Visualize / Explain in one view          | Required |
| `/progress`                     | Full progress report                           | Required |
| `/history`                      | Past visualizations                            | Required |
| `/login`                        | Login                                          | Public   |
| `/register`                     | Register                                       | Public   |

---

## Development Phases ✅

- **Phase 1**: Environment & Database Setup (Completed ✅)
- **Phase 2**: Core Execution Engine (Completed ✅)
- **Phase 3**: API & Backend Logic (Completed ✅)
- **Phase 4**: Frontend UI (Completed ✅)
- **Phase 5**: Integration & Polish (Completed ✅)
- **Phase 6**: Expanding Execution Engine — Comprehensions, Methods, OOP (Completed ✅)
- **Phase 7**: Bug Fixes & UI Polish — Serialization, History Nav, AI Toggle (Completed ✅)
- **Phase 8**: The Interactivity Engine — WebSocket Execution, input(), Breakpoints (Completed ✅)
- **Phase 9**: Multi-Language Support Foundation (Completed ✅)
- **Phase 10**: Real AI Integration — Multi-Provider Factory, Ollama, OpenRouter, and strict JWT expiry (Completed ✅)
- **Phase 11**: Learning Data Foundation — Database Curriculum Seeding (Completed ✅)
- **Phase 12**: Learning Backend API — Topic Navigation and Progress Tracking (Completed ✅)
- **Phase 13**: Compiler Backend — Sandboxed Execution via Piston API (Completed ✅)
- **Phase 14**: Code Explainer Backend — LLM Concept Detection + Curriculum Cross-Reference (Completed ✅)
- **Phase 15**: Complete Learning Frontend + Global Navbar + Landing Page (Completed ✅)
