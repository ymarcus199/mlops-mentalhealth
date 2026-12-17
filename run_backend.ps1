# Windows PowerShell script to start Mann Saathi Backend
Write-Host "Starting Mann Saathi Backend on http://localhost:8000 ..." -ForegroundColor Cyan
Push-Location "$PSScriptRoot\backend"
try {
    & ".\.venv\Scripts\uvicorn.exe" app.main:app --host 0.0.0.0 --port 8000 --reload
} finally {
    Pop-Location
}

