# VPS Infrastructure Setup Plan (Ubuntu 24.04 LTS)

## 1. Recommended Sizing
- **Recommended:** `4 vCPU`, `8 GB RAM`, `80 GB+ NVMe SSD` (supports `10.41 GB` backend image + `1.912 GB` `hf_cache` + `--profile monitoring` + 14-day backups).
- **Minimum:** `2 vCPU`, `4 GB RAM`, `40 GB SSD` (`backend` + `caddy` only).

## 2. OS, Docker & Firewall Hardening
1. Install Docker Engine and Docker Compose v2 plugin from official Docker apt repository (`ubuntu 24.04`).
2. Harden SSH (`/etc/ssh/sshd_config`): `PasswordAuthentication no`, `PermitRootLogin no`, SSH key-only access.
3. Configure UFW:
   - `ufw allow 22/tcp`
   - `ufw allow 80/tcp`
   - `ufw allow 443/tcp`
   - `ufw default deny incoming` (keep `8000` and `9090` closed externally).

## 3. DNS, Caddy HTTPS & Environment
1. Configure DNS `A`/`AAAA` record for `SAHHAY_DOMAIN` pointing to the VPS IP.
2. Clone repository (or copy `docker-compose.yml` and `deploy/`), create `deploy/.env.production` (`chmod 600`) from `deploy/.env.production.example` with fresh `JWT_SECRET`, `ENCRYPTION_KEY`, `SAHHAY_BACKEND_IMAGE=ghcr.io/ymarcus199/mlops-mentalhealth/sahhay-backend@sha256:<digest>`, `SAHHAY_DOMAIN`, `CORS_ORIGINS=https://<domain>`, and `HF_HUB_OFFLINE=1`.
3. Authenticate to GHCR with a read-only `read:packages` token, pull the exact `@sha256:` image, and start `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml --env-file deploy/.env.production up -d`.

## 4. Persistence, Monitoring & Backups
- Named volumes `sahhay_app_db`, `mlflow_data`, `mlflow_artifacts`, `hf_cache`, `caddy_data`, `caddy_config`, and `prometheus_data` persist across container recreations.
- Access Prometheus (`127.0.0.1:9090`) and Grafana only over SSH tunnel (`ssh -L 9090:127.0.0.1:9090 <user>@<vps>`).
- Store encrypted host backups in `/var/backups/sahhay` (`chmod 700`) and configure Alertmanager receiver before enabling automated alerts.
