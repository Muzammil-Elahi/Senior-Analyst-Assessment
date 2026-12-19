"""Step 1: clean and combine the two source sheets.

Run from the project folder:  python scripts/02_prepare_data.py
Reads the source workbook (never changes it) and writes to data/clean/:
  offences.csv      one row per court and offence type
  courts.csv        one row per court
  health_units.csv  one row per health unit: demographics, cases and rates
  checks.csv        the validation tests and their results
Optional: put Ottawa's demographics in data/external/ottawa_demographics.csv (one row, the column
names in DEMO below) and Ottawa joins the driver analysis automatically.
The script stops with an error if any validation test fails.
"""
import re
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "Ontario Open Data Crime Statistics.xlsx"
OUT = ROOT / "data" / "clean"
OUT.mkdir(parents=True, exist_ok=True)
OTTAWA = ROOT / "data" / "external" / "ottawa_demographics.csv"

DEMO = ["health_unit", "postal_code", "census_families", "lone_parent_female", "lone_parent_female_pct", "lone_parent",
        "lone_parent_pct", "lone_parent_male", "lone_parent_male_pct", "population", "avg_income_2010", "low_income_families",
        "employed_25_54", "employment_rate_25_54", "hs_grads_25_29", "hs_grad_pct_25_29", "immigrants", "immigrant_pct",
        "recent_immigrants", "recent_imm_pct_of_imm", "recent_imm_pct_of_pop", "labour_force_15plus", "lt_unemployed",
        "lt_unemployment_rate", "low_income_children", "population_25_29", "postsec_grads_25_54", "postsec_pct_25_54",
        "low_income_family_pct", "child_low_income_pct", "economic_families", "children_17_under", "population_private_hh",
        "unemployment_rate", "visible_minority", "visible_minority_pct"]
CASE = ["record_id", "health_unit_source", "court", "offence_group", "offence_type", "cases_received", "pct_of_court_cases",
        "cases_disposed", "avg_days_to_disposition", "avg_appearances", "cases_pending", "disposed_pre_trial",
        "pre_trial_withdrawn", "pre_trial_guilty_plea", "pre_trial_other", "disposed_at_trial_no_trial", "at_trial_withdrawn",
        "at_trial_guilty_plea", "at_trial_other", "disposed_after_trial", "trial_rate"]
COUNTS = [c for c in CASE[5:] if c not in ("pct_of_court_cases", "avg_days_to_disposition", "avg_appearances", "trial_rate")]

# Court regions as used in the Ontario Court of Justice youth reports (ontariocourts.ca, offence-based statistics).
REGIONS = {
    "Central East": ["Barrie", "Bracebridge", "Cobourg", "Durham", "Lindsay", "Newmarket", "Orillia", "Peterborough"],
    "Central West": ["Brampton", "Brant", "Haldimand", "Hamilton", "Milton", "Orangeville", "Simcoe", "St. Catharines", "Welland"],
    "East": ["Belleville", "Brockville", "Cornwall", "Kingston", "L'Orignal", "Napanee", "Ottawa", "Pembroke", "Perth", "Picton"],
    "Northeast": ["Cochrane", "Elliot Lake", "Espanola", "Gore Bay", "Kirkland Lake", "North Bay", "Parry Sound", "Sault Ste. Marie", "Sudbury", "Timmins"],
    "Northwest": ["Dryden", "Fort Frances", "Kenora", "Thunder Bay"],
    "Toronto": ["Toronto"],
    "West": ["Bruce", "Chatham", "Elgin", "Goderich", "Guelph", "Kitchener", "London", "Owen Sound", "Sarnia", "Stratford", "Windsor", "Woodstock"],
}
REGION_OF = {c: r for r, cs in REGIONS.items() for c in cs}
# Corrections to the supplied mapping. None means no demographics exist for that area in the file.
REMAP = {"Perth": "Leeds, Grenville and Lanark District Health Unit", "Simcoe": "Haldimand-Norfolk Health Unit", "Ottawa": None}
# Canadian Tire lens. These groupings are our judgement, not part of the source data.
THEMES = {"Stock loss": ["Theft", "Fraud", "Possess Stolen Property"],
          "Store damage and break-ins": ["Break and Enter", "Mischief"],
          "Staff and customer safety": ["Robbery", "Uttering Threats", "Common Assault", "Major Assault", "Weapons"]}
