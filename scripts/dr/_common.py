"""Shared helpers for Sahhay isolated disaster recovery tests."""

from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"

for p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import encrypted_backup as eb  # noqa: E402


def assert_safe_isolated_dir(target: Path) -> None:
    """Refuse live repository, backup, or production volume paths as restore targets."""
    resolved = target.resolve()
    forbidden = (
        REPO_ROOT.resolve(),
        Path(r"D:\SahhayBackups").resolve(),
    )
    for base in forbidden:
        if resolved == base or base in resolved.parents:
            raise RuntimeError(f"Unsafe restore target rejected: {resolved}")


__all__ = ["BACKEND_DIR", "REPO_ROOT", "assert_safe_isolated_dir", "eb"]
