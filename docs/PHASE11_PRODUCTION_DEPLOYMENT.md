# Phase 11 — Sahhay Production Deployment & Operationalization

## 1. Hosting Environment & Assessment (Phase A)
- **Current Status:** No external production Linux VM or domain has been provisioned or authorized yet. Local Windows + WSL2 Docker Desktop (`sahhay-backend` on `127.0.0.1:8000`) is **not** exposed to the internet.
- **Minimum Target Host Requirements:** Ubuntu 22.04/24.04 LTS Linux VM, **2+ vCPU**, **4+ GB RAM** (`MuRIL` peak + FastAPI + Caddy within `3g` + `256m` limits), **20+ GB SSD** (`~5 GB` image + `1.8 GB` `hf_cache` + DBs/backups), Docker Engine + Compose v2, static public IP, DNS A/AAAA record, ports `80`/`443` open (port `8000` **never** exposed publicly).

## 2. Deployment Architecture & Production Configuration (Phase B)
- **Release Commit:** `5a618ec0727be267a7128ecc4dc61b94aee1ea6e` (`develop`)
- **Verified Remote CI:** GitHub Actions Run `50136380847` (`completed` / `success` for both `backend-ci` and `docker-build-verify` — https://github.com/ymarcus199/mlops-mentalhealth/actions/runs/50136380847).
- **Production Overlay:** [deploy/docker-compose.prod.yml](file:///D:/mlops-mentalhealth/deploy/docker-compose.prod.yml) + [deploy/.env.production.example](file:///D:/mlops-mentalhealth/deploy/.env.production.example) enforce `ENVIRONMENT=production`, mandatory `CORS_ORIGINS`, `HF_HUB_OFFLINE=1`, `127.0.0.1:8000:8000`, UID `10001`, `no-new-privileges:true`, `cap_drop: ["ALL"]`, `stop_grace_period: 30s`, and resource limits.

## 3. HTTPS & Reverse Proxy (Phase C)
- [deploy/Caddyfile](file:///D:/mlops-mentalhealth/deploy/Caddyfile) terminates TLS automatically (HTTP->HTTPS redirect), enforces HSTS/security headers, caps request bodies at `1MB`, forwards `X-Request-ID`, and returns `403` on `/api/health/diagnostics` and `/health/diagnostics` so internal diagnostics are not exposed publicly.

## 4. Secret Management & Key Rotation (Phase D)
- Generate `JWT_SECRET` (`secrets.token_hex(32)`) and `ENCRYPTION_KEY` (`Fernet.generate_key()`) directly on the production host into `0600` `.env` (never committed or stored beside unencrypted backups).
- Back up `.env` separately in an encrypted password manager / KMS vault.
- **Rotation Plan:** Rotating `JWT_SECRET` logs out active users (`401`); rotating `ENCRYPTION_KEY` requires a dedicated offline re-encryption migration of `chat_messages`, `journal_entries`, `mood_logs`, and `nutrition_logs` before retiring the old key.

## 5. Database Persistence, Backup Schedule & Monitoring (Phases E & H)
- **Persistence:** `sahhay_app_db` (`/app/data_db`), `mlflow_data` (`/app/mlflow_data`), `mlflow_artifacts` (`/app/mlruns`), `hf_cache` (`/app/.cache/huggingface`), plus `:ro` `backend/models/muril_calibrated_v2` and `backend/mlruns`.
- **Scheduled Daily Backups (Proposed Cron on Production Linux Host):**
  ```cron
  0 2 * * * cd /opt/mlops-mentalhealth && /usr/bin/env bash scripts/backup_sahhay.sh >> /var/log/sahhay_backup.log 2>&1 && /usr/bin/env bash scripts/verify_sahhay_backup.sh "$(ls -1dt /mnt/backups/daily/sahhay_backup_* | head -n1)" >> /var/log/sahhay_backup.log 2>&1
  ```
  - Sync verified backups to an independent encrypted off-site destination (e.g., encrypted S3/GCS bucket or separate physical volume). Until scheduling + off-site sync are active on the target host, the 24-hour RPO remains a target.
- **Monitoring:** Monitor `/api/health/ready` (`200`), `docker stats`, disk usage, and Caddy/backend logs (`X-Request-ID`).

## 6. Rollback Procedure & Remaining Limitations (Phases F, G & I)
- **Rollback:** `git checkout <previous-verified-sha>`, verify with `verify_versioning.py`, restore pre-upgrade `sahhay_app_db` / `mlflow_data` snapshot if schema changed, and run `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml up -d --build backend`.
- **Remaining Limitations:** Phases G & H (live public HTTPS deployment and post-deployment production checks) have **not** been executed because no production host/domain has been provisioned or authorized.
