# Migration Report — `Mental-Health-App` $\rightarrow$ `mlops-mentalhealth`

## 1. Migration Summary
- **Reference Source:** `https://github.com/ymarcus199/Mental-Health-App` (cloned read-only to `D:\_ref_Mental-Health-App`; zero modifications or pushes performed on source)
- **Target Repository:** `https://github.com/ymarcus199/mlops-mentalhealth` (cloned to `D:\mlops-mentalhealth`)
- **Migration Date:** 2026-12-17

## 2. Migrated Components
- `backend/` — All FastAPI routers, SQLAlchemy models, Pydantic schemas, Alembic migrations, ML scripts (`ml/`, `scripts/`), datasets (`data/`), trained primary model (`models/muril_calibrated_v2/`), and pytest suite (`tests/`)
- `frontend/` — All React + TypeScript source files (`src/`), Vite/Tailwind/Vitest configs, i18n translations (`en.json`, `hi.json`, `kn.json`), public PWA assets (excluding `frontend/screenshots/` binary presentation snapshots)
- `scripts/` — Helper scripts (`start_app.ps1`, `stop_app.ps1`, `preflight_check.ps1`, `seed_demo_data.py`, etc.)
- Root files — `.gitignore`, `.env.example`, `run_all.ps1`, `run_backend.ps1`, `run_frontend.ps1`

## 3. Naming & Structure Adjustments
- Updated project branding to **Sahhay** in:
  - `README.md`
  - `backend/pyproject.toml` (`name = "sahhay-backend"`, updated description)
  - `backend/app/main.py` (`title="Sahhay API"`)
  - `frontend/package.json` (`"name": "sahhay-frontend"`)
  - `frontend/index.html` (`<title>Sahhay</title>` and meta description)
- Added clean MLOps placeholder directories (`.gitkeep` only, no advanced MLOps code implemented yet):
  - `mlops/pipelines/`
  - `mlops/registry/`
  - `mlops/monitoring/`
  - `docker/`
  - `.github/workflows/`
  - `docs/`

## 4. Safety, Test & Runtime Verification
- Preserved `backend/app/services/crisis.py`, `backend/app/services/distress.py`, `backend/app/data/crisis_lexicon.json`, `backend/models/muril_calibrated_v2/`, JWT auth, Fernet field-level encryption, and `SOSModal.tsx` without altering safety thresholds or routes.
- **Full Backend Pytest Suite (`pytest -q`):** `131 passed, 2 failed` in `186.56s` (`test_companion_name_sahaay_across_languages` and `test_crisis_path_never_calls_llm` failed with HTTP `429 Too Many Requests` due to `slowapi`'s `30/minute` rate limit on `/api/chat/message` during the continuous burst).
- **Live Server Verification (Target Repo):** Backend (`uvicorn` on `:8002`) returned `/health` `healthy` with `trained-model (MuRIL-MLPClassifier)` and `emotion: rule-based`; Frontend (`vite` on `:5175`) returned HTTP `200` and built cleanly (`npm run build` in `9.81s`).
- **Source Repo Isolation:** Confirmed `D:\_ref_Mental-Health-App` (`git status --short`) has zero modifications.
- **Migration Errors:** None encountered during file migration.
