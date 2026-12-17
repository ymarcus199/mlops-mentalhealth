# Sahhay Docker Deployment Guide

## 1. Docker Architecture
Sahhay's backend container packages the FastAPI application (`app.main:app`), pinned Python/ML dependencies (`requirements.txt` + `requirements-ml.txt`), and runtime configuration while keeping large/mutable assets outside the image layer via persistent volumes:
- **Image (`backend/Dockerfile`):** `python:3.12-slim`, non-root user `sahhay` (UID/GID `10001`), `uvicorn` on port `8000`, `HEALTHCHECK` against `http://127.0.0.1:8000/api/health`.
- **Production Model Volume:** `./backend/models/muril_calibrated_v2` mounted read-only at `/app/models/muril_calibrated_v2`.
- **Hugging Face Cache Volume:** Named volume `hf_cache` mounted at `/app/.cache/huggingface` (`HF_HOME`) so `google/muril-base-cased` (revision `afd9f36c7923d54e97903922ff1b260d091d202f`) is cached across container restarts.
- **MLflow Persistence:** Host `./mlflow.db` mounted at `/app/mlflow_data/mlflow.db` and `./backend/mlruns` mounted at `/app/backend/mlruns`, preserving the existing `Sahhay-MuRIL-Experiments` runs.
- **App Database:** Named volume `sahhay_app_db` mounted at `/app/data_db`.

## 2. Security & `.dockerignore`
[backend/.dockerignore](file:///d:/mlops-mentalhealth/backend/.dockerignore) excludes `.env`, `.env.*` (except `.env.example`), `.venv/`, `__pycache__/`, `*.db`, `mlflow.db`, `mlruns/`, temporary run directories (`models/mlflow_run*/`, `models/repro_run*/`), and training/test CSVs. No secrets are passed via Docker `ARG` or baked into image layers.

## 3. Environment Setup (Windows PowerShell)
Copy the safe template and set `JWT_SECRET` and `ENCRYPTION_KEY` before production runs:
```powershell
cd D:\mlops-mentalhealth
Copy-Item .env.example .env
```

## 4. Build & Startup Commands (Windows PowerShell)
```powershell
cd D:\mlops-mentalhealth
docker compose build backend
docker compose up -d
docker compose ps
docker compose logs -f backend
```

## 5. API & In-Container Verification Commands (Windows PowerShell)
```powershell
# 1. Health check (verifies DB, encryption, and MuRIL-MLPClassifier status)
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health"

# 2. Run targeted pytest suite inside the container
docker compose exec backend pytest tests/test_model_safety.py tests/test_companion.py tests/test_crisis.py tests/test_distress_deep.py -q

# 3. Verify MLflow experiment persistence inside the container
docker compose exec backend python -c "from mlflow.tracking import MlflowClient; c = MlflowClient('sqlite:////app/mlflow_data/mlflow.db'); exp = c.get_experiment_by_name('Sahhay-MuRIL-Experiments'); print(exp.name, len(c.search_runs([exp.experiment_id])))"

# 4. Restart container and confirm volumes persist
docker compose restart backend
```

## 6. Troubleshooting
- **Python / Wheel Compatibility:** The local `.venv` runs Python `3.15.2` with pinned wheels (`torch==2.15.0`, `transformers==5.27.0`). If `docker compose build` cannot find a wheel for `python:3.12-slim` on PyPI, update the `FROM` tag in [Dockerfile](file:///d:/mlops-mentalhealth/backend/Dockerfile) to match the target wheel Python version.
- **First-Start Model Download Latency:** On the very first container start with an empty `hf_cache` volume, `google/muril-base-cased` downloads into `/app/.cache/huggingface`; subsequent restarts reuse the cached weights.
- **Empty MLflow DB Warning:** Always start via `docker compose up` from `D:\mlops-mentalhealth` after `mlflow.db` exists on the host so Docker binds the existing SQLite file rather than creating an empty directory/file.

## 7. Verification Status (Phase 5 Audit)
- **Host Environment Check:** Docker Desktop / Docker CLI is **not installed** on this Windows host or in WSL2 `Ubuntu` (`docker: not found`).
- **PASSED (Verified Locally):**
  - Created `feature/phase5-docker` branch from `develop`.
  - Created [Dockerfile](file:///d:/mlops-mentalhealth/backend/Dockerfile), [.dockerignore](file:///d:/mlops-mentalhealth/backend/.dockerignore), [docker-compose.yml](file:///d:/mlops-mentalhealth/docker-compose.yml), and `docs/DOCKER_DEPLOYMENT.md`.
  - Verified production model SHA-256 unchanged (`d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0`).
  - Verified MLflow `Sahhay-MuRIL-Experiments` runs intact (`aaea9f1104514937b2728cf303fce30e`, `9dfdc209ee3343129c6f2e22c72a0751`).
  - Targeted `pytest` suite (`test_model_safety.py`, `test_companion.py`, `test_crisis.py`, `test_distress_deep.py`) passed locally.
- **UNVERIFIED (Blocked by Missing Docker Engine):**
  - `docker compose build`, container startup, live `/api/health` & `/api/chat/message` inside Docker, in-container `pytest`, and container restart persistence tests could not be executed in this environment.
