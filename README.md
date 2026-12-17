# Sahhay — Multilingual AI Mental Health Companion (MLOps Edition)

Sahhay is a multilingual (`en`, `hi`, `kn`, `hinglish`, `kanglish`) mental health support companion for college students, built with a **React + Vite + TypeScript** frontend, a **FastAPI + SQLAlchemy (SQLite)** backend, a calibrated **MuRIL (`google/muril-base-cased`) + `MLPClassifier`** distress classifier, and a deterministic multi-layer crisis safety pipeline.

## Project Structure

- `backend/` — FastAPI application, SQLAlchemy models, Alembic migrations, ML training/evaluation scripts, datasets, and `models/muril_calibrated_v2/`
- `frontend/` — React 18 + TypeScript + Tailwind CSS + i18next (`en`, `hi`, `kn`) web app
- `mlops/` — Skeleton structure for MLOps pipelines, model registry, and monitoring (to be implemented in upcoming phases)
- `docker/` — Placeholder for containerization (`Dockerfile`, `docker-compose.yml`)
- `.github/workflows/` — Placeholder for CI/CD workflows
- `docs/` — Project audit, migration report, MLOps architecture, and implementation roadmap

## Quick Start

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

### Frontend
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

## Documentation
- [docs/PROJECT_AUDIT.md](docs/PROJECT_AUDIT.md)
- [docs/MIGRATION_REPORT.md](docs/MIGRATION_REPORT.md)
- [docs/MLOPS_ARCHITECTURE.md](docs/MLOPS_ARCHITECTURE.md)
- [docs/IMPLEMENTATION_ROADMAP.md](docs/IMPLEMENTATION_ROADMAP.md)
