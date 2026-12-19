"""Test whether leaving Ottawa out changes the driver results.

Run after 02_prepare_data.py. Writes data/clean/ottawa_check.csv.

Compares the rank correlation between each demographic driver and the case rate:
  in_leeds     Ottawa's cases counted in Leeds, Grenville and Lanark
  excluded     Ottawa left out (our choice)
  low, high    the range if Ottawa were added with ANY driver value between the lowest
               and highest seen in the other 35 units. Ottawa's population is the published
               2011 census figure; its share of children is varied across the observed range.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parents[1] / "data" / "clean"
OTTAWA_POP = 883_391  # 2011 census, City of Ottawa report ACS2012-PAI-PGM-0099
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DRIVERS

hu = pd.read_csv(D / "health_units.csv")
courts = pd.read_csv(D / "courts.csv").set_index("court")
if courts.in_driver_analysis["Ottawa"]:
    raise SystemExit("Ottawa's demographics have been added, so this check is no longer needed.")
cases = courts.cases_received["Ottawa"]

def rho(x, y):
    return np.corrcoef(pd.Series(x).rank(), pd.Series(y).rank())[0, 1]

leeds = hu.health_unit.str.startswith("Leeds")
supplied = (hu.cases_received + np.where(leeds, cases, 0)) / hu.children_17_under * 1000
share = hu.children_17_under / hu.population
rows = []
for col, (label, _) in DRIVERS.items():
    x, y, sims = hu[col].values, hu.rate_all.values, []
    for s in (share.min(), share.median(), share.max()):
        o = cases / (OTTAWA_POP * s) * 1000
        sims += [rho(np.append(x, z), np.append(y, o)) for z in np.linspace(x.min() - 1e-6, x.max() + 1e-6, 60)]
    rows.append([col, label, rho(x, supplied), rho(x, y), min(sims), max(sims)])
out = pd.DataFrame(rows, columns=["driver", "label", "in_leeds", "excluded", "low", "high"])
out.to_csv(D / "ottawa_check.csv", index=False)
print(out.round(2).to_string(index=False))
strong = out[out.excluded.abs() >= 0.4]
print("\nStrong drivers (0.4 or more) that could change direction:", (np.sign(strong.low) != np.sign(strong.high)).sum(), "of", len(strong))
src = courts[courts.health_unit_source.str.startswith("Leeds")].cases_received.sum() / hu.children_17_under[leeds].iloc[0] * 1000
print(f"Leeds, Grenville and Lanark rate: {src:.1f} as supplied, {hu.rate_all[leeds].iloc[0]:.1f} corrected")
print(f"Population in file {hu.population.sum():,}; Ontario 2011 census 12,851,821; missing {12_851_821 - hu.population.sum():,}; Ottawa {OTTAWA_POP:,}")
