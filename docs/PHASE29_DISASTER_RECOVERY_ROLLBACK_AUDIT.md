# Phase 29 — Disaster Recovery, Restore & Rollback Validation

**Project:** Sahhay — MLOps Mental Health Support System
**Repository:** `D:\mlops-mentalhealth`
**Branch:** `develop`
**Baseline HEAD:** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **PASS WITH WARNINGS** *(All isolated DR scenarios, corruption/key-rotation tests, rollback config checks, `155` pytest tests, and Docker runtime checks passed; offsite object-storage DR, live VPS recovery, and `promtool` CLI rule compilation remain **BLOCKED**/unexecuted due to missing VPS, offsite bucket, and non-interactive WSL2 Docker pull credentials.)*

---

## 1. Executive Summary

Implemented reusable isolated disaster recovery automation under `scripts/dr/` and validated end-to-end recovery of synthetic WAL-mode SQLite databases, host MLflow SQLite + historical artifacts, production MuRIL model (`MuRIL-MLPClassifier`, SHA-256 `d43bf72b2fc3...`), AES-256-GCM key rotation, archive corruption rejection, and production rollback configurations in `64.984s` total isolated execution time (`DR_RC=0`).

---

## 2. Repository and Git State

- **Branch & HEAD:** `develop` at `bb3aaa70d933b3798dfc6da5e65df69230913947` (nothing staged, committed, or pushed).
- **Preserved backups (untouched):**
  - `mlflow.db.bak.20261217170430` (`1B2018CAFCB0407B6F44AAAD433C84614290F204F6C22D9AC4A1BE37D4C40D45`)
  - `mlflow.db.pre_phase7845.bak.20261217170417` (`1B2018CAFCB0407B6F44AAAD433C84614290F204F6C22D9AC4A1BE37D4C40D45`)
  - `D:\SahhayBackups` (`sahhay_backup_20261217T185326Z` and `sahhay_backup_20261217T185313Z`)

---

## 3. Recovery Inventory & Scenario Matrix

| Scenario / Component | Status | Evidence / Notes |
| :--- | :---: | :--- |
| **Scenario A — App SQLite DB recovery** | **PASS** | `test_database_restore.py` (`0.631s`): WAL snapshot restored, `PRAGMA integrity_check == ok`, records verified |
| **Scenario B — MLflow DB & artifact recovery** | **PASS** | `test_mlflow_restore.py` (`2.825s`): `2` runs, `2` Windows `file:` URIs identified, `2` artifact dirs resolved |
| **Scenario C — MuRIL model recovery** | **PASS** | `test_model_restore.py` (`49.554s`): SHA-256 `d43bf72b2fc3...` matched, `_MuRILCalibratedPredictor` loaded |
| **Scenario D — Encryption-key rotation & recovery** | **PASS** | `test_database_restore.py`: `key-v1` & `key-v2` isolated recovery; wrong key rejected |
| **Scenario E — Backup corruption rejection** | **PASS** | `test_database_restore.py` & `test_application_rollback.py`: truncated, tampered manifest, missing archive rejected |
| **Application & config rollback** | **PASS** | `test_application_rollback.py` (`0.340s`): immutable `SAHHAY_BACKEND_IMAGE` verified (no `:latest`), all 5 configs restored |
| **Offsite S3/B2 & Live VPS DR** | **BLOCKED** | No offsite bucket/credentials or live VPS provisioned |

---

## 4. Database, MLflow, Model, Key & Corruption Results

- **App DB:** Consistent WAL-mode snapshot restored to isolated temp directory (`mann_saathi.db`); original untouched.
- **MLflow:** Restored `mlflow.db` (`PRAGMA integrity_check == ok`) and `backend/mlruns` (`2` runs under `Sahhay-MuRIL-Experiments`); documented that historical runs carry Windows `file:D:/...` URIs requiring path mapping on Linux while new container runs write to `file:///app/mlruns`.
- **Model:** Restored `muril_classifier.joblib` matched source SHA-256 (`D43BF72B2FC360AB41B467964388C92A606ACD63D71FD95C6714BAC9E16375A0`) and loaded cleanly via `_MuRILCalibratedPredictor`.
- **Key & Corruption:** Verified `key-v1` vs `key-v2` key rotation, wrong-key `ValueError`, truncated archive rejection, tampered `manifest.json` SHA-256 rejection, and missing-archive `FileNotFoundError`; zero secrets printed or written.

---

## 5. Docker Image Rollback Readiness

