# Sahhay MLOps Integration Architecture

## 1. End-to-End Component Interaction
- **Training & Versioning (`train_muril_calibrated.py`, `verify_versioning.py`):** Produces `backend/models/muril_calibrated_v2/muril_classifier.joblib` (`d43bf72b...`), logs parameters/metrics/tags (`model_artifact_sha256`, `git_commit`) + artifacts to MLflow (`sqlite:///mlflow.db`, `backend/mlruns`), and optionally registers candidate versions in MLflow Model Registry (`--register-model`).
- **Containerized Inference (`backend/Dockerfile`, `docker-compose.yml`):** Mounts `muril_calibrated_v2` read-only (`:ro`), caches `google/muril-base-cased` in `hf_cache`, runs FastAPI (`sahhay-backend`, UID `10001`, `stop_grace_period: 30s`, `127.0.0.1:8000`) with persistent `sahhay_app_db` (Fernet-encrypted via `.env` `ENCRYPTION_KEY`), `mlflow_data`, and `mlflow_artifacts`.
- **Monitoring & Health:** `/api/health`, `/api/health/live`, `/api/health/ready`, `/api/health/diagnostics` + `X-Request-ID` middleware (no PII/secrets logged).
- **CI/CD (`ci.yml`, `release-validate.yml`, `publish-ghcr.yml`, `deploy.yml`):** Enforces YAML syntax, `pip check`, Ruff, `verify_versioning.py`, `pytest`, dev/prod Compose validation, Docker build, and manual `environment: production` gates.
