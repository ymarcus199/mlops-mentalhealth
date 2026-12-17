# Windows PowerShell script to launch both Mann Saathi Backend and Frontend
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Starting Mann Saathi (मन साथी / ಮನ್ ಸಾಥಿ) Full Stack" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# Launch backend in a separate PowerShell window
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "$PSScriptRoot\run_backend.ps1"

Write-Host "Backend process launched on http://localhost:8000" -ForegroundColor Green
Write-Host "Starting frontend in current window on http://localhost:5173..." -ForegroundColor Green

& "$PSScriptRoot\run_frontend.ps1"

