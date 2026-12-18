"""Scenario C: Isolated MuRIL model restoration, SHA-256, and load/inference verification."""

from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import time

import joblib

from _common import BACKEND_DIR, REPO_ROOT, assert_safe_isolated_dir, eb

from app.services.distress import _MuRILCalibratedPredictor  # noqa: E402


def main() -> int:
    t0 = time.perf_counter()
    model_dir = BACKEND_DIR / "models/muril_calibrated_v2"
    model_file = model_dir / "muril_classifier.joblib"
    expected_sha = hashlib.sha256(model_file.read_bytes()).hexdigest()

    with tempfile.TemporaryDirectory(prefix="sahhay_dr_model_") as tmp:
        root = Path(tmp)
        assert_safe_isolated_dir(root)

        key = eb.generate_backup_key_b64()
        bundle = eb.create_encrypted_backup(
            repo_root=REPO_ROOT,
            output_dir=root / "backups",
            key_b64=key,
            model_dir=model_dir,
        )
        restore_dir = root / "restore"
        eb.verify_and_restore_backup(bundle_dir=bundle, restore_dir=restore_dir, key_b64=key)

        restored_model = restore_dir / "model/muril_classifier.joblib"
        actual_sha = hashlib.sha256(restored_model.read_bytes()).hexdigest()
        assert actual_sha == expected_sha, f"Model SHA mismatch: {actual_sha} != {expected_sha}"

        artifact = joblib.load(restored_model)
        predictor = _MuRILCalibratedPredictor(artifact)
        assert predictor.model_name == "MuRIL-MLPClassifier"

    elapsed = round(time.perf_counter() - t0, 3)
    print(f"DR_MODEL_RESTORE_OK: model={predictor.model_name} sha256={actual_sha[:12]} duration_s={elapsed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
