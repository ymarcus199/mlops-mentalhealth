# Phase 20 — Security Audit, Dependency Remediation & Release Hardening

**Project:** Sahhay — Student Mental Health Support System
**Repository:** `D:\mlops-mentalhealth` (`https://github.com/ymarcus199/mlops-mentalhealth`)
**Branch:** `develop`
**Baseline Commit:** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **PASS WITH WARNINGS**

---

## 1. Findings by Severity

### Medium Severity
1. **Unpatched upstream JWT/ECDSA dependencies (`python-jose==3.5.0` & `ecdsa==0.19.2`)**
   - **Advisories:** `PYSEC-2026-4298` (`CVE-2026-85394`, `GHSA-3qf3-8w2g-rqmx`) in `python-jose<=3.5.0`; `PYSEC-2026-1325` (`CVE-2024-23342`, `GHSA-wj6h-64fc-37mp`) in `ecdsa<=0.19.2`.
   - **Affected files:** `backend/requirements.txt` (`python-jose[cryptography]==3.5.0`), `backend/pyproject.toml`, `backend/app/security.py`.
   - **Status:** Open — **no patched version exists** on PyPI for either `python-jose` (latest `3.5.0`) or `ecdsa` (latest `0.19.2`, side-channel attacks declared out of scope upstream).
2. **GitHub `production` Environment & Required Reviewers Not Configured**
   - **Evidence:** `GET https://api.github.com/repos/ymarcus199/mlops-mentalhealth/environments` returned `0` configured environments (`GH_ENVIRONMENTS: 0`).
   - **Affected files:** `.github/workflows/publish-ghcr.yml`, `.github/workflows/deploy.yml` (both reference `environment: production`).
   - **Status:** Open — requires manual configuration in GitHub repository **Settings -> Environments** before any GHCR publish or production deployment.

### Low Severity
3. **Short 7-Character Commit SHA Image Tags in GHCR & Deploy Workflows**
   - **Evidence:** `.github/workflows/publish-ghcr.yml` and `.github/workflows/deploy.yml` tag images with `sha-${GITHUB_SHA::7}` instead of full 40-character `${GITHUB_SHA}`.
   - **Recommendation:** Replace `sha-${GITHUB_SHA::7}` with `sha-${GITHUB_SHA}` in both workflows before production image publishing.
4. **Permissive CORS `allow_headers=["*"]` with `allow_credentials=True`**
   - **Evidence:** `backend/app/main.py` (`allow_origins=settings.cors_origin_list`, `allow_credentials=True`, `allow_headers=["*"]`).
   - **Status:** Mitigated by strict `CORS_ORIGINS` validation in `deploy/docker-compose.prod.yml` (`:?`), but tightening `allow_headers` to `["Authorization", "Content-Type", "X-Request-ID"]` is recommended as a defense-in-depth hardening step.
5. **Legacy Ruff Lint & Formatting Warnings (`RUFF_FMT=1`)**
   - **Evidence:** `ruff check --select E9,F63,F7,F82` passed (`0` critical errors), while `ruff format --check` reported `17 files would be reformatted, 59 files already formatted`.

---

## 2. Dependency Vulnerability Investigation

