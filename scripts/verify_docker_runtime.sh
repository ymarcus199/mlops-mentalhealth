#!/usr/bin/env bash
set -euo pipefail

# Phase 7.8 Docker runtime verification for Sahhay backend.
# Persistent writes performed during execution:
#   1. hf_cache (/app/.cache/huggingface): populates/reuses google/muril-base-cased cache.
#   2. sahhay_app_db (/app/data_db/mann_saathi.db): inserts 1 guest user, 1 chat session, and chat messages.
#   3. mlflow_data (/app/mlflow_data/mlflow.db): logs 1 smoke run ('phase78-smoke-*').
#   4. mlflow_artifacts (/app/mlruns): stores 1 smoke artifact ('smoke/smoke_note.txt').
# Never removes volumes or runs 'docker compose down -v'.

wait_for_health() {
  for i in $(seq 1 24); do
    if curl -fsS "http://127.0.0.1:8000/api/health" >/dev/null 2>&1; then
      return 0
    fi
    sleep 5
  done
  echo "ERROR: /api/health did not become ready within 120s"
  return 1
}

check_health_schema() {
  curl -fsS "http://127.0.0.1:8000/api/health" | python3 -c '
import json, sys
h = json.load(sys.stdin)
assert set(h.keys()) == {"status", "database", "encryption", "environment", "ml"}, h
assert h["status"] == "healthy" and h["database"] == "ok" and h["encryption"] == "active", h
ml = h["ml"]
assert set(ml.keys()) == {"distress", "emotion", "distress_mode", "emotion_mode", "active_encoder"}, ml
assert set(ml["distress"].keys()) == {"mode", "model_name", "timestamp"}, ml["distress"]
print("HEALTH_OK:", ml["distress"])
'
}

snapshot_volumes() {
  local cid="$1"
  local mounts_json
  mounts_json="$(docker inspect --format '{{json .Mounts}}' "$cid")"
  python3 -c '
import json, subprocess, sys
mounts = {m["Destination"]: m for m in json.loads(sys.argv[1])}
targets = ["/app/.cache/huggingface", "/app/mlruns", "/app/mlflow_data", "/app/data_db"]
for dest in targets:
    m = mounts.get(dest)
    assert m is not None and m.get("Type") == "volume" and m.get("Name"), f"Missing volume mount for {dest}: {m}"
    vol_name = m["Name"]
    created = subprocess.check_output(
        ["docker", "volume", "inspect", "--format", "{{.CreatedAt}}", vol_name],
        text=True,
    ).strip()
    print(f"{dest}|{vol_name}|{created}")
' "$mounts_json"
}

docker compose config --quiet
docker compose build backend
docker compose up -d backend
wait_for_health
CID="$(docker compose ps -a -q backend)"
test -n "$CID" && test "$(printf '%s\n' "$CID" | wc -l)" -eq 1
test "$(docker compose exec -T backend id -u | tr -d '\r')" = "10001"
docker compose exec -T backend test ! -f /app/.env
docker compose exec -T backend sh -eu -c 'test -w /app/mlflow_data && test -w /app/mlruns && test -w /app/data_db'

VOL_SNAPSHOT_BEFORE="$(snapshot_volumes "$CID")"
check_health_schema

docker compose exec -T backend python -c '
import math
from app.services.distress import load_distress_model, get_distress_status, predict_distress
load_distress_model(background=False)
st = get_distress_status()
assert st["mode"] == "trained" and st["model_name"] == "MuRIL-MLPClassifier", st
res = predict_distress("I feel overwhelmed with semester deadlines and cannot sleep.")
assert set(res.keys()) == {"level", "probabilities", "is_rule_based"}, res
assert res["level"] in {"low", "moderate", "severe"}
assert isinstance(res["is_rule_based"], bool)
probs = res["probabilities"]
assert set(probs.keys()) == {"low", "moderate", "severe"}
assert all(isinstance(v, (int, float)) and math.isfinite(v) and 0.0 <= v <= 1.0 for v in probs.values())
assert abs(sum(probs.values()) - 1.0) < 1e-3
print("MURIL_WARM_OK:", st["model_name"], res["level"])
'
docker compose exec -T -e HF_HUB_OFFLINE=1 backend python -c '
import math
from app.services.distress import load_distress_model, predict_distress
load_distress_model(background=False)
res = predict_distress("I feel overwhelmed with semester deadlines and cannot sleep.")
assert res["level"] in {"low", "moderate", "severe"}
assert all(isinstance(v, (int, float)) and math.isfinite(v) and 0.0 <= v <= 1.0 for v in res["probabilities"].values())
print("MURIL_HF_OFFLINE_OK:", res["level"])
'

