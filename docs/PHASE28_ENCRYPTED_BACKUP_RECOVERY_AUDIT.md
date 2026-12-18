# Phase 28 — Encrypted Offsite Backups & Automated Backup Readiness

**Project:** Sahhay — MLOps Mental Health Support System
**Repository:** `D:\mlops-mentalhealth`
**Branch:** `develop`
**Baseline HEAD:** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **PASS WITH WARNINGS** *(Local AES-256-GCM encrypted backup, SQLite Online Backup snapshots, manifest/SHA-256 verification, corruption rejection, and isolated restore passed; live offsite object-storage upload remains **BLOCKED** pending external bucket credentials and VPS scheduling.)*

---

## 1. Existing Backup Audit

- **Existing scripts (`scripts/backup_sahhay.sh`, `scripts/verify_sahhay_backup.sh`):** Use SQLite Online Backup API (`src.backup(dst)`) + `PRAGMA integrity_check` from named Docker volumes, tarballing `mlflow_artifacts`, `backend/mlruns`, and `muril_calibrated_v2`.
- **Existing external directory (`D:\SahhayBackups`):** Preserved untouched (`sahhay_backup_20261217T185326Z` complete unencrypted backup; `sahhay_backup_20261217T185313Z` partial early snapshot).
- **Preserved repo-root backups (untracked):** `mlflow.db.bak.20261217170430` and `mlflow.db.pre_phase7845.bak.20261217170417` (`1,032,192` bytes each).
- **Gaps identified & closed in Phase 28:** Added AES-256-GCM authenticated encryption, extended `manifest.json` metadata, config/versioning bundle inclusion, isolated restore verification CLI (`backend/scripts/encrypted_backup.py`), offsite config template (`deploy/backup/offsite.env.example`), and Prometheus backup metrics/alerts.

---

## 2. Protected Data Inventory

- Application SQLite DB (`mann_saathi.db`, Fernet-encrypted student chat/journal/mood/nutrition records)
- MLflow SQLite DB (`mlflow.db`) + `mlruns/` historical artifacts + `mlflow_artifacts` volume
- Production MuRIL model (`backend/models/muril_calibrated_v2/muril_classifier.joblib` + `model_metadata.json`)
- Deployment, monitoring & reproducibility configs (`docker-compose.yml`, `deploy/docker-compose.prod.yml`, `deploy/Caddyfile`, `deploy/.env.production.example`, `deploy/monitoring/*.yml`, `backend/requirements*.txt`, `backend/data/dataset_manifest.json`)

---

## 3. 4-Layer Backup Architecture

1. **Layer 1 — Consistent Local Snapshot:** SQLite Online Backup API + tar staging.
2. **Layer 2 — Authenticated Encryption:** `AES-256-GCM` (`backend/scripts/encrypted_backup.py`) producing `backup.tar.gz.enc` + `manifest.json` (zero keys/secrets).
3. **Layer 3 — Offsite Sync (Prepared):** Provider-neutral S3-compatible / Backblaze B2 template (`deploy/backup/offsite.env.example`, placeholders only).
4. **Layer 4 — Isolated Recovery Verification:** `verify_and_restore_backup` validates archive SHA-256, AES-GCM tag, per-file SHA-256s, and SQLite `PRAGMA integrity_check` into an empty isolated directory.

---

## 4. SQLite Consistency & MLflow / Model Backup

- `_sqlite_consistent_snapshot` opens source DBs read-only (`mode=ro`, URI) and calls `sqlite3.Connection.backup()`, handling WAL state safely without modifying source DBs, followed by `PRAGMA integrity_check`.
- Historical `mlruns/` and `mlflow.db` records (including historical Windows `file:` URIs) are preserved verbatim without rewriting.
- Restored `muril_classifier.joblib` is verified against its exact source SHA-256 and `joblib.load()` compatibility.

---

## 5. Encryption & Key Recovery Design

