"""Isolated application rollback, config restore, and failure-simulation validation."""

from __future__ import annotations

from pathlib import Path
import tempfile
import time

from _common import REPO_ROOT, assert_safe_isolated_dir, eb


def main() -> int:
    t0 = time.perf_counter()
    prod_compose = (REPO_ROOT / "deploy/docker-compose.prod.yml").read_text(encoding="utf-8")
    assert "SAHHAY_BACKEND_IMAGE" in prod_compose
    assert ":latest" not in prod_compose, "Production Compose must not use :latest"

    with tempfile.TemporaryDirectory(prefix="sahhay_dr_rollback_") as tmp:
        root = Path(tmp)
        assert_safe_isolated_dir(root)

        key = eb.generate_backup_key_b64()
        bundle = eb.create_encrypted_backup(
            repo_root=REPO_ROOT,
            output_dir=root / "backups",
            key_b64=key,
        )
        restore_dir = root / "restore"
        eb.verify_and_restore_backup(bundle_dir=bundle, restore_dir=restore_dir, key_b64=key)

        for rel in (
            "config/docker-compose.yml",
            "config/deploy/docker-compose.prod.yml",
            "config/deploy/Caddyfile",
            "config/deploy/monitoring/prometheus.yml",
            "config/deploy/monitoring/alerts.yml",
        ):
            assert (restore_dir / rel).is_file(), f"Missing restored config: {rel}"

        # Simulate missing component (e.g., deleted encrypted archive)
        missing_bundle = root / "missing_bundle"
        missing_bundle.mkdir()
        (missing_bundle / "manifest.json").write_text((bundle / "manifest.json").read_text(), encoding="utf-8")
        try:
            eb.verify_and_restore_backup(
                bundle_dir=missing_bundle,
                restore_dir=root / "r_missing",
                key_b64=key,
            )
            raise AssertionError("Expected FileNotFoundError for missing archive")
        except FileNotFoundError:
            pass

    elapsed = round(time.perf_counter() - t0, 3)
    print(f"DR_ROLLBACK_CONFIG_OK: duration_s={elapsed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
