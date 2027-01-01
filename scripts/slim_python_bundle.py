"""Remove unused PyArrow libraries from the hosted Python environment.

Streamlit imports PyArrow, but the dashboard only reads local CSV files.
Flight and S3 libraries, tests, and headers are not needed at runtime and
push the function bundle over the host size limit.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def venv_roots() -> list[Path]:
    roots = []
    env_path = os.environ.get("VERCEL_PYTHON_VENV_PATH")
    if env_path:
        roots.append(Path(env_path))
    roots.append(ROOT / ".vercel" / "python" / ".venv")
    roots.append(ROOT / ".venv")
    return roots


def slim_pyarrow(site: Path) -> None:
    pyarrow = site / "pyarrow"
    if not pyarrow.exists():
        return
    for pattern in ("libarrow_flight.so*", "libarrow_s3.so*"):
        for path in pyarrow.glob(pattern):
            path.unlink()
    for name in ("tests", "include"):
        target = pyarrow / name
        if target.exists():
            shutil.rmtree(target)


def main() -> None:
    slimmed = False
    for root in venv_roots():
        if not root.exists():
            continue
        for site in root.glob("lib/python*/site-packages"):
            slim_pyarrow(site)
            slimmed = True
    if not slimmed:
        raise SystemExit("No Python environment found to slim")
    print("Removed unused PyArrow files from the hosted environment")


if __name__ == "__main__":
    main()