| Package | Pinned / Installed | Latest on PyPI | Advisory | Patched Version Exists? | Dependency Chain | Exposure in Sahhay |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ecdsa` | `0.19.2` | `0.19.2` | `PYSEC-2026-1325` (`CVE-2024-23342`): Minerva timing attack on P-256 `sign_digest()` / keygen / ECDH | **No** (out of scope upstream) | Transitive via `python-jose==3.5.0` | Not imported directly in `app/` or `tests/`. Sahhay uses `HS256` HMAC-SHA256, not ECDSA P-256 signing, though the vulnerable library remains installed in `.venv` and container image. |
| `python-jose` | `3.5.0` | `3.5.0` | `PYSEC-2026-4298` (`CVE-2026-85394`): Algorithm confusion guard bypassed by DER-encoded public keys in HMAC init | **No** (latest is `3.5.0`) | Direct in `backend/requirements.txt` and `backend/pyproject.toml` | Imported in `backend/app/security.py` (`jwt.encode` / `jwt.decode` with `algorithms=[settings.jwt_algorithm]`, default `HS256` and symmetric `JWT_SECRET`). HS256 alone does **not** eliminate the vulnerable dependency or transitive `ecdsa` package. |

### Safe Replacement Plan (Not Yet Applied)
- **Recommended replacement:** Migrate `backend/app/security.py`, `backend/requirements.txt`, and `backend/pyproject.toml` from `python-jose[cryptography]==3.5.0` to **`PyJWT==2.15.1`** (latest on PyPI; zero dependency on `ecdsa`).
- **Token compatibility:** Existing `HS256` JWTs containing `sub`, `iat`, and `exp` claims signed with `JWT_SECRET` are standard RFC 7519 tokens and remain valid across a `python-jose` -> `PyJWT` switch.
- **Why not changed in Phase 20:** `requirements.txt` was kept unchanged pending explicit approval to modify pinned dependencies and run full compatibility verification.

---

## 3. Authentication & Authorization Audit

- **JWT creation, validation & expiry (`backend/app/security.py`, `backend/app/config.py`):**
  - Uses `HS256` with `iat` and `exp` (`jwt_expiry_hours: int = 12` default) and validates `algorithms=[settings.jwt_algorithm]`.
  - `decode_access_token` catches `JWTError` and returns `None`; `get_current_user` in `backend/app/deps.py` returns HTTP `401 Unauthorized` with `WWW-Authenticate: Bearer` for missing, invalid, expired, or orphaned user tokens.
- **Password hashing (`backend/app/security.py`):**
  - Uses `passlib.context.CryptContext(schemes=["argon2"], deprecated="auto")`.
  - `backend/app/routers/auth.py` normalizes email (`strip().lower()`), rejects duplicate emails (`400`), and returns uniform `401 Invalid email or password.` for both unknown emails and wrong passwords.
- **Authorization & endpoint scoping:**
  - Single-tier `User` model (`is_guest` boolean); no admin/privileged roles exist.
  - User-owned resources (`/api/me`, `/api/chat/*`, `/api/mood/*`, `/api/journal/*`, `/api/nutrition/*`, `/api/screening/*`) all require `Depends(get_current_user)` and filter queries strictly by `current_user.id`.
- **Secret validation (`backend/app/config.py`):**
  - `Settings.validate_security()` raises `ValueError` in `ENVIRONMENT=production` if `JWT_SECRET` or `ENCRYPTION_KEY` is empty. Development auto-generates ephemeral secrets with `UserWarning`.

---

## 4. Privacy & Data-Protection Audit

- **Field-level encryption (`backend/app/services/encryption.py`):**
  - Sensitive user fields (chat message content, journal entries, mood notes, nutrition notes) are encrypted with `cryptography.fernet.Fernet` using `ENCRYPTION_KEY`.
  - Invalid keys or decryption mismatches raise `ValueError` without leaking plaintext or key material.
- **Logging & observability (`backend/app/main.py`, `backend/app/services/*.py`):**
  - `RequestObservabilityMiddleware` logs only `request_id`, `method`, `path`, `status`, and `latency_ms` (no request bodies, headers, or PII).
  - `companion.py` logs only UUID `current_user.id` and `crisis_reason` (`logger.warning`), never student message text.
  - `health.py` logs only exception class names (`type(exc).__name__`).
- **Retention, export & hard deletion (`backend/app/routers/me.py`, `backend/app/routers/chat.py`):**
  - `GET /api/me/export` returns decrypted user data for the authenticated user.
  - `DELETE /api/me/data` and `DELETE /api/me` explicitly hard-delete child `ChatMessage`, `ChatSession`, `MoodEntry`, `JournalEntry`, `ScreeningResult`, `NutritionLog`, and `User` rows in SQLite.
- **Production docs/OpenAPI gating (`backend/app/main.py`):**
  - `/docs`, `/redoc`, and `/openapi.json` are disabled (`None`) when `ENVIRONMENT=production`, and `SecurityHeadersMiddleware` injects `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Content-Security-Policy`.
- **Backup confidentiality:**
  - `.env` and both local MLflow database backups (`mlflow.db.bak.20261217170430`, `mlflow.db.pre_phase7845.bak.20261217170417`) remain untracked and excluded from Git commits.

---

## 5. Docker, Deployment & GitHub Actions Security

- **Container hardening (`backend/Dockerfile`, `docker-compose.yml`, `deploy/docker-compose.prod.yml`):**
  - Non-root user `sahhay` (`uid=10001`, `gid=10001`, `/usr/sbin/nologin`).
  - `no-new-privileges:true` and `cap_drop: [ALL]` on both `backend` and `caddy` (`caddy` adds only `NET_BIND_SERVICE` for ports 80/443).
  - Resource limits enforced (`backend`: `2.0` CPUs, `3g` RAM, `256` PIDs; `caddy`: `0.5` CPU, `256m` RAM, `64` PIDs).
  - `backend` port bound strictly to `127.0.0.1:${BACKEND_PORT:-8000}:8000` (not `0.0.0.0`).
  - Read-only production model mount (`./backend/models/muril_calibrated_v2:/app/models/muril_calibrated_v2:ro`).
- **Reverse proxy (`deploy/Caddyfile`):**
  - Enforces `max_size 1MB`, security headers (`HSTS`, `nosniff`, `DENY`, `Referrer-Policy`, `-Server`), and returns `403` for `/api/health/diagnostics` and `/health/diagnostics`.
- **GitHub Actions (`.github/workflows/*.yml`):**
  - `actions/checkout` and `actions/setup-python` are pinned to full commit SHAs across all 4 workflows.
  - Top-level `permissions: contents: read` on all workflows; `packages: write` scoped strictly to `publish-ghcr.yml`'s job.
  - `publish-ghcr.yml` (`confirm_publish == 'PUBLISH'`) and `deploy.yml` (`confirm_deploy == 'DEPLOY'`) enforce manual `workflow_dispatch` confirmation gates.
  - Pull requests run `ci.yml` with read-only permissions and no secret/registry push exposure.

---

## 6. Changes Made

- **No application code, dependency pins, secrets, databases, backups, models, or GitHub settings were modified** during Phase 20 (strict audit-only pass; created `docs/PHASE20_SECURITY_AUDIT.md` only).

---

## 7. Verification & Test Results

| Check | Command | Result | Notes |
| :--- | :--- | :--- | :--- |
| Dependency consistency | `.\.venv\Scripts\python.exe -m pip check` | **PASS** (`exit 0`) | `No broken requirements found.` |
| Ruff critical syntax | `.\.venv\Scripts\python.exe -m ruff check --select E9,F63,F7,F82 app tests scripts` | **PASS** (`exit 0`) | `All checks passed!` |
| Ruff format check | `.\.venv\Scripts\python.exe -m ruff format --check app tests scripts` | **WARN** (`exit 1`) | `17 files would be reformatted, 59 files already formatted` |
| Dataset & model integrity | `.\.venv\Scripts\python.exe scripts/verify_versioning.py` | **PASS** (`exit 0`) | All 3 datasets, prod model v2 (`d43bf72b...`), and 2 MLflow runs verified |
| Full backend test suite | `.\.venv\Scripts\python.exe -m pytest -q -rs` | **PASS** (`exit 0`) | `142 passed, 1 warning in 71.56s` (sklearn `ConvergenceWarning` in `test_mlflow_lifecycle.py`) |
| Docker Compose validation | `docker compose -f docker-compose.yml config --quiet` & prod overlay (`SAHHAY_DOMAIN` + `CORS_ORIGINS`) | **PASS** (`exit 0`) | `COMPOSE_OK` |
| Vulnerability scanner (local `.venv`) | `.\.venv\Scripts\python.exe -m pip_audit` | **NOT INSTALLED** | `No module named pip_audit` locally; verified remotely in CI `backend-ci` Step 10 (`PYSEC-2026-1325`, `PYSEC-2026-4298` tracked) |

---

## 8. Remaining Risks & Final Decision

- **Remaining Risks:**
  1. `python-jose==3.5.0` (`PYSEC-2026-4298`) and transitive `ecdsa==0.19.2` (`PYSEC-2026-1325`) remain installed with no upstream patch; migrating to `PyJWT==2.15.1` is required to eliminate them.
  2. GitHub `production` Environment and required reviewers (`GH_ENVIRONMENTS: 0`) are not yet configured in GitHub repository settings.
  3. `publish-ghcr.yml` and `deploy.yml` still use 7-character `sha-${GITHUB_SHA::7}` tags rather than full 40-character `${GITHUB_SHA}` tags.
- **Final Decision:** **`PASS WITH WARNINGS`** — Authentication, encryption, privacy, Docker isolation, and all 142 backend tests pass, but **do not publish GHCR images or deploy to production** until (1) `production` Environment reviewers are configured in GitHub Settings, (2) `sha-${GITHUB_SHA::7}` is updated to `sha-${GITHUB_SHA}`, and (3) `python-jose` -> `PyJWT` migration is approved and executed.
