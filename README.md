# CodeLume — Full-Stack Python Code Visualizer

CodeLume is a web-based Python code visualizer that executes code step-by-step, tracks variable states, explains steps in natural language, and estimates Big-O time complexity.

## Technology Stack
- **Backend**: FastAPI, SQLAlchemy, SQLite, Alembic, Pydantic, JWT Auth
- **Frontend**: Vue 3, Monaco Editor, Vite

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
*Ensure your virtual environment is activated first.*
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

#### 5. Run the Server (All Platforms)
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
