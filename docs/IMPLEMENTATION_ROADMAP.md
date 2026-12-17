# MLOps Implementation Roadmap — Sahhay

> **Note:** This roadmap outlines the planned phases. Only **Phase 0 (Audit & Migration)** is executed now; subsequent phases await user approval.

## Phase 0: Audit, Migration & Baseline Verification (Completed)
- Inspect `Mental-Health-App` and document full audit (`PROJECT_AUDIT.md`).
- Migrate application code, datasets, and `muril_calibrated_v2` into `mlops-mentalhealth`.
- Establish MLOps directory skeleton (`mlops/`, `docker/`, `.github/workflows/`, `docs/`) and verify backend + frontend run cleanly.

## Phase 1: Containerization & Reproducible Environments
- Author `docker/Dockerfile.backend`, `docker/Dockerfile.frontend`, and `docker-compose.yml`.
- Ensure emotion fallback model (`emotion_model.joblib`) or clean startup handling is reproducible in containers.

## Phase 2: Experiment Tracking & Data/Model Versioning
- Integrate MLflow tracking into `backend/scripts/train_muril_calibrated.py` and `backend/ml/train_emotion.py`.
- Add DVC pipeline (`dvc.yaml`) linking `prepare_dataset.py` $\rightarrow$ `train_muril_calibrated.py` $\rightarrow$ evaluation report.

## Phase 3: CI/CD & Automated Model Safety Gates
- Add GitHub Actions workflows (`.github/workflows/ci.yml`) for `pytest`, `ruff`, frontend `tsc`/`vite build`, and Crisis Recall regression checks.

## Phase 4: Production Monitoring & Drift Detection
- Add Prometheus metrics instrumentation to FastAPI (`/metrics`) and prediction logging for distribution/confidence drift monitoring.
- Add automated retraining trigger documentation and runbook.
