"""Encrypted backup, integrity verification, and isolated restore for Sahhay (AES-256-GCM)."""

from __future__ import annotations

import argparse
import base64
from datetime import UTC, datetime
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import time
import uuid

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

BACKUP_FORMAT_VERSION = "2.0"
ENCRYPTION_ALGORITHM = "AES-256-GCM"
MAGIC_HEADER = b"SAHHAYBK2"


def generate_backup_key_b64() -> str:
    """Generate a URL-safe base64-encoded 256-bit AES-GCM key."""
    return base64.urlsafe_b64encode(AESGCM.generate_key(bit_length=256)).decode("ascii")


def _decode_key(key_b64: str) -> bytes:
    raw = base64.urlsafe_b64decode(key_b64.strip().encode("ascii"))
    if len(raw) != 32:
        raise ValueError("Backup key must decode to exactly 32 bytes (256 bits).")
    return raw


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sqlite_consistent_snapshot(src_db: Path, dst_db: Path) -> None:
    """Create a consistent SQLite snapshot using the Online Backup API (read-only source)."""
    if not src_db.is_file():
        raise FileNotFoundError(f"Missing SQLite database: {src_db}")
    dst_db.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(f"file:{src_db.as_posix()}?mode=ro", uri=True, timeout=5.0)
    dst = sqlite3.connect(dst_db.as_posix())
    try:
        src.backup(dst)
        check = dst.execute("PRAGMA integrity_check").fetchone()
        if not check or check[0] != "ok":
            raise RuntimeError(f"SQLite integrity check failed for {src_db.name}: {check}")
    finally:
        dst.close()
        src.close()


def _git_head_sha(repo_root: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return res.stdout.strip() if res.returncode == 0 else "unknown"
    except Exception:
        return "unknown"


def _encrypt_bytes(plaintext: bytes, key_b64: str, aad: bytes) -> bytes:
    """Encrypt bytes with AES-256-GCM using a unique 96-bit nonce and AAD."""
    key = _decode_key(key_b64)
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, aad)
    return MAGIC_HEADER + nonce + ciphertext


def _decrypt_bytes(blob: bytes, key_b64: str, aad: bytes) -> bytes:
    """Decrypt and authenticate AES-256-GCM payload; raises ValueError on tampering."""
    if not blob.startswith(MAGIC_HEADER) or len(blob) < len(MAGIC_HEADER) + 12 + 16:
        raise ValueError("Corrupted or invalid encrypted backup header.")
    nonce_start = len(MAGIC_HEADER)
    nonce = blob[nonce_start : nonce_start + 12]
    ciphertext = blob[nonce_start + 12 :]
    key = _decode_key(key_b64)
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, aad)
    except InvalidTag as exc:
        raise ValueError("Encrypted backup authentication failed (corrupted archive or wrong key).") from exc


