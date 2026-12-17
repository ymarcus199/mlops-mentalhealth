# Phase 13 — MLflow End-to-End Audit Report

**Final Decision:** **MLFLOW COMPLETE WITH WARNINGS**

## 1. Audit Summary
- **MLflow Version & Backend:** `3.18.1` with SQLite (`sqlite:///mlflow.db` on host, `sqlite:////app/mlflow_data/mlflow.db` in Docker).
- **Path Discrepancy Resolved:** `D:\mlops-mentalhealth\mlruns` does not exist; `D:\mlops-mentalhealth\backend\mlruns` is the authoritative historical artifact store (`/app/backend/mlruns:ro`), while `mlops-mentalhealth_mlflow_artifacts` (`/app/mlruns`) stores container runs.
- **Improvements Implemented:**
  1. Added `model_artifact_sha256`, `git_commit` tag, and optional `--register-model` (sets `candidate` alias without auto-promoting to `production`) in `backend/scripts/train_muril_calibrated.py`.
  2. Added isolated lifecycle test suite `backend/tests/test_mlflow_lifecycle.py` (experiment creation, params/metrics/tags, artifact SHA-256 download + `joblib.load()`, SQLite persistence, and Model Registry alias promotion).
  3. Created `docs/MLFLOW_ARCHITECTURE.md` and `docs/MLFLOW_OPERATIONS.md`.
- **Warnings / Limitations:** Historical Phase 3 runs (`aaea9f11...`, `9dfdc209...`) retain Windows `file:D:/...` URIs (files verified directly at `/app/backend/mlruns/1:ro`); live `mlflow.db` currently has `REG_MODELS: []` in SQLite Model Registry because `mlops/registry/model_registry.json` is the active static registry for `v2` (we intentionally preserved `mlflow.db` unmodified).