- **Algorithm:** `AES-256-GCM` (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`) with unique 96-bit `os.urandom(12)` nonce per archive and AAD `backup_id|backup_format_version`.
- **Key rotation & separation:** `SAHHAY_BACKUP_KEY_ID` recorded in `manifest.json` (never the key itself); `SAHHAY_BACKUP_KEY_B64` stored out-of-band (password manager / offline vault), never in Git or alongside `.enc` archives.
- **Key recovery:** Tested via `test_encrypted_backup_recovery.py` (provision `SAHHAY_BACKUP_KEY_B64` on recovery host -> run `encrypted_backup.py restore` into clean target -> verify SHA-256 & SQLite integrity).

---

## 6. Offsite Storage Comparison

| Option | Encryption & Immutability | Versioning & Lock | Notes |
| :--- | :--- | :--- | :--- |
| **Backblaze B2 (S3-compatible)** | Client-side AES-256-GCM + B2 SSE + Object Lock | Bucket versioning + WORM Object Lock | Simple S3 API (`rclone` / AWS CLI); no pricing invented here |
| **AWS S3 / S3-compatible** | Client-side AES-256-GCM + SSE-S3/KMS + Object Lock | Versioning + Governance/Compliance Lock | Broad ecosystem & lifecycle tiers |

*(No external storage account or upload was connected or executed.)*

---

## 7. Scheduling, Retention & RPO/RTO Proposal

- **Proposed schedule & retention defaults:** Daily DB/MLflow backups (`14` daily), weekly full snapshots (`8` weekly), monthly checkpoints (`6` monthly), plus on-change model/config backups. Existing `D:\SahhayBackups` and `mlflow.db.*.bak.*` files are never auto-deleted.
- **Proposed RPO / RTO:** **RPO `<= 24 hours`** (daily encrypted offsite sync); **RTO `~15–30 minutes`** on a pre-provisioned Ubuntu/Docker VPS (pull immutable GHCR image + restore encrypted bundle + restore `.env.production` from offline vault).

---

## 8. Restore & Monitoring Verification Results

- **Backup & restore tests (`backend/tests/test_encrypted_backup_recovery.py`):**
  - Verified WAL-mode app DB, MLflow DB, `mlruns` artifacts, and real `muril_classifier.joblib` (SHA-256 + `joblib.load`) encrypted backup and isolated restore.
  - Verified rejection of corrupted `.enc` payload (`SHA-256 mismatch`), wrong key (`authentication failed`), and non-empty restore target (`FileExistsError`).
  - Verified `/metrics` backup gauges (`sahhay_last_backup_timestamp_seconds`, `sahhay_backup_success`, `sahhay_backup_duration_seconds`, `sahhay_backup_size_bytes`, `sahhay_backup_verified`, `sahhay_offsite_sync_status`, `sahhay_backup_age_seconds`) without leaking file paths or keys.
- **Automated suite & runtime checks:**
  - YAML syntax (`9/9` files): `YAML_OK` (`exit 0`)
  - `pip check` & `ruff check --select E9,F63,F7,F82`: `PIP_CHECK=0`, `RUFF_CRIT=0`
  - `scripts/verify_versioning.py`: `VERIFY_VER=0`
  - `pytest -q -rs`: **`155 passed, 2 warnings in 71.56s`** (`PYTEST_RC=0`)
  - `trivy config` (`CRITICAL,HIGH`): `TRIVY_CFG_OK` (`0` misconfigurations)
  - `scripts/verify_docker_runtime.sh`: `MLFLOW_RECREATE_PERSIST_OK: 7ea7f4788bf242488d56e7515d11f537 hist_files_verified= 6`, `PRIVACY_CHECK=PASS`.

---

## 9. Exact Changed Files & Remaining Blockers

- **Added in Phase 28:** `backend/scripts/encrypted_backup.py`, `backend/tests/test_encrypted_backup_recovery.py`, `deploy/backup/offsite.env.example`, `docs/PHASE28_ENCRYPTED_BACKUP_RECOVERY_AUDIT.md`
- **Modified in Phase 28:** `backend/app/metrics.py`, `deploy/monitoring/alerts.yml`, `backend/tests/test_monitoring_metrics.py`
- **Remaining external blockers:** No offsite object-storage bucket/credentials provisioned; no live VPS cron/systemd timer active.
- **Final Recommendation:** **`PASS WITH WARNINGS`** — Local encrypted backup, integrity verification, and isolated restore are production-ready; enable offsite sync only after provisioning a target bucket and authorizing `offsite.env`.
