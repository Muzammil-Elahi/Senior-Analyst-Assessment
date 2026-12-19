"""Step 4: what happens to a case after it reaches court, and which courts differ.

Run after 05_models.py:  python scripts/06_court_outcomes.py   (about 20 seconds)

Questions, in terms of what they mean for a retailer that reports offences
  Length          How long cases take (average days and court appearances) by offence and court region.
  Endings         How cases end: withdrawn or stayed, guilty plea, or trial.
  Trial-date      Of the cases that reach a trial date, how many end that day without a trial.
  Courts          Which courts differ from what their own mix of offences predicts.
  Models          Court-level regressions: do being a northern court, the Toronto court, or court size go with
                  case length, withdrawals, guilty pleas and trial-date endings, with the offence mix accounted for?
  Communities     Do the 15 census characteristics go with these outcomes across the 35 health units?

Method
  Expected          Each court's expected result applies the Ontario rate for each offence type to that court's own mix
                    of offences. A ratio of 1 means the court is where its mix predicts.
  Intervals         Approximate 95% intervals for counts (Byar), 2,000 bootstrap resamples of courts for regressions.
  Many courts       A court is flagged only if it is beyond what chance allows across all 54 courts (Bonferroni).
  Case length       Only a mean per court and offence is in the file, so there is no uncertainty for case length. Gaps
                    are reported as sizes, not as statistical findings.
Court analyses use all 54 courts, including Ottawa, because they need no demographics. The community check uses
the 35 health units with demographics.
"""
import json
import math
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DRIVERS, bh, byar, north_removed, perm_p, poisson_fit, ranks, unit, wls_fit

D = Path(__file__).resolve().parents[1] / "data" / "clean"
N_BOOT, SEED = 2000, 11
off = pd.read_csv(D / "offences.csv")
hu = pd.read_csv(D / "health_units.csv")
checks = []
def check(name, ok, detail=""):
    checks.append({"check": name, "result": "Pass" if ok else "FAIL", "detail": detail})

# ---------- cell-level quantities ----------
c = off.copy()
c["wd"] = c.pre_trial_withdrawn + c.at_trial_withdrawn
c["gp"] = c.pre_trial_guilty_plea + c.at_trial_guilty_plea
c["other"] = c.cases_disposed - c.wd - c.gp - c.disposed_after_trial
c["tdate"] = c.disposed_at_trial_no_trial + c.disposed_after_trial
c["collapse"] = c.disposed_at_trial_no_trial
c["has_days"] = c.avg_days_to_disposition.notna() & (c.cases_disposed > 0)
c["w_days"] = np.where(c.has_days, c.cases_disposed, 0.0)
c["d_x"] = c.avg_days_to_disposition.fillna(0) * c.w_days
c["a_x"] = c.avg_appearances.fillna(0) * c.w_days
check("Every completed case is a withdrawal, a guilty plea, a trial or another ending", (c.other >= 0).all() and c.other.sum() == c.cases_disposed.sum() - c.wd.sum() - c.gp.sum() - c.disposed_after_trial.sum())

# Ontario rate by offence type (all 54 courts) and each cell's expected value
ty = c.groupby("offence_type").agg(disp=("cases_disposed", "sum"), wd=("wd", "sum"), gp=("gp", "sum"), tdate=("tdate", "sum"), collapse=("collapse", "sum"),
                                   w=("w_days", "sum"), dx=("d_x", "sum"), ax=("a_x", "sum"), trial=("disposed_after_trial", "sum"))
ty["days"], ty["app"] = ty.dx / ty.w, ty.ax / ty.w
ty["wd_rate"], ty["gp_rate"], ty["trial_rate"] = ty.wd / ty.disp, ty.gp / ty.disp, ty.trial / ty.disp
ty["collapse_rate"] = ty.collapse / ty.tdate.where(ty.tdate > 0)
c["e_wd"] = c.cases_disposed * c.offence_type.map(ty.wd_rate)
c["e_gp"] = c.cases_disposed * c.offence_type.map(ty.gp_rate)
c["e_collapse"] = c.tdate * c.offence_type.map(ty.collapse_rate).fillna(0)
c["e_days_x"] = c.w_days * c.offence_type.map(ty.days)
for a, b in (("wd", "e_wd"), ("gp", "e_gp"), ("collapse", "e_collapse")):
    check(f"Expected {a} counts add up to the observed total", abs(c[b].sum() - c[a].sum()) < 1e-6, f"{c[a].sum():,}")

