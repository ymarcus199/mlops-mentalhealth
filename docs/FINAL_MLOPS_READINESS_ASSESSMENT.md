# Final MLOps Readiness Assessment — Sahhay

**Final Decision:** **MLOPS IMPLEMENTATION COMPLETE WITH WARNINGS**

## 1. Executive Summary
Sahhay's core MLOps pipeline — dataset/model versioning, MLflow experiment tracking, Docker containerization & security hardening, health/readiness monitoring, CI/CD workflows, and backup/disaster recovery scripts — is implemented and verified locally (plus GitHub Actions Run `50136380847` for commit `5a618ec`). However, public production deployment is **not** yet operational because VPS provisioning, DNS/TLS certificate issuance, GitHub `production` environment protection, remote execution of Phase 13–15 workflow edits, GHCR publishing, off-site encrypted backup storage, and automated daily backup scheduling remain pending.

## 2. Implemented MLOps Architecture
```mermaid
flowchart LR
    Train["train_muril_calibrated.py\n(frozen MuRIL + MLPClassifier)"] -->|logs params/metrics/artifacts| MLflowDB[("mlflow.db / mlflow_data")]
    Train -->|optional --register-model| MLflowReg["MLflow Model Registry\n(candidate alias)"]
    Train -->|saves immutable v2| ModelArtifact["muril_calibrated_v2\n(SHA-256 verified)"]
    Git["GitHub develop (5a618ec)\n+ Phase 13-16 local edits"] --> CI["ci.yml (pytest, Ruff, pip-audit,\nCompose, Docker build)"]
    ModelArtifact -->|":ro mount"| Backend["sahhay-backend\n(UID 10001, 127.0.0.1:8000)"]
    Backend -->|":rw"| AppDB[("sahhay_app_db\nFernet encrypted")]
    Backend -->|":rw"| MLflowDB
    Backend -->|":rw"| MLflowArt[("mlflow_artifacts\n/app/mlruns")]
    Backend -->|":ro"| HistArt[("backend/mlruns\n/app/backend/mlruns")]
    Backend -->|"backup_sahhay.sh\n(manual)"| LocalBak["/mnt/d/SahhayBackups\n(verified via SHA256SUMS)"]
```

## 3. Phase 10–16 Evidence Summary
- **Phase 10 (`5a618ec`):** Committed/pushed 22 files; GitHub Actions Run `50136380847` (`backend-ci` + `docker-build-verify`) completed with `success`.
- **Phase 11–12:** Prepared `deploy/docker-compose.prod.yml`, `deploy/Caddyfile`, `deploy/.env.production.example`; fixed `./deploy/Caddyfile` path; local `caddy:2.8-alpine` image not cached (`caddy validate` pending target host).
- **Phase 13:** Resolved `mlruns` vs `backend/mlruns` discrepancy; added `git_commit`, `model_artifact_sha256`, `--register-model` (`candidate` alias) in `train_muril_calibrated.py` and `tests/test_mlflow_lifecycle.py` (`1 passed`).
- **Phase 14:** Hardened `caddy` capabilities; verified all 16 Docker audit checks (`TEST_1`–`TEST_16`, `10.4GB` image, `ExitCode=0`, `PRIVACY_SCAN=PASS`).
- **Phase 15:** Added YAML validation + prod Compose validation to `ci.yml`, `confirm_deploy` gate to `deploy.yml`, and `publish-ghcr.yml` (`142 passed` in `pytest`, missing-`CORS_ORIGINS` failure path verified).
- **Phase 16:** End-to-end integration verified (`MURIL_SEQ_OK`, `ISOLATED_MLFLOW_LIFECYCLE_OK=0`, `POST_RESTART_MLFLOW_AND_HIST_OK: 6`, 4 isolated failure paths, `142 passed` in `pytest`).

## 4. Final MLOps Scorecard

