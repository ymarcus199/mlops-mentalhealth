# Phase 25 — GHCR Publishing & Immutable Image Verification

**Project:** Sahhay — MLOps Mental Health Support System
**Repository:** `D:\mlops-mentalhealth` (`ymarcus199/mlops-mentalhealth`)
**Branch:** `develop`
**Baseline HEAD:** `bb3aaa70d933b3798dfc6da5e65df69230913947`
**Final Decision:** **PASS WITH WARNINGS** *(Local GHCR pipeline & image verification passed; live GHCR publishing remains **BLOCKED** until the GitHub `production` Environment is configured and Phases 21–25 changes are authorized for commit/push.)*

---

## 1. Git Baseline

- **Branch & HEAD:** `develop` at `bb3aaa70d933b3798dfc6da5e65df69230913947` (nothing staged, committed, or pushed).
- **Preserved host backups (untracked, excluded from Git):** `mlflow.db.bak.20261217170430` and `mlflow.db.pre_phase7845.bak.20261217170417` (`1,032,192` bytes each).

---

## 2. Phase 23 & 24 Verification

- All Phase 21–24 changes (`PyJWT==2.15.1`, CORS allowlist, `read_only: true` + `tmpfs`, Trivy `CRITICAL` gates, SBOM uploads, concurrency controls, and full 40-char SHA tags) are present locally and still uncommitted.
- Remote GitHub Actions has **not** yet executed on these uncommitted changes.

---

## 3. GHCR Workflow Audit (`.github/workflows/publish-ghcr.yml`)

- **Registry & naming:** `ghcr.io/${GITHUB_REPOSITORY,,}/sahhay-backend` (computed once in `meta` step as lowercase `image_ref` and reused identically across `docker build`, `trivy-action`, and `docker push`).
- **Authentication & permissions:** Uses `GITHUB_TOKEN`; top-level `permissions: contents: read`; `packages: write` scoped strictly to `publish-ghcr` job; no hardcoded PATs or printed secrets.
- **Immutable tagging & metadata:** Uses full 40-character `sha-${GITHUB_SHA}`, adds OCI labels (`org.opencontainers.image.source`, `org.opencontainers.image.revision`), and prints `PUBLISHED_DIGEST` (`RepoDigests`) after push.
- **Sequence & gates:** `concurrency: production-ghcr-publish` -> `validate` job (`pip check`, `pip-audit`, `ruff`, `verify_versioning.py`, `pytest`) -> `publish-ghcr` (`needs: validate`, `environment: production`, `docker build`, UID `10001`/no `.env` check, Trivy `CRITICAL` gate `exit-code: 1`, full Trivy JSON + CycloneDX SBOM artifact upload, and `confirm_publish == 'PUBLISH'` push gate).

---

## 4. GitHub Permissions & Environment Status

- Queried `GET https://api.github.com/repos/ymarcus199/mlops-mentalhealth/environments`: **`GH_ENVS: 0`**.
- The `production` Environment is **not yet configured** in GitHub Settings -> Environments (blocker for live GHCR publishing).

---

## 5. Docker Image Identity

- **Local image:** `mlops-mentalhealth-backend:latest` (verified healthy container `sahhay-backend` on `127.0.0.1:8000->8000/tcp`)
- **Image ID:** `sha256:bf21155e03609e66656d67bfd0edc6d4e115a913150707f905fdb1687b900d47`
- **Created:** `2026-12-17T21:37:57.466606963Z`
- **Size:** `10,412,850,235` bytes (`10.4 GB`)
- **User:** `sahhay` (UID `10001`, non-root)
- **Base image digest:** `python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` (`python:3.12-slim`)
- **Runtime hardening:** `ReadonlyRootfs=true`, `CapDrop=[ALL]`, `SecurityOpt=[no-new-privileges:true]`, `/app/.env` absent, offline MuRIL (`HF_HUB_OFFLINE=1`) and MLflow persistence verified in Phase 23.
- **Image contents note:** `backend/Dockerfile` copies `tests/` and installs `pytest`/`ruff` from `requirements.txt` (practical for in-container CI verification; can be split into a multi-stage runtime target in a future optimization if desired).

---

## 6. Image Vulnerability Results (Trivy `0.77.0`)

- **Backend image (`mlops-mentalhealth-backend:latest`):** `0` `CRITICAL`, `69` `HIGH` (`68` Debian `13.8` OS + `1` `setuptools 70.3.0`), `152` `MEDIUM`, `187` `LOW`, `25` `UNKNOWN`.
- **Base image (`python:3.12-slim`):** `0` `CRITICAL`, `60` `HIGH`, `93` `MEDIUM`, `90` `LOW`, `21` `UNKNOWN`.
- **Config scan (`trivy-config.json`):** `0` misconfigurations (`TRIVY_CFG_OK`).
- Zero `CRITICAL` findings does **not** mean zero vulnerabilities: `11` Debian `HIGH` OS CVEs have fixes available via `apt-get upgrade`, while `0` CVEs exist in runtime Python packages.

