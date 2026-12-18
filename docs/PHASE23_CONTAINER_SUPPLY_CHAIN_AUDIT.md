# Phase 23 — Container Supply-Chain Security, Image Scanning & Final Release Hardening

**Project:** Sahhay — Student Mental Health Support System
**Repository:** `D:\mlops-mentalhealth` (`https://github.com/ymarcus199/mlops-mentalhealth`)
**Branch:** `develop`
**Baseline Commit:** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **PASS WITH WARNINGS**

---

## 1. Original Security Findings (Phases 20–22)

1. `python-jose==3.5.0` (`PYSEC-2026-4298`) and transitive `ecdsa==0.19.2` (`PYSEC-2026-1325`) lacked upstream patches.
2. Permissive CORS `allow_headers=["*"]` with `allow_credentials=True`.
3. Short 7-character `sha-${GITHUB_SHA::7}` image tags in GHCR/deploy workflows.
4. No local Trivy OS/container vulnerability scan or CycloneDX/SPDX SBOM generation.
5. Container root filesystem was writable (`ReadonlyRootfs=false`), allowing writes to `/home/sahhay/.config/mlflow` and `/tmp`.
6. GitHub `production` Environment (`GH_ENVIRONMENTS: 0`) and required reviewers unconfigured; no live VPS deployment executed yet.

---

## 2. Remediations Implemented (Phases 21–23)

- **JWT Modernization & Claim Hardening (`backend/app/security.py`, `backend/requirements.txt`, `backend/pyproject.toml`):** Replaced `python-jose[cryptography]==3.5.0` with `PyJWT==2.15.1`; uninstalled `python-jose`, `ecdsa`, `rsa`; enforced `HS256` allowlist, `options={"require": ["exp", "sub"]}`, and strict `str` `sub` validation.
- **CORS Allowlist (`backend/app/main.py`):** Restricted `allow_headers` to `["Authorization", "Content-Type", "X-Request-ID"]`.
- **Docker Read-Only Root Filesystem (`docker-compose.yml`):** Added `read_only: true` and `tmpfs` mounts for `/tmp:rw,nosuid,nodev,size=512m` and `/home/sahhay:rw,nosuid,nodev,size=64m` after verifying writable paths via `docker diff sahhay-backend`.
- **CI/CD Supply-Chain Hardening (`.github/workflows/ci.yml`, `publish-ghcr.yml`, `deploy.yml`):** Added blocking `pip-audit -r backend/requirements.txt`, SHA-pinned `aquasecurity/trivy-action` (`CRITICAL` image gate + CycloneDX SBOM generation), SHA-pinned `actions/upload-artifact` SBOM upload, and full 40-character `sha-${GITHUB_SHA}` tags.

---

## 3. Container Vulnerability Scan Results (Trivy `aquasec/trivy:latest`)

| Target | CRITICAL | HIGH | MEDIUM | LOW | UNKNOWN | Notes |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `mlops-mentalhealth-backend:latest` (OS `debian 13.8`) | **0** | 68 | 151 | 186 | 25 | 11 `HIGH` have Debian fixes (`libc6` `2.41-12+deb13u6`, `openssl`/`libssl3t64` `3.5.10-1~deb13u1`, `libzstd1` `1.5.7+dfsg-1+deb13u1`, `login.defs` `1:4.17.5-0+deb13u1`); 57 have no upstream Debian 13 fix (`bsdutils`, `curl`, `krb5`, `dpkg`, etc.) |
| `mlops-mentalhealth-backend:latest` (`python-pkg`) | **0** | 1 | 1 | 1 | 0 | All 3 are in build-time `setuptools 70.3.0` (`CVE-2025-47273` HIGH, `CVE-2026-59890` MEDIUM, `GHSA-xmj3-9gf7-h52w` LOW); **0 CVEs** in all 145 runtime Python packages (`python-jose` and `ecdsa` absent) |
| `python:3.12-slim` (base image) | **0** | 60 | 93 | 90 | 21 | Matches base OS layer of backend image |
| IaC / Config (`Dockerfile`, `docker-compose*.yml`, `Caddyfile`) | **0** | **0** | **0** | **0** | **0** | `trivy-config.json` returned `0` misconfigurations |