AUTH_JSON="$(curl -fsS -X POST "http://127.0.0.1:8000/api/auth/guest" -H 'Content-Type: application/json' -d '{"language":"en"}')"
TOKEN="$(python3 -c '
import json, sys
d = json.load(sys.stdin)
assert set(d.keys()) == {"access_token", "token_type", "user_id", "is_guest"}, d
assert d["token_type"] == "bearer" and d["is_guest"] is True and d["access_token"]
print(d["access_token"])
' <<< "$AUTH_JSON")"

CHAT_JSON="$(curl -fsS -X POST "http://127.0.0.1:8000/api/chat/message" -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"content":"I feel overwhelmed with semester deadlines and cannot sleep."}')"
SESSION_ID="$(python3 -c '
import json, sys
d = json.load(sys.stdin)
assert set(d.keys()) == {"reply", "session_id", "language", "distress_level", "emotions", "crisis", "sos", "suggested_resources", "suggest_mood_entry"}, d
assert d["session_id"] and d["reply"]
print(d["session_id"])
' <<< "$CHAT_JSON")"

RUN_ID="$(docker compose exec -T backend python -c '
import os, tempfile, time, mlflow
mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
mlflow.set_experiment(os.environ["MLFLOW_EXPERIMENT_NAME"])
with mlflow.start_run(run_name=f"phase78-smoke-{int(time.time())}") as run:
    mlflow.log_param("smoke_check", "phase78")
    mlflow.log_metric("smoke_ok", 1.0)
    with tempfile.TemporaryDirectory() as d:
        fp = os.path.join(d, "smoke_note.txt")
        with open(fp, "w", encoding="utf-8") as f:
            f.write("phase78-artifact-ok\n")
        mlflow.log_artifact(fp, artifact_path="smoke")
    print(run.info.run_id)
' | tail -n 1 | tr -d '\r')"
test -n "$RUN_ID"

docker compose config --format json | python3 -c '
import json, sys
cfg = json.load(sys.stdin)
grace = cfg["services"]["backend"].get("stop_grace_period")
if grace is None:
    print("EXPLICIT_STOP_GRACE_PERIOD: none")
    print("DOCKER_DEFAULT_STOP_TIMEOUT: 10s (SIGTERM)")
else:
    print("EXPLICIT_STOP_GRACE_PERIOD:", grace)
'
docker compose stop backend
EXIT_STATE="$(docker inspect --format '{{.State.ExitCode}} {{.State.OOMKilled}}' "$CID")"
echo "CONTAINER_EXIT_STATUS: $EXIT_STATE"
test "$EXIT_STATE" = "0 false"

if ! SHUTDOWN_LOGS="$(docker compose logs --no-color --tail=100 backend 2>&1)"; then
  echo "SHUTDOWN_LOGS_RETRIEVAL: FAIL"
  exit 1
fi
if ! grep -qiE 'Application shutdown complete|Shutting down' <<< "$SHUTDOWN_LOGS"; then
  echo "APP_SHUTDOWN_LOGS: MISSING"
  exit 1
fi
echo "APP_SHUTDOWN_LOGS: PASS"

docker compose up -d --force-recreate backend
wait_for_health
CID_NEW="$(docker compose ps -a -q backend)"
test -n "$CID_NEW" && test "$(printf '%s\n' "$CID_NEW" | wc -l)" -eq 1 && test "$CID" != "$CID_NEW"
VOL_SNAPSHOT_AFTER="$(snapshot_volumes "$CID_NEW")"
test "$VOL_SNAPSHOT_BEFORE" = "$VOL_SNAPSHOT_AFTER"

