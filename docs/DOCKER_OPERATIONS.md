# Sahhay Docker Operations Guide

## 1. Build, Startup, Restart & Shutdown
```bash
# Validate Compose
docker compose config --quiet

# Build & start development backend (localhost-only 127.0.0.1:8000)
docker compose build backend
docker compose up -d backend

# Graceful restart & stop (respects stop_grace_period: 30s)
docker compose restart backend
docker compose stop backend

# Production overlay validation & startup (on approved Linux host)
docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml config -q
docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml up -d
```
> **Never** run `docker compose down -v` or `docker volume prune` on live data.

## 2. Health, Backup & Troubleshooting
- **Probes:** `curl -fsS http://127.0.0.1:8000/api/health/live` and `/api/health/ready`
- **Stats & Logs:** `docker stats --no-stream sahhay-backend` and `docker compose logs --tail=100 backend`
- **Backups:** `bash scripts/backup_sahhay.sh` and `bash scripts/verify_sahhay_backup.sh <backup_dir>`
- **Troubleshooting:** If port `8000` fails to bind on Windows, check `netstat -ano | findstr :8000` for an existing local process.
