# Phase 21 — Security Remediation, JWT Modernization & Dependency Hardening

**Project:** Sahhay — Student Mental Health Support System
**Repository:** `D:\mlops-mentalhealth`
**Branch:** `develop`
**Baseline Commit:** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **PASS WITH WARNINGS**

---

## 1. Before / After Dependency Inventory

| Package | Before | After | Status / Advisory Impact |
| :--- | :--- | :--- | :--- |
| `python-jose[cryptography]` | `3.5.0` | **Removed** | Eliminated `PYSEC-2026-4298` (`CVE-2026-85394`) |
| `ecdsa` | `0.19.2` (transitive via `python-jose`) | **Removed** | Eliminated `PYSEC-2026-1325` (`CVE-2024-23342`) |
| `rsa` | `4.9.1` (transitive via `python-jose`) | **Removed** | Unused after `python-jose` removal |
| `PyJWT` | Not installed | **`2.15.1`** | Direct replacement in `requirements.txt` and `pyproject.toml`; `Requires: ` (zero transitive dependencies) |

- **Preserved shared dependencies:** `pyasn1==0.6.5` (required by `pyasn1_modules` / `google-auth`) and `six==1.17.0` (required by `langdetect`, `python-dateutil`) were left untouched.
- **OSV vulnerability scan (`backend/requirements.txt`):** `16` exact-pinned packages checked against `api.osv.dev/v1/querybatch` -> **`0` vulnerabilities (`VULNS: []`)**.
- **Environment integrity (`pip check`):** `No broken requirements found.` (`exit 0`).

---

## 2. JWT Compatibility Evidence

1. **Pre-migration token generation (`python-jose==3.5.0`):**
   - Generated an `HS256` token with `sub="user-123"`, `iat`, and `exp` using a dedicated test secret (`sample-test-secret-for-compat-check-only`), decoding to `{'sub': 'user-123', 'iat': 1797540840, 'exp': 1797584040}`.
2. **Post-migration token verification (`PyJWT==2.15.1`):**
   - Decoded the exact `python-jose`-generated token with `PyJWT==2.15.1` (`algorithms=['HS256']`) -> `{'sub': 'user-123', 'iat': 1797540840, 'exp': 1797584040}` (identical claims).
   - Preserved `HS256` signing, `jwt_expiry_hours` (`12`), `iat`/`exp` claims, and explicit `algorithms=[settings.jwt_algorithm]` in `backend/app/security.py`.
   - `JWT_SECRET` and `ENCRYPTION_KEY` were **not** rotated; existing valid user sessions remain compatible.

---

## 3. Security & CI/CD Changes Made

1. **JWT Library Migration (`backend/app/security.py`, `backend/requirements.txt`, `backend/pyproject.toml`):**
   - Replaced `from jose import JWTError, jwt` with `import jwt` and `from jwt import PyJWTError`.
   - Replaced `python-jose[cryptography]==3.5.0` with `PyJWT==2.15.1` in `backend/requirements.txt` and `backend/pyproject.toml`, and removed `jose.*` from `mypy` `ignore_missing_imports`.
2. **CORS Allowlist Hardening (`backend/app/main.py`):**
   - Replaced `allow_headers=["*"]` with `allow_headers=["Authorization", "Content-Type", "X-Request-ID"]` (verified against `frontend/src/api/client.ts`, which sends `Content-Type` and `Authorization`).
3. **CI/CD Security Hardening (`.github/workflows/ci.yml`, `.github/workflows/publish-ghcr.yml`, `.github/workflows/deploy.yml`):**
   - Added a blocking `Core requirements vulnerability gate (pip-audit)` step (`pip-audit -r backend/requirements.txt --progress-spinner off`) in `ci.yml` while retaining the full-environment advisory `pip-audit` check (`continue-on-error: true`).
   - Replaced 7-character `sha-${GITHUB_SHA::7}` image tags with full 40-character `sha-${GITHUB_SHA}` tags in `publish-ghcr.yml` and `deploy.yml`.
