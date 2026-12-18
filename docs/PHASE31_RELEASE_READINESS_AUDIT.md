# Phase 31 — Controlled Release Preparation & Production Infrastructure Readiness

**Project:** Sahhay — Student Mental Health Support System
**Repository:** `D:\mlops-mentalhealth` (`https://github.com/ymarcus199/mlops-mentalhealth`)
**Branch:** `develop`
**Current HEAD (Remote Baseline):** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **READY FOR AUTHORIZED RELEASE PREPARATION** *(Local engineering, security, Docker, CI workflow definitions, backup, and DR suites are verified; remote CI, GitHub `production` Environment, GHCR publishing, `promtool` validation, VPS provisioning, and offsite sync require explicit authorization and manual/external steps.)*

---

## 1. Repository State & Change Inventory (Phases 21–31)

- **Staged files:** `0` (nothing staged, committed, or pushed).
- **Secret scan:** `SECRET_SCAN_HITS: []` across source, workflows, configs, tests, and docs.
- **Preserved host backups (excluded from Git):** `mlflow.db.bak.20261217170430`, `mlflow.db.pre_phase7845.bak.20261217170417`, `D:\SahhayBackups`.

### Logical Commit Separation Recommendation
The uncommitted changes form a coherent release set and can be committed cleanly in **3 logical commits** (or 1 squashed release-prep commit when authorized):
1. **Security & JWT/CORS hardening:** `backend/app/security.py`, `backend/app/main.py`, `backend/requirements.txt`, `backend/pyproject.toml`, `backend/tests/test_security_remediation.py`.
2. **Docker, Monitoring, Backups & DR:** `docker-compose.yml`, `deploy/docker-compose.prod.yml`, `deploy/Caddyfile`, `deploy/.env.production.example`, `deploy/monitoring/*`, `deploy/backup/offsite.env.example`, `backend/app/metrics.py`, `backend/app/routers/__init__.py`, `backend/app/routers/health.py`, `backend/app/services/distress.py`, `backend/scripts/encrypted_backup.py`, `backend/tests/test_monitoring_metrics.py`, `backend/tests/test_encrypted_backup_recovery.py`, `scripts/dr/*`.
3. **CI/CD & Audit Documentation:** `.github/workflows/*`, `docs/PHASE19`..`PHASE31` + `PRODUCTION_LAUNCH_CHECKLIST.md` + `PRODUCTION_DEPLOYMENT_RUNBOOK.md` + `GITHUB_PRODUCTION_ENVIRONMENT_SETUP.md` + `VPS_INFRASTRUCTURE_SETUP.md` + `OFFSITE_BACKUP_SETUP.md`.

---

## 2. Release Workflow & GHCR Publishing Audit

- **`.github/workflows/ci.yml`:** Triggers on `push` / `pull_request` to `main`/`develop`, `contents: read`, SHA-pinned Actions, `pip check`, blocking `pip-audit -r backend/requirements.txt`, Ruff, `verify_versioning.py`, `pytest`, Compose validation, Docker build (UID `10001`, no `.env`), Trivy `CRITICAL` gate, and CycloneDX SBOM upload. Cannot publish or deploy.
- **`.github/workflows/release-validate.yml`:** Manual `workflow_dispatch`, `contents: read`, clean checkout + version consistency + `pip check` + `pip-audit` + Ruff + `verify_versioning.py` + `pytest` + dev/prod Compose + `sahhay-backend:sha-${GITHUB_SHA}` + Trivy `CRITICAL` gate + SBOM upload. Cannot publish or deploy.
- **`.github/workflows/publish-ghcr.yml`:** Manual `workflow_dispatch`, `concurrency: production-ghcr-publish`, `validate` job -> `publish-ghcr` (`needs: validate`, `environment: production`, `packages: write`), lowercase `ghcr.io/${GITHUB_REPOSITORY,,}/sahhay-backend:sha-${GITHUB_SHA}`, OCI labels, UID `10001`/no `.env`, Trivy `CRITICAL` gate, Trivy JSON + CycloneDX SBOM upload, `confirm_publish == 'PUBLISH'` push gate, and `PUBLISHED_DIGEST` output.
- **`.github/workflows/deploy.yml`:** Manual `workflow_dispatch`, `concurrency: production-deploy`, `environment: production`, `contents: read`, pre-flight + `sahhay-backend:sha-${GITHUB_SHA}`, and `confirm_deploy == 'DEPLOY'` gate.

---

## 3. Remote CI, `gh` CLI & `promtool` Status

- **`gh` CLI:** Not installed (`False`); remote GitHub API inspection via public REST API confirmed `GH_ENVIRONMENTS: 0` (`production` Environment missing).
- **`promtool`:** Not installed locally (`False`); `prom/prometheus:v2.55.1` pull failed in non-interactive WSL2 (`docker: error getting credentials`). Rule syntax validated locally via `yaml.safe_load` and `pytest` (`test_prometheus_and_alert_rules_valid_yaml`); `promtool check rules` remains pending on the target Linux host or CI.

---

## 4. Verification Boundary Matrix

| Scope | Status |
| :--- | :--- |
| **Locally verified** | `155` pytest tests, `DR_SUITE_PASS` (`30.015s`), `pip check`, Ruff critical, `verify_versioning.py`, YAML (`9/9`), dev/prod/monitoring Compose, Trivy config (`0` misconfigs), Docker runtime (`UID 10001`, `read_only: true`, `/metrics`, offline MuRIL, MLflow persistence) |
| **Remotely verified (baseline `bb3aaa7` only)** | GitHub Actions Run `50149617730` (`ci.yml` `success`) |
| **Manually configured / Not yet available** | GitHub `production` Environment (`GH_ENVIRONMENTS: 0`), `promtool check rules`, GHCR published image, Ubuntu 24.04 VPS, DNS/Caddy TLS, offsite S3/B2 bucket, alert receiver |
| **Requires explicit authorization** | Any `git add` / `commit` / `push`, GHCR publish, VPS provisioning, offsite upload, or production deploy |