- Local image `mlops-mentalhealth-backend:latest` is available locally (`sha256:825edebdedae...`); `deploy/docker-compose.prod.yml` references `${SAHHAY_BACKEND_IMAGE:-ghcr.io/ymarcus199/mlops-mentalhealth/sahhay-backend:sha-UNSET}` and contains zero `:latest` tags.
- Live GHCR image pull/rollback remains unverified until Phase 25 publishes immutable `@sha256:` images.

---

## 6. Failure Simulation Summary (10 Scenarios)

1. **Container failure:** Detected by Docker `HEALTHCHECK` & `SahhayApiUnavailable` -> restart/recreate preserves named volumes (`verify_docker_runtime.sh` **PASS**).
2. **DB corruption:** Detected by `PRAGMA integrity_check` -> isolated restore (`test_database_restore.py` **PASS**).
3. **Missing MLflow artifact:** Detected by `verify_and_restore_backup` missing-file check (`test_application_rollback.py` **PASS**).
4. **Invalid model file:** Detected by SHA-256 mismatch (`test_model_restore.py` / `verify_versioning.py` **PASS**).
5. **Missing encryption key:** Detected by `encrypted_backup.py` exit code `2` (**PASS**).
6. **Corrupted encrypted backup:** Detected by SHA-256 & AES-GCM `InvalidTag` (`test_database_restore.py` **PASS**).
7. **Missing config file:** Restored cleanly from encrypted `config/` bundle (`test_application_rollback.py` **PASS**).
8. **Unavailable backup directory:** Detected by `FileNotFoundError` (`test_application_rollback.py` **PASS**).
9. **Insufficient disk space:** Detected by `backup_sahhay.sh` `MIN_KB` pre-flight & `SahhayLowDiskSpace` alert (`< 15%`).
10. **Mid-recovery failure:** Refuses non-empty target directories; partial temp extractions remain isolated from live data.

---

## 7. Measured RPO/RTO & Monitoring Validation

- **Measured isolated-test recovery durations (`run_disaster_recovery_tests.py`):**
  - DB + key/corruption checks: `0.631s`
  - MLflow DB + artifacts: `2.825s`
  - MuRIL model restore + load: `49.554s`
  - Config rollback validation: `0.340s`
  - **Total isolated DR suite:** **`64.984s`** (`5` scripts)
- **Proposed production targets (unverified on live VPS):** `RPO <= 24h` (daily encrypted offsite backup), `RTO ~15–30 min` (pre-provisioned VPS + GHCR pull + restore).
- **Prometheus & Alert validation:** `yaml.safe_load` and `test_prometheus_and_alert_rules_valid_yaml` passed (`15` rules); `promtool check rules` could not run locally because `promtool` is not installed and `prom/prometheus:v2.55.1` pull failed in non-interactive WSL2 (`docker: error getting credentials`). No external notification receiver is configured.

---

## 8. Automated & Runtime Regression Results

| Check | Exit Code | Result |
| :--- | :---: | :--- |
| `scripts/dr/run_disaster_recovery_tests.py` | `0` | `DR_SUITE_PASS: scripts=5 total_duration_s=64.984` |
| `pip check` & `ruff check --select E9,F63,F7,F82` | `0` | `PIP_CHECK=0`, `RUFF_CRIT=0` |
| `scripts/verify_versioning.py` | `0` | Datasets, prod model v2, 2 MLflow runs `[OK]` |
| `pytest -q -rs` | `0` | **`155 passed, 2 warnings in 70.83s`** |
| `trivy config` (`CRITICAL,HIGH`) | `0` | `TRIVY_CFG_OK` (`0` misconfigurations) |
| `scripts/verify_docker_runtime.sh` | `0`* | `MLFLOW_RECREATE_PERSIST_OK: d01b773dc74b44d096c5303acc60a356 hist_files_verified= 6`, `PRIVACY_CHECK=PASS` |

---

## 9. Outstanding Production Blockers & Exact Next Steps

- **Blockers:** (1) Uncommitted local changes from Phases 21–29 not yet pushed/verified in remote CI, (2) GitHub `production` Environment (`GH_ENVIRONMENTS: 0`) not yet configured, (3) no GHCR image published, (4) no VPS/domain/offsite bucket provisioned.
- **Exact next step:** Review and explicitly authorize staging, committing, and pushing the approved Phase 21–29 files (excluding `.env`, DBs, backups, models, datasets, and MLflow artifacts) to `origin/develop`.