4. **Regression Test Suite (`backend/tests/test_security_remediation.py`):**
   - Added 7 dedicated tests covering Argon2 hashing, `PyJWT` + legacy `python-jose` token compatibility, expired/tampered/malformed/`alg=none`/`HS384` rejection, cross-user isolation, `401` unauthorized access, CORS preflight allowlist + unapproved header rejection, privacy/no-secrets logging, Fernet encryption, export/deletion, and production secret validation.

---

## 4. Verification & Test Results

| Check | Result | Details |
| :--- | :--- | :--- |
| Full backend `pytest -q -rs` | **PASS** (`149 passed, 2 warnings in 71.63s`) | Includes all 7 new tests in `tests/test_security_remediation.py`; warnings are sklearn `ConvergenceWarning` and PyJWT `InsecureKeyLengthWarning` in the intentional `HS384` negative test |
| `pip check` | **PASS** (`exit 0`) | `No broken requirements found.` |
| OSV check (`requirements.txt`) | **PASS** | `16` pinned packages checked, `0` vulnerabilities |
| `ruff check --select E9,F63,F7,F82` | **PASS** (`exit 0`) | `All checks passed!` |
| `scripts/verify_versioning.py` | **PASS** (`exit 0`) | Train/val/test datasets, prod model v2 (`d43bf72b...`), and 2 MLflow runs verified |
| Workflow & Compose YAML syntax | **PASS** | All 7 YAML files (`ci.yml`, `deploy.yml`, `publish-ghcr.yml`, `release-validate.yml`, `dependabot.yml`, `docker-compose.yml`, `deploy/docker-compose.prod.yml`) valid |
| Compose config validation | **PASS** | Both dev and prod Compose configs (`SAHHAY_DOMAIN=example.com CORS_ORIGINS=https://example.com`) passed `docker compose config --quiet` |
| Docker image build & inspection | **PASS** | Built `sahhay-backend:phase21-verify`; verified UID `10001`, absent `/app/.env`, `PyJWT 2.15.1` installed, and neither `ecdsa` nor `python-jose` present |
| Preserved MLflow backups | **PASS** | `mlflow.db.bak.20261217170430` (`1,032,192` bytes) and `mlflow.db.pre_phase7845.bak.20261217170417` (`1,032,192` bytes) untouched |

---

## 5. Remaining Vulnerabilities & Warnings

1. **GitHub `production` Environment & Required Reviewers:** Still not configured in GitHub repository **Settings -> Environments** (`GH_ENVIRONMENTS: 0`); must be configured manually before any GHCR publish or production deployment.
2. **Remote CI re-verification:** Phase 21 changes are uncommitted locally per strict safety rules and have not yet been pushed to `origin/develop` to trigger remote GitHub Actions.
3. **Full-environment advisory `pip-audit`:** Remains advisory (`continue-on-error: true`) for ML transitive dependencies in `requirements-ml.txt`, while `requirements.txt` is now enforced by a blocking `pip-audit` gate.

---

## 6. Rollback Instructions

If an unexpected JWT compatibility issue occurs after deployment:
1. Revert `backend/app/security.py`, `backend/requirements.txt`, `backend/pyproject.toml`, `backend/app/main.py`, and `.github/workflows/` to commit `bb3aaa70d933b3798dfc6da5e65df69230913947` (`git checkout bb3aaa7 -- ...`).
2. Reinstall `python-jose[cryptography]==3.5.0` and rebuild the Docker image (`docker compose build backend`).
3. Do **not** rotate `JWT_SECRET` or `ENCRYPTION_KEY` during rollback so existing sessions and encrypted database records remain readable.

---

## 7. Final Readiness Decision

**`PASS WITH WARNINGS`** — `python-jose==3.5.0` (`PYSEC-2026-4298`) and `ecdsa==0.19.2` (`PYSEC-2026-1325`) have been cleanly eliminated, CORS headers are allowlisted, full 40-character SHA tags and a blocking `requirements.txt` `pip-audit` gate are in place, and all 149 backend tests plus the rebuilt Docker image pass. Remaining manual steps before production release are committing/pushing these changes (when authorized) to verify remote CI and configuring the `production` Environment with required reviewers in GitHub Settings.
