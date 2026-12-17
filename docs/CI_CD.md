# Sahhay CI/CD Pipeline Guide

## 1. Workflow Architecture
The GitHub Actions workflow is defined in [.github/workflows/ci.yml](file:///d:/mlops-mentalhealth/.github/workflows/ci.yml) and runs two sequential jobs on `ubuntu-latest`:
1. **`backend-ci`**: Sets up Python `3.12`, installs pinned dependencies, runs `pip check`, runs dataset/model SHA-256 verification (`verify_versioning.py`), and executes the full backend `pytest` suite (`pytest -q -rs`).
2. **`docker-build-verify`** (`needs: backend-ci`): Validates `docker-compose.yml` (`docker compose config --quiet`), builds `backend/Dockerfile` (`sahhay-backend:ci-test`), and verifies non-root UID `10001` and absence of `/app/.env` inside the image. No images are pushed to a registry and no deployment is triggered.

## 2. Trigger Conditions
- `push` to `develop`
- `pull_request` targeting `develop` or `main`
- `workflow_dispatch` (manual trigger from the GitHub Actions UI)

## 3. Dependency Installation & Integrity
Dependencies are installed from the pinned manifests:
- [requirements.txt](file:///d:/mlops-mentalhealth/backend/requirements.txt)
- [requirements-ml.txt](file:///d:/mlops-mentalhealth/backend/requirements-ml.txt)

`pip check` verifies there are zero broken or conflicting dependency requirements.

## 4. Automated Tests & SlowAPI Test Isolation
The workflow runs `pytest -q -rs` in `backend/` with `TESTING=1` (set in [conftest.py](file:///d:/mlops-mentalhealth/backend/tests/conftest.py)) and an in-memory SQLite database.

### SlowAPI 429 Full-Suite Fix (Phase 6.4)
- **Root Cause:** `app/routers/chat.py` and `app/routers/auth.py` instantiate router-level `slowapi.Limiter` objects separate from `app.state.limiter`. Previously, `conftest.py` only set `app.state.limiter.enabled = False`, causing 2 chat tests (`test_companion_name_sahaay_across_languages`, `test_crisis_path_never_calls_llm`) to exceed `30/minute` and fail with `429 Too Many Requests` when the full suite ran sequentially.
- **Fix:** Disabled `chat_limiter.enabled = False` inside `backend/tests/conftest.py` (test-only isolation), while leaving production rate limits (`30/minute` chat, `10/minute` auth) and `test_auth_rate_limiting` completely intact.

## 5. Dataset & Model Integrity Verification
`verify_versioning.py` validates:
- `backend/data/sahaay_train.csv` (`4,365` rows, SHA-256 `5b1257fffd34aa814b31da6927b8e7a64067371aea19f398a37269cabdce90df`)
- `backend/data/sahaay_val.csv` (`485` rows, SHA-256 `bdf46594285a43e2a4b4dfc81a6c7cf2ffbde9660888325acf4bbbf377fb3409`)
- `backend/data/sahaay_hf_test_clean.csv` (`965` rows, SHA-256 `aeb9f6dbd07726cb56d4376bc36ef5543fc2303e0a0aca900ceadec540e88d5c`)
- `backend/models/muril_calibrated_v2/muril_classifier.joblib` (SHA-256 `d43bf72b2fc360ab41b467964388c92a606acd63d71fd95c6714bac9e16375a0`)

## 6. Executing in GitHub Actions
1. Push branch / open a Pull Request against `develop` or `main`, **or**
2. Open the repository on GitHub → **Actions** → **Sahhay Backend CI & Docker Build Verification** → **Run workflow** (`workflow_dispatch`).

## 7. Known Limitations
- Because Docker Engine is not installed locally, `docker-build-verify` is statically validated locally and executes on GitHub-hosted `ubuntu-latest` runners once pushed.
- Local `mlflow.db` is excluded from Git by `.gitignore`, so `verify_versioning.py` cleanly skips the local SQLite MLflow DB check in CI while verifying all tracked dataset/model SHA-256 hashes.

## 8. Verified GitHub Actions Execution Evidence
- **Run ID:** `50025696840` (`status=completed`, `conclusion=success`)
- **Run URL:** https://github.com/ymarcus199/mlops-mentalhealth/actions/runs/50025696840
- **Branch & Commit SHA:** `develop` (`4ac6284e9970fcf5a9e73b9615980a6e51140801`)
- **Job 1 (`backend-ci` — `Backend Tests, Dependencies & Integrity`):** `success` (https://github.com/ymarcus199/mlops-mentalhealth/actions/runs/50025696840/job/154210193057)
  - Set up Python `3.12`: `success`
  - Install pinned dependencies (`requirements.txt` + `requirements-ml.txt`): `success`
  - `pip check`: `success`
  - `python backend/scripts/verify_versioning.py`: `success`
  - `pytest -q -rs` (in `backend/`): `success`
- **Job 2 (`docker-build-verify` — `Docker Compose & Backend Image Build Check`):** `success` (https://github.com/ymarcus199/mlops-mentalhealth/actions/runs/50025696840/job/154212178184)
  - `docker compose config --quiet`: `success`
  - `docker build --file backend/Dockerfile --tag sahhay-backend:ci-test ./backend`: `success`
  - Non-root UID `10001` & absence of `/app/.env` check: `success`

## 9. Phase 8C CI/CD Hardening, Ruff, Dependency Audit & Release Validation
- **GitHub Actions Security Hardening:** Both [ci.yml](file:///d:/mlops-mentalhealth/.github/workflows/ci.yml) and [deploy.yml](file:///d:/mlops-mentalhealth/.github/workflows/deploy.yml) pin `actions/checkout` (`11d5960a326750d5838078e36cf38b85af677262 # v4`) and `actions/setup-python` (`a26af69be951a213d495a4c3e4e4022e16d87065 # v5`) to full-length commit SHAs, enforce `permissions: contents: read`, and set explicit `timeout-minutes`.
- **Ruff Quality Checks:** [pyproject.toml](file:///d:/mlops-mentalhealth/backend/pyproject.toml) ignores justified ML/PyTorch naming conventions (`N803`, `N806`, `N812`) alongside `A003`, `B008`, `E501`. `ci.yml` enforces blocking critical syntax/undefined-name checks (`ruff check . --select E9,F63,F7,F82`) and runs advisory `ruff check .` + `ruff format --check .` for remaining legacy style/formatting items.
- **Dependency Security (`pip-audit` & Dependabot):** Added [.github/dependabot.yml](file:///d:/mlops-mentalhealth/.github/dependabot.yml) (weekly `pip` and `github-actions` checks) and advisory `pip-audit` in `ci.yml`. Current pinned scan: `ecdsa==0.19.2` (`PYSEC-2026-1325`, no fix version) and `python-jose==3.5.0` (`PYSEC-2026-4298`, no fix version; mitigated by `HS256` symmetric JWT signing).
- **Controlled Release Validation:** Added [.github/workflows/release-validate.yml](file:///d:/mlops-mentalhealth/.github/workflows/release-validate.yml) (`workflow_dispatch`, read-only permissions, verifies clean checkout, `pyproject.toml` vs `app/main.py` version consistency, `pip check`, `verify_versioning.py`, `pytest`, and Docker image build without tagging or publishing).
- **Limitation:** Updated workflows have been validated locally (YAML syntax, Ruff, `pip check`, `verify_versioning.py`, `pytest`, Docker build + UID `10001`/no-`.env`); GitHub-hosted execution will occur after commit/push is authorized.
