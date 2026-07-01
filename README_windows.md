# CodeLume — Windows Setup Guide

This is the Windows-specific setup guide for CodeLume, the full-stack Python code visualizer.

## What CodeLume Is
- **Backend**: FastAPI, SQLAlchemy, SQLite, Alembic, Pydantic, JWT Auth
- **Frontend**: Vue 3, Monaco Editor, Vite
- **Purpose**: Visualize Python code execution step-by-step, show runtime state, explain code in natural language, and estimate complexity.

---

## Windows Prerequisites
- Python 3.10 or newer
- Node.js 18 or newer
- Git (optional, but recommended)
- PowerShell

> If `python` or `node` are not recognized, install them and restart PowerShell.

---

## Quick Windows Setup

### 1. Open PowerShell from the project root
Open PowerShell in the `Code_Lume` folder.

### 2. Run the Windows setup script
```powershell
.\\setup_windows.ps1
```

This script will:
- verify that Python and Node.js are installed
- create and activate the backend virtual environment
- install backend dependencies from `backend\requirements.txt`
- run Alembic migrations
- install frontend dependencies from `frontend\package.json`

---

## Manual Windows Setup

If you prefer to run steps manually, follow this process.

### Backend Setup
1. Open PowerShell and navigate to the backend folder:
```powershell
cd backend
```

2. Create a virtual environment:
```powershell
python -m venv venv
```

3. Activate the environment:
```powershell
.\venv\Scripts\Activate.ps1
```

4. Install backend dependencies:
```powershell
pip install -r requirements.txt
```

5. Run database migrations:
```powershell
alembic upgrade head
```

6. Start the backend server:
```powershell
uvicorn app.main:app --reload
```

The backend API will be available at `http://localhost:8000`.

---

### Frontend Setup
1. Open a second PowerShell window and navigate to the frontend folder:
```powershell
cd frontend
```

2. Install dependencies:
```powershell
npm install
```

3. Start the frontend server:
```powershell
npm run dev
```

The frontend will run at `http://localhost:5173`.

---

## Running the App on Windows
- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`
- Open the frontend URL in your browser to use CodeLume.

---

## Notes
- Use `py -m venv venv` if `python` is not available.
- If PowerShell blocks script execution, run:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## Recommended Windows Workflow
1. Run `.\setup_windows.ps1` from the project root.
2. Open one terminal for the backend, activate `backend\venv`, and run `uvicorn app.main:app --reload`.
3. Open another terminal in `frontend` and run `npm run dev`.
4. Browse to `http://localhost:5173`.