---

## 7. SBOM Verification

- `sbom-backend.json` (CycloneDX 1.5, 145 Python pkgs, `20,243` bytes): `0fc4532d40018fe43a4a67fa6a7a71386013afc413f87999a082de7407c78755`
- `sbom-docker-cyclonedx.json` (Trivy `0.77.0`, `510,809` bytes): `693f7bd269de5f70a23c749d31157983c0ddd4f2c229cdecc9a0e9f5ff8871b5`
- `sbom-docker-spdx.json` (Trivy `0.77.0`, `747,898` bytes): `f8bee9de9ae96b748ddbfff9620ce5f36d1e04edbdec821e32edeb2e77b680ca`
- In CI, `publish-ghcr.yml` now uploads both `sbom-ghcr-cyclonedx.json` and `trivy-ghcr-vulns.json` (`retention-days: 30`).

---

## 8. Provenance & Attestation Status

- BuildKit locally emitted an OCI attestation manifest (`sha256:e3a2794577d44c723986ed586f18b7d3080e0454a490f5e0376bbfa0a91a8d89`) alongside `sha-${GITHUB_SHA}` tagging and OCI labels.
- **Unsigned:** Cryptographic signing (`cosign` / Sigstore SLSA provenance) is **not** configured and no signing keys were added.

---

## 9. Publishing Workflow Security

- Verified all 10 sequence steps in `publish-ghcr.yml`: Checkout -> `pip check` / `pip-audit` / `ruff` / `verify_versioning.py` -> `pytest` -> `environment: production` gate -> `docker build` -> UID `10001`/no `.env` -> Trivy `CRITICAL` gate -> Trivy JSON + CycloneDX SBOM export/upload -> `confirm_publish == 'PUBLISH'` push + digest output.
- No publishing step can execute before `validate` passes and `confirm_publish == 'PUBLISH'` is supplied.

---

## 10. Automated Test Results (Local)

| Check | Exit Code | Result |
| :--- | :---: | :--- |
| YAML syntax (`yaml.safe_load`, all 7 `.yml` files) | `0` | `YAML_OK` |
| `pip check` | `0` | `No broken requirements found.` |
| `ruff check --select E9,F63,F7,F82 app tests scripts` | `0` | `All checks passed!` |
| `scripts/verify_versioning.py` | `0` | Datasets, prod model v2, 2 MLflow runs `[OK]` |
| Dev & Prod Compose validation | `0` | `COMPOSE_BOTH_OK` |
| `pytest -q -rs` | `0` | **`149 passed, 2 warnings in 71.36s`** |

*(Remote GitHub Actions has not yet run on these uncommitted edits.)*

---

## 11. Exact Changed Files (17-File Uncommitted Allowlist)

- **Modified (9):** `.github/workflows/ci.yml`, `.github/workflows/deploy.yml`, `.github/workflows/publish-ghcr.yml`, `.github/workflows/release-validate.yml`, `backend/app/main.py`, `backend/app/security.py`, `backend/pyproject.toml`, `backend/requirements.txt`, `docker-compose.yml`
- **Untracked approved (8):** `backend/tests/test_security_remediation.py`, `docs/PHASE19_REMOTE_CI_VERIFICATION.md`, `docs/PHASE20_SECURITY_AUDIT.md`, `docs/PHASE21_SECURITY_REMEDIATION.md`, `docs/PHASE22_FINAL_SECURITY_RUNTIME_AUDIT.md`, `docs/PHASE23_CONTAINER_SUPPLY_CHAIN_AUDIT.md`, `docs/PHASE24_GITHUB_PRODUCTION_ENVIRONMENT_AUDIT.md`, `docs/PHASE25_GHCR_PUBLISHING_IMMUTABLE_IMAGE_AUDIT.md`

---

## 12. Remaining Blockers & Manual Steps Before Publishing

1. **GitHub `production` Environment (`GH_ENVS: 0`):** Create `production` in GitHub **Settings -> Environments** with required reviewers and branch protection (`develop`/`main`).
2. **Authorize Git commit & push:** Stage and push the 17-file allowlist to `origin/develop` and verify remote `ci.yml` passes.
3. **Optional `release-validate.yml` dry run:** Trigger manually via GitHub Actions UI before any `publish-ghcr.yml` (`confirm_publish=PUBLISH`) execution.

---

## 13. Final Recommendation

**`PASS WITH WARNINGS`** — Local GHCR publishing pipeline, immutable `sha-${GITHUB_SHA}` identity, Trivy `CRITICAL` gate, and SBOM retention are ready and locally verified; do **not** publish to GHCR until `production` Environment reviewers are configured and Phases 21–25 are committed, pushed, and remotely verified.
