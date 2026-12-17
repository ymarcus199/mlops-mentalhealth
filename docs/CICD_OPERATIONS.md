# Sahhay CI/CD Operations Guide

## 1. Local Pre-Push Commands
```bash
python -c "import pathlib, yaml; [yaml.safe_load(p.read_text(encoding='utf-8')) for p in [*pathlib.Path('.github').rglob('*.yml'), pathlib.Path('docker-compose.yml'), pathlib.Path('deploy/docker-compose.prod.yml')]]"
cd backend && pip check && ruff check . --select E9,F63,F7,F82 && python scripts/verify_versioning.py && pytest -q -rs --cov=app --cov-report=term-missing
docker compose config --quiet
CORS_ORIGINS="https://sahaay.example.org" SAHHAY_DOMAIN="sahaay.example.org" docker compose -f docker-compose.yml -f deploy/docker-compose.prod.yml config --quiet
```

## 2. Release, GHCR Publish & Approval Process
1. Trigger `release-validate.yml` (`workflow_dispatch`) with optional `release_tag` (e.g. `v0.1.0`).
2. Configure GitHub **Settings → Environments → `production`** with required reviewers and branch protection on `develop`/`main`.
3. Trigger `publish-ghcr.yml` with `confirm_publish=PUBLISH` to push immutable `ghcr.io/<owner>/sahhay-backend:sha-<short>`.
4. Trigger `deploy.yml` with `confirm_deploy=DEPLOY` after environment approval; rollback by checking out `<previous-sha>` and redeploying the previous immutable image tag.

## 3. Limitations
- Unpatched upstream advisories: `ecdsa==0.19.2` (`PYSEC-2026-1325`) and `python-jose==3.5.0` (`PYSEC-2026-4298`), mitigated by `HS256` symmetric signing (`pip-audit` runs advisory).
- `publish-ghcr.yml`, `release-validate.yml`, and `deploy.yml` require manual `workflow_dispatch` + remote `production` environment setup on GitHub.
