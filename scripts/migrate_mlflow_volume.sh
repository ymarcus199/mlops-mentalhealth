#!/usr/bin/env bash
set -euo pipefail

# Non-destructive migration of host mlflow.db into the Docker named volume 'mlflow_data'.
# Never deletes or overwrites existing databases, backups, or volume contents.

STAGE="preflight"
BACKEND_STOPPED="no"
PARTIAL_COPY="no"
BACKUP_FILE=""

on_err() {
  local rc=$?
  echo "ERROR: Migration failed at stage='$STAGE' exit_code=$rc backend_stopped=$BACKEND_STOPPED partial_copy=$PARTIAL_COPY" >&2
  echo "Host mlflow.db was not modified. Backup file: ${BACKUP_FILE:-none}" >&2
  echo "Recovery: Do NOT auto-start backend blindly if partial_copy=yes. Inspect volume /target, then run 'docker compose start backend' once safe." >&2
  exit "$rc"
}
trap on_err ERR

# Preflight checks BEFORE stopping backend
test -f docker-compose.yml
test -f mlflow.db
for cmd in docker python3 sha256sum stat; do
  command -v "$cmd" >/dev/null
done
docker compose config --quiet

STAGE="stop_backend"
if [ -n "$(docker compose ps -q backend)" ]; then
  docker compose stop backend
  BACKEND_STOPPED="yes"
fi
test -z "$(docker compose ps -q backend)"

STAGE="hash_host_db"
HOST_SHA_BEFORE="$(sha256sum mlflow.db | cut -d " " -f 1)"
echo "HOST_MLFLOW_DB_SHA256_BEFORE=$HOST_SHA_BEFORE"

STAGE="backup_and_verify_sqlite"
BACKUP_FILE="mlflow.db.bak.$(date +%Y%m%d%H%M%S)"
python3 -c '
import os, sqlite3, sys
backup_file = sys.argv[1]
with open(backup_file, "xb"):
    pass
os.chmod(backup_file, 0o600)

src = sqlite3.connect("file:mlflow.db?mode=ro", uri=True)
dst = sqlite3.connect(backup_file)
src.backup(dst)
assert dst.execute("PRAGMA integrity_check").fetchone()[0] == "ok"

src_exps = sorted(src.execute("SELECT experiment_id, name FROM experiments").fetchall())
dst_exps = sorted(dst.execute("SELECT experiment_id, name FROM experiments").fetchall())
assert src_exps == dst_exps

src_runs = sorted(src.execute("SELECT run_uuid, experiment_id, status FROM runs").fetchall())
dst_runs = sorted(dst.execute("SELECT run_uuid, experiment_id, status FROM runs").fetchall())
assert src_runs == dst_runs

exp = dst.execute("SELECT experiment_id FROM experiments WHERE name=?", ("Sahhay-MuRIL-Experiments",)).fetchone()
assert exp is not None
runs = dict(dst.execute("SELECT run_uuid, status FROM runs WHERE experiment_id=?", (exp[0],)).fetchall())
assert runs.get("aaea9f1104514937b2728cf303fce30e") == "FINISHED"
assert runs.get("9dfdc209ee3343129c6f2e22c72a0751") == "FINISHED"
dst.close()
src.close()
assert os.path.isfile(backup_file) and os.path.getsize(backup_file) > 0
print("BACKUP_VERIFIED:", backup_file, "exps=", len(dst_exps), "runs=", len(dst_runs))
' "$BACKUP_FILE"

BACKUP_SHA="$(sha256sum "$BACKUP_FILE" | cut -d " " -f 1)"
echo "BACKUP_SHA256=$BACKUP_SHA"

STAGE="discover_and_validate_volume"
docker compose create backend
CID="$(docker compose ps -a -q backend)"
test -n "$CID" && test "$(printf '%s\n' "$CID" | wc -l)" -eq 1
PROJECT="$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' "$CID")"
test -n "$PROJECT"
MOUNT_INFO="$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/app/mlflow_data"}}{{.Type}}|{{.Name}}{{end}}{{end}}' "$CID")"
test "${MOUNT_INFO%%|*}" = "volume"
VOL_NAME="${MOUNT_INFO#*|}"
test -n "$VOL_NAME"
test "$(docker volume inspect --format '{{index .Labels "com.docker.compose.project"}}' "$VOL_NAME")" = "$PROJECT"
test "$(docker volume inspect --format '{{index .Labels "com.docker.compose.volume"}}' "$VOL_NAME")" = "mlflow_data"

STAGE="copy_to_volume_and_verify"
PARTIAL_COPY="yes"
docker run --rm -e BACKUP_FILE="$BACKUP_FILE" -e BACKUP_SHA="$BACKUP_SHA" -v "${VOL_NAME}:/target" -v "$(pwd):/src:ro" alpine:3.20 sh -eu -c '
  if [ -e /target/mlflow.db ] || [ -e /target/mlflow.db-wal ] || [ -e /target/mlflow.db-shm ] || [ -e /target/mlflow.db-journal ] || [ -n "$(ls -A /target)" ]; then
    echo "ABORT: /target already contains database/sidecar/unexpected files; refusing to overwrite."
    exit 1
  fi
  chown 10001:10001 /target && chmod 750 /target
  cp "/src/$BACKUP_FILE" /target/mlflow.db
  chown 10001:10001 /target/mlflow.db && chmod 640 /target/mlflow.db
  test "$(stat -c "%u:%g %a" /target)" = "10001:10001 750"
  test "$(stat -c "%u:%g %a" /target/mlflow.db)" = "10001:10001 640"
  TARGET_SHA="$(sha256sum /target/mlflow.db | cut -d " " -f 1)"
  test "$TARGET_SHA" = "$BACKUP_SHA"
'
PARTIAL_COPY="no"

STAGE="verify_host_unchanged"
HOST_SHA_AFTER="$(sha256sum mlflow.db | cut -d " " -f 1)"
echo "HOST_MLFLOW_DB_SHA256_AFTER=$HOST_SHA_AFTER"
test "$HOST_SHA_BEFORE" = "$HOST_SHA_AFTER"
echo "MIGRATION_COMPLETE: mlflow.db copied safely into volume '$VOL_NAME'."
