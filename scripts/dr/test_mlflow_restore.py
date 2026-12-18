"""Scenario B: Isolated MLflow SQLite + artifact restoration verification."""

from __future__ import annotations

from pathlib import Path
import shutil
import sqlite3
import tempfile
import time

from mlflow.tracking import MlflowClient

from _common import BACKEND_DIR, REPO_ROOT, assert_safe_isolated_dir, eb


def main() -> int:
    t0 = time.perf_counter()
    host_mlflow_db = REPO_ROOT / "mlflow.db"
    host_mlruns = BACKEND_DIR / "mlruns"
    assert host_mlflow_db.is_file(), f"Missing host mlflow.db: {host_mlflow_db}"
    assert host_mlruns.is_dir(), f"Missing host mlruns: {host_mlruns}"

    with tempfile.TemporaryDirectory(prefix="sahhay_dr_mlflow_", ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        assert_safe_isolated_dir(root)

        key = eb.generate_backup_key_b64()
        bundle = eb.create_encrypted_backup(
            repo_root=REPO_ROOT,
            output_dir=root / "backups",
            key_b64=key,
            mlflow_db_path=host_mlflow_db,
            mlruns_dir=host_mlruns,
        )

        restore_dir = root / "restore"
        eb.verify_and_restore_backup(bundle_dir=bundle, restore_dir=restore_dir, key_b64=key)

        restored_db = restore_dir / "databases/mlflow.db"
        restored_mlruns = restore_dir / "mlruns"
        conn = sqlite3.connect(f"file:{restored_db.as_posix()}?mode=ro", uri=True)
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        conn.close()

        client = MlflowClient(tracking_uri=f"sqlite:///{restored_db.as_posix()}")
        exp = client.get_experiment_by_name("Sahhay-MuRIL-Experiments")
        assert exp is not None, "Missing Sahhay-MuRIL-Experiments in restored MLflow DB"
        runs = client.search_runs([exp.experiment_id])
        assert len(runs) >= 2, f"Expected >=2 runs, got {len(runs)}"

        # Check historical artifact resolution & Windows file: URI portability
        windows_uri_count = 0
        resolved_count = 0
        for run in runs:
            uri = run.info.artifact_uri
            if uri.startswith("file:D:") or uri.startswith("file:///D:"):
                windows_uri_count += 1
                # Map historical .../backend/mlruns/<rel> into restored_mlruns/<rel>
                marker = "mlruns/"
                if marker in uri:
                    rel = uri.split(marker, 1)[1]
                    candidate = restored_mlruns / rel
                    if candidate.is_dir() and any(candidate.rglob("*")):
                        resolved_count += 1

        assert resolved_count == len(runs), (
            f"Expected {len(runs)} restored artifact dirs, resolved {resolved_count}"
        )
        engine = getattr(getattr(getattr(client, "_tracking_client", None), "store", None), "engine", None)
        if engine is not None:
            engine.dispose()

    elapsed = round(time.perf_counter() - t0, 3)
    print(
        f"DR_MLFLOW_RESTORE_OK: runs={len(runs)} windows_uris={windows_uri_count} "
        f"restored_artifacts={resolved_count} duration_s={elapsed}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
