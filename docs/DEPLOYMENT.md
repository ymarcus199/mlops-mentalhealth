# Sahhay Deployment Guide (Phase 7)

## 1. Deployment Architecture & Platform Evaluation
- **Recommended Target:** **Docker Compose on a Docker-enabled Linux VM (or single-node container host behind an HTTPS reverse proxy such as Nginx/Caddy)**.
- **Why Suitable:**
  - `MuRIL-MLPClassifier` loads `google/muril-base-cased` (~1.5–2 GB RAM footprint at runtime; recommend **2+ vCPU, 4 GB RAM, 15 GB disk**).
  - Persistent named volumes (`sahhay_app_db`, `hf_cache`, `mlflow_data`, `mlflow_artifacts`) and read-only binds (`./backend/models/muril_calibrated_v2:ro`, `./backend/mlruns:ro`) map directly onto Docker Compose without requiring Kubernetes or paid managed ML services.
  - Zero cloud spend or external account lock-in until an approved hosting target is selected.

## 2. Required Environment Variables & Secret Hygiene (Names Only)
- **Required in `ENVIRONMENT=production`:** `ENVIRONMENT`, `JWT_SECRET`, `ENCRYPTION_KEY`, `CORS_ORIGINS` (startup raises `ValueError` if `JWT_SECRET` or `ENCRYPTION_KEY` is empty in production; in `development`, empty values auto-generate ephemeral in-memory keys that invalidate JWTs and Fernet ciphertext across container recreation).
- **HTTPS & CORS in Production:** Terminate TLS at an HTTPS reverse proxy (Nginx/Caddy) and restrict `CORS_ORIGINS` to exact HTTPS frontend origins.
- **Secret Storage:** Store secrets in repository-root `.env` (excluded by `.gitignore` and `backend/.dockerignore`, injected via Compose `env_file:`, never baked into `/app/.env` or image layers). On Windows NTFS, restrict `.env` ACLs to your user, `SYSTEM`, and `Administrators` (`icacls /inheritance:r`).
- **Runtime & Storage:** `BACKEND_PORT`, `LOG_LEVEL`, `DATABASE_URL`, `RATE_LIMIT_CHAT`, `RATE_LIMIT_AUTH`, `SAHAAY_MODEL_OUTPUT_DIR`, `HF_HOME`, `HF_HUB_OFFLINE`
- **Optional AI / MLflow:** `GEMINI_API_KEY`, `GEMINI_MODEL`, `MLFLOW_TRACKING_URI`, `MLFLOW_EXPERIMENT_NAME`, `MLFLOW_DEFAULT_ARTIFACT_ROOT`

## 3. Storage Architecture (Non-Interchangeable Locations)
1. **Host-side `backend/mlruns` (`/app/backend/mlruns:ro`):** Read-only historical Windows Phase 3 artifacts (`aaea9f1104514937b2728cf303fce30e`, `9dfdc209ee3343129c6f2e22c72a0751`). Preserved unmodified; not writable by the container.
2. **Docker volume `mlflow_data` (`/app/mlflow_data`):** Persistent MLflow SQLite store (`mlflow.db` + WAL/journal files) seeded non-destructively from host `mlflow.db` via `scripts/migrate_mlflow_volume.sh`.
3. **Docker volume `mlflow_artifacts` (`/app/mlruns`):** Writable Linux-compatible artifact storage for new container-based MLflow runs (`MLFLOW_DEFAULT_ARTIFACT_ROOT=file:///app/mlruns`).
4. **Docker volume `sahhay_app_db` (`/app/data_db`):** Persistent application SQLite database (`mann_saathi.db`).
5. **Docker volume `hf_cache` (`/app/.cache/huggingface`):** Persistent Hugging Face cache for `google/muril-base-cased`.
6. **Container Runtime & Hardening:** Non-root UID/GID `10001` (`sahhay`), `stop_grace_period: 30s`, `security_opt: ["no-new-privileges:true"]`, `cap_drop: ["ALL"]`, `cpus: "2.0"`, `mem_limit: 3g`, `pids_limit: 256`, localhost-only port binding `127.0.0.1:${BACKEND_PORT:-8000}:8000` (for local Vite proxy / reverse-proxy termination), `HEALTHCHECK` on `http://127.0.0.1:8000/api/health`, `MuRIL-MLPClassifier` warm & offline inference.

