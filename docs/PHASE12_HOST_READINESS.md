# Phase 12 — Production Host Provisioning Assessment & Pre-Deployment Validation

## 1. Hosting Recommendations & Resource Requirements (Phase A)
- **Recommended VPS Configuration:** Ubuntu 22.04/24.04 LTS x86_64 Linux VM, **2–4 vCPU**, **4–8 GB RAM**, **25–40 GB SSD**, static public IPv4/IPv6.
- **Measured Footprint & Sizing Basis:**
  - Container image (`python:3.12-slim` + `torch` + `transformers` + `mlflow`): ~`5 GB`.
  - `hf_cache` (`google/muril-base-cased`): `1.8 GB`.
  - `backend/models/muril_calibrated_v2`: `2.5 MB`; `backend/mlruns`: `5.0 MB`; `mlflow_data` + `sahhay_app_db`: `~1.1 MB` initial (grows with usage + daily backups).
  - Runtime RAM: `~651 MiB` idle (`docker stats`), `3g` limit on `backend` + `256m` limit on `caddy`.
  - Localhost-bound backend (`127.0.0.1:8000:8000`) + Caddy (`80:80`, `443:443`).

## 2. Production Configuration & Caddy HTTPS Audit (Phases B & C)
- **Compose Overlay (`deploy/docker-compose.prod.yml`):** Verified `source: /mnt/d/mlops-mentalhealth/deploy/Caddyfile` (`read_only: true`), `ENVIRONMENT=production`, mandatory `CORS_ORIGINS` & `SAHHAY_DOMAIN`, `HF_HUB_OFFLINE=1`, `127.0.0.1:8000:8000`, UID `10001`, `no-new-privileges:true`, `cap_drop: ["ALL"]`, `stop_grace_period: 30s`, and persistent volumes (`sahhay_app_db`, `mlflow_data`, `mlflow_artifacts`, `hf_cache`, `caddy_data`, `caddy_config`).
- **Caddy & HTTPS (`deploy/Caddyfile`):** Automatic Let's Encrypt/ZeroSSL TLS (requires DNS `A`/`AAAA` pointing to the host and ports `80`/`443` open), persistent `/data` and `/config` volumes across container recreation, `reverse_proxy backend:8000` over the internal Compose network, HSTS + security headers, `1MB` request limit, `X-Request-ID` forwarding, and `403` block on `/api/health/diagnostics` and `/health/diagnostics`.
- **Audit Note:** `caddy validate` could not run locally because `caddy:2.8-alpine` is not cached in local Docker Desktop (`docker run` without registry auth); syntax must be verified on the target host during pre-flight (`docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml up -d caddy` or `caddy validate`).

## 3. Secret Management & Independent Backup Architecture (Phases D & E)
- **Secrets:** Generate `JWT_SECRET` (`secrets.token_hex(32)`) and `ENCRYPTION_KEY` (`Fernet.generate_key()`) on the target host into `0600` `.env` (never in Git or Docker images). Store an encrypted offline copy in a password manager/KMS vault; rotation of `ENCRYPTION_KEY` requires offline re-encryption.
- **Off-Site Backup Plan:** Run `scripts/backup_sahhay.sh` + `scripts/verify_sahhay_backup.sh` daily via cron, then sync verified backups (encrypted at rest, separate from `.env`) to an independent off-site object store (e.g., S3/GCS/B2) or separate physical volume. **24-hour RPO is not achieved until daily scheduling, failure alerting, and off-site sync are active and tested.**

## 4. Production Deployment & Rollback Checklist (Phase F)
1. **Host & Firewall:** Provision Ubuntu LTS VPS, configure UFW (`22`, `80`, `443` only; block `8000` externally), install Docker Engine + Compose v2.
2. **Domain & DNS:** Point `SAHHAY_DOMAIN` `A`/`AAAA` records to VPS IP and verify propagation.
3. **Code & Secrets:** Clone `develop` (`5a618ec`), create `0600` `.env` from `deploy/.env.production.example` with fresh `JWT_SECRET`, `ENCRYPTION_KEY`, `SAHHAY_DOMAIN`, `CORS_ORIGINS`.
4. **Data & Cache:** Migrate/restore `mlflow_data` if needed (`scripts/migrate_mlflow_volume.sh`), pre-seed `hf_cache` before enabling `HF_HUB_OFFLINE=1`.
5. **Validate & Start:** Run `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml config --quiet`, `build`, and `up -d`.
6. **Verify:** Check `https://$SAHHAY_DOMAIN/api/health/ready` (`200`), `/api/health/diagnostics` (`403` externally), guest auth + synthetic chat, `MuRIL` offline inference, MLflow connectivity, and zero secrets/PII in logs.
7. **Rollback:** `git checkout <previous-sha>`, restore pre-upgrade SQLite backup if needed, and run `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml up -d --build`.

## 5. Outstanding Blockers
- No production VPS/cloud host or domain (`SAHHAY_DOMAIN`) has been provisioned or authorized yet.
- `caddy:2.8-alpine` live `caddy validate` / TLS issuance not yet executed locally.
