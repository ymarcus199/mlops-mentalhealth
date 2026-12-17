#!/usr/bin/env bash
set -euo pipefail

# Verify an existing Sahhay backup directory (manifest, SHA-256 checksums, SQLite integrity, tarballs).

if [ $# -ne 1 ]; then
  echo "Usage: $0 <backup_dir>" >&2
  exit 2
fi

BACKUP_DIR="$1"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

test -d "$BACKUP_DIR"
test -f "$BACKUP_DIR/manifest.json"
test -f "$BACKUP_DIR/SHA256SUMS"

(
  cd "$BACKUP_DIR"
  sha256sum -c SHA256SUMS
)

python3 -c '
import hashlib, json, pathlib, sqlite3, sys
bdir = pathlib.Path(sys.argv[1])
repo = pathlib.Path(sys.argv[2])
manifest = json.loads((bdir / "manifest.json").read_text(encoding="utf-8"))
for key in ("created_utc", "tier", "sqlite_integrity", "production_model_sha256", "files"):
    assert key in manifest, f"Missing manifest key: {key}"
for rel in ("databases/mann_saathi.db", "databases/mlflow.db", "archives/mlflow_artifacts.tar.gz", "archives/historical_mlruns.tar.gz", "archives/muril_calibrated_v2.tar.gz"):
    assert (bdir / rel).is_file(), f"Missing backup file: {rel}"

for db_rel in ("databases/mann_saathi.db", "databases/mlflow.db"):
    c = sqlite3.connect(f"file:{(bdir / db_rel).as_posix()}?mode=ro", uri=True)
    assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    c.close()

live_model_sha = hashlib.sha256((repo / "backend/models/muril_calibrated_v2/muril_classifier.joblib").read_bytes()).hexdigest()
assert manifest["production_model_sha256"] == live_model_sha, "Model SHA-256 mismatch"
print("MANIFEST_AND_SQLITE_VERIFY_OK:", bdir.name)
' "$BACKUP_DIR" "$REPO_ROOT"

for tgz in "$BACKUP_DIR"/archives/*.tar.gz; do
  tar -tzf "$tgz" >/dev/null
  echo "ARCHIVE_OK: $(basename "$tgz")"
done

echo "BACKUP_VERIFICATION_PASS: $BACKUP_DIR"
