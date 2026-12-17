# Windows PowerShell script to start Mann Saathi Frontend
Write-Host "Starting Mann Saathi Frontend on http://localhost:5173 ..." -ForegroundColor Green
Push-Location "$PSScriptRoot\frontend"
try {
    npm run dev
} finally {
    Pop-Location
}

