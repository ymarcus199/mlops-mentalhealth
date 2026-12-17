# Sahhay Backup & Disaster Recovery Guide

## 1. Data Inventory & Storage Classification

| Component | Location | Size (Baseline) | Classification |
| :--- | :--- | :---: | :--- |
| Application DB (`mann_saathi.db`) | Docker volume `mlops-mentalhealth_sahhay_app_db` (`/app/data_db`) | `104.0K` | **Critical** (Fernet-encrypted student records) |
| MLflow DB (`mlflow.db`) | Docker volume `mlops-mentalhealth_mlflow_data` (`/app/mlflow_data`) | `1012.0K` | **Critical** (experiment/run metadata) |
| MLflow Container Artifacts | Docker volume `mlops-mentalhealth_mlflow_artifacts` (`/app/mlruns`) | `56.0K` | **Critical** (new container run artifacts) |
| Historical MLflow Artifacts | Host `backend/mlruns` (`/app/backend/mlruns:ro`) | `5.0M` | **Critical** (Phase 3 Windows runs) |
| Production MuRIL Model | Host `backend/models/muril_calibrated_v2` (`/app/models/muril_calibrated_v2:ro`) | `2.5M` | **Critical** (tracked in Git + SHA-256 verified) |
| Hugging Face Cache | Docker volume `mlops-mentalhealth_hf_cache` (`/app/.cache/huggingface`) | `1.8G` | **Reproducible** (`google/muril-base-cased`; optional `--include-hf-cache`) |
| Persistent Secrets (`.env`) | Host `D:\mlops-mentalhealth\.env` (NTFS ACL restricted, gitignored) | `160 B` | **Recovery-Critical** (managed separately; never in unencrypted manifests) |

## 2. Backup Scripts & Commands
- **Create backup (outside Git repo, default `/mnt/d/SahhayBackups/<tier>/sahhay_backup_<UTC>`):**
  ```bash
  bash scripts/backup_sahhay.sh                    # Daily backup (SQLite Online Backup API + artifacts + model)
  bash scripts/backup_sahhay.sh --tier weekly      # Weekly tier
  bash scripts/backup_sahhay.sh --include-hf-cache # Optional 1.8 GB HF cache inclusion
  ```
- **Verify backup (`manifest.json`, `SHA256SUMS`, `PRAGMA integrity_check`, tarballs, model SHA-256):**
  ```bash
  bash scripts/verify_sahhay_backup.sh /mnt/d/SahhayBackups/daily/sahhay_backup_<UTC>
  ```

## 3. Retention, Confidentiality & Scheduling
- **Initial Retention Policy (Pruning Disabled by Default):** `daily: 7`, `weekly: 4`, `monthly: 3`. Cleanup only runs when `--prune` is explicitly passed and never deletes the only remaining backup or original data.
- **Confidentiality & Key Loss Warning:** `backup_sahhay.sh` never copies `.env`, `JWT_SECRET`, or `ENCRYPTION_KEY` into backup archives or manifests. Back up `.env` separately in an encrypted password manager or offline encrypted vault — **losing `ENCRYPTION_KEY` makes existing Fernet-encrypted `chat_messages`, `journal_entries`, `mood_logs`, and `nutrition_logs` permanently undecryptable**.
- **Same-Disk Limitation:** Storing backups on `D:\SahhayBackups` protects against accidental deletion, DB corruption, container failure, and bad upgrades, **not** physical `D:` disk failure. Periodically copy verified backups + encrypted `.env` to a separate drive or off-site encrypted storage.
- **Scheduling (Not Auto-Enabled):** After independent verification, schedule `wsl -d Ubuntu -- bash -c "cd /mnt/d/mlops-mentalhealth && bash scripts/backup_sahhay.sh"` via **Windows Task Scheduler** (or WSL2 `cron`) and monitor exit codes + `SHA256SUMS` verification logs.

## 4. Proposed Recovery Targets (RPO / RTO)
- **Backup Frequency vs. RPO vs. RTO:** *Backup frequency* is how often snapshots run; *RPO (Recovery Point Objective)* is the maximum tolerable data loss window; *RTO (Recovery Time Objective)* is the maximum acceptable time to restore service.
- **Proposed Targets (Pending Full Production Restore Drill):**
  - Application DB (`sahhay_app_db`) RPO: **24 hours**
  - MLflow DB (`mlflow_data`) & Artifacts (`mlflow_artifacts`) RPO: **24 hours**
  - Application Recovery RTO: **4 hours**

## 5. Restore Procedures (Never Delete Volumes Routinely)
1. **Database Restore (`sahhay_app_db` / `mlflow_data`):** Run `docker compose stop backend`, verify backup via `verify_sahhay_backup.sh`, copy verified `.db` into the target named volume with `10001:10001` ownership (`0640`), verify `PRAGMA integrity_check == ok`, then run `docker compose start backend`.
2. **Artifact / Model Restore:** Extract `historical_mlruns.tar.gz` or `muril_calibrated_v2.tar.gz` on host (or `mlflow_artifacts.tar.gz` into `mlops-mentalhealth_mlflow_artifacts`), verify SHA-256 checksums.
3. **Image Rebuild / Container Recreation:** `docker compose build backend` / `docker compose up -d --force-recreate backend` (preserves all named volumes).
