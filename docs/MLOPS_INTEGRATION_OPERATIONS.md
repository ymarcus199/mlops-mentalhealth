# Sahhay MLOps Integration Operations Guide

- **Startup & Shutdown:** `docker compose up -d backend` / `docker compose stop backend` (never `docker compose down -v`).
- **Health Verification:** `curl -fsS http://127.0.0.1:8000/api/health/ready`
- **Model Verification:** `docker compose exec -T -e HF_HUB_OFFLINE=1 backend python -c "from app.services.distress import load_distress_model, predict_distress; load_distress_model(background=False); print(predict_distress('I feel overwhelmed with deadlines.')['level'])"`
- **MLflow Verification:** `python backend/scripts/verify_versioning.py` and `pytest tests/test_mlflow_lifecycle.py -q`.
- **Backup & Recovery:** `bash scripts/backup_sahhay.sh` and `bash scripts/verify_sahhay_backup.sh <backup_dir>` (see `docs/BACKUP_AND_RECOVERY.md` and `docs/DISASTER_RECOVERY_TEST.md`).
- **Troubleshooting:** Check `docker compose logs --tail=100 backend`, `docker stats --no-stream sahhay-backend`, and `netstat -ano | findstr :8000` on Windows if port `8000` conflicts.
