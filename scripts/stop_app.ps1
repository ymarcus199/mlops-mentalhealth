# Mann Saathi - Stop Application Script
# Terminates Backend (port 8000) and Frontend (port 5173) cleanly

$ErrorActionPreference = "SilentlyContinue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ProjectDir = Split-Path -Parent $ScriptDir

Write-Host "Stopping Mann Saathi services..." -ForegroundColor Yellow

# 1. Kill tracked PIDs from .server_pids.json
$PidsFile = Join-Path $ScriptDir ".server_pids.json"
if (Test-Path $PidsFile) {
    try {
        $pids = Get-Content $PidsFile -Raw | ConvertFrom-Json
        if ($pids.backend_pid) {
            Stop-Process -Id $pids.backend_pid -Force -ErrorAction SilentlyContinue
        }
        if ($pids.frontend_pid) {
            Stop-Process -Id $pids.frontend_pid -Force -ErrorAction SilentlyContinue
        }
        Remove-Item $PidsFile -Force -ErrorAction SilentlyContinue
    } catch {}
}

# 2. Terminate any remaining processes on port 8000 or 5173
$ports = @(8000, 5173)
foreach ($port in $ports) {
    $connections = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($connections) {
        foreach ($conn in $connections) {
            $procId = $conn.OwningProcess
            if ($procId -gt 0) {
                Write-Host "Killing process $procId listening on port $port..." -ForegroundColor Gray
                Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
            }
        }
    }
}

Start-Sleep -Seconds 1

# 3. Verify ports are free
$free = $true
foreach ($port in $ports) {
    $check = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($check) {
        Write-Host "[WARNING] Port $port is still in use." -ForegroundColor Red
        $free = $false
    }
}

if ($free) {
    Write-Host "[OK] Both ports 8000 and 5173 are clean and free." -ForegroundColor Green
}

