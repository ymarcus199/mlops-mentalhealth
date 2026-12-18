"""Scenario A, D & E: Isolated SQLite DB recovery, key rotation, and corruption rejection."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import tempfile
import time

from _common import REPO_ROOT, assert_safe_isolated_dir, eb


def main() -> int:
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="sahhay_dr_db_") as tmp:
        root = Path(tmp)
        assert_safe_isolated_dir(root)

        src_db = root / "src" / "mann_saathi.db"
        src_db.parent.mkdir(parents=True)
        conn = sqlite3.connect(src_db.as_posix())
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("CREATE TABLE users (id TEXT PRIMARY KEY, is_guest INTEGER)")
        conn.execute("CREATE TABLE chat_messages (id TEXT PRIMARY KEY, content TEXT)")
        conn.execute("INSERT INTO users VALUES ('dr-user-1', 1)")
        conn.execute("INSERT INTO chat_messages VALUES ('msg-1', 'gAAAAAsynthetic_cipher')")
        conn.commit()
        conn.close()

        # Key rotation test: key1 encrypts backup1; key2 encrypts backup2; key1 still restores backup1
        key1 = eb.generate_backup_key_b64()
        key2 = eb.generate_backup_key_b64()

        b1 = eb.create_encrypted_backup(
            repo_root=REPO_ROOT,
            output_dir=root / "backups",
            key_b64=key1,
            key_id="key-v1",
            app_db_path=src_db,
        )
        b2 = eb.create_encrypted_backup(
            repo_root=REPO_ROOT,
            output_dir=root / "backups",
            key_b64=key2,
            key_id="key-v2",
            app_db_path=src_db,
        )

        r1 = root / "restore_1"
        m1 = eb.verify_and_restore_backup(bundle_dir=b1, restore_dir=r1, key_b64=key1)
        assert m1["key_id"] == "key-v1"
        rc = sqlite3.connect((r1 / "databases/mann_saathi.db").as_posix())
        assert rc.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert rc.execute("SELECT id FROM users").fetchone() == ("dr-user-1",)
        rc.close()

        # Wrong key fails safely
        try:
            eb.verify_and_restore_backup(bundle_dir=b2, restore_dir=root / "r_wrong", key_b64=key1)
            raise AssertionError("Expected wrong-key rejection")
        except ValueError:
            pass

        # Truncated archive fails safely
        b_trunc = root / "b_trunc"
        b_trunc.mkdir()
        (b_trunc / "manifest.json").write_text((b1 / "manifest.json").read_text(), encoding="utf-8")
        enc_bytes = (b1 / "backup.tar.gz.enc").read_bytes()
        (b_trunc / "backup.tar.gz.enc").write_bytes(enc_bytes[: len(enc_bytes) // 2])
        try:
            eb.verify_and_restore_backup(bundle_dir=b_trunc, restore_dir=root / "r_trunc", key_b64=key1)
            raise AssertionError("Expected truncated archive rejection")
        except ValueError:
            pass

        # Modified manifest SHA-256 fails safely
        b_badm = root / "b_badm"
        b_badm.mkdir()
        bad_m = json.loads((b1 / "manifest.json").read_text(encoding="utf-8"))
        bad_m["encrypted_archive_sha256"] = "0" * 64
        (b_badm / "manifest.json").write_text(json.dumps(bad_m), encoding="utf-8")
        (b_badm / "backup.tar.gz.enc").write_bytes(enc_bytes)
        try:
            eb.verify_and_restore_backup(bundle_dir=b_badm, restore_dir=root / "r_badm", key_b64=key1)
            raise AssertionError("Expected tampered manifest rejection")
        except ValueError:
            pass

    elapsed = round(time.perf_counter() - t0, 3)
    print(f"DR_DB_KEY_CORRUPTION_OK: duration_s={elapsed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
