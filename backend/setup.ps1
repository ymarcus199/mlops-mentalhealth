# Windows PowerShell setup script for Mann Saathi backend
Write-Host "Setting up Mann Saathi Backend on Windows..." -ForegroundColor Cyan

# 1. Verify Python
$pythonVersion = & python --version 2>&1
Write-Host "Detected Python: $pythonVersion" -ForegroundColor Green

# 2. Virtual environment
if (-not (Test-Path "$PSScriptRoot\.venv")) {
    Write-Host "Creating virtual environment in backend\.venv..." -ForegroundColor Yellow
    python -m venv "$PSScriptRoot\.venv"
} else {
    Write-Host "Virtual environment already exists in backend\.venv." -ForegroundColor Green
}

# 3. Install dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
& "$PSScriptRoot\.venv\Scripts\pip.exe" install -r "$PSScriptRoot\requirements.txt"
& "$PSScriptRoot\.venv\Scripts\pip.exe" install mypy types-python-jose types-passlib

# 4. Run Alembic migrations
Write-Host "Applying database migrations..." -ForegroundColor Yellow
Push-Location $PSScriptRoot
try {
    & "$PSScriptRoot\.venv\Scripts\alembic.exe" upgrade head
} finally {
    Pop-Location
}

Write-Host "Backend setup completed successfully!" -ForegroundColor Green

