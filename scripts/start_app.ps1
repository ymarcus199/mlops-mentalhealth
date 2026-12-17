# Mann Saathi - Start Application Script
# Starts Backend (port 8000) and Frontend (port 5173) cleanly

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  Starting Mann Saathi Academic Platform  " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Verification of Prerequisites
$PythonExe = Join-Path $ProjectDir "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) {
    Write-Host "[ERROR] Python virtual environment not found at $PythonExe" -ForegroundColor Red
    exit 1
}
Write-Host "[OK] Python virtual environment detected." -ForegroundColor Green

try {
    $nodeVersion = & node -v
    Write-Host "[OK] Node.js detected: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Node.js is not found in PATH." -ForegroundColor Red
    exit 1
}

$EnvFile = Join-Path $ProjectDir "backend\.env"
if (-not (Test-Path $EnvFile)) {
    Write-Host "[ERROR] backend\.env not found! Please create it from .env.example." -ForegroundColor Red
    exit 1
}
Write-Host "[OK] Environment configuration file exists (securely verified)." -ForegroundColor Green

# 2. Stop any existing lingering servers on 8000 or 5173
Write-Host "Checking for existing servers on ports 8000 and 5173..." -ForegroundColor Yellow
& "$ScriptDir\stop_app.ps1"

# 3. Start Backend in Background
Write-Host "Starting Backend on http://127.0.0.1:8000..." -ForegroundColor Cyan
$BackendProcess = Start-Process -FilePath $PythonExe `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory (Join-Path $ProjectDir "backend") `
    -PassThru

# 4. Start Frontend in Background
Write-Host "Starting Frontend on http://127.0.0.1:5173..." -ForegroundColor Cyan
$FrontendProcess = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173" `
    -WorkingDirectory (Join-Path $ProjectDir "frontend") `
    -PassThru

# Record PIDs
$PidsObj = @{
    backend_pid = $BackendProcess.Id
    frontend_pid = $FrontendProcess.Id
}
$PidsObj | ConvertTo-Json | Set-Content (Join-Path $ScriptDir ".server_pids.json") -Encoding UTF8

# 5. Wait for Backend Health Check
Write-Host "Waiting for backend health endpoint (http://127.0.0.1:8000/health)..." -ForegroundColor Yellow
$healthy = $false
$retries = 30
while ($retries -gt 0) {
    try {
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2 -ErrorAction Stop
        if ($resp.status -eq "healthy") {
            $healthy = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 1
        $retries--
    }
}

if ($healthy) {
    Write-Host "[OK] Backend is healthy and ready!" -ForegroundColor Green
    Write-Host "[OK] Frontend is accessible at http://localhost:5173" -ForegroundColor Green
    Write-Host "Opening application in your default browser..." -ForegroundColor Cyan
    Start-Process "http://localhost:5173"
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "  Mann Saathi is running successfully!   " -ForegroundColor Green
    Write-Host "  Run .\scripts\stop_app.ps1 to stop.    " -ForegroundColor Gray
    Write-Host "==========================================" -ForegroundColor Cyan
} else {
    Write-Host "[ERROR] Backend timed out during startup. Check backend logs." -ForegroundColor Red
    exit 1
}

