"""Verify prerequisites for Sahhay isolated disaster recovery tests."""

from __future__ import annotations

from pathlib import Path

from _common import BACKEND_DIR, REPO_ROOT, eb


def main() -> int:
    required = [
        BACKEND_DIR / "scripts/encrypted_backup.py",
        BACKEND_DIR / "models/muril_calibrated_v2/muril_classifier.joblib",
        REPO_ROOT / "deploy/docker-compose.prod.yml",
        REPO_ROOT / "deploy/Caddyfile",
        REPO_ROOT / "deploy/monitoring/prometheus.yml",
        REPO_ROOT / "deploy/monitoring/alerts.yml",
        REPO_ROOT / "deploy/backup/offsite.env.example",
    ]
    for item in required:
        if not item.is_file():
            raise FileNotFoundError(f"Missing DR prerequisite: {item}")

    key = eb.generate_backup_key_b64()
    assert len(eb._decode_key(key)) == 32
    backups_dir = Path(r"D:\SahhayBackups")
    print(
        f"DR_PREREQ_OK: files={len(required)} external_backups_present={backups_dir.is_dir()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
