"""Copy the checked data into the dashboard folder so deliverables/dashboard runs on its own.

Run after scripts 02 to 06:  python scripts/11_package_dashboard.py
(scripts/07_capture_screenshots.py runs it first, so the dashboard and the screenshots always use the same data.)
The dashboard reads deliverables/dashboard/data/clean when it exists, otherwise the project's data/clean.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC, DST = ROOT / "data" / "clean", ROOT / "deliverables" / "dashboard" / "data" / "clean"
if not SRC.exists():
    raise SystemExit("data/clean is missing. Run scripts 02 to 06 first.")
shutil.copytree(SRC, DST, dirs_exist_ok=True)
print(f"copied {len(list(DST.glob('*')))} files to {DST.relative_to(ROOT)}")