# ---------- court table ----------
g = c.groupby("court")
ct = g.agg(court_region=("court_region", "first"), recv=("cases_received", "sum"), disp=("cases_disposed", "sum"), pend=("cases_pending", "sum"), trials=("disposed_after_trial", "sum"),
           tdate=("tdate", "sum"), wd=("wd", "sum"), gp=("gp", "sum"), collapse=("collapse", "sum"), e_wd=("e_wd", "sum"), e_gp=("e_gp", "sum"), e_collapse=("e_collapse", "sum"),
           w=("w_days", "sum"), dx=("d_x", "sum"), ax=("a_x", "sum"), edx=("e_days_x", "sum"))
ct["days"], ct["appearances"], ct["exp_days"] = ct.dx / ct.w, ct.ax / ct.w, ct.edx / ct.w
ct["days_ratio"] = ct.days / ct.exp_days
for k in ("stock_loss", "store_damage", "safety"):
    ct[f"cases_{k}"] = c[c.retail_theme == {"stock_loss": "Stock loss", "store_damage": "Store damage and break-ins", "safety": "Staff and customer safety"}[k]].groupby("court").cases_received.sum()
ct["cases_retail"] = ct.cases_stock_loss + ct.cases_store_damage + ct.cases_safety
Z_CUT = 3.31  # two-sided 5% across 54 courts (Bonferroni)
for m in ("wd", "gp", "collapse"):
    o, e = ct[m].to_numpy(float), ct[f"e_{m}"].to_numpy(float)
    ct[f"{m}_ratio"] = np.where(e > 0, o / np.where(e > 0, e, 1), np.nan)
    lo, hi = byar(o, np.where(e > 0, e, np.nan))
    ct[f"{m}_lo"], ct[f"{m}_hi"] = lo, hi
    ct[f"{m}_z"] = np.where(e > 0, (o - e) / np.sqrt(np.where(e > 0, e, 1)), np.nan)
    ct[f"{m}_flag"] = np.where(ct[f"{m}_z"] > Z_CUT, "More than expected", np.where(ct[f"{m}_z"] < -Z_CUT, "Fewer than expected", "Within the range of chance"))
ct["days_flag"] = np.where((ct.disp >= 100) & (ct.days_ratio >= 1.25), "At least 25% longer than expected", np.where((ct.disp >= 100) & (ct.days_ratio <= 0.8), "At least 20% shorter than expected", "Close to expected"))
ct["is_north"] = ct.court_region.isin(["Northeast", "Northwest"])
ct = ct.reset_index()
check("Court totals equal the source", ct.disp.sum() == 22260 and ct.recv.sum() == 20524 and ct.trials.sum() == 469, f"{ct.disp.sum():,} completed, {ct.recv.sum():,} received")
# Little's law: pending cases should be about cases received x average days / 365 if the file covers 12 months
lit = ct.recv * ct.days / 365
check("Pending cases are about cases received times average days over 365 (a 12-month period)", abs(ct.pend.sum() / lit.sum() - 1) < 0.2 and np.corrcoef(lit, ct.pend)[0, 1] > 0.9,
      f"pending {ct.pend.sum():,} against {lit.sum():,.0f}; correlation across courts {np.corrcoef(lit, ct.pend)[0, 1]:.2f}")
# exact Poisson interval for one small case, to test the approximation
def exact(o, e):
    pm = lambda k, mu: math.exp(-mu + k * math.log(mu) - math.lgamma(k + 1))
    f_lo = lambda mu: 1 - sum(pm(k, mu) for k in range(o)) - 0.025
    f_hi = lambda mu: sum(pm(k, mu) for k in range(o + 1)) - 0.025
    def bis(f, a, b):
        for _ in range(100):
            mid = (a + b) / 2
            (a, b) = (mid, b) if f(a) * f(mid) > 0 else (a, mid)
        return (a + b) / 2
    return bis(f_lo, 1e-6, o + 1) / e, bis(f_hi, o, 10 * o + 10) / e
lo_, hi_ = byar([5], 3.0); ex = exact(5, 3.0)
check("The count interval matches the exact Poisson interval for a small case", abs(lo_[0] - ex[0]) < 0.1 and abs(hi_[0] - ex[1]) < 0.15, f"approximate {lo_[0]:.2f} to {hi_[0]:.2f}, exact {ex[0]:.2f} to {ex[1]:.2f}")

