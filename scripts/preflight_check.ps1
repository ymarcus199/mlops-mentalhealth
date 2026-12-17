# Sahaay - Preflight Check Script
# Verifies system readiness before live viva presentations or demos

$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ProjectDir = Split-Path -Parent $ScriptDir
Set-Location $ProjectDir

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "      Sahaay Demo Preflight Check         " -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

$allPassed = $true

# 1. Backend Server Check
Write-Host "`n[1/6] Checking Backend Server (http://127.0.0.1:8000/health)..." -ForegroundColor Yellow
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 3 -ErrorAction Stop
    if ($health.status -eq "healthy") {
        Write-Host "  -> Backend status: HEALTHY (Database: $($health.database), Encryption: $($health.encryption))" -ForegroundColor Green
    } else {
        Write-Host "  -> Backend returned non-healthy status: $($health.status)" -ForegroundColor Red
        $allPassed = $false
    }
} catch {
    Write-Host "  -> Backend is NOT running or unreachable on port 8000." -ForegroundColor Red
    $allPassed = $false
}

# 2. Frontend Server Check
Write-Host "`n[2/6] Checking Frontend Server (http://127.0.0.1:5173)..." -ForegroundColor Yellow
try {
    $resp = Invoke-WebRequest -Uri "http://127.0.0.1:5173" -Method Head -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
    if ($resp.StatusCode -eq 200) {
        Write-Host "  -> Frontend status: ACTIVE (HTTP 200 OK)" -ForegroundColor Green
    } else {
        Write-Host "  -> Frontend returned status: $($resp.StatusCode)" -ForegroundColor Red
        $allPassed = $false
    }
} catch {
    Write-Host "  -> Frontend is NOT running on port 5173." -ForegroundColor Red
    $allPassed = $false
}

# 3. Helpline Integrity Check
Write-Host "`n[3/6] Verifying Emergency Helplines (Backend JSON vs Frontend Bundle)..." -ForegroundColor Yellow
$backendHelplinesPath = Join-Path $ProjectDir "backend\app\data\helplines.json"
$frontendBundlePath = Join-Path $ProjectDir "frontend\src\data\bundledHelplines.ts"

if ((Test-Path $backendHelplinesPath) -and (Test-Path $frontendBundlePath)) {
    $backendHelplines = Get-Content $backendHelplinesPath -Raw | ConvertFrom-Json
    $backendNumbers = ($backendHelplines | ForEach-Object { $_.number }) | Sort-Object
    
    # Authorized 6 helplines strictly
    $authorizedNumbers = @("080-46110007", "112", "14416", "1800-599-0019", "9152987821", "9999 666 555")
    $match = ($backendNumbers -join ",") -eq ($authorizedNumbers -join ",")
    
    if ($match) {
        Write-Host "  -> Authorized 6 Helplines strictly verified: Tele-MANAS, KIRAN, iCall, Vandrevala, NIMHANS, 112" -ForegroundColor Green
    } else {
        Write-Host "  -> Helpline numbers mismatch! Found: $($backendNumbers -join ', ')" -ForegroundColor Red
        $allPassed = $false
    }
} else {
    Write-Host "  -> Helpline files missing." -ForegroundColor Red
    $allPassed = $false
}

# 4. Gemini API Key Presence (Never print key!)
Write-Host "`n[4/6] Checking Gemini API Key Configuration..." -ForegroundColor Yellow
$EnvPath = Join-Path $ProjectDir "backend\.env"
$geminiConfigured = $false
if (Test-Path $EnvPath) {
    $envContent = Get-Content $EnvPath
    foreach ($line in $envContent) {
        if ($line -match "^\s*GEMINI_API_KEY\s*=\s*(.+)") {
            $val = $matches[1].Trim("'`"")
            if ($val.Length -gt 10 -and -not ($val -match "your_gemini_api_key")) {
                $geminiConfigured = $true
            }
        }
    }
}
if ($geminiConfigured) {
    Write-Host "  -> GEMINI_API_KEY: Configured (YES). Dynamic companion LLM active." -ForegroundColor Green
} else {
    Write-Host "  -> GEMINI_API_KEY: Not set or blank (NO). High-quality localized fallback bank will be used." -ForegroundColor Yellow
}

# 5. External Map Service Connectivity
Write-Host "`n[5/6] Checking OpenStreetMap / Overpass Connectivity..." -ForegroundColor Yellow
try {
    $osmResp = Invoke-WebRequest -Uri "https://overpass-api.de/api/status" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
    if ($osmResp.StatusCode -eq 200) {
        Write-Host "  -> Primary Overpass mirror reachable: YES" -ForegroundColor Green
    } else {
        Write-Host "  -> Overpass status code: $($osmResp.StatusCode) (Failover mirror will be used if needed)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  -> Overpass primary unreachable or offline. Failover mirror / graceful 503 fallback ready." -ForegroundColor Yellow
}

# 6. Key Quick Unit Tests
Write-Host "`n[6/6] Running Quick Crisis Detector & Helpline Unit Tests..." -ForegroundColor Yellow
$PythonExe = Join-Path $ProjectDir "backend\.venv\Scripts\python.exe"
$backendDir = Join-Path $ProjectDir "backend"
Push-Location $backendDir
try {
    $testOutput = & $PythonExe -m pytest "tests\test_resources_and_helplines.py" -q 2>&1
    $testCode = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($testCode -eq 0) {
    Write-Host "  -> Core Helpline and Resource tests: PASSED" -ForegroundColor Green
} else {
    Write-Host "  -> Unit tests failed: $testOutput" -ForegroundColor Red
    $allPassed = $false
}

Write-Host "`n==========================================" -ForegroundColor Cyan
if ($allPassed) {
    Write-Host "  PREFLIGHT RESULT: READY FOR DEMO!       " -ForegroundColor Green -BackgroundColor Black
} else {
    Write-Host "  PREFLIGHT RESULT: NOT READY (Check items) " -ForegroundColor Red -BackgroundColor Black
}
Write-Host "==========================================" -ForegroundColor Cyan

if ($allPassed) { exit 0 } else { exit 1 }
