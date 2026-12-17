# Phase 9 — Controlled Release Preparation & Readiness Report

## 1. Repository & Branch Information
- **Project:** Sahhay
- **Repository:** `D:\mlops-mentalhealth` (`/mnt/d/mlops-mentalhealth`)
- **Branch:** `develop`
- **Current HEAD:** `2e49635` (`merge: integrate Phase 7 production readiness`)

## 2. Changes from Phases 7.8–8G
- **Docker & Runtime Persistence (Phases 7.8, 8B):** Named volume `mlflow_data:/app/mlflow_data`, `stop_grace_period: 30s`, `127.0.0.1:8000:8000`, `no-new-privileges:true`, `cap_drop: ["ALL"]`, `cpus: "2.0"`, `mem_limit: 3g`, `pids_limit: 256`.
- **CI/CD & Security (Phase 8C):** SHA-pinned GitHub Actions, `contents: read`, timeouts, Ruff critical gate + advisory lint/format, advisory `pip-audit`, `.github/dependabot.yml`, `.github/workflows/release-validate.yml`.
- **Monitoring & Observability (Phase 8D):** `/api/health/live`, `/api/health/ready`, `/api/health/diagnostics`, MuRIL load/inference counters, read-only MLflow SQLite probe, `X-Request-ID` correlation, and tests.
- **Backup & Disaster Recovery (Phases 8E–8F):** `scripts/backup_sahhay.sh`, `scripts/verify_sahhay_backup.sh`, `scripts/migrate_mlflow_volume.sh`, `scripts/verify_docker_runtime.sh`, and documentation.

## 3. Files Intended for Release (22 Files — Explicit Staging Only)
- **Modified (11):**
  - `.github/workflows/ci.yml`
  - `.github/workflows/deploy.yml`
  - `backend/app/main.py`
  - `backend/app/routers/health.py`
  - `backend/app/services/distress.py`
  - `backend/pyproject.toml`
  - `backend/tests/test_production_readiness.py`
  - `docker-compose.yml`
  - `docs/CI_CD.md`
  - `docs/DEPLOYMENT.md`
  - `docs/PHASE7_VERIFICATION.md`
- **New Files (11):**
  - `.github/dependabot.yml`
  - `.github/workflows/release-validate.yml`
  - `docs/BACKUP_AND_RECOVERY.md`
  - `docs/DISASTER_RECOVERY_TEST.md`
  - `docs/MONITORING.md`
  - `docs/PHASE8_FINAL_READINESS.md`
  - `docs/PHASE9_RELEASE_READINESS.md`
  - `scripts/backup_sahhay.sh`
  - `scripts/migrate_mlflow_volume.sh`
  - `scripts/verify_docker_runtime.sh`
  - `scripts/verify_sahhay_backup.sh`

## 4. Files Explicitly Excluded from Git
- `.env` (gitignored; contains live `JWT_SECRET` and `ENCRYPTION_KEY`)
- `mlflow.db`, `mann_saathi.db`, SQLite WAL/SHM/journal files, `mlruns/` (gitignored)
- `mlflow.db.bak.20261217170430` and `mlflow.db.pre_phase7845.bak.20261217170417` (local untracked host backups — never stage or commit)
- `D:\SahhayBackups` (external host backup directory outside repository)
- Docker named volumes (`hf_cache`, `mlflow_artifacts`, `mlflow_data`, `sahhay_app_db`)

## 5. Security & Sensitive-File Audit
- `git ls-files` contains zero `.env`, `*.db`, `*.sqlite`, `*.bak`, or `*.log` files.
- `git diff` scan found zero debug breakpoints, hardcoded secrets, or old project naming.

## 6. Local Validation & Remote CI Status
- **Local Validation (Passed):** YAML syntax (`5/5`), `pip check` (`0`), Ruff critical (`0`), `verify_versioning.py` (`0`), `pytest` (`141 passed`, `81%` coverage), `docker compose config --quiet` (`0`), `docker build` + UID `10001`/no-`/app/.env` (`0`), `/api/health/ready`, offline `MuRIL`, MLflow persistence, `verify_sahhay_backup.sh` (`0`).
- **Remote CI Status:** **NOT YET EXECUTED** for these Phase 7.8–9 changes (pending authorized commit and push to `origin/develop`).

## 7. Remaining Warnings & Limitations
1. Public cloud deployment has not been performed (`ENVIRONMENT=development` locally).
2. Daily automated backup scheduling and off-site encrypted backup storage remain to be enabled on the target host.
3. `ecdsa==0.19.2` (`PYSEC-2026-1325`) and `python-jose==3.5.0` (`PYSEC-2026-4298`) advisories have no upstream fix (mitigated by `HS256`).

## 8. Proposed Commit Message
```text
feat(mlops): finalize Docker hardening, monitoring, CI/CD, and backup/DR readiness (Phases 7.8-8G)
```

## 9. Proposed Release Checklist (Pending Authorization)
1. Stage only the 22 explicit release files (never `git add .` or `git add -A`).
2. Verify `git diff --cached --name-only` contains zero `.env` or `*.bak*` files.
3. Commit with the proposed message on `develop` and push to `origin develop`.
4. Verify remote GitHub Actions (`Sahhay Backend CI & Docker Build Verification`) passes both `backend-ci` and `docker-build-verify`.
5. Optionally run manual `workflow_dispatch` on `release-validate.yml` before tagging/deploying.
