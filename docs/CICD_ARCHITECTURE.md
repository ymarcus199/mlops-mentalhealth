# Sahhay CI/CD Architecture

## 1. CI/CD Flow Diagram
```mermaid
flowchart LR
    PushPR["Push (develop) / PR (develop, main)"] --> CI["ci.yml: backend-ci"]
    CI -->|"pip check + Ruff + pip-audit + versioning + pytest"| DockerCI["ci.yml: docker-build-verify"]
    Manual["Manual workflow_dispatch"] --> RelVal["release-validate.yml (read-only)"]
    Manual --> GHCR["publish-ghcr.yml (env: production, confirm=PUBLISH)"]
    Manual --> Deploy["deploy.yml (env: production, confirm=DEPLOY)"]
```

## 2. Workflows & Security Controls
All workflows pin `actions/checkout` (`11d5960a326750d5838078e36cf38b85af677262 # v4`) and `actions/setup-python` (`a26af69be951a213d495a4c3e4e4022e16d87065 # v5`) to full-length commit SHAs, enforce explicit `permissions` (`contents: read`, with `packages: write` isolated only to `publish-ghcr.yml`), and set `timeout-minutes`:
1. **[ci.yml](file:///D:/mlops-mentalhealth/.github/workflows/ci.yml):** YAML syntax, `pip check`, Ruff critical (`E9,F63,F7,F82`) + advisory lint/format, advisory `pip-audit`, `verify_versioning.py`, `pytest --cov`, dev + prod Compose validation, Docker build, UID `10001` & no-`/app/.env` check.
2. **[release-validate.yml](file:///D:/mlops-mentalhealth/.github/workflows/release-validate.yml):** Manual clean-checkout, version-tag, test, and image validation (no publish/deploy).
3. **[publish-ghcr.yml](file:///D:/mlops-mentalhealth/.github/workflows/publish-ghcr.yml):** Manual `workflow_dispatch` + `environment: production` GHCR publish (`sha-<short>` + optional `release_tag`) using `GITHUB_TOKEN`; requires `confirm_publish=PUBLISH`.
4. **[deploy.yml](file:///D:/mlops-mentalhealth/.github/workflows/deploy.yml):** Manual `workflow_dispatch` + `environment: production` deployment gate (`confirm_deploy=DEPLOY`).
5. **[dependabot.yml](file:///D:/mlops-mentalhealth/.github/dependabot.yml):** Weekly `pip` (`/backend`) and `github-actions` (`/`) dependency PRs.
