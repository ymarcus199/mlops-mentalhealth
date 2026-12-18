"""Phase 28 encrypted backup, corruption detection, isolated restore, and metrics tests."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sqlite3
import sys

import joblib
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import encrypted_backup as eb  # noqa: E402


def _make_sample_sqlite(path: Path, table_sql: str, insert_sql: str) -> None:
    conn = sqlite3.connect(path.as_posix())
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(table_sql)
    conn.execute(insert_sql)
    conn.commit()
    conn.close()


def test_encrypted_backup_and_isolated_restore_end_to_end(tmp_path: Path) -> None:
    """Create AES-256-GCM backup of SQLite WAL DBs, MLflow artifacts, and MuRIL model, then restore."""
    repo_root = Path(__file__).resolve().parents[2]
    src_dir = tmp_path / "src"
    src_dir.mkdir()

    app_db = src_dir / "mann_saathi.db"
    _make_sample_sqlite(
        app_db,
        "CREATE TABLE users (id TEXT PRIMARY KEY, is_guest INTEGER)",
        "INSERT INTO users (id, is_guest) VALUES ('u-1', 1)",
    )
    mlflow_db = src_dir / "mlflow.db"
    _make_sample_sqlite(
        mlflow_db,
        "CREATE TABLE experiments (experiment_id INTEGER PRIMARY KEY, name TEXT)",
        "INSERT INTO experiments (experiment_id, name) VALUES (1, 'Sahhay-MuRIL-Experiments')",
    )
    mlruns_dir = src_dir / "mlruns" / "1" / "run_abc" / "artifacts"
    mlruns_dir.mkdir(parents=True)
    (mlruns_dir / "eval_report.json").write_text('{"macro_f1": 0.72}', encoding="utf-8")

    real_model_dir = repo_root / "backend/models/muril_calibrated_v2"
    expected_model_sha = hashlib.sha256(
        (real_model_dir / "muril_classifier.joblib").read_bytes()
    ).hexdigest()

    key_b64 = eb.generate_backup_key_b64()
    backup_out = tmp_path / "backups"
    status_file = tmp_path / "backup_status.json"

    bundle_dir = eb.create_encrypted_backup(
        repo_root=repo_root,
        output_dir=backup_out,
        key_b64=key_b64,
        key_id="test-v1",
        app_db_path=app_db,
        mlflow_db_path=mlflow_db,
        mlruns_dir=src_dir / "mlruns",
        model_dir=real_model_dir,
        status_file=status_file,
    )

    manifest_text = (bundle_dir / "manifest.json").read_text(encoding="utf-8")
    assert key_b64 not in manifest_text
    manifest = json.loads(manifest_text)
    assert manifest["encryption_algorithm"] == "AES-256-GCM"
    assert manifest["key_id"] == "test-v1"
    assert manifest["backup_format_version"] == "2.0"

    restore_dir = tmp_path / "isolated_restore"
    restored_manifest = eb.verify_and_restore_backup(
        bundle_dir=bundle_dir,
        restore_dir=restore_dir,
        key_b64=key_b64,
    )
    assert restored_manifest["backup_id"] == manifest["backup_id"]

    # Verify restored SQLite records and model SHA-256 + joblib load
    c_app = sqlite3.connect((restore_dir / "databases/mann_saathi.db").as_posix())
    assert c_app.execute("SELECT id FROM users").fetchone() == ("u-1",)
    c_app.close()

    c_mlf = sqlite3.connect((restore_dir / "databases/mlflow.db").as_posix())
    assert c_mlf.execute("SELECT name FROM experiments").fetchone() == ("Sahhay-MuRIL-Experiments",)
    c_mlf.close()

    restored_model = restore_dir / "model/muril_classifier.joblib"
    assert hashlib.sha256(restored_model.read_bytes()).hexdigest() == expected_model_sha
    loaded_artifact = joblib.load(restored_model)
    assert loaded_artifact is not None
    assert (restore_dir / "mlruns/1/run_abc/artifacts/eval_report.json").is_file()


def test_encrypted_backup_rejects_corruption_wrong_key_and_nonempty_target(tmp_path: Path) -> None:
    """Tampered archives, wrong keys, and non-empty restore targets must fail safely."""
    repo_root = Path(__file__).resolve().parents[2]
    src_db = tmp_path / "mann_saathi.db"
    _make_sample_sqlite(src_db, "CREATE TABLE t (x INT)", "INSERT INTO t VALUES (42)")

    key1 = eb.generate_backup_key_b64()
    key2 = eb.generate_backup_key_b64()
    bundle_dir = eb.create_encrypted_backup(
        repo_root=repo_root,
        output_dir=tmp_path / "backups",
        key_b64=key1,
        app_db_path=src_db,
    )

    # Wrong key fails
    with pytest.raises(ValueError, match="authentication failed"):
        eb.verify_and_restore_backup(
            bundle_dir=bundle_dir,
            restore_dir=tmp_path / "r_wrong_key",
            key_b64=key2,
        )

    # Non-empty target fails
    nonempty = tmp_path / "nonempty"
    nonempty.mkdir()
    (nonempty / "keep.txt").write_text("existing", encoding="utf-8")
    with pytest.raises(FileExistsError):
        eb.verify_and_restore_backup(
            bundle_dir=bundle_dir,
            restore_dir=nonempty,
            key_b64=key1,
        )

    # Corrupted encrypted payload fails SHA-256 / AES-GCM check
    enc_path = bundle_dir / "backup.tar.gz.enc"
    raw = bytearray(enc_path.read_bytes())
    raw[-1] ^= 0xFF
    enc_path.write_bytes(bytes(raw))
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        eb.verify_and_restore_backup(
            bundle_dir=bundle_dir,
            restore_dir=tmp_path / "r_corrupt",
            key_b64=key1,
        )


@pytest.mark.asyncio
async def test_backup_metrics_exposed_without_path_or_key_leakage(
    client, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Backup status gauges appear on /metrics without leaking file paths or keys."""
    status_file = tmp_path / "secret_backup_status.json"
    status_file.write_text(
        json.dumps(
            {
                "last_success_timestamp": 1797500000.0,
                "success": 1,
                "duration_seconds": 3.25,
                "size_bytes": 1048576,
                "verified": 1,
                "offsite_sync_status": 0,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("SAHHAY_BACKUP_STATUS_FILE", str(status_file))
    body = (await client.get("/metrics")).text
    assert "sahhay_last_backup_timestamp_seconds 1797500000.00" in body
    assert "sahhay_backup_success 1" in body
    assert "sahhay_backup_verified 1" in body
    assert "sahhay_backup_size_bytes 1048576" in body
    assert "sahhay_offsite_sync_status 0" in body
    assert "secret_backup_status.json" not in body