- **Exploitability & compatibility assessment:** None of the `setuptools 70.3.0` build-tool CVEs or Debian `bsdutils`/`dpkg`/`ncurses` CVEs are exposed via Sahhay's FastAPI/MuRIL HTTP surface; blindly upgrading `torch`/`transformers`/`mlflow` is unnecessary and avoided. An `apt-get upgrade -y` in `Dockerfile` can remediate the 11 fixable Debian `HIGH` CVEs cleanly in a future image refresh without affecting PyTorch/MuRIL/CUDA compatibility.

---

## 4. SBOM Locations and SHA-256 Hashes

Generated in session scratch (`C:\Users\MARCUS\.gemini\antigravity\brain\1eba1433-aab6-4979-afdd-92c2304c4b41\scratch\` — kept outside Git repository):

| Artifact | Size (bytes) | SHA-256 |
| :--- | :---: | :--- |
| `sbom-backend.json` (CycloneDX 1.5, 145 Python pkgs) | `20,243` | `0fc4532d40018fe43a4a67fa6a7a71386013afc413f87999a082de7407c78755` |
| sbom-docker-cyclonedx.json (Trivy CycloneDX) | 510,809 | 693f7bd269de5f70a23c749d31157983c0ddd4f2c229cdecc9a0e9f5ff8871b5 |
| `sbom-docker-spdx.json` (Trivy SPDX JSON) | `747,898` | `f8bee9de9ae96b748ddbfff9620ce5f36d1e04edbdec821e32edeb2e77b680ca` |
| `trivy-image-vulns.json` | `2,117,835` | `e9da105a61d9d410b98e6b35bfd839f1232a07d761e1b23ba7020606b80895bb` |
| `trivy-base-vulns.json` | `1,431,742` | `ee63339e2eb3a871eb5a637f8b49222bb96b98188bdbfc024cb490061f31df73` |
| `trivy-config.json` | `432` | `8a4d2324b630c14899d38ba42be90802a9491fb4fb1277ef4ebc96b67a0820df` |


---

## 5. Docker Hardening Results

- `docker inspect sahhay-backend`: `ReadonlyRootfs=true`, `UID=sahhay` (`10001`), `CapDrop=[ALL]`, `SecurityOpt=[no-new-privileges:true]`, `NanoCpus=2000000000`, `Memory=3221225472`, `PidsLimit=256`, port `127.0.0.1:8000->8000/tcp`.
- Image size: `10.4GB` (includes `torch` + CUDA wheels for MuRIL).
- All 17 Phase F/C runtime checks passed under `read_only: true` + `tmpfs` via `scripts/verify_docker_runtime.sh`: `HEALTH_OK`, `MURIL_WARM_OK`, `MURIL_HF_OFFLINE_OK`, `EXPLICIT_STOP_GRACE_PERIOD: 30s`, `CONTAINER_EXIT_STATUS: 0 false`, `APP_SHUTDOWN_LOGS: PASS`, `POST_RECREATE_MODEL_OK`, `DB_PERSIST_OK: 2`, `MLFLOW_RECREATE_PERSIST_OK: 8ec579708b794c7382c4424d81cd0dfc hist_files_verified= 6`, `PRIVACY_CHECK=PASS`.

---

## 6. JWT Verification

- `PyJWT==2.15.1` enforced with `HS256` allowlist, `options={"require": ["exp", "sub"]}`, and strict `str` `sub` validation.
- Legacy `python-jose` `HS256` token compatibility verified via static test fixture in `backend/tests/test_security_remediation.py`.
- `app/security.py` achieved **100% test coverage**.

---

## 7. CI/CD Supply-Chain Improvements

- `.github/workflows/ci.yml`: Added blocking `pip-audit -r backend/requirements.txt`, Trivy `CRITICAL` image scan (`aquasecurity/trivy-action@ed142fd0673e97e23eac54620cfb913e5ce36c25`), and CycloneDX SBOM artifact upload (`actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9`).
- `.github/workflows/publish-ghcr.yml` & `.github/workflows/deploy.yml`: Updated to full 40-character `sha-${GITHUB_SHA}` immutable image tags.
- **Remote readiness (Phase H):** `GH_ENVIRONMENTS: 0` (`production` Environment and required reviewers still need manual setup in GitHub Settings); `release-validate.yml`, `publish-ghcr.yml`, and `deploy.yml` have `0` remote executions.

---

## 8. MLflow & Baseline Integrity Results

- Production MuRIL model SHA-256: `D43BF72B2FC360AB41B467964388C92A606ACD63D71FD95C6714BAC9E16375A0` (unchanged).
- Host `mlflow.db` SHA-256: `67C5B2776F0D7EE61B50F88792D8109D18DFAB8606AD12C1790B9151E6EB6FA4` (unchanged).
- Both preserved MLflow backups (`mlflow.db.bak.20261217170430` and `mlflow.db.pre_phase7845.bak.20261217170417`): `1B2018CAFCB0407B6F44AAAD433C84614290F204F6C22D9AC4A1BE37D4C40D45` (unchanged).
- All 4 Docker volumes (`mlops-mentalhealth_hf_cache`, `mlops-mentalhealth_mlflow_artifacts`, `mlops-mentalhealth_mlflow_data`, `mlops-mentalhealth_sahhay_app_db`) preserved intact.

---

## 9. Full Automated Test Results

| Check | Exit Code | Result |
| :--- | :---: | :--- |
| `pip check` | `0` | `No broken requirements found.` |
| `ruff check --select E9,F63,F7,F82 app tests scripts` | `0` | `All checks passed!` |
| `ruff format --check app tests scripts` | `1` | `18 files would be reformatted, 59 files already formatted` |
| `scripts/verify_versioning.py` | `0` | Datasets, prod model v2, 2 MLflow runs `[OK]` |
| All 7 YAML syntax checks | `0` | `YAML_OK` for all 5 `.github` files + both Compose files |
| Dev & Prod Compose validation | `0` | `COMPOSE_BOTH_OK` |
| `pytest -q -rs --cov=app --cov-report=term-missing` | `0` | **`149 passed, 2 warnings in 74.21s`**, **82% coverage** |
| `scripts/verify_docker_runtime.sh` | `0`* | All runtime, MuRIL offline, MLflow, DB, and privacy checks `PASS` (*WSL stderr wrapped by PowerShell) |

---

## 10. Remaining Risks & Unverified Items

1. **GitHub `production` Environment (`GH_ENVIRONMENTS: 0`):** Required reviewers and branch protection rules must be configured in GitHub Settings -> Environments.
2. **Remote CI for Phases 21–23:** Changes are uncommitted locally and have not yet run on GitHub Actions.
3. **11 fixable Debian `HIGH` OS CVEs & `setuptools 70.3.0`:** Present in base image/build layer (`0` `CRITICAL` CVEs); remediable via `apt-get upgrade -y` in a future `Dockerfile` pass.
4. **Live VPS / Caddy HTTPS verification:** Not executed (no production VPS provisioned yet).

---

## 11. Exact Git Changes & Explicit Staging Allowlist

- **Modified tracked files (8):** `.github/workflows/ci.yml`, `.github/workflows/deploy.yml`, `.github/workflows/publish-ghcr.yml`, `backend/app/main.py`, `backend/app/security.py`, `backend/pyproject.toml`, `backend/requirements.txt`, `docker-compose.yml`
- **New approved untracked files (6):** `backend/tests/test_security_remediation.py`, `docs/PHASE19_REMOTE_CI_VERIFICATION.md`, `docs/PHASE20_SECURITY_AUDIT.md`, `docs/PHASE21_SECURITY_REMEDIATION.md`, `docs/PHASE22_FINAL_SECURITY_RUNTIME_AUDIT.md`, `docs/PHASE23_CONTAINER_SUPPLY_CHAIN_AUDIT.md`
- **Strictly excluded (never stage):** `.env`, `mlflow.db`, `mlflow.db.bak.20261217170430`, `mlflow.db.pre_phase7845.bak.20261217170417`, model binaries, datasets, and MLflow artifacts.

---

## 12. Recommended Next Phase & Final Decision

- **Final Decision:** **`PASS WITH WARNINGS`**
- **Recommended Next Phase:** Authorize committing and pushing the 14-file allowlist to `origin/develop` to verify remote `ci.yml` (including the new Trivy `CRITICAL` gate and SBOM artifact upload), configure the `production` Environment with required reviewers in GitHub Settings, and run `release-validate.yml`.
