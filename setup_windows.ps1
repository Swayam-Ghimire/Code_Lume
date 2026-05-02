# ============================================================
# CodeLume — Windows Setup Script (PowerShell)
# ============================================================
# Run this from the project root:  .\setup_windows.ps1
# ============================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  CodeLume — Windows Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# --- Step 1: Check prerequisites ---
Write-Host "[1/6] Checking prerequisites..." -ForegroundColor Yellow

try {
    $pyVersion = python --version 2>&1
    Write-Host "  Found: $pyVersion" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Python not found. Install Python 3.10+ from https://python.org" -ForegroundColor Red
    exit 1
}

try {
    $nodeVersion = node --version 2>&1
    Write-Host "  Found: Node.js $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Node.js not found. Install Node.js 18+ from https://nodejs.org" -ForegroundColor Red
    exit 1
}

# --- Step 2: Backend virtual environment ---
Write-Host ""
Write-Host "[2/6] Creating Python virtual environment..." -ForegroundColor Yellow

Push-Location backend

if (-Not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "  Virtual environment created." -ForegroundColor Green
} else {
    Write-Host "  Virtual environment already exists, skipping." -ForegroundColor Green
}

# Activate venv
& .\venv\Scripts\Activate.ps1
Write-Host "  Virtual environment activated." -ForegroundColor Green

# --- Step 3: Install backend dependencies ---
Write-Host ""
Write-Host "[3/6] Installing backend dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt
Write-Host "  Backend dependencies installed." -ForegroundColor Green

# --- Step 4: Run database migrations ---
Write-Host ""
Write-Host "[4/6] Running database migrations..." -ForegroundColor Yellow
alembic upgrade head
Write-Host "  Database migrated successfully." -ForegroundColor Green

Pop-Location

# --- Step 5: Install frontend dependencies ---
Write-Host ""
Write-Host "[5/6] Installing frontend dependencies..." -ForegroundColor Yellow

Push-Location frontend
npm install
Write-Host "  Frontend dependencies installed." -ForegroundColor Green
Pop-Location

# --- Step 6: Done ---
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "To run the application:" -ForegroundColor White
Write-Host ""
Write-Host "  Backend (Terminal 1):" -ForegroundColor Yellow
Write-Host "    cd backend" -ForegroundColor Gray
Write-Host "    .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host "    uvicorn app.main:app --reload" -ForegroundColor Gray
Write-Host ""
Write-Host "  Frontend (Terminal 2):" -ForegroundColor Yellow
Write-Host "    cd frontend" -ForegroundColor Gray
Write-Host "    npm run dev" -ForegroundColor Gray
Write-Host ""
Write-Host "  Then open: http://localhost:5173" -ForegroundColor Cyan
Write-Host ""