# ---------- journey tables ----------
def summarise(sub):
    d = sub[sub.has_days]
    n = sub.cases_disposed.sum()
    return pd.Series(dict(received=sub.cases_received.sum(), disposed=n, pending=sub.cases_pending.sum(), days=d.d_x.sum() / d.w_days.sum() if d.w_days.sum() > 0 else np.nan,
                          appearances=d.a_x.sum() / d.w_days.sum() if d.w_days.sum() > 0 else np.nan, withdrawn=sub.wd.sum(), guilty_plea=sub.gp.sum(), trial=sub.disposed_after_trial.sum(), other=sub.other.sum(),
                          trial_date=sub.tdate.sum(), trial_date_withdrawn=sub.at_trial_withdrawn.sum(), trial_date_guilty=sub.at_trial_guilty_plea.sum(), trial_date_other=sub.at_trial_other.sum()))
c["theme"] = c.retail_theme.replace({"Other": "Other offences"})
rows = []
for th in ["Stock loss", "Store damage and break-ins", "Staff and customer safety", "Other offences", "All offences"]:
    sub_t = c if th == "All offences" else c[c.theme == th]
    for rg in ["All regions"] + sorted(c.court_region.unique()):
        sub = sub_t if rg == "All regions" else sub_t[sub_t.court_region == rg]
        rows.append(summarise(sub).rename(None).to_frame().T.assign(theme=th, region=rg))
jg = pd.concat(rows, ignore_index=True)
jg["withdrawn_share"], jg["guilty_share"], jg["trial_share"] = jg.withdrawn / jg.disposed, jg.guilty_plea / jg.disposed, jg.trial / jg.disposed
jg["collapse_share"] = (jg.trial_date - jg.trial) / jg.trial_date.where(jg.trial_date > 0)
check("Journey tables add up to the source", jg[(jg.theme == "All offences") & (jg.region == "All regions")].disposed.iloc[0] == 22260 and
      jg[(jg.region == "All regions") & (jg.theme != "All offences")].disposed.sum() == 22260)
check("Trial-date endings split into withdrawn, guilty plea and other", (jg.trial_date - jg.trial - jg.trial_date_withdrawn - jg.trial_date_guilty - jg.trial_date_other).abs().max() < 1e-9)
tyo = ty.reset_index().merge(c.drop_duplicates("offence_type")[["offence_type", "offence_group", "theme"]], on="offence_type")
jg.to_csv(D / "journey_groups.csv", index=False)
tyo.to_csv(D / "journey_types.csv", index=False)

# ---------- court-level regressions ----------
# Toronto is one court, so it cannot be resampled or generalised. It is left out of the regressions and described on its own.
cm = ct[ct.court != "Toronto"].reset_index(drop=True)
cm["log2_size"] = np.log2(cm.recv) - np.log2(cm.recv).mean()
TERMS = {"north": "Northern court region", "log2_size": "Cases received, per doubling"}
Xc = np.column_stack([np.ones(len(cm)), cm.is_north.astype(float), cm.log2_size])
nc = len(cm)
rng = np.random.default_rng(SEED)
BW = rng.multinomial(nc, np.full(nc, 1 / nc), size=N_BOOT).astype(float)
ok_boot = (BW @ cm.is_north.to_numpy(float) > 0)
rows, disp_rows, fit_ok = [], [], []
def record(o, est, beta, boot):
    for k, t in enumerate(TERMS, start=1):
        rows.append(dict(outcome=o, estimator=est, term=t, label=TERMS[t], ratio=np.exp(beta[k]), ci_low=np.exp(np.percentile(boot[:, k], 2.5)), ci_high=np.exp(np.percentile(boot[:, k], 97.5)),
                         share_same_sign=float((np.sign(boot[:, k]) == np.sign(beta[k])).mean()), unit="yes or no" if t == "north" else "each doubling"))
