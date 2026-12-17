# Sahhay MLflow Architecture

## 1. Version & Tracking Backend
- **MLflow Version:** `3.18.1` (pinned in `backend/requirements-ml.txt`)
- **Host Tracking URI:** `sqlite:///mlflow.db` (configured in `backend/configs/train_muril.json`)
- **Container Tracking URI:** `sqlite:////app/mlflow_data/mlflow.db` (stored in persistent Docker named volume `mlops-mentalhealth_mlflow_data`)

## 2. Authoritative Artifact Locations (`backend/mlruns` vs `mlruns`)
- **`D:\mlops-mentalhealth\mlruns`:** Does **not** exist in the repository (`.gitignore` excludes `mlruns/` only as a safeguard).
- **`D:\mlops-mentalhealth\backend\mlruns` (Authoritative Historical Store):** Contains Phase 3 experiment `1` (`Sahhay-MuRIL-Experiments`) artifacts (`aaea9f1104514937b2728cf303fce30e` and `9dfdc209ee3343129c6f2e22c72a0751`) with Windows `file:D:/mlops-mentalhealth/backend/mlruns/1` URIs. Mounted read-only at `/app/backend/mlruns:ro` in Docker.
- **Docker Volume `mlops-mentalhealth_mlflow_artifacts` (`/app/mlruns`):** Authoritative writable Linux artifact store (`MLFLOW_DEFAULT_ARTIFACT_ROOT=file:///app/mlruns`) for container runs (`MLFLOW_EXPERIMENT_NAME=Sahhay-MuRIL-Experiments-Docker`).

## 3. Model Registry & Controlled Promotion
- **Dual Registry:** Static immutable Git-tracked manifest [mlops/registry/model_registry.json](file:///D:/mlops-mentalhealth/mlops/registry/model_registry.json) (used by `verify_versioning.py` and production `:ro` mount) + native MLflow `3.18.1` SQLite Model Registry (`--register-model` in `train_muril_calibrated.py`, registering under alias `candidate` without auto-promoting to `production`).
- **Production Safety:** Live inference loads `backend/models/muril_calibrated_v2/muril_classifier.joblib` (`:ro` mount in Docker) — new experiments never automatically replace the production model.
