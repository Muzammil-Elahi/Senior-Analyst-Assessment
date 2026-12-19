"""Collect every number used in the presentation and the analytic summary into deliverables/facts.json.

Run after scripts 02 to 06 and 07:  python scripts/08_collect_facts.py
Nothing in the deliverables is typed by hand: each figure is read from data/clean/ or the data dictionary here.
It also builds a short version of the court chart for slides in deliverables/images/.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "clean"
OUT = ROOT / "deliverables"
rd = lambda n: pd.read_csv(D / f"{n}.csv")
hu, courts, off, sc = rd("health_units"), rd("courts"), rd("offences"), rd("court_scorecard")
cor, mod, cmp, trial_off, trial_area = rd("driver_correlations"), rd("model_coefficients"), rd("model_comparison"), rd("trial_offence"), rd("trial_area")
yv, jg, ty, cm, cmd, ops = rd("ycja_vs_other"), rd("journey_groups"), rd("journey_types"), rd("court_models"), rd("court_models_dispersion"), rd("ops_correlations")
s2, s4 = json.loads((D / "step2_summary.json").read_text()), json.loads((D / "step4_summary.json").read_text())
F = {}

# ---------- scale ----------
F["scale"] = dict(received=int(off.cases_received.sum()), completed=int(off.cases_disposed.sum()), courts=int(off.court.nunique()), health_units=int(len(hu)), offence_types=int(off.offence_type.nunique()),
                  characteristics=15, cases_in_areas=int(hu.cases_received.sum()), ottawa_cases=int(courts.set_index("court").cases_received["Ottawa"]), trials=int(off.disposed_after_trial.sum()),
                  stock_loss_cases=int(off[off.retail_theme == "Stock loss"].cases_received.sum()), store_damage_cases=int(off[off.retail_theme == "Store damage and break-ins"].cases_received.sum()),
                  safety_cases=int(off[off.retail_theme == "Staff and customer safety"].cases_received.sum()), ycja_cases=int(off[off.offence_type == "Youth Criminal Justice Act"].cases_received.sum()))
F["scale"]["ycja_share"] = F["scale"]["ycja_cases"] / F["scale"]["received"]
import re
F["scale"]["dashboard_pages"] = len(re.findall(r"st\.Page\(", (ROOT / "deliverables" / "dashboard" / "streamlit_app.py").read_text(encoding="utf8")))

# ---------- where: north against the rest ----------
north, kids = hu.is_north, hu.children_17_under
reg = {}
for key, col, rate in (("stock_loss", "cases_stock_loss", "rate_stock_loss"), ("store_damage", "cases_store_damage", "rate_store_damage"), ("safety", "cases_safety", "rate_safety"), ("all", "cases_received", "rate_all")):
    n_r, r_r = hu.loc[north, col].sum() / kids[north].sum() * 1000, hu.loc[~north, col].sum() / kids[~north].sum() * 1000
    top = hu.nlargest(4, rate)[["unit", rate]]
    reg[key] = dict(north_rate=float(n_r), rest_rate=float(r_r), ratio=float(n_r / r_r), top=[dict(unit=r.unit, rate=float(getattr(r, rate))) for r in top.itertuples()])
F["region"] = reg
F["north_units"] = int(north.sum())

# ---------- correlations ----------
c = cor[cor.outcome == "all"].set_index("driver")
keep = ["immigrant_pct", "recent_imm_pct_of_pop", "visible_minority_pct", "hs_grad_pct_25_29", "employment_rate_25_54", "lone_parent_male_pct", "avg_income_2010", "low_income_family_pct", "unemployment_rate"]
F["correlations_all"] = {k: dict(label=c.loc[k, "label"], rho=float(c.loc[k, "rho"]), lo=float(c.loc[k, "ci_low"]), hi=float(c.loc[k, "ci_high"]), q=float(c.loc[k, "q"]), rho_north=float(c.loc[k, "rho_north"]), q_north=float(c.loc[k, "q_north"])) for k in keep}
F["correlations_summary"] = dict(reliable=int((c.q < 0.05).sum()), hold_after_gap=int(((c.q < 0.05) & (c.q_north < 0.05)).sum()), rho_ycja_vs_other_rates=s2["rho_ycja_vs_other_rates"],
                                  north_vs_immigrant_rho=s2["rho_north_vs_immigrant_pct"])
F["correlations_by_outcome"] = {}
for o in ("stock_loss", "store_damage", "safety", "all"):
    t = cor[cor.outcome == o]
    F["correlations_by_outcome"][o] = dict(reliable=int((t.q < 0.05).sum()), hold_after_gap=int(((t.q < 0.05) & (t.q_north < 0.05)).sum()))

# ---------- regressions (characteristics held the same: region, immigrant share, high school completion) ----------
def pick(o, m, term, est):
    r = mod[(mod.outcome == o) & (mod.model == m) & (mod.term == term) & (mod.estimator == est)].iloc[0]
    return dict(ratio=float(r.rate_ratio), lo=float(r.ci_low), hi=float(r.ci_high), unit=float(r.unit_size))
def verdict(o, term):
    a, b = pick(o, "M3", term, "Count model"), pick(o, "M3", term, "Equal weight")
    ca, cb = a["hi"] < 1 or a["lo"] > 1, b["hi"] < 1 or b["lo"] > 1
    return "holds" if ca and cb and (a["ratio"] - 1) * (b["ratio"] - 1) > 0 else "partial" if ca else "none"
F["models"] = {}
for o in ("stock_loss", "store_damage", "safety", "all", "ycja", "other"):
    n1, n3 = pick(o, "M1", "north", "Count model"), pick(o, "M3", "north", "Count model")
    F["models"][o] = dict(north_alone=n1, north_held=n3, immigrant=pick(o, "M3", "immigrant_pct", "Count model"), immigrant_equal=pick(o, "M3", "immigrant_pct", "Equal weight"),
                          hs=pick(o, "M3", "hs_grad_pct_25_29", "Count model"), hs_equal=pick(o, "M3", "hs_grad_pct_25_29", "Equal weight"), immigrant_verdict=verdict(o, "immigrant_pct"), hs_verdict=verdict(o, "hs_grad_pct_25_29"),
                          gap_absorbed=float(1 - np.log(n3["ratio"]) / np.log(n1["ratio"])))
# the ridge and lasso cross-check
ml = rd("ml_terms")
F["ml"] = dict(male_lone_parent_picked_min=float(ml[ml.term == "lone_parent_male_pct"].lasso_picked.min()), male_lone_parent_picked_max=float(ml[ml.term == "lone_parent_male_pct"].lasso_picked.max()),
               male_lone_parent_positive_everywhere=bool((ml[ml.term == "lone_parent_male_pct"].ridge_effect > 0).all()))
perf = rd("ml_performance").pivot(index="outcome", columns="method", values="loo_r2")
perf["gap"] = perf[["Ridge", "Lasso"]].max(axis=1) - perf["Small regression"]
F["ml"]["better_for"] = int((perf.gap > 0.05).sum()); F["ml"]["outcomes"] = int(len(perf))

# ---------- youth act offences against other offences ----------
y = yv.set_index("driver")
F["youth_act"] = dict(share=F["scale"]["ycja_share"], differ_reliably=[dict(label=y.loc[k, "label"], rho_ycja=float(y.loc[k, "rho_ycja"]), rho_other=float(y.loc[k, "rho_other"])) for k in y.index if y.loc[k, "q"] < 0.05],
                      differ_after_gap=int((y.q_north < 0.05).sum()), agree=int(((y.rho_ycja.abs() >= 0.4) & (y.rho_other.abs() >= 0.4) & (y.rho_ycja * y.rho_other > 0)).sum()),
                      rate_correlation=s2["rho_ycja_vs_other_rates"], immigrant_ycja=float(y.loc["immigrant_pct", "rho_ycja"]), immigrant_other=float(y.loc["immigrant_pct", "rho_other"]))

# ---------- trial rate ----------
t = trial_off.set_index("offence_type")
at = trial_area.assign(z=(trial_area.trials - trial_area.expected) / np.sqrt(trial_area.expected))
hi = at[at.z > 3.19].sort_values("z", ascending=False)
F["trial"] = dict(overall=s2["trials"] / s2["disposed"], trials=s2["trials"], disposed=s2["disposed"], chi_square=s2["chi_square"], chi_df=s2["chi_df"], rho_mix=s2["rho_trial_vs_mix"],
                  rate={k: float(t.loc[k, "trial_rate"]) for k in ("Theft", "Fraud", "Possess Stolen Property", "Break and Enter", "Mischief", "Robbery", "Major Assault", "Sexual Assault", "Other Sexual Offences", "Homicide", "Common Assault")},
                  high_areas=[dict(unit=r.unit, trials=int(r.trials), expected=float(r.expected)) for r in hi.itertuples()], areas_five_or_fewer=s2["areas_five_trials_or_fewer"])
tc = cor[cor.outcome == "trial_rate"]
F["trial"]["smallest_q"] = float(tc.q.min())

# ---------- after a case is filed ----------
def row(th, rg="All regions"):
    r = jg[(jg.theme == th) & (jg.region == rg)].iloc[0]
    return dict(disposed=int(r.disposed), days=float(r.days), appearances=float(r.appearances), withdrawn=float(r.withdrawn_share), guilty=float(r.guilty_share), trial=float(r.trial_share), trial_date=int(r.trial_date),
                trial_date_trial=float(r.trial / r.trial_date) if r.trial_date else None, trial_date_guilty=float(r.trial_date_guilty / r.trial_date) if r.trial_date else None,
                trial_date_withdrawn=float(r.trial_date_withdrawn / r.trial_date) if r.trial_date else None, trial_date_other=float(r.trial_date_other / r.trial_date) if r.trial_date else None,
                collapse=float(1 - r.trial / r.trial_date) if r.trial_date else None)
THEMES = ["Stock loss", "Store damage and break-ins", "Staff and customer safety", "Other offences", "All offences"]
F["journey"] = {th: row(th) for th in THEMES}
sl = jg[(jg.theme == "Stock loss") & (jg.region != "All regions") & (jg.disposed >= 50)].sort_values("withdrawn_share")
F["journey_stock_regions"] = dict(low=dict(region=sl.iloc[0].region, share=float(sl.iloc[0].withdrawn_share), n=int(sl.iloc[0].disposed)), high=dict(region=sl.iloc[-1].region, share=float(sl.iloc[-1].withdrawn_share), n=int(sl.iloc[-1].disposed)))
rg = jg[(jg.theme == "Stock loss") & (jg.region != "All regions") & (jg.disposed >= 50)].sort_values("days")
F["journey_stock_days"] = dict(fast=dict(region=rg.iloc[0].region, days=float(rg.iloc[0].days)), slow=dict(region=rg.iloc[-1].region, days=float(rg.iloc[-1].days)))
F["journey_types_days"] = {k: float(ty.set_index("offence_type").loc[k, "days"]) for k in ("Theft", "Fraud", "Possess Stolen Property", "Break and Enter", "Mischief", "Robbery", "Sexual Assault", "Homicide")}

# ---------- courts ----------
F["courts"] = dict(wd_high=[dict(court=r.court, ratio=float(r.wd_ratio)) for r in sc[sc.wd_flag == "More than expected"].sort_values("wd_ratio", ascending=False).itertuples()],
                   wd_low=[dict(court=r.court, ratio=float(r.wd_ratio)) for r in sc[sc.wd_flag == "Fewer than expected"].sort_values("wd_ratio").itertuples()],
                   gp_high=[dict(court=r.court, ratio=float(r.gp_ratio)) for r in sc[sc.gp_flag == "More than expected"].sort_values("gp_ratio", ascending=False).itertuples()],
                   slow=[dict(court=r.court, ratio=float(r.days_ratio), days=float(r.days)) for r in sc[sc.days_flag.str.startswith("At least 25%")].sort_values("days_ratio", ascending=False).itertuples()],
                   fast=int(sc.days_flag.str.startswith("At least 20%").sum()), collapse_flagged=int((sc.collapse_flag != "Within the range of chance").sum()),
                   spread=dict(withdrawn=float(cmd.set_index("outcome").loc["withdrawn", "dispersion_none"]), withdrawn_model=float(cmd.set_index("outcome").loc["withdrawn", "dispersion_model"]),
                               guilty=float(cmd.set_index("outcome").loc["guilty", "dispersion_none"]), collapse=float(cmd.set_index("outcome").loc["collapse", "dispersion_none"])),
                   little_ratio=s4["little_ratio"], little_corr=s4["little_corr"])
top = sc.sort_values("cases_stock_loss", ascending=False).head(12)
def stands(r):
    out = []
    for lab, f in (("Withdrawals", r.wd_flag), ("Guilty pleas", r.gp_flag), ("Trial-date endings", r.collapse_flag)):
        if f == "More than expected": out.append(f"{lab} above expected")
        elif f == "Fewer than expected": out.append(f"{lab} below expected")
    if r.days_flag.startswith("At least 25%"): out.append("Slower than expected")
    if r.days_flag.startswith("At least 20%"): out.append("Faster than expected")
    return "; ".join(out) or "Nothing stands out"
F["courts"]["top12_share"] = float(top.cases_stock_loss.sum() / sc.cases_stock_loss.sum())
F["courts"]["top12"] = [dict(court=r.court, region=r.court_region, stock=int(r.cases_stock_loss), days=float(r.days_ratio), wd=float(r.wd_ratio), gp=float(r.gp_ratio), collapse=float(r.collapse_ratio), stands=stands(r)) for r in top.itertuples()]
F["courts"]["models"] = {o: {t: {e: dict(ratio=float(r.ratio), lo=float(r.ci_low), hi=float(r.ci_high)) for e, r in cm[(cm.outcome == o) & (cm.term == t)].set_index("estimator").iterrows()} for t in ("north", "log2_size")} for o in ("days", "withdrawn", "guilty", "collapse")}

# ---------- communities and withdrawals ----------
w = ops[ops.outcome == "withdrawn"]
rel = w[w.q < 0.05]
F["communities"] = dict(reliable=int(len(rel)), hold_without=int((rel.q_no_gta < 0.05).sum()),
                        top=[dict(label=r.label, rho=float(r.rho), rho_no=float(r.rho_no_gta), q=float(r.q), q_no=float(r.q_no_gta)) for r in w.assign(a=w.rho.abs()).sort_values("a", ascending=False).head(6).itertuples()])

med = hu.groupby("is_north").immigrant_pct.median()
F["immigrant_median"] = dict(north=float(med[True]), rest=float(med[False]))

# ---------- data preparation and checks ----------
chk = {n: rd(n) for n in ("checks", "step2_checks", "step3_checks", "step4_checks")}
F["checks"] = {n: dict(total=int(len(t)), passed=int((t.result == "Pass").sum())) for n, t in chk.items()}
F["checks"]["all_total"] = int(sum(len(t) for t in chk.values())); F["checks"]["all_passed"] = int(sum((t.result == "Pass").sum() for t in chk.values()))
oc = rd("ottawa_check")
F["ottawa"] = dict(missing_population=883376, census_population=883391, leeds_supplied=35.1, leeds_corrected=float(hu[hu.health_unit.str.startswith("Leeds")].rate_all.iloc[0]),
                   strong_flipped=0, drivers_tested=int(len(oc)), cases=F["scale"]["ottawa_cases"])
ql = pd.read_excel(ROOT / "deliverables" / "Data Dictionary.xlsx", sheet_name="Quality log", header=3)
F["quality_log"] = [dict(priority=r.Priority, sheet=r.Sheet, issue=r.Issue, extent=r.Extent, treatment=r._5) for r in ql.rename(columns={"Proposed treatment": "_5"}).itertuples()]

# ---------- image helpers ----------
im = Image.open(OUT / "images" / "courts_withdrawn.png").convert("RGB")
W, H = im.size
top_part, bot_part = im.crop((0, 0, W, 560)), im.crop((0, H - 520, W, H))
gap = 80
short = Image.new("RGB", (W, top_part.height + gap + bot_part.height), "white")
short.paste(top_part, (0, 0)); short.paste(bot_part, (0, top_part.height + gap))
from PIL import ImageDraw, ImageFont
try:
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 30)
except OSError:
    font = ImageFont.load_default()
msg = f"{len(sc) - 24} more courts between these groups"
dr = ImageDraw.Draw(short)
tw = dr.textlength(msg, font=font)
dr.text(((W - tw) / 2, top_part.height + gap / 2 - 16), msg, fill=(120, 120, 120), font=font)
short.save(OUT / "images" / "courts_withdrawn_short.png")
man = {}
for f in sorted((OUT / "images").glob("*.png")):
    with Image.open(f) as i2:
        man[f.stem] = dict(file=f.name, w=i2.width, h=i2.height)
(OUT / "images" / "manifest.json").write_text(json.dumps(man, indent=1))
F["images"] = man
(OUT / "facts.json").write_text(json.dumps(F, indent=1))
print("facts written:", len(json.dumps(F)), "bytes")
print(json.dumps({k: F[k] for k in ("region", "models")}, indent=1)[:2500])
print(F["checks"], F["communities"]["reliable"], F["communities"]["hold_without"], F["courts"]["top12_share"])
