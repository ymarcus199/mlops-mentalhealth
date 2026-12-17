#!/usr/bin/env bash
set -euo pipefail

# Non-destructive backup for Sahhay persistent databases, MLflow artifacts, and MuRIL model.
# Stores backups outside the Git repository (default: /mnt/d/SahhayBackups).
# Never modifies live volumes, overwrites existing backups, or logs/stores .env secrets.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_ROOT="${SAHHAY_BACKUP_ROOT:-/mnt/d/SahhayBackups}"
TIER="daily"
INCLUDE_HF_CACHE="no"
PRUNE="no"

while [ $# -gt 0 ]; do
  case "$1" in
    --tier)
      TIER="${2:-}"
      shift 2
      ;;
    --backup-root)
      BACKUP_ROOT="${2:-}"
      shift 2
      ;;
    --include-hf-cache)
      INCLUDE_HF_CACHE="yes"
      shift
      ;;
    --prune)
      PRUNE="yes"
      shift
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

case "$TIER" in
  daily|weekly|monthly) ;;
  *)
    echo "ERROR: --tier must be daily, weekly, or monthly (got '$TIER')." >&2
    exit 2
    ;;
esac

for cmd in docker python3 sha256sum tar df; do
  command -v "$cmd" >/dev/null
done

mkdir -p "$BACKUP_ROOT/$TIER"
AVAIL_KB="$(df -Pk "$BACKUP_ROOT/$TIER" | awk 'NR==2 {print $4}')"
MIN_KB=512000
if [ "$INCLUDE_HF_CACHE" = "yes" ]; then
  MIN_KB=3145728
fi
if [ "$AVAIL_KB" -lt "$MIN_KB" ]; then
  echo "ERROR: Insufficient free space in $BACKUP_ROOT/$TIER (${AVAIL_KB}K < ${MIN_KB}K)." >&2
  exit 1
fi

TS="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET_DIR="$BACKUP_ROOT/$TIER/sahhay_backup_$TS"
if [ -e "$TARGET_DIR" ]; then
  echo "ERROR: Backup directory already exists: $TARGET_DIR" >&2
  exit 1
fi
mkdir -p "$TARGET_DIR/databases" "$TARGET_DIR/archives"
chmod 700 "$TARGET_DIR"

# 1. Consistent read-only SQLite Online Backup API snapshots from named volumes
docker run --rm \
  -v mlops-mentalhealth_sahhay_app_db:/src_app:ro \
  -v mlops-mentalhealth_mlflow_data:/src_mlflow:ro \
  -v "$TARGET_DIR/databases:/out" \
  mlops-mentalhealth-backend:latest \
  python -c '
import os, sqlite3

pairs = [
    ("/src_app/mann_saathi.db", "/out/mann_saathi.db"),
    ("/src_mlflow/mlflow.db", "/out/mlflow.db"),
]
for src_path, dst_path in pairs:
    assert os.path.isfile(src_path), f"Missing source DB: {src_path}"
    src = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True, timeout=5.0)
    dst = sqlite3.connect(dst_path)
    src.backup(dst)
    assert dst.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    dst.close()
    src.close()
    print("SQLITE_BACKUP_OK:", os.path.basename(dst_path))
'
chmod 600 "$TARGET_DIR/databases/"*.db

# 2. Named volume & host artifact archives (never includes .env or secrets)
docker run --rm \
  -v mlops-mentalhealth_mlflow_artifacts:/src_artifacts:ro \
  -v "$TARGET_DIR/archives:/out" \
  alpine:3.20 \
  tar -czf /out/mlflow_artifacts.tar.gz -C /src_artifacts .

tar -czf "$TARGET_DIR/archives/historical_mlruns.tar.gz" -C "$REPO_ROOT/backend" mlruns
tar -czf "$TARGET_DIR/archives/muril_calibrated_v2.tar.gz" -C "$REPO_ROOT/backend/models" muril_calibrated_v2

if [ "$INCLUDE_HF_CACHE" = "yes" ]; then
  docker run --rm \
    -v mlops-mentalhealth_hf_cache:/src_hf:ro \
    -v "$TARGET_DIR/archives:/out" \
    alpine:3.20 \
    tar -czf /out/hf_cache.tar.gz -C /src_hf .
fi

# 3. Manifest (no secrets or PII) & SHA-256 checksums
MODEL_SHA="$(sha256sum "$REPO_ROOT/backend/models/muril_calibrated_v2/muril_classifier.joblib" | cut -d ' ' -f 1)"
python3 -c '
import json, pathlib, sys
target = pathlib.Path(sys.argv[1])
tier = sys.argv[2]
ts = sys.argv[3]
include_hf = sys.argv[4] == "yes"
model_sha = sys.argv[5]
files = sorted(p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file())
manifest = {
    "created_utc": ts,
    "tier": tier,
    "include_hf_cache": include_hf,
    "sqlite_integrity": "ok",
    "production_model_sha256": model_sha,
    "retention_policy": {"daily": 7, "weekly": 4, "monthly": 3},
    "files": files,
}
(target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
' "$TARGET_DIR" "$TIER" "$TS" "$INCLUDE_HF_CACHE" "$MODEL_SHA"

(
  cd "$TARGET_DIR"
  find databases archives manifest.json -type f | sort | xargs sha256sum > SHA256SUMS
  chmod 600 SHA256SUMS manifest.json
)

# 4. Optional retention pruning (disabled by default; never deletes the last backup)
if [ "$PRUNE" = "yes" ]; then
  case "$TIER" in
    daily) KEEP=7 ;;
    weekly) KEEP=4 ;;
    monthly) KEEP=3 ;;
  esac
  mapfile -t ALL_BACKUPS < <(ls -1dt "$BACKUP_ROOT/$TIER"/sahhay_backup_* 2>/dev/null || true)
  if [ "${#ALL_BACKUPS[@]}" -gt "$KEEP" ]; then
    for old_dir in "${ALL_BACKUPS[@]:$KEEP}"; do
      rm -rf -- "$old_dir"
      echo "PRUNED_OLD_BACKUP: $old_dir"
    done
  fi
fi

echo "BACKUP_COMPLETE: $TARGET_DIR"
