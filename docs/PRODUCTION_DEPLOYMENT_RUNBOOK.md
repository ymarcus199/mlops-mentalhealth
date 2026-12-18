# Sahhay Production Deployment Runbook (Authorized Execution Only)

Execute steps sequentially. Stop immediately if any verification condition fails.

1. **Approve source changes:** Review `git status -s` and `git diff` against the Phase 31 allowlist (exclude `.env`, `.db`, `mlflow.db.*.bak.*`, models, datasets, `mlruns`). *Stop if any secret or data file appears.*
2. **Commit & push to `develop`:** Stage allowlisted files explicitly, run `git diff --cached --check`, commit, and `git push origin develop`. *Verify `HEAD == origin/develop`.*
3. **Verify remote CI (`ci.yml`):** Inspect GitHub Actions run for the pushed SHA. *Stop if `backend-ci`, `docker-build-verify`, Trivy `CRITICAL` gate, or SBOM upload fails.*
4. **Configure `production` Environment:** Follow `docs/GITHUB_PRODUCTION_ENVIRONMENT_SETUP.md`. *Verify `GH_ENVIRONMENTS >= 1` via GitHub Settings/API.*
5. **Run `release-validate.yml`:** Trigger manually from GitHub Actions UI. *Verify `success` and `sahhay-release-sbom` artifact.*
6. **Publish immutable GHCR image:** Trigger `publish-ghcr.yml` (`confirm_publish=PUBLISH`), approve `production` Environment review. *Stop if Trivy `CRITICAL` gate fails.*
7. **Capture image digest:** Record `PUBLISHED_DIGEST` (`ghcr.io/ymarcus199/mlops-mentalhealth/sahhay-backend@sha256:...`) and download `sahhay-ghcr-supply-chain` artifacts.
8. **Provision VPS & DNS:** Follow `docs/VPS_INFRASTRUCTURE_SETUP.md` (Ubuntu 24.04 LTS, `4 vCPU / 8 GB / 80 GB NVMe`, Docker, UFW `22/80/443`, DNS `A`/`AAAA`). *Verify `dig +short <domain>` matches VPS IP.*
9. **Configure production secrets:** On VPS, create `deploy/.env.production` (`chmod 600`) with freshly generated `JWT_SECRET`, `ENCRYPTION_KEY`, `SAHHAY_BACKEND_IMAGE=@sha256:...`, `SAHHAY_DOMAIN`, `CORS_ORIGINS`. *Never commit `.env.production`.*
10. **Configure offsite backups:** Follow `docs/OFFSITE_BACKUP_SETUP.md`; store `SAHHAY_BACKUP_KEY_B64` in offline vault. *Verify `encrypted_backup.py` dry/local test.*
11. **Deploy exact image digest:** `docker login ghcr.io`, `docker pull "$SAHHAY_BACKEND_IMAGE"`, `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml --env-file deploy/.env.production up -d`. *Rollback: revert `SAHHAY_BACKEND_IMAGE` to previous digest and run `up -d`.*
12. **Verify HTTPS:** `curl -I https://<domain>/api/health/ready` (`200`), `curl -I http://<domain>/api/health/ready` (`308`/`301` redirect), `curl -I https://<domain>/metrics` (`403`), `curl -I https://<domain>/api/health/diagnostics` (`403`).
13. **Verify health & MuRIL smoke test:** Confirm `status: ready`, `distress_model.ready: true`, and guest auth + chat turn returns `200`.
14. **Verify monitoring & alerts:** Start `--profile monitoring` (on `8 GB+` VPS), run `promtool check rules /etc/prometheus/alerts.yml`, inspect `127.0.0.1:9090/targets` via SSH tunnel, and verify alert receiver delivery.
15. **Verify backup & isolated recovery:** Run `encrypted_backup.py backup` + `encrypted_backup.py restore` into `/tmp/dr_verify` and confirm `PRAGMA integrity_check == ok`.
16. **Record rollback digest:** Log the deployed `@sha256:` digest, previous rollback digest, and `manifest.json` `backup_id` in the release log.