| Component | Implementation Status | Verification Status | Remaining Work |
| :--- | :--- | :--- | :--- |
| **MLflow** | COMPLETE WITH WARNINGS | COMPLETE WITH WARNINGS | Historical Phase 3 runs retain Windows `file:D:/...` URIs (files verified at `/app/backend/mlruns:ro`). |
| **Model tracking and versioning** | COMPLETE | COMPLETE | Commit/push Phase 13 `train_muril_calibrated.py` enhancements. |
| **Model registry** | COMPLETE WITH WARNINGS | PARTIALLY COMPLETE | Verified in isolated `tmp_path` test; live `mlflow.db` registry has `0` entries (`model_registry.json` tracks `v2`). |
| **Docker** | COMPLETE WITH WARNINGS | COMPLETE WITH WARNINGS | `10.4GB` image size; `caddy:2.8-alpine` not cached/validated locally. |
| **Backend API** | COMPLETE | COMPLETE | None for core API; `/api/health/diagnostics` restricted via Caddy in prod overlay. |
| **MuRIL inference** | COMPLETE | COMPLETE | None (`load_ms=15404.0`, warm `189.74 ms`, `HF_HUB_OFFLINE=1` verified). |
| **Monitoring** | COMPLETE WITH WARNINGS | COMPLETE | Process-local counters reset on restart; host disk/proxy alerting pending target VPS. |
| **Privacy and security** | COMPLETE WITH WARNINGS | COMPLETE WITH WARNINGS | Unpatched `ecdsa==0.19.2` (`PYSEC-2026-1325`) & `python-jose==3.5.0` (`PYSEC-2026-4298`) mitigated by `HS256`; `PRIVACY_SCAN=PASS`. |
| **CI** | COMPLETE WITH WARNINGS | PARTIALLY COMPLETE | `5a618ec` passed remotely (`50136380847`); Phase 15 `ci.yml` edits verified locally only. |
| **CD** | COMPLETE WITH WARNINGS | NOT VERIFIED | `deploy.yml` / `release-validate.yml` are `workflow_dispatch`-only; never executed remotely; `production` env unconfigured. |
| **GHCR** | COMPLETE WITH WARNINGS | NOT VERIFIED | `publish-ghcr.yml` created; never executed remotely (`NOT RUN`). |
| **Backup and recovery** | COMPLETE WITH WARNINGS | COMPLETE WITH WARNINGS | Manual backup & isolated DR verified (`671 ms`); daily cron, monitoring, and off-site encrypted storage pending. |
| **Production deployment** | PARTIALLY COMPLETE | NOT VERIFIED | No VPS/domain provisioned, no TLS cert issued, no live production deployment executed. |

## 5. Readiness Assessments (MLflow, Docker, CI/CD, Model, Security, Backup/DR)
- **MLflow Readiness:** SQLite tracking (`sqlite:///mlflow.db` / `sqlite:////app/mlflow_data/mlflow.db`), `train_muril_calibrated.py` logging, and `test_mlflow_lifecycle.py` are complete; historical Windows URIs remain read-only without rewriting `mlflow.db`.
- **Docker Readiness:** Dev (`127.0.0.1:8000`, UID `10001`, `cap_drop: ALL`, `no-new-privileges:true`, `3g` RAM, `2.0` CPU, `256` PIDs, `stop_grace_period: 30s`) and prod overlay (`deploy/docker-compose.prod.yml`) validated; live Caddy TLS awaits target host.
- **CI/CD Readiness:**
  - *Implemented & remotely verified:* `ci.yml` on `5a618ec` (Run `50136380847`).
  - *Implemented & locally verified:* Phase 15 `ci.yml` YAML + prod Compose checks, `pytest` (`142 passed`), `ruff`, `pip check`, `verify_versioning.py`.
  - *Implemented, not yet executed remotely:* Phase 15 `ci.yml` edits, `deploy.yml`, `release-validate.yml`, `publish-ghcr.yml`.
  - *Pending:* GitHub `production` environment reviewers/protection.
- **Model & Backend Readiness:** `muril_classifier.joblib` (`d43bf72b...`) loads offline (`HF_HUB_OFFLINE=1`), falls back transparently to `rule-based` if missing (verified), and enforces JWT + Fernet encryption (not clinical diagnoses).
- **Monitoring & Security:** `/api/health`, `/api/health/live`, `/api/health/ready`, `/api/health/diagnostics` (blocked with `403` in `Caddyfile`), `X-Request-ID`, `.env` NTFS ACLs (`Administrators`, `SYSTEM`, `MARCUS`), `ecdsa`/`python-jose` advisories documented (`HS256` mitigation).
- **Backup & DR Readiness:** `scripts/backup_sahhay.sh` + `scripts/verify_sahhay_backup.sh` verified; isolated DR restore took `671 ms` (~`15 s` container ready). **24-hour RPO is NOT operational until automated daily scheduling + monitoring are active; 4-hour RTO is a proposed target demonstrated in an isolated exercise, not a universal guarantee.** 6 pre-`.env` synthetic messages remain undecryptable by the current key.

## 6. Critical Risks & Exact Prerequisites Before Deployment
- **Critical Risks:** No off-site encrypted backup yet (single-disk `D:\` risk); unpatched upstream `ecdsa`/`python-jose` advisories; no live VPS/TLS/environment protection configured yet.
- **Exact Prerequisites & Recommended Order:**
  1. Commit and push Phase 13–17 changes on `develop` (excluding `mlflow.db.*.bak.*`, `.env`, `mlflow.db`) and verify GitHub Actions remotely.
  2. Configure GitHub **Settings → Environments → `production`** with required reviewers.
  3. Test `release-validate.yml` and `publish-ghcr.yml` (`confirm_publish=PUBLISH`) via `workflow_dispatch`.
  4. Provision Ubuntu LTS VPS (`2–4 vCPU`, `4–8 GB RAM`, `25–40 GB SSD`), DNS, firewall (`22`/`80`/`443` only), and `0600` `.env`.
  5. Deploy with `deploy/docker-compose.prod.yml` + `deploy/Caddyfile`, verify HTTPS `/api/health/ready` and `403` on `/api/health/diagnostics`, and enable daily `backup_sahhay.sh` cron + off-site encrypted backup sync.