def create_encrypted_backup(
    *,
    repo_root: Path,
    output_dir: Path,
    key_b64: str,
    key_id: str = "primary-v1",
    app_db_path: Path | None = None,
    mlflow_db_path: Path | None = None,
    mlruns_dir: Path | None = None,
    model_dir: Path | None = None,
    status_file: Path | None = None,
) -> Path:
    """Create a consistent, encrypted backup bundle with manifest and SHA-256 checksums."""
    t0 = time.perf_counter()
    output_dir.mkdir(parents=True, exist_ok=True)
    backup_id = f"sahhay_enc_{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}_{uuid.uuid4().hex[:8]}"
    bundle_dir = output_dir / backup_id
    if bundle_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing backup directory: {bundle_dir}")
    bundle_dir.mkdir(parents=True, exist_ok=False)

    staging = bundle_dir / "_staging"
    staging.mkdir(parents=True, exist_ok=True)
    try:
        components: list[str] = []
        file_sizes: dict[str, int] = {}
        sha256_hashes: dict[str, str] = {}

        if app_db_path is not None:
            dst_app = staging / "databases" / "mann_saathi.db"
            _sqlite_consistent_snapshot(app_db_path, dst_app)
            components.append("app_database")

        if mlflow_db_path is not None:
            dst_mlf = staging / "databases" / "mlflow.db"
            _sqlite_consistent_snapshot(mlflow_db_path, dst_mlf)
            components.append("mlflow_database")

        if mlruns_dir is not None and mlruns_dir.is_dir():
            shutil.copytree(mlruns_dir, staging / "mlruns")
            components.append("mlflow_artifacts")

        if model_dir is not None and model_dir.is_dir():
            shutil.copytree(model_dir, staging / "model")
            components.append("muril_model")

        # Essential deployment, monitoring & versioning configs (never .env or secrets)
        cfg_dst = staging / "config"
        cfg_dst.mkdir(parents=True, exist_ok=True)
        for rel in (
            "docker-compose.yml",
            "deploy/docker-compose.prod.yml",
            "deploy/Caddyfile",
            "deploy/.env.production.example",
            "deploy/monitoring/prometheus.yml",
            "deploy/monitoring/alerts.yml",
            "backend/requirements.txt",
            "backend/requirements-ml.txt",
            "backend/data/dataset_manifest.json",
        ):
            src_cfg = repo_root / rel
            if src_cfg.is_file():
                dst_cfg = cfg_dst / rel
                dst_cfg.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_cfg, dst_cfg)
        components.append("configs")

        for item in sorted(p for p in staging.rglob("*") if p.is_file()):
            rel_name = item.relative_to(staging).as_posix()
            file_sizes[rel_name] = item.stat().st_size
            sha256_hashes[rel_name] = _sha256_file(item)

        tar_buf = io.BytesIO()
        with tarfile.open(fileobj=tar_buf, mode="w:gz") as tf:
            for item in sorted(p for p in staging.rglob("*") if p.is_file()):
                tf.add(item, arcname=item.relative_to(staging).as_posix())
        tar_bytes = tar_buf.getvalue()

        aad = f"{backup_id}|{BACKUP_FORMAT_VERSION}".encode()
        enc_bytes = _encrypt_bytes(tar_bytes, key_b64, aad)
        enc_path = bundle_dir / "backup.tar.gz.enc"
        enc_path.write_bytes(enc_bytes)

        manifest = {
            "backup_id": backup_id,
            "created_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "backup_format_version": BACKUP_FORMAT_VERSION,
            "encryption_algorithm": ENCRYPTION_ALGORITHM,
            "key_id": key_id,
            "app_version": "0.1.0",
            "model_version": "muril_calibrated_v2",
            "git_commit_sha": _git_head_sha(repo_root),
            "source_components": components,
            "encrypted_archive_size": len(enc_bytes),
            "encrypted_archive_sha256": _sha256_file(enc_path),
            "file_sizes": file_sizes,
            "sha256_hashes": sha256_hashes,
        }
        manifest_path = bundle_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        if status_file is not None:
            status_file.parent.mkdir(parents=True, exist_ok=True)
            status_payload = {
                "last_success_timestamp": time.time(),
                "success": 1,
                "duration_seconds": round(time.perf_counter() - t0, 4),
                "size_bytes": len(enc_bytes),
                "verified": 1,
                "offsite_sync_status": 0,
            }
            status_file.write_text(json.dumps(status_payload, indent=2) + "\n", encoding="utf-8")

        return bundle_dir
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def verify_and_restore_backup(
    *,
    bundle_dir: Path,
    restore_dir: Path,
    key_b64: str,
) -> dict[str, object]:
    """Verify manifest, encrypted archive SHA-256, AES-GCM tag, and restore to isolated dir."""
    manifest_path = bundle_dir / "manifest.json"
    enc_path = bundle_dir / "backup.tar.gz.enc"
    if not manifest_path.is_file() or not enc_path.is_file():
        raise FileNotFoundError(f"Incomplete backup bundle: {bundle_dir}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    actual_enc_sha = _sha256_file(enc_path)
    if actual_enc_sha != manifest["encrypted_archive_sha256"]:
        raise ValueError("Encrypted archive SHA-256 mismatch (corrupted or tampered file).")

    aad = f"{manifest['backup_id']}|{manifest['backup_format_version']}".encode()
    tar_bytes = _decrypt_bytes(enc_path.read_bytes(), key_b64, aad)

    if restore_dir.exists() and any(restore_dir.iterdir()):
        raise FileExistsError(f"Refusing to restore into non-empty directory: {restore_dir}")
    restore_dir.mkdir(parents=True, exist_ok=True)

    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tf:
        tf.extractall(restore_dir, filter="data")

    for rel_name, expected_sha in manifest["sha256_hashes"].items():
        restored_file = restore_dir / rel_name
        if not restored_file.is_file():
            raise FileNotFoundError(f"Restored file missing: {rel_name}")
        if _sha256_file(restored_file) != expected_sha:
            raise ValueError(f"Restored file SHA-256 mismatch: {rel_name}")

    for db_rel in ("databases/mann_saathi.db", "databases/mlflow.db"):
        db_file = restore_dir / db_rel
        if db_file.is_file():
            conn = sqlite3.connect(f"file:{db_file.as_posix()}?mode=ro", uri=True)
            try:
                chk = conn.execute("PRAGMA integrity_check").fetchone()
                if not chk or chk[0] != "ok":
                    raise RuntimeError(f"Restored SQLite integrity failed: {db_rel}")
            finally:
                conn.close()

    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Sahhay encrypted backup & isolated restore CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("keygen", help="Generate a new 256-bit base64 backup key")

    p_bak = sub.add_parser("backup", help="Create an encrypted backup bundle")
    p_bak.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    p_bak.add_argument("--output-dir", type=Path, required=True)
    p_bak.add_argument("--app-db", type=Path, default=None)
    p_bak.add_argument("--mlflow-db", type=Path, default=None)
    p_bak.add_argument("--mlruns-dir", type=Path, default=None)
    p_bak.add_argument("--model-dir", type=Path, default=None)
    p_bak.add_argument("--key-id", default=os.environ.get("SAHHAY_BACKUP_KEY_ID", "primary-v1"))
    p_bak.add_argument("--status-file", type=Path, default=None)

    p_res = sub.add_parser("restore", help="Verify and restore into an isolated empty directory")
    p_res.add_argument("--bundle-dir", type=Path, required=True)
    p_res.add_argument("--restore-dir", type=Path, required=True)

    args = parser.parse_args()
    if args.cmd == "keygen":
        print(generate_backup_key_b64())
        return 0

    key_b64 = os.environ.get("SAHHAY_BACKUP_KEY_B64", "").strip()
    if not key_b64:
        print("ERROR: SAHHAY_BACKUP_KEY_B64 environment variable must be set.", file=sys.stderr)
        return 2

    if args.cmd == "backup":
        bundle = create_encrypted_backup(
            repo_root=args.repo_root,
            output_dir=args.output_dir,
            key_b64=key_b64,
            key_id=args.key_id,
            app_db_path=args.app_db,
            mlflow_db_path=args.mlflow_db,
            mlruns_dir=args.mlruns_dir,
            model_dir=args.model_dir,
            status_file=args.status_file,
        )
        print(f"ENCRYPTED_BACKUP_OK: {bundle.name}")
        return 0

    manifest = verify_and_restore_backup(
        bundle_dir=args.bundle_dir,
        restore_dir=args.restore_dir,
        key_b64=key_b64,
    )
    print(f"ENCRYPTED_RESTORE_OK: {manifest['backup_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
