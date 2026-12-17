"""Verify Sahhay dataset, model registry, and lineage integrity."""

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    manifest = json.loads((REPO_ROOT / "backend/data/dataset_manifest.json").read_text(encoding="utf-8"))
    registry = json.loads((REPO_ROOT / "mlops/registry/model_registry.json").read_text(encoding="utf-8"))
    lineage = json.loads((REPO_ROOT / "mlops/registry/lineage.json").read_text(encoding="utf-8"))

    # 1. Verify datasets
    for key, info in manifest["datasets"].items():
        ds_path = REPO_ROOT / info["path"]
        assert ds_path.exists(), f"Missing dataset: {ds_path}"
        actual_size = ds_path.stat().st_size
        actual_sha = sha256_file(ds_path)
        actual_rows = len(pd.read_csv(ds_path))
        assert actual_size == info["size_bytes"], f"{key} size mismatch: {actual_size} != {info['size_bytes']}"
        assert actual_sha == info["sha256"], f"{key} sha256 mismatch: {actual_sha} != {info['sha256']}"
        assert actual_rows == info["row_count"], f"{key} rows mismatch: {actual_rows} != {info['row_count']}"
        print(f"[OK] Dataset {key}: {actual_rows} rows | {actual_size} bytes | sha256={actual_sha}")

    # 2. Verify production model
    prod = registry["models"][registry["active_production_version"]]
    model_path = REPO_ROOT / prod["artifact_path"]
    meta_path = REPO_ROOT / prod["metadata_path"]
    cfg_path = REPO_ROOT / prod["training_config_path"]
    assert model_path.exists(), f"Missing production model: {model_path}"
    actual_model_sha = sha256_file(model_path)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert actual_model_sha == prod["artifact_sha256"] == meta["artifact_sha256"], "Production model SHA256 mismatch"
    assert sha256_file(cfg_path) == prod["training_config_sha256"] == lineage["training_lineage"]["config_sha256"], "Config SHA256 mismatch"
    print(f"[OK] Production model {prod['version']}: sha256={actual_model_sha}")

    # 3. Verify MLflow store if present locally
    mlflow_db = REPO_ROOT / "mlflow.db"
    if mlflow_db.exists():
        from mlflow.tracking import MlflowClient

        client = MlflowClient(tracking_uri=f"sqlite:///{mlflow_db.as_posix()}")
        exp = client.get_experiment_by_name(prod["mlflow"]["experiment_name"])
        assert exp is not None, "Missing MLflow experiment"
        runs = {r.info.run_id: r for r in client.search_runs([exp.experiment_id])}
        for rec in prod["mlflow"]["verified_reproduction_runs"]:
            rid = rec["run_id"]
            assert rid in runs, f"Missing MLflow run: {rid}"
            assert runs[rid].info.status == "FINISHED", f"Run {rid} not FINISHED"
        print(f"[OK] MLflow experiment '{exp.name}' verified with {len(runs)} runs")
    else:
        print("[INFO] Local mlflow.db not present (expected on fresh clone); skipped MLflow DB check.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
