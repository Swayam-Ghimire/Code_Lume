# CodeLume - Project Status & Referential Summary

This document serves as a comprehensive summary of the CodeLume project up to the current state. It is intended to be used as a reference point for any future updates, architectural changes, or integrations.

## 1. Project Overview
CodeLume is a full-stack, interactive code visualizer. It allows users to write code, validate it, and execute it step-by-step. It provides real-time state snapshots, Big-O complexity estimations, and AI-powered natural language explanations for the execution trace. 

Currently, the primary execution simulator is heavily optimized for Python (via AST parsing), but the architecture is modularly designed to support future languages (like Java and JavaScript) via a generic `LanguageAdapter` contract.

## 2. Resources & Tech Stack Used
**Backend Structure:**
* **Language**: Python 3.14 (Note: Runs with `PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1` to support `pydantic-core` under the latest Python version)
* **Framework**: FastAPI (for REST & WebSockets)
* **Database & ORM**: SQLite, SQLAlchemy 2.0, Alembic (for migrations)
* **Data Validation**: Pydantic v2
* **Authentication**: JWT (JSON Web Tokens) with `bcrypt` / `passlib`
* **Additional Libraries**: `javalang` (prepared for Java support), `httpx` (for LLM API interactions)

**Frontend Structure:**
* **Language/Framework**: Vue 3 with Vite
* **Code Editor**: Monaco Editor (`monaco-editor`)
* **State & Networking**: Axios, Pinia (for state management)
* **UI/UX**: Custom CSS (themes, execution playback UI, step-by-step navigation)

## 3. Milestones Achieved (Phases 1-10)
1. **Core Infrastructure (Phase 1 & 3):** FastAPI bootstrapping, SQLite database schema (Users, Analyses, AI_Responses), Alembic migrations, JWT Auth, and REST endpoints.
2. **Execution Engine (Phase 2 & 6):** Custom AST-based execution simulator for Python. Supports assignments, loops, conditionals, object-oriented concepts, and comprehensions. Includes Big-O complexity estimation.
3. **Frontend UI (Phase 4 & 5):** Vue-based dashboard, interactive playback visualizer, and history persistence.
4. **Real-time Interactivity (Phase 8):** Shift from static request/response to live WebSockets (`/ws/analyze`). Supports live `input()` prompts, breakpoint pausing, and streaming execution steps.
5. **Agnostic LLM Factory (Phase 10):** Replaced hardcoded AI logic with a Factory Pattern (`app/llm/`). Supports dynamic prompt templating and connects natively via `httpx` to OpenAI, Anthropic, xAI, OpenRouter, and local Ollama models.
6. **Recent Fixes:**
   - Resolved `git stash` merge conflicts in `.gitignore` and `backend/requirements.txt`.
   - Adapted deployment for Python 3.14 PyO3 compiler issues.
   - Database schema migrated from rigid alters to `batch_alter_table` for robust SQLite compatibility.

## 4. Guide for Future Integrations
When adding new features to the project, adhere to the established architectural boundaries:

* **Adding New Languages:** 
  Do not shoehorn other languages into the Python AST logic. Build a new adapter inside `backend/app/languages/` implementing the `LanguageAdapter` interface (`validate`, `execute`, `explain_step`, `estimate_complexity`, `serialize_result`).
* **Adding New LLMs:** 
  Implement the `BaseLLMProvider` in `backend/app/llm/`. No need to bloat the app with vendor SDKs; use the native `httpx` logic already established.
* **Adding Database Changes:** 
  Update the SQLAlchemy models in `backend/app/models/`, then generate a migration using `alembic revision --autogenerate -m "description"`. Because we use SQLite, always ensure Alembic uses `batch_alter_table` for structural changes.
* **Adding Interactive Frontend Features:**
  If altering the WebSocket execution flow, update `frontend/src/composables/useWebSocketAnalyzer.js` and ensure the state machine handles `START`, `STEP`, `INPUT_REQUIRED`, `BREAKPOINT_HIT`, and `DONE` properly.

## 5. Quick Start (Windows)
```powershell
# 1. Run the Backend
cd backend
$env:PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload

# 2. Run the Frontend (New Terminal)
cd frontend
npm run dev
```
