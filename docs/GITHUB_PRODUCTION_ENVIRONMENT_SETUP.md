# GitHub `production` Environment Setup Guide

Current repository state: `ymarcus199/mlops-mentalhealth` (`visibility: public`), `GH_ENVIRONMENTS: 0`.

## Manual Configuration Steps
1. Open **GitHub Repository -> Settings -> Environments -> New environment**.
2. Name the environment exactly: `production`.
3. Enable **Required reviewers** and add authorized reviewer account(s) (keep **Prevent self-review** enabled if a second reviewer is available).
4. Under **Deployment branches and tags**, choose **Selected branches and tags** and allow `develop` (and `main` / `v*` tags when cut).
5. Enable **Do not allow bypassing the above settings** (where supported) so administrators cannot skip environment protection rules.
6. Keep production deployment secrets scoped strictly to the `production` environment (never repository-wide or in `.env` files).

## Verification Evidence
- `GET https://api.github.com/repos/ymarcus199/mlops-mentalhealth/environments` returns `total_count >= 1` with `production` listed.
- Triggering `publish-ghcr.yml` or `deploy.yml` pauses in **Waiting for review** before executing `publish-ghcr` or `production-preflight`.
