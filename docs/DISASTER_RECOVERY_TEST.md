# Sahhay Disaster Recovery Simulation & Validation Report (Phase 8F)

## 1. Recovery Architecture & Dependencies
- **Verified Backup Source:** `/mnt/d/SahhayBackups/daily/sahhay_backup_20261217T185326Z` (`8.2M`)
- **Required Components:**
  - `databases/mann_saathi.db` (`98,304` B) + `databases/mlflow.db` (`1,032,192` B)
  - `archives/mlflow_artifacts.tar.gz` (`406` B)
  - `archives/historical_mlruns.tar.gz` (`4,950,341` B)
  - `archives/muril_calibrated_v2.tar.gz` (`2,475,471` B)
  - Separately protected `.env` containing `JWT_SECRET` and `ENCRYPTION_KEY` (required to validate existing JWTs and decrypt Fernet `gAAAAA...` database fields)
  - `hf_cache` (or internet access to `huggingface.co` on first boot if `hf_cache` is rebuilt from scratch)

## 2. Measured Recovery Durations & RPO/RTO Assessment
- **Database Restore (`mann_saathi.db` + `mlflow.db`):** `133 ms`
- **Artifact Extraction (`mlflow_artifacts` + `historical_mlruns`):** `259 ms`
- **Model Restoration (`muril_calibrated_v2`):** `132 ms`
- **Total Data & Artifact Recovery Time:** `671 ms` (`0.67 s`; full isolated container startup + readiness took ~`15 s`)
- **RTO Assessment:** Measured recovery (~`< 1 minute` locally, well under **4-hour RTO**).
- **RPO Assessment:** **24-hour RPO** is supported *once* a daily scheduled backup job (Windows Task Scheduler / WSL2 `cron`) is enabled; while manual, RPO equals time since last manual run.

## 3. Tested Failure Scenarios (Isolated Copies Only)
All 6 simulated failures were detected and rejected (non-zero exit) by `scripts/verify_sahhay_backup.sh`:
1. `missing_app_db`
2. `corrupt_app_db`
3. `missing_mlflow_artifact`
4. `missing_model`
5. `invalid_checksum`
6. `incomplete_manifest`

## 4. Manual Recovery Commands (Summary)
1. Verify backup integrity: `bash scripts/verify_sahhay_backup.sh <backup_dir>`
2. Stop backend: `docker compose stop backend`
3. Restore `mann_saathi.db` and `mlflow.db` into their named volumes with `10001:10001` ownership (`0640`) and verify `PRAGMA integrity_check == ok`.
4. Extract `historical_mlruns.tar.gz` / `muril_calibrated_v2.tar.gz` / `mlflow_artifacts.tar.gz` if host or artifact volumes were lost, ensure `.env` is restored, and run `docker compose up -d backend`.
