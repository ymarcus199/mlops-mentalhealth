# Final Sahhay Project Report

**Project:** Sahhay — Student Mental Health Support System
**Repository:** `https://github.com/ymarcus199/mlops-mentalhealth` (`develop`)
**Status:** **ENGINEERING COMPLETE — DEPLOYMENT BLOCKED** *(All local engineering, security, Docker, CI/CD workflow definitions, monitoring, encrypted backup, and isolated DR validations passed; live production deployment awaits external VPS, DNS, GitHub `production` Environment, GHCR publish, and offsite storage credentials.)*

## 1. Architecture & Technologies
- **Backend:** FastAPI, SQLAlchemy Async (`aiosqlite`), Alembic, `PyJWT==2.15.1` (`HS256`), Argon2 (`passlib`), Fernet field-level encryption (`cryptography==50.0.2`), SlowAPI rate limiting.
- **ML Pipeline:** `google/muril-base-cased` (768-dim) + `MLPClassifier(hidden_layer_sizes=(256, 64))` (`MuRIL-MLPClassifier`, `max_len=128`), `HF_HUB_OFFLINE=1` production support, rule-based crisis safety layer.
- **Experiment Tracking:** MLflow `3.18.1` with SQLite backend (`mlflow_data` volume) and historical `backend/mlruns` preserved read-only.
- **Containers & Edge:** Python `3.12-slim` non-root `UID 10001`, `read_only: true` + `tmpfs`, `cap_drop: [ALL]`, `no-new-privileges:true`, Caddy `2.8-alpine` TLS reverse proxy.
- **Observability & DR:** Bounded Prometheus `/metrics`, 15 alert rules, Grafana dashboard template, `AES-256-GCM` encrypted backups (`encrypted_backup.py`), and `scripts/dr/` isolated DR suite.

## 2. Known Limitations & Remaining Blockers
- No VPS, domain/DNS, or offsite S3/B2 bucket provisioned yet.
- GitHub `production` Environment (`GH_ENVIRONMENTS: 0`) requires manual creation in GitHub Settings.
- `promtool` not installed locally; `11` fixable Debian `13.8` `HIGH` OS CVEs + `3` build-time `setuptools 70.3.0` CVEs remain in the base image (`0` `CRITICAL` CVEs; `0` runtime Python CVEs).
