"""Run all isolated Sahhay disaster recovery and rollback verification checks."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import time


def main() -> int:
    dr_dir = Path(__file__).resolve().parent
    scripts = [
        "verify_recovery_prerequisites.py",
        "test_database_restore.py",
        "test_mlflow_restore.py",
        "test_model_restore.py",
        "test_application_rollback.py",
    ]
    t_total = time.perf_counter()
    for script in scripts:
        t0 = time.perf_counter()
        res = subprocess.run(
            [sys.executable, str(dr_dir / script)],
            capture_output=True,
            text=True,
            check=False,
        )
        dt = round(time.perf_counter() - t0, 3)
        sys.stdout.write(res.stdout)
        if res.stderr:
            sys.stderr.write(res.stderr)
        if res.returncode != 0:
            print(f"DR_SUITE_FAIL: {script} rc={res.returncode} duration_s={dt}")
            return res.returncode

    total_dt = round(time.perf_counter() - t_total, 3)
    print(f"DR_SUITE_PASS: scripts={len(scripts)} total_duration_s={total_dt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
