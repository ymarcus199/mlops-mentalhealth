# Phase 26 — VPS Provisioning & Production Deployment Readiness

**Project:** Sahhay — MLOps Mental Health Support System
**Repository:** `D:\mlops-mentalhealth`
**Branch:** `develop`
**Baseline HEAD:** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **BLOCKED** *(Live production deployment is blocked because no VPS, public domain/DNS, `production` GitHub Environment, or published GHCR image exists yet; all local production configurations, Compose overlays, and tests passed.)*

---

## 1. Baseline Git State

- **Branch & HEAD:** `develop` at `bb3aaa70d933b3798dfc6da5e65df69230913947` (nothing staged, committed, or pushed).
- **Preserved host backups (untracked, excluded from Git):** `mlflow.db.bak.20261217170430` and `mlflow.db.pre_phase7845.bak.20261217170417` (`1,032,192` bytes each).

---

## 2. VPS Infrastructure Requirements (Provider-Neutral)

- **OS:** Ubuntu 24.04 LTS (or 22.04 LTS) x86_64.
- **Runtime:** Docker Engine + Docker Compose v2 plugin.
- **Network / Firewall (UFW):** Allow `22/tcp` (SSH key-only, root login disabled), `80/tcp` (ACME HTTP-01 + redirect), `443/tcp` (HTTPS); block `8000/tcp` externally.
- **Monitoring & Backups:** `/api/health` + `/api/health/ready` + `/var/backups/sahhay` (14-day retention).

---

## 3. Resource Sizing (Grounded in Measured Footprints)

| Component | Measured Size / Limit | Production Provisioning Note |
| :--- | :---: | :--- |
| `mlops-mentalhealth-backend` image | `10.41 GB` extracted (~`4–5 GB` compressed pull) | Needs ~`15–16 GB` during `docker pull`/unpack |
| `hf_cache` (`google/muril-base-cased`) | `1.912 GB` | Pre-seed once, then run `HF_HUB_OFFLINE=1` |
| `muril_calibrated_v2` model dir | `2.46 MB` (`2,583,623` B) | Mounted `:ro` |
| `backend/mlruns` + `mlflow_data` + `sahhay_app_db` | `4.92 MB` + `1.032 MB` + `98.3 kB` | Grows with chat/journal/experiment volume |
| `caddy:2.8-alpine` | ~`45 MB` | `cpus: "0.5"`, `mem_limit: 256m`, `pids_limit: 64` |
| `backend` container limits | `cpus: "2.0"`, `mem_limit: 3g`, `pids_limit: 256` | MuRIL CPU inference + FastAPI |

- **Minimum VPS:** `2 vCPU`, `4 GB RAM`, `40 GB SSD` (supports ~`10–25` concurrent student sessions).
- **Recommended VPS:** `4 vCPU`, `8 GB RAM`, `80 GB NVMe SSD` (comfortable headroom for image updates, 14-day backups, and `50+` concurrent sessions).

---

## 4. Docker Production Audit (`deploy/docker-compose.prod.yml`)

- Inherits from `docker-compose.yml`: non-root `UID 10001` (`sahhay`), `read_only: true` + `tmpfs` (`/tmp`, `/home/sahhay`), `cap_drop: [ALL]`, `no-new-privileges:true`, CPU/RAM/PID limits, healthcheck, persistent volumes (`hf_cache`, `mlflow_data`, `mlflow_artifacts`, `sahhay_app_db`).
- **Hardened in Phase 26:** Added `image: ${SAHHAY_BACKEND_IMAGE:-ghcr.io/ymarcus199/mlops-mentalhealth/sahhay-backend:sha-UNSET}` to `backend` so production Compose never falls back to `:latest` or local `build:`.
- **Network isolation:** `backend` binds strictly to `127.0.0.1:${BACKEND_PORT:-8000}:8000`; no MLflow UI/admin port exposed; `caddy` is the sole public proxy (`80`, `443`) with `NET_BIND_SERVICE` only.

---

## 5. Production Secrets Readiness (`deploy/.env.production.example`)

- `.gitignore` excludes `.env` and `.env.*` (while keeping `!.env.example`), ensuring `.env.production` never enters Git.
- Updated `deploy/.env.production.example` with placeholders only (`SAHHAY_BACKEND_IMAGE` `@sha256:` digest, `DATABASE_URL`, `MLFLOW_TRACKING_URI`, `SAHAAY_MODEL_OUTPUT_DIR`, `HF_HOME`, `HF_HUB_OFFLINE=1`, `BACKUP_DIR`, `BACKUP_RETENTION_DAYS=14`, empty `JWT_SECRET=` & `ENCRYPTION_KEY=` with generator commands).

---

## 6. GHCR Image Dependency

