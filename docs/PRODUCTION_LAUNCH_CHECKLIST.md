# Sahhay Production Launch Checklist

Use this checklist before cutting over Sahhay to production. Every item must have recorded verification evidence before go-live.

## 1. Repository & Remote CI/CD Gate
- [ ] Review and explicitly authorize staging, committing, and pushing the Phase 21–30 allowlist to `origin/develop` (excluding `.env`, `.db`, `mlflow.db.*.bak.*`, models, datasets, and `mlruns`).
- [ ] Confirm `Sahhay Backend CI & Docker Build Verification` (`.github/workflows/ci.yml`) passes remotely (`backend-ci` + `docker-build-verify` + Trivy `CRITICAL` gate + SBOM artifact upload).
- [ ] In GitHub **Settings -> Environments**, create `production` with **Required reviewers**, **Prevent self-review**, and branch restrictions (`develop` / `main`).
- [ ] Trigger `.github/workflows/release-validate.yml` manually and confirm `success`.

## 2. Immutable GHCR Image Release
- [ ] Trigger `.github/workflows/publish-ghcr.yml` with `confirm_publish=PUBLISH` and approve the `production` Environment gate.
- [ ] Record the published immutable image digest (`ghcr.io/ymarcus199/mlops-mentalhealth/sahhay-backend@sha256:...`) and verify the uploaded CycloneDX SBOM & Trivy JSON artifacts.

## 3. VPS, DNS & Secrets Provisioning
- [ ] Provision Ubuntu 24.04 LTS VPS (`4 vCPU / 8 GB RAM / 80 GB NVMe SSD` recommended; minimum `2 vCPU / 4 GB RAM / 40 GB SSD`) with Docker Engine & Compose v2.
- [ ] Configure UFW firewall (`22/tcp` SSH key-only, `80/tcp`, `443/tcp`; keep `8000` and `9090` closed externally).
- [ ] Point DNS `A`/`AAAA` record for `SAHHAY_DOMAIN` to the VPS public IP.
- [ ] Create `deploy/.env.production` (mode `600`, never committed) from `deploy/.env.production.example` with freshly generated `JWT_SECRET`, `ENCRYPTION_KEY`, `SAHHAY_BACKEND_IMAGE=@sha256:...`, `CORS_ORIGINS=https://<domain>`, and `SAHHAY_DOMAIN=<domain>`.

## 4. Deployment, TLS & Smoke Verification
- [ ] Pull the verified `@sha256:` image on the VPS and start `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml --env-file deploy/.env.production up -d`.
- [ ] Verify `https://<domain>/api/health/ready` returns HTTP `200` (`status: ready`, `database: ok`, `distress_model.ready: true`).
- [ ] Verify `https://<domain>/metrics` and `https://<domain>/api/health/diagnostics` return HTTP `403` publicly, and confirm HSTS/CSP/`nosniff`/`DENY` headers.
- [ ] If using `8 GB+` RAM, start `--profile monitoring` and verify `127.0.0.1:9090/targets` & `/alerts` via SSH tunnel (`promtool check rules /etc/prometheus/alerts.yml`).

## 5. Encrypted Offsite Backups & DR Drill
- [ ] Store `SAHHAY_BACKUP_KEY_B64` in an offline vault/password manager separate from the VPS and offsite bucket.
- [ ] Configure `offsite.env` with S3/Backblaze B2 Object Lock credentials and schedule daily `encrypted_backup.py` runs.
- [ ] Execute one isolated restore drill on the VPS using `encrypted_backup.py restore` and confirm SHA-256 + SQLite `PRAGMA integrity_check == ok`.
