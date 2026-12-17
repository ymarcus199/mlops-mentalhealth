<#
.SYNOPSIS
    Mann Saathi - Project Backup Utility
.DESCRIPTION
    Creates a clean zip archive of the project for archival, sharing, or grading.
    By default, excludes virtual environments, node_modules, caches, databases,
    trained model weights, and sensitive credentials (.env).
.PARAMETER IncludeSecrets
    If set, includes the local .env file. PRINTS A PROMINENT SECURITY WARNING!
.PARAMETER IncludeModels
    If set, includes the pre-trained ML model weight artifacts (*.joblib, *.pt).
.PARAMETER OutputDir
    Directory where the backup zip will be saved. Default is the project root.
#>
param(
    [switch]$IncludeSecrets,
    [switch]$IncludeModels,
    [string]$OutputDir = "",
    [string]$CustomName = ""
)

$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

# Default output directory:
# If secrets are included, store OUTSIDE the repository by default for security.
if ([string]::IsNullOrWhiteSpace($OutputDir)) {
    if ($IncludeSecrets) {
        $OutputDir = Join-Path (Split-Path $ProjectRoot -Parent) "MANN_SAATHI_PRIVATE_BACKUP"
    } else {
        $OutputDir = $ProjectRoot
    }
}

if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
}

$Timestamp = (Get-Date).ToString("yyyyMMdd_HHmmss")
if ([string]::IsNullOrWhiteSpace($CustomName)) {
    $BackupName = "mann_saathi_backup_$Timestamp.zip"
} else {
    $BackupName = $CustomName
}
$BackupPath = Join-Path $OutputDir $BackupName
$TempDir = Join-Path $env:TEMP "mann_saathi_backup_$Timestamp"

Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "Mann Saathi - Automated Project Backup Archive" -ForegroundColor Cyan
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "Source: $ProjectRoot"
Write-Host "Target: $BackupPath"

if ($IncludeSecrets) {
    Write-Host ""
    Write-Host "****************************************************************" -ForegroundColor Red
    Write-Host "CRITICAL SECURITY WARNING: -IncludeSecrets WAS SPECIFIED!" -ForegroundColor Red
    Write-Host "THE RESULTING ARCHIVE CONTAINS LIVE CREDENTIALS (.env)!" -ForegroundColor Red
    Write-Host "IT IS BEING SAVED OUTSIDE THE PROJECT AT:" -ForegroundColor Red
    Write-Host "  $BackupPath" -ForegroundColor Yellow
    Write-Host "THIS ARCHIVE CONTAINS SECRETS AND MUST NEVER BE SHARED OR UPLOADED!" -ForegroundColor Red
    Write-Host "****************************************************************" -ForegroundColor Red
    Write-Host ""
}

# Directories and file patterns to exclude
$ExcludeDirs = @(
    "\.venv",
    "node_modules",
    "\.git",
    "__pycache__",
    "\.pytest_cache",
    "\.mypy_cache",
    "\.ruff_cache",
    "frontend\\dist",
    "scratch"
)

# Exclude backup output folder if it resides inside ProjectRoot
$ResolvedOutputDir = (Resolve-Path $OutputDir).Path
if ($ResolvedOutputDir.StartsWith($ProjectRoot, [System.StringComparison]::OrdinalIgnoreCase) -and $ResolvedOutputDir.Length -gt $ProjectRoot.Length) {
    $RelOutputDir = $ResolvedOutputDir.Substring($ProjectRoot.Length).TrimStart("\", "/")
    $ExcludeDirs += [regex]::Escape($RelOutputDir)
}

$ExcludeFiles = @(
    "\.db$",
    "\.sqlite$",
    "\.sqlite3$",
    "\.zip$"
)

if (-not $IncludeModels) {
    $ExcludeFiles += "\.pt$"
    $ExcludeFiles += "\.joblib$"
}

if (-not $IncludeSecrets) {
    $ExcludeFiles += "^\.env$"
    $ExcludeFiles += "\\\.env$"
}

Write-Host "Staging clean file set in temporary directory..." -ForegroundColor Yellow
if (Test-Path $TempDir) {
    Remove-Item -Recurse -Force $TempDir
}
New-Item -ItemType Directory -Path $TempDir | Out-Null

$Files = Get-ChildItem -Path $ProjectRoot -Recurse -File

$CopiedCount = 0
$SkippedCount = 0

foreach ($File in $Files) {
    $RelativePath = $File.FullName.Substring($ProjectRoot.Length).TrimStart("\", "/")
    
    # Check directory exclusion
    $Skip = $false
    foreach ($DirPattern in $ExcludeDirs) {
        if ($RelativePath -match $DirPattern) {
            $Skip = $true
            break
        }
    }

    if (-not $Skip) {
        # Check file pattern exclusion
        foreach ($FilePattern in $ExcludeFiles) {
            if ($File.Name -match $FilePattern -or $RelativePath -match $FilePattern) {
                $Skip = $true
                break
            }
        }
    }

    if ($Skip) {
        $SkippedCount++
        continue
    }

    $DestFile = Join-Path $TempDir $RelativePath
    $DestFolder = Split-Path $DestFile -Parent
    if (-not (Test-Path $DestFolder)) {
        New-Item -ItemType Directory -Path $DestFolder -Force | Out-Null
    }

    Copy-Item -Path $File.FullName -Destination $DestFile -Force
    $CopiedCount++
}

Write-Host "Staged $CopiedCount files (skipped $SkippedCount ignored/secret files)." -ForegroundColor Green
Write-Host "Compressing archive to $BackupPath ..." -ForegroundColor Yellow

if (Test-Path $BackupPath) {
    Remove-Item -Force $BackupPath
}

Compress-Archive -Path "$TempDir\*" -DestinationPath $BackupPath -CompressionLevel Optimal

# Clean up temp
Remove-Item -Recurse -Force $TempDir

$ArchiveSize = (Get-Item $BackupPath).Length
$ArchiveSizeMB = [math]::Round($ArchiveSize / 1MB, 2)

Write-Host ""
Write-Host "====================================================" -ForegroundColor Green
Write-Host "BACKUP COMPLETED SUCCESSFULLY!" -ForegroundColor Green
Write-Host "Archive: $BackupPath ($ArchiveSizeMB MB)" -ForegroundColor Green
Write-Host "====================================================" -ForegroundColor Green

if ($IncludeSecrets) {
    Write-Host "CRITICAL SECURITY WARNING: Live credentials (.env) are included in this archive!" -ForegroundColor Red
    Write-Host "Location: $BackupPath" -ForegroundColor Yellow
    Write-Host "THIS ARCHIVE CONTAINS SECRETS AND MUST NEVER BE SHARED, COMMITTED, OR UPLOADED!" -ForegroundColor Red
} else {
    Write-Host "Verified: .env, .venv, node_modules, and *.db were safely excluded." -ForegroundColor Cyan
}

if ($IncludeModels) {
    Write-Host "Included: Trained ML model weight artifacts (*.joblib, *.pt)." -ForegroundColor Yellow
} else {
    Write-Host "Excluded: Model weights (*.joblib, *.pt) omitted. Retrain on fresh install via 'python ml/train_distress.py' and 'python ml/train_emotion.py'." -ForegroundColor Cyan
}