- Production deployment depends on Phase 25's `publish-ghcr.yml` workflow having published an immutable `sha-<40-char>` / `@sha256:<digest>` image, verified against its Trivy report and CycloneDX SBOM artifact.
- Because no GHCR image has been published yet, live VPS pull/verification cannot run.

---

## 7. Caddy & HTTPS Readiness (`deploy/Caddyfile`)

- Verified: `{$SAHHAY_DOMAIN}` automatic HTTPS + HTTP->HTTPS redirect, `max_size 1MB`, `HSTS`, `nosniff`, `DENY`, `Referrer-Policy`, `-Server`, `403` block on `/api/health/diagnostics` & `/health/diagnostics`, `dial_timeout 5s`, `response_header_timeout 30s`, proxy to `backend:8000`.
- Requires DNS `A`/`AAAA` record pointing `<domain>` to the VPS IP and ports `80`/`443` open before certificate issuance.

---

## 8. Deployment Architecture, Backup & Rollback Runbook

1. **Pre-deployment backup:** Run `scripts/backup_sahhay.sh` to snapshot `mann_saathi.db` and `mlflow.db` + artifacts to `/var/backups/sahhay`.
2. **Pull & verify immutable image:** `docker login ghcr.io`, `docker pull "$SAHHAY_BACKEND_IMAGE"`, verify `RepoDigests`, source commit OCI label, and SBOM/Trivy artifact.
3. **Start & verify:** `docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml --env-file deploy/.env.production up -d` -> verify `sahhay-backend` (`healthy`), `sahhay-caddy` (`running`), `/api/health/ready`, MuRIL `HF_HUB_OFFLINE=1` inference, and MLflow/SQLite persistence.
4. **Rollback:** Restore previous `SAHHAY_BACKEND_IMAGE` digest in `.env.production`, run `docker compose ... up -d`, and if needed restore SQLite backups into isolated volumes without rotating `JWT_SECRET` or `ENCRYPTION_KEY`.

---

## 9. Tests Executed and Results

| Check | Scope | Exit Code | Result |
| :--- | :--- | :---: | :--- |
| YAML syntax (`yaml.safe_load`, 7 files) | Local | `0` | `YAML_OK` |
| `pip check` & `ruff check --select E9,F63,F7,F82` | Local | `0` | `PIP_CHECK=0`, `RUFF_CRIT=0` |
| `scripts/verify_versioning.py` | Local | `0` | Datasets, prod model v2, 2 MLflow runs `[OK]` |
| `pytest -q -rs` | Local | `0` | **`149 passed, 2 warnings in 72.25s`** |
| Dev & Prod Compose validation | Local WSL2 | `0` | `COMPOSE_BOTH_OK` |
| Trivy config scan (`CRITICAL,HIGH`) | Local WSL2 | `0` | `TRIVY_CFG_OK` (`0` misconfigurations) |
| Live VPS, Caddy TLS, GHCR pull | Production VPS | — | **Not executed** (no VPS/domain/GHCR image) |

---

## 10. Changed Files (20-File Uncommitted Allowlist)

- **Modified (11):** `.github/workflows/ci.yml`, `.github/workflows/deploy.yml`, `.github/workflows/publish-ghcr.yml`, `.github/workflows/release-validate.yml`, `backend/app/main.py`, `backend/app/security.py`, `backend/pyproject.toml`, `backend/requirements.txt`, `deploy/.env.production.example`, `deploy/docker-compose.prod.yml`, `docker-compose.yml`
- **Untracked approved (9):** `backend/tests/test_security_remediation.py`, `docs/PHASE19_REMOTE_CI_VERIFICATION.md`, `docs/PHASE20_SECURITY_AUDIT.md`, `docs/PHASE21_SECURITY_REMEDIATION.md`, `docs/PHASE22_FINAL_SECURITY_RUNTIME_AUDIT.md`, `docs/PHASE23_CONTAINER_SUPPLY_CHAIN_AUDIT.md`, `docs/PHASE24_GITHUB_PRODUCTION_ENVIRONMENT_AUDIT.md`, `docs/PHASE25_GHCR_PUBLISHING_IMMUTABLE_IMAGE_AUDIT.md`, `docs/PHASE26_VPS_PRODUCTION_DEPLOYMENT_READINESS.md`

---

## 11. External Blockers & Manual Steps Required

1. No VPS provisioned (`Ubuntu LTS + Docker Engine + UFW`).
2. No domain / DNS `A`/`AAAA` record configured.
3. GitHub `production` Environment (`GH_ENVS: 0`) not yet configured.
4. Phases 21–26 changes not yet committed/pushed, and no immutable GHCR image published yet.

---

## 12. Final Recommendation

**`BLOCKED`** for live VPS deployment until (1) the 20-file allowlist is authorized for commit/push and passes remote CI, (2) `production` Environment reviewers are configured and `publish-ghcr.yml` publishes an immutable `@sha256:` image, and (3) a target VPS + DNS domain are provisioned and authorized for deployment.