THEME_OF = {t: k for k, ts in THEMES.items() for t in ts}
SLUG = {"Stock loss": "stock_loss", "Store damage and break-ins": "store_damage", "Staff and customer safety": "safety"}

def clean_unit(v):
    """'Peel Regional Health Unit, Ontario 3553-H ' -> 'Peel Regional Health Unit'"""
    v = re.sub(r"\s+", " ", v.replace("\xa0", " ")).strip()
    return re.sub(r", Ontario(\s*\[?\d{4}-[A-Z]\]?)?$", "", v)

def to_share(v):
    """'0.8%' and 0.008 both become 0.008."""
    return float(v.strip("% ")) / 100 if isinstance(v, str) else v

checks = []
def check(name, ok, detail=""):
    checks.append({"check": name, "result": "Pass" if ok else "FAIL", "detail": detail})

# ---------- demographics ----------
demo = pd.read_excel(SRC, sheet_name="population_education_income")
check("Demographics has 35 rows and 36 columns", demo.shape == (35, 36), str(demo.shape))
demo.columns = DEMO
demo["health_unit"] = demo.health_unit.map(clean_unit)
demo["postal_code"] = demo.postal_code.str.replace("\xa0", " ").str.strip()
blank = demo.census_families.isna()
demo.loc[blank, "census_families"] = (demo.lone_parent / demo.lone_parent_pct * 100).round(-1)[blank]
check("Only Oxford's census families was estimated", demo.health_unit[blank].tolist() == ["Oxford County Health Unit"],
      f"{demo.census_families[blank].iloc[0]:,.0f}")
for pct, n, d in [("lone_parent_pct", "lone_parent", "census_families"), ("hs_grad_pct_25_29", "hs_grads_25_29", "population_25_29"),
                  ("immigrant_pct", "immigrants", "population_private_hh"), ("visible_minority_pct", "visible_minority", "population_private_hh"),
                  ("lt_unemployment_rate", "lt_unemployed", "labour_force_15plus"), ("low_income_family_pct", "low_income_families", "economic_families"),
                  ("child_low_income_pct", "low_income_children", "children_17_under")]:
    gap = (demo[n] / demo[d] * 100 - demo[pct]).abs().max()
    check(f"{pct} equals {n} / {d}", gap < 0.06, f"largest gap {gap:.3f} points")

source_units = set(demo.health_unit)
if OTTAWA.exists():
    extra = pd.read_csv(OTTAWA)
    check("Ottawa file has one complete row and the right columns", list(extra.columns) == DEMO and len(extra) == 1 and extra.notna().all().all())
    demo = pd.concat([demo, extra], ignore_index=True)
    REMAP["Ottawa"] = extra.health_unit.iloc[0]

# ---------- offences ----------
raw = pd.read_excel(SRC, sheet_name="Criminal_Offences")
check("Offences has 1,674 rows and 21 columns", raw.shape == (1674, 21), str(raw.shape))
off = raw.copy()
off.columns = CASE
off["court"] = off.court.str.strip().replace("NewMarket", "Newmarket")
off["offence_group"] = off.offence_group.replace("Admin of Justice", "Administration of Justice")
off["health_unit_source"] = off.health_unit_source.map(clean_unit)
check("Every health unit name joins", set(off.health_unit_source) == source_units, f"{off.health_unit_source.nunique()} units")
check("Every court has all 31 offence types", (off.groupby("court").offence_type.nunique() == 31).all() and off.court.nunique() == 54, "54 courts")
off["court_region"] = off.court.map(REGION_OF)
check("Every court has a region", off.court_region.notna().all())
off["health_unit"] = [REMAP.get(c, h) for c, h in zip(off.court, off.health_unit_source)]
off["in_driver_analysis"] = off.health_unit.notna()
off["retail_theme"] = off.offence_type.map(THEME_OF).fillna("Other")
check("Every retail theme offence exists in the data", set(THEME_OF) <= set(off.offence_type))