one = np.ones((1, nc))
y_days = np.log(cm.days_ratio.to_numpy())
w_days = cm.disp.to_numpy(float)
b = wls_fit(Xc, y_days, w_days[None, :])[0]; record("days", "Main result", b, wls_fit(Xc, y_days, BW[ok_boot] * w_days))
b = wls_fit(Xc, y_days, one)[0]; record("days", "Check: equal weight", b, wls_fit(Xc, y_days, BW[ok_boot]))
for o, m in (("withdrawn", "wd"), ("guilty", "gp"), ("collapse", "collapse")):
    y, e = cm[m].to_numpy(float), cm[f"e_{m}"].to_numpy(float)
    keep = e > 0
    X, yy, ee = Xc[keep], y[keep], np.log(e[keep])
    Wb = BW[ok_boot][:, keep]
    b = poisson_fit(X, yy, ee, np.ones((1, keep.sum())))[0]
    mu = np.exp(X @ b + ee); fit_ok.append(np.abs(X.T @ (yy - mu)).max() < 1e-4 * max(1, yy.sum()))
    record(o, "Main result", b, poisson_fit(X, yy, ee, Wb))
    lr = np.log((yy + 0.5) / (np.exp(ee) + 0.5))
    b2 = wls_fit(X, lr, np.ones((1, keep.sum())))[0]; record(o, "Check: equal weight", b2, wls_fit(X, lr, Wb))
    null = poisson_fit(X[:, :1], yy, ee, np.ones((1, keep.sum())))[0]; mu0 = np.exp(X[:, :1] @ null + ee)
    disp_rows.append(dict(outcome=o, dispersion_none=float(((yy - mu0) ** 2 / mu0).sum() / (keep.sum() - 1)), dispersion_model=float(((yy - mu) ** 2 / mu).sum() / (keep.sum() - X.shape[1]))))
coef = pd.DataFrame(rows)
disp = pd.DataFrame(disp_rows)
check("Count-model fits satisfy their score equations", all(fit_ok), f"{len(fit_ok)} fits")
check("Bootstrap draws without a northern court are rare", (1 - ok_boot.mean()) < 0.01, f"{(~ok_boot).sum()} of {N_BOOT} drawn out")
bw2 = np.random.default_rng(SEED + 5).multinomial(nc, np.full(nc, 1 / nc), size=N_BOOT).astype(float); bw2 = bw2[bw2 @ cm.is_north.to_numpy(float) > 0]
y_, e_ = cm.wd.to_numpy(float), np.log(cm.e_wd.to_numpy(float))
a1 = np.exp(np.percentile(poisson_fit(Xc, y_, e_, BW[ok_boot])[:, 1], [2.5, 97.5])); a2 = np.exp(np.percentile(poisson_fit(Xc, y_, e_, bw2)[:, 1], [2.5, 97.5]))
check("Bootstrap intervals are stable across two seeds", np.abs(a1 - a2).max() < 0.05, f"largest gap {np.abs(a1 - a2).max():.3f}")
check("Court-level predictors do not overlap much", abs(np.corrcoef(Xc[:, 1], Xc[:, 2])[0, 1]) < 0.7, f"correlation {np.corrcoef(Xc[:, 1], Xc[:, 2])[0, 1]:.2f}")
coef.to_csv(D / "court_models.csv", index=False)
disp.to_csv(D / "court_models_dispersion.csv", index=False)

# ---------- do census characteristics go with these outcomes? (35 health units) ----------
d = c[c.in_driver_analysis]
h = d.groupby("health_unit").agg(disp=("cases_disposed", "sum"), wd=("wd", "sum"), e_wd=("e_wd", "sum"), gp=("gp", "sum"), e_gp=("e_gp", "sum"), collapse=("collapse", "sum"), e_collapse=("e_collapse", "sum"),
                                 w=("w_days", "sum"), dx=("d_x", "sum"), edx=("e_days_x", "sum"))
h["days_ratio"], h["wd_ratio"], h["gp_ratio"] = (h.dx / h.edx), h.wd / h.e_wd, h.gp / h.e_gp
h["collapse_ratio"] = h.collapse / h.e_collapse.where(h.e_collapse > 0)
hh = hu.merge(h, left_on="health_unit", right_index=True, validate="one_to_one")
n = len(hh); north = hh.is_north.to_numpy(); rest = ~north
HU_OUT = {"days": "days_ratio", "withdrawn": "wd_ratio", "guilty": "gp_ratio", "collapse": "collapse_ratio"}
r2 = np.random.default_rng(SEED + 1)
perms, perms_rest = np.argsort(r2.random((10_000, n)), axis=1), np.argsort(r2.random((10_000, rest.sum())), axis=1)
idx = r2.integers(0, n, size=(N_BOOT, n))
GTA = ["City of Toronto Health Unit", "Peel Regional Health Unit", "York Regional Health Unit"]  # the three areas whose courts stand out on withdrawals
keep_g = ~hh.health_unit.isin(GTA).to_numpy()
perms_g = np.argsort(r2.random((10_000, keep_g.sum())), axis=1)
rows = []
for o, col in HU_OUT.items():
    y = hh[col].to_numpy(float)
    ok = ~np.isnan(y)
    if not ok.all():
        y = np.where(ok, y, np.nanmedian(y))
    zy, zyn, zyr = unit(ranks(y))[0], unit(north_removed(ranks(y)[0], north)), unit(ranks(y[rest])[0])
    ryb = unit(ranks(y[idx]))
    for dcol, (lab, theme) in DRIVERS.items():
        x = hh[dcol].to_numpy(float)
        zx, zxn, zxr = unit(ranks(x))[0], unit(north_removed(ranks(x)[0], north)), unit(ranks(x[rest])[0])
        bt = (unit(ranks(x[idx])) * ryb).sum(1)
        r_, p_ = perm_p(zx, zy, perms); rn, pn = perm_p(zxn, zyn, perms); rr, pr = perm_p(zxr, zyr, perms_rest)
        rg, pg = perm_p(unit(ranks(x[keep_g]))[0], unit(ranks(y[keep_g]))[0], perms_g)
        rows.append(dict(outcome=o, driver=dcol, label=lab, theme=theme, n=n, rho=r_, ci_low=np.percentile(bt, 2.5), ci_high=np.percentile(bt, 97.5), p=p_, rho_north=rn, p_north=pn, rho_rest=rr, p_rest=pr, rho_no_gta=rg, p_no_gta=pg))
