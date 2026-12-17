# Windows PowerShell test & verification script for Mann Saathi backend
Write-Host "Running Mann Saathi Backend Quality Checks..." -ForegroundColor Cyan

Push-Location $PSScriptRoot
try {
    Write-Host "1. Running Ruff linter..." -ForegroundColor Yellow
    & "$PSScriptRoot\.venv\Scripts\ruff.exe" check .
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "2. Running Mypy type checker..." -ForegroundColor Yellow
    & "$PSScriptRoot\.venv\Scripts\mypy.exe" app
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "3. Running Pytest test suite..." -ForegroundColor Yellow
    & "$PSScriptRoot\.venv\Scripts\pytest.exe" -v
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "All checks and tests passed cleanly!" -ForegroundColor Green
} finally {
    Pop-Location
}