## 4. Backup, Recovery & Rollback
- **Database Backup:** Snapshot `mlflow_data` (`mlflow.db`) and `sahhay_app_db` (`mann_saathi.db`) using SQLite's online backup API (`sqlite3.backup`) while the backend is stopped or read-only. Never delete named volumes as a routine recovery step.
- **Restoring a Database vs. Artifact Directory:**
  - *Database restore:* Stop `backend`, restore the verified SQLite backup into `mlflow_data` or `sahhay_app_db` with `10001:10001` ownership and `PRAGMA integrity_check == ok`, then start `backend`.
  - *Historical artifact recovery:* Restore `backend/mlruns/` on the host and verify SHA-256 checksums; `mlflow_artifacts` (`/app/mlruns`) is restored independently for container runs.
  - *Model cache recovery:* If `hf_cache` is empty, `google/muril-base-cased` re-downloads on first startup (or pre-seed `hf_cache` before setting `HF_HUB_OFFLINE=1`).
- **Image Rebuild vs. Container Recreation:**
  - *Rebuild image:* `docker compose build backend` (updates code/dependencies; leaves named volumes intact).
  - *Recreate container:* `docker compose up -d --force-recreate backend` (replaces container instance; preserves `sahhay_app_db`, `mlflow_data`, `mlflow_artifacts`, `hf_cache`).
- **JWT & Encryption Key Recovery:** Keep `.env` backed up securely offline. Replacing `JWT_SECRET` invalidates active JWTs (`401`); replacing `ENCRYPTION_KEY` makes previously Fernet-encrypted database fields undecryptable.
- **Rollback:** Check out the previous verified Git commit (`git checkout <commit-sha>`), verify hashes with `verify_versioning.py`, and run `docker compose up -d --build backend`.
- **Controlled CI Gate:** [.github/workflows/deploy.yml](file:///d:/mlops-mentalhealth/.github/workflows/deploy.yml) requires manual `workflow_dispatch` + `environment: production` approval and performs pre-flight + image build checks without auto-deploying.

## 5. Phase 7.8 Runtime Verification Procedure (Verified)
1. **Migrate host `mlflow.db` into `mlflow_data`:** `bash scripts/migrate_mlflow_volume.sh`
2. **Run end-to-end Docker runtime verification:** `bash scripts/verify_docker_runtime.sh`
   - Verifies UID `10001`, no `/app/.env`, `/api/health`, warm & `HF_HUB_OFFLINE=1` `MuRIL-MLPClassifier` inference, guest auth, chat persistence, MLflow smoke run + artifact, `stop_grace_period: 30s` (`ExitCode=0`, `OOMKilled=false`), `--force-recreate` volume/JWT/encryption/MLflow persistence, 6 historical artifact SHA-256s, and privacy log scan.
> **Note:** Never run `docker compose down -v` or `docker volume prune` during verification or recovery.

## 6. Monitoring & Backup References (Phase 8D–8E)
- **Monitoring & Probes:** See [MONITORING.md](file:///d:/mlops-mentalhealth/docs/MONITORING.md) (`/api/health`, `/api/health/live`, `/api/health/ready`, `/api/health/diagnostics`).
- **Backup & Disaster Recovery:** See [BACKUP_AND_RECOVERY.md](file:///d:/mlops-mentalhealth/docs/BACKUP_AND_RECOVERY.md) (`scripts/backup_sahhay.sh`, `scripts/verify_sahhay_backup.sh`).
