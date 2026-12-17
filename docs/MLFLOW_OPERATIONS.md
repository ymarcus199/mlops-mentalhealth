# Sahhay MLflow Operations Guide

## 1. Training & Experiment Logging
Run from repository root (`D:\mlops-mentalhealth`):
```bash
PYTHONHASHSEED=42 python backend/scripts/train_muril_calibrated.py --run-name sahhay-muril-run-next
# Optional: register candidate version in MLflow Model Registry (never auto-promotes):
PYTHONHASHSEED=42 python backend/scripts/train_muril_calibrated.py --run-name sahhay-muril-candidate --register-model
```
Logged fields: `base_model`, `model_revision`, `seed`, `max_length`, `batch_size`, `cv_splits`, `classifier_name`, `mlp_*`, `train_path`, `val_path`, `train_sha256`, `val_sha256`, `train_rows`, `val_rows`, 9 validation/CV/latency metrics, `model_artifact_sha256`, `git_commit`, dependency tags, and 3 artifacts (`model/muril_classifier.joblib`, `model/config.json`, `reports/eval_report.json`).

## 2. Verification, Persistence & Backups
- **Versioning & Integrity:** `python backend/scripts/verify_versioning.py`
- **Isolated Lifecycle Tests:** `pytest tests/test_mlflow_lifecycle.py -q`
- **Container Persistence:** `mlflow_data` and `mlflow_artifacts` persist across `docker compose restart` and `--force-recreate`; backed up via `scripts/backup_sahhay.sh` (`sqlite3.backup` + `mlflow_artifacts.tar.gz` + `historical_mlruns.tar.gz`) and verified via `scripts/verify_sahhay_backup.sh`.

## 3. Limitations & Security
- Never log student conversations, PII, `.env`, `JWT_SECRET`, or `ENCRYPTION_KEY` in MLflow params, tags, or artifacts.
- Historical Windows `file:D:/...` URIs in `mlflow.db` cannot be fetched via `MlflowClient.download_artifacts()` inside Linux containers; historical artifact files are verified directly at `/app/backend/mlruns/1`.