check_health_schema
docker compose exec -T backend python -c '
from app.services.distress import load_distress_model, get_distress_status
load_distress_model(background=False)
assert get_distress_status()["mode"] == "trained"
print("POST_RECREATE_MODEL_OK")
'
curl -fsS -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:8000/api/chat/history?session_id=$SESSION_ID" | python3 -c '
import json, sys
session_id = sys.argv[1]
msgs = json.load(sys.stdin)
assert isinstance(msgs, list) and len(msgs) >= 2
assert {m["role"] for m in msgs} >= {"user", "assistant"}
expected_fields = {"id", "session_id", "role", "content", "language", "distress_level", "emotions", "crisis_flag", "created_at"}
assert all(set(m.keys()) == expected_fields and m["session_id"] == session_id for m in msgs)
print("DB_PERSIST_OK:", len(msgs))
' "$SESSION_ID"

docker compose exec -T -e TEST_RUN_ID="$RUN_ID" backend python -c '
import hashlib, os, tempfile
from pathlib import Path
from mlflow.tracking import MlflowClient

run_id = os.environ["TEST_RUN_ID"]
c = MlflowClient(tracking_uri=os.environ["MLFLOW_TRACKING_URI"])
hist = c.get_experiment_by_name("Sahhay-MuRIL-Experiments")
assert hist is not None
hist_runs = {r.info.run_id: r.info.status for r in c.search_runs([hist.experiment_id])}
assert hist_runs.get("aaea9f1104514937b2728cf303fce30e") == "FINISHED"
assert hist_runs.get("9dfdc209ee3343129c6f2e22c72a0751") == "FINISHED"

expected_hist = {
    "aaea9f1104514937b2728cf303fce30e": {
        "model/config.json": "44103c6a49082563ec72809eeeeab4f84508a96085f761e17295d857d41852bf",
        "model/muril_classifier.joblib": "b0cd7caf7f6af9dbed63026b66da6e978bf2214e7594e65f2f339eec22daf78a",
        "reports/eval_report.json": "7b47a8d68ee0d4522051afafb2a5dc00c8796829d00bc6f34101802edee06e3d",
    },
    "9dfdc209ee3343129c6f2e22c72a0751": {
        "model/config.json": "44103c6a49082563ec72809eeeeab4f84508a96085f761e17295d857d41852bf",
        "model/muril_classifier.joblib": "b0cd7caf7f6af9dbed63026b66da6e978bf2214e7594e65f2f339eec22daf78a",
        "reports/eval_report.json": "09a95162490c5a5f0c5a97a19b7ae52d5e9ad05137e27bb82accee8015020a32",
    },
}
verified_files = []
for rid, files in expected_hist.items():
    base = Path("/app/backend/mlruns/1") / rid / "artifacts"
    actual_rel = sorted(p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file())
    assert actual_rel == sorted(files.keys()), f"{rid}: {actual_rel}"
    for rel, exp_sha in files.items():
        actual_sha = hashlib.sha256((base / rel).read_bytes()).hexdigest()
        assert actual_sha == exp_sha, f"{rid}/{rel}: {actual_sha} != {exp_sha}"
        verified_files.append((rid, rel))
assert len(verified_files) == 6, len(verified_files)

r = c.get_run(run_id)
assert r.info.status == "FINISHED"
with tempfile.TemporaryDirectory() as d:
    p = c.download_artifacts(run_id, "smoke/smoke_note.txt", d)
    assert open(p, encoding="utf-8").read() == "phase78-artifact-ok\n"
print("MLFLOW_RECREATE_PERSIST_OK:", run_id, "hist_files_verified=", len(verified_files))
'

if ! LOGS_OUT="$(docker compose logs --no-color --tail=200 backend 2>&1)"; then
  echo "PRIVACY_LOGS_RETRIEVAL=FAIL"
  exit 1
fi
if grep -qiE 'Bearer |JWT_SECRET|ENCRYPTION_KEY|semester deadlines|password' <<< "$LOGS_OUT"; then
  echo "PRIVACY_CHECK=FAIL"
  exit 1
fi
echo "PRIVACY_CHECK=PASS"
