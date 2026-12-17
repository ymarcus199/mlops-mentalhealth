# Sahhay Deployment Guide (Phase 7)

## 1. Deployment Architecture & Platform Evaluation
- **Recommended Target:** **Docker Compose on a Docker-enabled Linux VM (or single-node container host behind an HTTPS reverse proxy such as Nginx/Caddy)**.
- **Why Suitable:**
  - `MuRIL-MLPClassifier` loads `google/muril-base-cased` (~1.5–2 GB RAM footprint at runtime; recommend **2+ vCPU, 4 GB RAM, 15 GB disk**).
  - Persistent local volumes (`sahhay_app_db`, `hf_cache`, `mlflow_artifacts`, `mlflow.db`, and `:ro` `muril_calibrated_v2`) map directly onto Docker Compose without requiring Kubernetes or paid managed ML services.
  - Zero cloud spend or external account lock-in until an approved hosting target is selected.

## 2. Required Environment Variables (Names Only)
- **Required in `ENVIRONMENT=production`:** `ENVIRONMENT`, `JWT_SECRET`, `ENCRYPTION_KEY`, `CORS_ORIGINS`
- **Runtime & Storage:** `BACKEND_PORT`, `LOG_LEVEL`, `DATABASE_URL`, `RATE_LIMIT_CHAT`, `RATE_LIMIT_AUTH`, `SAHAAY_MODEL_OUTPUT_DIR`, `HF_HOME`, `HF_HUB_OFFLINE`
- **Optional AI / MLflow:** `GEMINI_API_KEY`, `GEMINI_MODEL`, `MLFLOW_TRACKING_URI`, `MLFLOW_EXPERIMENT_NAME`, `MLFLOW_DEFAULT_ARTIFACT_ROOT`

## 3. Deployment Prerequisites & Procedure (Docker-Enabled Host)
```powershell
# 1. Clone repository & checkout approved branch
git clone https://github.com/ymarcus199/mlops-mentalhealth.git
cd mlops-mentalhealth
git checkout develop

# 2. Create production .env from template and populate JWT_SECRET, ENCRYPTION_KEY, CORS_ORIGINS
Copy-Item .env.example .env

# 3. Validate config, build, and start
docker compose config --quiet
docker compose build backend
docker compose up -d

# 4. Verify health & logs
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health"
docker compose logs -f backend
```

## 4. Backup, Recovery & Rollback
- **Backup:** Periodically snapshot `sahhay_app_db`, `mlflow.db`, `backend/mlruns/`, and `backend/models/muril_calibrated_v2/`.
- **Rollback:** Check out the previous verified Git commit (`git checkout <commit-sha>`), verify hashes with `verify_versioning.py`, and run `docker compose up -d --build backend`.
- **Controlled CI Gate:** [.github/workflows/deploy.yml](file:///d:/mlops-mentalhealth/.github/workflows/deploy.yml) requires manual `workflow_dispatch` + `environment: production` approval and performs pre-flight + image build checks without auto-deploying.
