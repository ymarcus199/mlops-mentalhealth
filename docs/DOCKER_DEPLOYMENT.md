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

## 8. Phase 5.1 Audit & Verification Results
- **Branch:** `feature/phase5-docker-verification` (branched from `feature/phase5-docker` `eb61577`).
- **Python 3.12 Dependency Compatibility (PyPI Metadata & Linux Wheel Check):**
  - `fastapi==0.162.2` (`>=3.10`, `py3-none-any`), `uvicorn==0.54.0` (`>=3.10`, `py3-none-any`), `torch==2.15.0` (`>=3.11`, `cp312` Linux), `transformers==5.27.0` (`>=3.11.0`, `py3-none-any`), `tokenizers==0.23.3` (`>=3.10`, `cp310-abi3-manylinux_2_17_*`), `scikit-learn==1.10.0` (`>=3.12`, `cp312` Linux), `numpy==2.5.4` (`>=3.12`, `cp312` Linux), `pandas==3.1.1` (`>=3.11`, `cp312` Linux), `mlflow==3.18.1` (`>=3.10`, `py3-none-any`) — all verified compatible with `python:3.12-slim` without upgrading any pinned package.
- **MLflow Persistence Path Audit:**
  - `mlflow.db` mounted at `/app/mlflow_data/mlflow.db` preserves experiment `Sahhay-MuRIL-Experiments` (ID `1`) and both `FINISHED` runs (`aaea9f1104514937b2728cf303fce30e`, `9dfdc209ee3343129c6f2e22c72a0751`) metadata/metrics/params/tags inside Docker.
  - **Limitation:** Historical Phase 3 runs were logged on Windows with `artifact_location: file:D:/mlops-mentalhealth/backend/mlruns/1/...`. Inside a Linux container, `D:/...` is not a Linux filesystem path, so artifact downloads for those two historical Windows runs require host access (new runs logged inside Docker will resolve `/app/backend/mlruns/...`).
- **Model Loading & Offline Cache Verification:**
  - `load_distress_model(background=False)` loaded `MuRIL-MLPClassifier` (`mode=trained`).
  - `AutoTokenizer.from_pretrained('google/muril-base-cased', revision='afd9f36c7923d54e97903922ff1b260d091d202f', local_files_only=True)` and `AutoModel.from_pretrained(...)` succeeded offline from local Hugging Face cache.
  - Verified predictions for `low` (fatigue rule-path), `moderate` (`MuRIL-MLPClassifier` `p_moderate=0.8507`), and `severe` (crisis safety rule-path).
- **Integrity & Tests:**
  - `verify_versioning.py` passed (`[OK]` for all 3 datasets, production model SHA-256 `d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0`, and 2 MLflow runs).
  - `pytest tests/test_model_safety.py tests/test_companion.py tests/test_crisis.py tests/test_distress_deep.py -q -rs`: **44 passed, 0 failed, 0 skipped** (`76.89s`).
- **External Blocker:** Docker Desktop / Engine is not installed on the host or WSL2 `Ubuntu`; live Docker build/startup/API/in-container tests remain **UNVERIFIED**.

## 9. Phase 5.2 Corrective Audit & Verification
- **MLflow SQLite & Linux Artifact Correction:**
  - `docker-compose.yml` binds `./mlflow.db:/app/mlflow_data/mlflow.db` matching `MLFLOW_TRACKING_URI=sqlite:////app/mlflow_data/mlflow.db`.
  - Historical Windows artifacts (`./backend/mlruns`) are mounted read-only (`:ro`) to preserve existing runs without modification.
  - Added named volume `mlflow_artifacts:/app/mlruns`, `MLFLOW_DEFAULT_ARTIFACT_ROOT=file:///app/mlruns`, and `MLFLOW_EXPERIMENT_NAME=${MLFLOW_EXPERIMENT_NAME:-Sahhay-MuRIL-Experiments-Docker}` so new container-based MLflow runs store artifacts under Linux-compatible `/app/mlruns` without colliding with historical Windows `D:/...` URIs.
  - Updated `backend/Dockerfile` to create and `chown` `/app/mlruns` for non-root user `sahhay`.