oc = pd.DataFrame(rows)
for col in ("p", "p_north", "p_rest", "p_no_gta"):
    oc["q" + col[1:]] = oc.groupby("outcome")[col].transform(lambda s: bh(s.values))
check("Rank correlations match pandas", all(abs(r.rho - hh[r.driver].corr(hh[HU_OUT[r.outcome]].fillna(hh[HU_OUT[r.outcome]].median()), method="spearman")) < 1e-9 for r in oc.itertuples()), f"{len(oc)} pairs")
oc.to_csv(D / "ops_correlations.csv", index=False)

# ---------- outputs for the dashboard ----------
keep = ["court", "court_region", "is_north", "recv", "disp", "pend", "trials", "days", "exp_days", "days_ratio", "days_flag", "appearances", "wd", "e_wd", "wd_ratio", "wd_lo", "wd_hi", "wd_z", "wd_flag", "gp", "e_gp", "gp_ratio", "gp_lo", "gp_hi", "gp_z", "gp_flag",
        "tdate", "collapse", "e_collapse", "collapse_ratio", "collapse_lo", "collapse_hi", "collapse_z", "collapse_flag", "cases_stock_loss", "cases_store_damage", "cases_safety", "cases_retail"]
ct[keep].to_csv(D / "court_scorecard.csv", index=False)
pd.DataFrame(checks).to_csv(D / "step4_checks.csv", index=False)
json.dump(dict(courts=int(len(ct)), model_courts=int(nc), z_cut=Z_CUT, little_ratio=float(ct.pend.sum() / lit.sum()), little_corr=float(np.corrcoef(lit, ct.pend)[0, 1]),
               rho_days_withdrawn=float(pd.Series(ct.days).corr(pd.Series(ct.wd_ratio), method="spearman"))), open(D / "step4_summary.json", "w"), indent=1)

pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 50)
print(pd.DataFrame(checks).to_string(index=False))
print("\ncourt models (rate ratio, 95% interval)"); print(coef[coef.estimator == "Main result"][["outcome", "label", "ratio", "ci_low", "ci_high", "share_same_sign"]].round(2).to_string(index=False))
print(coef[coef.estimator != "Main result"][["outcome", "label", "ratio", "ci_low", "ci_high"]].round(2).to_string(index=False))
print("\ndispersion"); print(disp.round(2).to_string(index=False))
print("\nflags"); [print(m, ct[f"{m}_flag"].value_counts().to_dict()) for m in ("wd", "gp", "collapse")]; print(ct.days_flag.value_counts().to_dict())
for m in ("wd", "collapse"):
    print(m, ct[ct[f"{m}_flag"] != "Within the range of chance"][["court", f"{m}", f"e_{m}", f"{m}_ratio", f"{m}_z"]].round(2).to_string(index=False))
print(ct[ct.days_flag != "Close to expected"][["court", "disp", "days", "exp_days", "days_ratio"]].round(2).to_string(index=False))
print("\ncommunity scan: smallest adjusted p per outcome"); print(oc.groupby("outcome")[["q", "q_north"]].min().round(2))
print(oc[oc.q < 0.1][["outcome", "label", "rho", "q", "rho_north", "q_north", "rho_no_gta", "q_no_gta"]].round(2).to_string(index=False))
print(json.dumps(json.load(open(D / "step4_summary.json")), indent=1))