check("Disposals add up", (off.disposed_pre_trial + off.disposed_at_trial_no_trial + off.disposed_after_trial == off.cases_disposed).all())
pct = off.cases_received / off.groupby("court").cases_received.transform("sum")
rate = off.disposed_after_trial / off.cases_disposed.where(off.cases_disposed > 0)
check("Recalculated share of cases matches the source", ((pct - off.pct_of_court_cases.map(to_share)).abs() < 0.0011).all())
src_rate = off.trial_rate.map(to_share)
check("Recalculated trial rate matches the source", ((rate - src_rate).abs().dropna() < 0.0011).all() and (rate.isna() == src_rate.isna()).all())
off["pct_of_court_cases"], off["trial_rate"] = pct, rate
check("Negative counts are the four known transfer adjustments", off.loc[off.cases_received < 0, "record_id"].tolist() == [52, 500, 811, 835])

# ---------- aggregates ----------
def summarise(df, key):
    g = df.groupby(key)[COUNTS].sum()
    g["trial_rate"] = g.disposed_after_trial / g.cases_disposed
    g["trial_date_no_trial_rate"] = g.disposed_at_trial_no_trial / g.cases_disposed
    g["withdrawn_rate"] = (g.pre_trial_withdrawn + g.at_trial_withdrawn) / g.cases_disposed
    ok = df[df.avg_days_to_disposition.notna()]
    g["avg_days"] = (ok.avg_days_to_disposition * ok.cases_disposed).groupby(ok[key]).sum() / ok.groupby(key).cases_disposed.sum()
    for theme, s in SLUG.items():
        g[f"cases_{s}"] = df[df.retail_theme == theme].groupby(key).cases_received.sum()
    g["cases_ycja"] = df[df.offence_type == "Youth Criminal Justice Act"].groupby(key).cases_received.sum()
    g["cases_non_ycja"] = g.cases_received - g.cases_ycja
    return g

courts = summarise(off, "court").reset_index()
courts = off[["court", "court_region", "health_unit_source", "health_unit", "in_driver_analysis"]].drop_duplicates().merge(courts, on="court")
hu = demo.merge(summarise(off[off.in_driver_analysis], "health_unit").reset_index(), on="health_unit", how="left", validate="one_to_one")
main_region = off[off.in_driver_analysis].groupby(["health_unit", "court_region"]).cases_received.sum().reset_index()
split = main_region.health_unit[main_region.health_unit.duplicated()].tolist()
check("Only Wellington-Dufferin-Guelph spans two court regions", split == ["Wellington-Dufferin-Guelph Health Unit"], "placed in the region with most of its cases")
main_region = main_region.sort_values("cases_received").drop_duplicates("health_unit", keep="last")
hu["court_region"] = hu.health_unit.map(main_region.set_index("health_unit").court_region)
hu["is_north"] = hu.court_region.isin(["Northeast", "Northwest"])
hu["unit"] = (hu.health_unit.str.replace(r"^(City|District) of ", "", regex=True)
              .str.replace(r"( and District| District| Regional Area| Regional| County-City| County)? Health Unit$", "", regex=True))
check("Short unit names are unique", hu.unit.is_unique)
for c in ["cases_received", "cases_ycja", "cases_non_ycja"] + [f"cases_{s}" for s in SLUG.values()]:
    hu[f"rate_{c.replace('cases_', '')}"] = hu[c] / hu.children_17_under * 1000
hu = hu.rename(columns={"rate_received": "rate_all"})
check("No cases lost: court totals equal the source", courts.cases_received.sum() == raw["Cases Received"].sum(), f"{courts.cases_received.sum():,}")
left_out = courts.loc[~courts.in_driver_analysis, "cases_received"].sum()
check("Health unit totals plus Ottawa, if left out, equal the source", hu.cases_received.sum() + left_out == raw["Cases Received"].sum(), f"{hu.cases_received.sum():,.0f} + {left_out:,}")
check("No blanks in the health unit table", hu.notna().all().all())

off.to_csv(OUT / "offences.csv", index=False)
courts.to_csv(OUT / "courts.csv", index=False)
hu.to_csv(OUT / "health_units.csv", index=False)
res = pd.DataFrame(checks)
res.to_csv(OUT / "checks.csv", index=False)
print(res.to_string(index=False))
if (res.result == "FAIL").any():
    raise SystemExit("Validation failed")
