"""Capture the dashboard charts used in the presentation and the analytic summary.

Run after the dashboard data exists:  python scripts/07_capture_screenshots.py [image names to redo]
Needs: playwright (pip install playwright) and Microsoft Edge. Starts the dashboard on a spare port, saves each chart
as a PNG at twice the screen resolution into deliverables/images/, and writes manifest.json with each image's size.
"""
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "deliverables" / "images"
OUT.mkdir(parents=True, exist_ok=True)
PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8591
ONLY = {a for a in sys.argv[1:] if not a.isdigit()}
CHART = '[data-testid="stVegaLiteChart"]'

# (page, name, chart index, clicks before capturing)
SHOTS = [
    ("", "retail_stock_loss", 0, []),
    ("", "retail_store_damage", 0, ["Store damage and break-ins"]),
    ("drivers", "drivers_all", 0, []),
    ("drivers", "drivers_store_damage", 0, ["Store damage and break-ins"]),
    ("youth_act", "youth_act", 0, []),
    ("models", "models_forest_store_damage", 0, ["Store damage and break-ins"]),
    ("models", "models_region_store_damage", 1, ["Store damage and break-ins"]),
    ("trial_rate", "trial_offence", 0, []),
    ("trial_rate", "trial_areas", 1, []),
    ("case_journey", "journey_days", 0, []),
    ("case_journey", "journey_regions", 1, []),
    ("case_journey", "journey_trialdate", 2, []),
    ("court_comparison", "courts_withdrawn", 0, []),
    ("court_comparison", "courts_models", 1, []),
    ("court_comparison", "courts_communities", 2, []),
    ("data_notes", "ottawa_check", 0, []),
]
TOPS = [("", "dashboard_overview"), ("court_comparison", "dashboard_courts"), ("models", "dashboard_models")]

subprocess.run([sys.executable, str(ROOT / "scripts" / "11_package_dashboard.py")], check=True)  # keep the dashboard's data copy current
srv = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "streamlit_app.py", "--server.port", str(PORT), "--server.headless", "true"], cwd=ROOT / "deliverables" / "dashboard", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
manifest = {}
try:
    for _ in range(80):
        try:
            urllib.request.urlopen(f"http://localhost:{PORT}/_stcore/health", timeout=1)
            break
        except Exception:
            time.sleep(0.5)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        ctx = browser.new_context(viewport={"width": 900, "height": 2600}, device_scale_factor=2)  # narrower so chart text stays legible on slides; tall, so the page never scrolls under the sticky header
        for path, name, idx, clicks in SHOTS:
            if ONLY and name not in ONLY:
                continue
            pg = ctx.new_page()
            pg.goto(f"http://localhost:{PORT}/{path}")
            pg.wait_for_selector(CHART, timeout=60000)
            pg.wait_for_timeout(3000)
            for label in clicks:
                pg.get_by_text(label, exact=True).first.click()
                pg.wait_for_timeout(3500)
            el = pg.locator(CHART).nth(idx)
            el.scroll_into_view_if_needed()
            pg.wait_for_timeout(1500)
            el.screenshot(path=str(OUT / f"{name}.png"))
            pg.close()
            print("saved", name)
        for path, name in TOPS:
            if ONLY and name not in ONLY:
                continue
            pg = ctx.new_page()
            pg.set_viewport_size({"width": 1280, "height": 820})
            pg.goto(f"http://localhost:{PORT}/{path}")
            pg.wait_for_selector(CHART, timeout=60000)
            pg.wait_for_timeout(4000)
            pg.screenshot(path=str(OUT / f"{name}.png"))
            pg.close()
            print("saved", name)
        browser.close()
finally:
    srv.terminate()
    srv.wait(15)
for f in sorted(OUT.glob("*.png")):
    with Image.open(f) as im:
        manifest[f.stem] = {"file": f.name, "w": im.width, "h": im.height}
(OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
print(len(manifest), "images")