- **MuRIL Offline Availability & First-Start Behavior:**
  - Fresh container with empty `hf_cache` volume downloads `google/muril-base-cased` (`afd9f36c7923d54e97903922ff1b260d091d202f`) into `/app/.cache/huggingface` on first startup; subsequent restarts load offline from `hf_cache`.
  - For strictly offline first-start environments, pre-seed `hf_cache` from the host cache (`C:\Users\MARCUS\.cache\huggingface\hub\models--google--muril-base-cased`) or mount it read-only and set `HF_HUB_OFFLINE=1`.
- **Complete 29-Package Python 3.12 Audit (`requirements.txt` + `requirements-ml.txt`):**
  - **29 / 29 packages verified compatible with `python:3.12-slim` without upgrading/downgrading:** 27 direct `py3-none-any`/`cp312`/`abi3` Linux wheels + `ruff==0.17.4` (`py3-none-manylinux_2_17_*`) + `langdetect==1.0.9` (pure-Python `.tar.gz` sdist).
- **PASSED Checks (Phase 5.2):**
  - Static Docker config audit (`Dockerfile`, `.dockerignore`, `docker-compose.yml`).
  - Complete 29-package Python 3.12 compatibility check.
  - `verify_versioning.py` passed (`[OK]` for datasets, production model SHA-256 `d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0`, and 2 historical MLflow runs).
  - `pytest tests/test_model_safety.py tests/test_companion.py tests/test_crisis.py tests/test_distress_deep.py -q -rs`: **44 passed, 0 failed, 0 skipped** (`35.56s`).
- **FAILED Checks:** None.
- **UNVERIFIED Checks (External Blocker — Missing Docker Engine):**
  - Live `docker compose build`, container startup, non-root `whoami`, `/api/health`, `/api/chat/message`, in-container `pytest`, and container restart persistence remain unverified until Docker Desktop / Engine is installed.

## 10. Phase 5.3 Final Docker Runtime Readiness Audit
- **Environment Audit:**
  - `docker --version`: not recognized (CLI not installed on Windows host).
  - `docker compose version`: not recognized (Compose plugin not installed).
  - `C:\Program Files\Docker\Docker\resources\bin\docker.exe`: `False` (Docker Desktop not installed).
  - `wsl -d Ubuntu -e sh -c "which docker"`: `docker not found in WSL2 Ubuntu`.
- **Static Configuration Audit:** Verified `backend/Dockerfile`, `backend/.dockerignore`, `docker-compose.yml`, and `docs/DOCKER_DEPLOYMENT.md` (Python 3.12 compatibility, non-root `sahhay` user, `:ro` production model mount, `sahhay_app_db`, `hf_cache`, MLflow SQLite + Linux `/app/mlruns` volume, `/api/health` check, and environment variable consistency).
- **Integrity (`verify_versioning.py`):**
  - Production model: `d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0` (`[OK]`)
  - Training dataset (`4365` rows): `5b1257fffd34aa814b31da6927b8e7a64067371aea19f398a37269cabdce90df` (`[OK]`)
  - Validation dataset (`485` rows): `bdf46594285a43e2a4b4dfc81a6c7cf2ffbde9660888325acf4bbbf377fb3409` (`[OK]`)
  - Independent test dataset (`965` rows): `aeb9f6dbd07726cb56d4376bc36ef5543fc2303e0a0aca900ceadec540e88d5c` (`[OK]`)
  - MLflow `Sahhay-MuRIL-Experiments`: 2 `FINISHED` runs intact (`[OK]`)
- **Tests (`pytest`):** `tests/test_model_safety.py`, `tests/test_companion.py`, `tests/test_crisis.py`, `tests/test_distress_deep.py` → **44 passed in 101.75s** (`0 failed, 0 skipped`).
- **Step 3 Runtime Checks (`docker compose config/build/up`, in-container `whoami`/`pip check`/`/api/health`/`/api/chat/message`/MLflow new run/restart):** **UNVERIFIED** (blocked by missing Docker Desktop / Docker Engine on host and WSL2).
