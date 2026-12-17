# MLOps Architecture — Sahhay

## 1. Current Baseline Architecture (Migrated State)
```text
[React + Vite Frontend]
        │  (/api/*)
        ▼
[FastAPI Backend (app/main.py)]
   ├── Auth / Encryption (JWT HS256 + Fernet)
   ├── SQLite (SQLAlchemy Async + Alembic)
   ├── Safety Pipeline: crisis.py (Layer 1 Lexicon) -> distress.py (Layer 2)
   │        └── Primary Model: models/muril_calibrated_v2/muril_classifier.joblib
   │            (google/muril-base-cased embeddings + MLPClassifier)
   └── Companion: companion.py -> GeminiProvider (if GEMINI_API_KEY set) or fallback_replies.json
```

## 2. Target MLOps Architecture (Planned for Subsequent Phases)
1. **Data & Artifact Versioning (`mlops/`, DVC):**
   - Track `backend/data/*.csv` and `backend/models/muril_calibrated_v2/*` with reproducible hashes and lineage.
2. **Experiment Tracking & Model Registry (MLflow):**
   - Log hyperparameters, CV Macro F1, Crisis Recall, Confusion Matrices, and latency per training run in `train_muril_calibrated.py`.
   - Promote validated models (`Staging` $\rightarrow$ `Production`) with explicit Crisis Recall gates.
3. **Containerization (`docker/`):**
   - Separate multi-stage `Dockerfile.backend` and `Dockerfile.frontend` orchestrated via `docker-compose.yml`.
4. **CI/CD Pipelines (`.github/workflows/`):**
   - Automated `ruff`, `pytest`, `npm run typecheck`, `npm run build`, and model safety gate checks on every pull request.
5. **Observability & Drift Monitoring (`mlops/monitoring/`):**
   - Expose `/metrics` (request latency, `distress_level` distribution, crisis trigger rate, rule-based vs. MuRIL routing ratio) and periodic embedding/prediction drift checks.
6. **Runtime Unknowns:**
   - Cloud deployment target (e.g., AWS/GCP/Render/local Docker) and `GEMINI_API_KEY` availability in production are **Unknown** until confirmed by the project owner.
