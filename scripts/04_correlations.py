"""Step 2: which area characteristics go with youth case rates and trial rates?

Run after 02_prepare_data.py:  python scripts/04_correlations.py   (about 30 seconds)
Uses 35 health units (Ottawa is left out because the file has no demographics for it).

Method
  Statistic       Spearman rank correlation. It ignores outliers and curved links.
  Uncertainty     95% bootstrap interval (2,000 resamples) and a permutation test (10,000 shuffles).
  Many tests      Benjamini-Hochberg false discovery rate across the 15 drivers, separately for each outcome.
  North check     The north has few immigrants and many cases, so every test is repeated with the north-versus-rest
                  difference removed ('north accounted for') and within the 28 non-northern units only.
  Stability       Each result is re-run leaving out one health unit at a time.
  Trial rate      Compared with the trial rate expected from each unit's mix of offence types.
Nothing here shows cause. These are links between area averages.
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DRIVERS

D = Path(__file__).resolve().parents[1] / "data" / "clean"
B_PERM, B_BOOT = 10_000, 2_000
hu = pd.read_csv(D / "health_units.csv")
off = pd.read_csv(D / "offences.csv")
n = len(hu)
checks = []
def check(name, ok, detail=""):
    checks.append({"check": name, "result": "Pass" if ok else "FAIL", "detail": detail})

# ---------- trial rate: what the offence mix alone would predict ----------
od = off[off.in_driver_analysis]
by_type = od.groupby("offence_type")[["disposed_after_trial", "cases_disposed"]].sum()
by_type["trial_rate"] = by_type.disposed_after_trial / by_type.cases_disposed
od = od.assign(expected=od.cases_disposed * od.offence_type.map(by_type.trial_rate))
area = od.groupby("health_unit").agg(disposed=("cases_disposed", "sum"), trials=("disposed_after_trial", "sum"), expected=("expected", "sum"))
area["observed_rate"], area["expected_rate"] = area.trials / area.disposed, area.expected / area.disposed
area["ratio"] = area.trials / area.expected
hu = hu.merge(area[["ratio", "expected_rate"]].rename(columns={"ratio": "trial_ratio", "expected_rate": "trial_expected_rate"}), left_on="health_unit", right_index=True, validate="one_to_one")
check("Trials add up across areas", int(area.trials.sum()) == int(od.disposed_after_trial.sum()), f"{int(area.trials.sum())} trials")
check("Expected trials equal observed trials in total", abs(area.expected.sum() - area.trials.sum()) < 1e-6)

def wilson(k, m, z=1.96):
    p = k / m; d = 1 + z * z / m; c = p + z * z / (2 * m); h = z * np.sqrt(p * (1 - p) / m + z * z / (4 * m * m))
    return (c - h) / d, (c + h) / d
tt = by_type.reset_index()
tt["ci_low"], tt["ci_high"] = wilson(tt.disposed_after_trial.values, tt.cases_disposed.values)
tt = tt.merge(od.drop_duplicates("offence_type")[["offence_type", "offence_group"]], on="offence_type")
tt.sort_values("trial_rate", ascending=False).to_csv(D / "trial_offence.csv", index=False)

rng = np.random.default_rng(2026)
sim = rng.poisson(area.expected.values, size=(20_000, n))
chi_obs = ((area.trials - area.expected) ** 2 / area.expected).sum()
chi_sim = ((sim - area.expected.values) ** 2 / area.expected.values).sum(axis=1)
chi_p = (1 + (chi_sim >= chi_obs).sum()) / (len(chi_sim) + 1)
area.reset_index().assign(unit=lambda d: d.health_unit.map(hu.set_index("health_unit").unit)).to_csv(D / "trial_area.csv", index=False)

# ---------- correlation machinery ----------
def ranks(a):
    return pd.DataFrame(np.atleast_2d(a)).rank(axis=1).to_numpy()
def unit(r):
    r = r - r.mean(axis=-1, keepdims=True)
    return r / np.sqrt((r ** 2).sum(axis=-1, keepdims=True))
def rho(x, y):
    return float(unit(ranks(x))[0] @ unit(ranks(y))[0])
def perm_p(zx, zy, perms):
    obs = zx @ zy
    return float(obs), (1 + (np.abs(zy[perms] @ zx) >= abs(obs) - 1e-12).sum()) / (len(perms) + 1)
def bh(p):
    p = np.asarray(p, float); m = len(p); o = np.argsort(p); q = np.empty(m)
    q[o] = np.minimum.accumulate((p[o] * m / np.arange(1, m + 1))[::-1])[::-1]
    return np.minimum(q, 1)
def north_removed(r, north):
    r = r.copy()
    for g in (True, False):
        r[north == g] -= r[north == g].mean()
    return r

OUTCOMES = {"all": "rate_all", "stock_loss": "rate_stock_loss", "store_damage": "rate_store_damage", "safety": "rate_safety",
            "ycja": "rate_ycja", "other": "rate_non_ycja", "trial_rate": "trial_rate", "trial_ratio": "trial_ratio"}
north = hu.is_north.to_numpy()
rest = ~north
X = {d: hu[d].to_numpy(float) for d in DRIVERS}
Y = {o: hu[c].to_numpy(float) for o, c in OUTCOMES.items()}

def run(seed):
    r = np.random.default_rng(seed)
    perms, perms_rest = np.argsort(r.random((B_PERM, n)), axis=1), np.argsort(r.random((B_PERM, rest.sum())), axis=1)
    idx = r.integers(0, n, size=(B_BOOT, n))
    RXb = {d: unit(ranks(X[d][idx])) for d in X}
    RYb = {o: unit(ranks(Y[o][idx])) for o in Y}
    rows, boot = [], {}
    for o in Y:
        zy = unit(ranks(Y[o]))[0]
        zy_n = unit(north_removed(ranks(Y[o])[0], north))
        zy_r = unit(ranks(Y[o][rest])[0])
        for d in X:
            zx = unit(ranks(X[d]))[0]
            zx_n = unit(north_removed(ranks(X[d])[0], north))
            zx_r = unit(ranks(X[d][rest])[0])
            b = (RXb[d] * RYb[o]).sum(axis=1); boot[(o, d)] = b
            full, p = perm_p(zx, zy, perms)
            part, p_n = perm_p(zx_n, zy_n, perms)
            within, p_r = perm_p(zx_r, zy_r, perms_rest)
            loo = [rho(np.delete(X[d], i), np.delete(Y[o], i)) for i in range(n)]
            rows.append(dict(outcome=o, driver=d, label=DRIVERS[d][0], theme=DRIVERS[d][1], n=n, rho=full, ci_low=np.percentile(b, 2.5), ci_high=np.percentile(b, 97.5),
                             p=p, rho_north=part, p_north=p_n, rho_rest=within, p_rest=p_r, loo_min=min(loo), loo_max=max(loo)))
    t = pd.DataFrame(rows)
    for col in ("p", "p_north", "p_rest"):
        t["q" + col[1:]] = t.groupby("outcome")[col].transform(lambda s: bh(s.values))
    return t, boot

t, boot = run(1)
t2, _ = run(2)
check("Rank correlations match pandas", all(abs(r.rho - hu[r.driver].corr(hu[OUTCOMES[r.outcome]], method="spearman")) < 1e-9 for r in t.itertuples()), f"{len(t)} pairs")
check("Permutation p-values are stable across two random seeds", (t.p - t2.p).abs().max() < 0.03, f"largest gap {(t.p - t2.p).abs().max():.3f}")
check("Q-values never fall below p-values", (t.q >= t.p - 1e-12).all() and (t.q_north >= t.p_north - 1e-12).all())
check("Intervals contain the estimate", ((t.ci_low <= t.rho + 0.02) & (t.rho - 0.02 <= t.ci_high)).all())
check("No blanks in the correlation table", t.notna().all().all())
t.to_csv(D / "driver_correlations.csv", index=False)

# ---------- youth act offences against all other offences ----------
# Same resamples as above, so the difference between two correlations has a proper interval.
# The second version removes the north-versus-rest difference inside every resample.
r = np.random.default_rng(1)
r.random((B_PERM, n)); r.random((B_PERM, rest.sum()))
idx = r.integers(0, n, size=(B_BOOT, n))
mask = north[idx]
def centred_unit(a):
    a = ranks(a)
    m1 = np.where(mask.sum(1) > 0, (a * mask).sum(1) / np.maximum(mask.sum(1), 1), 0)
    m0 = np.where((~mask).sum(1) > 0, (a * ~mask).sum(1) / np.maximum((~mask).sum(1), 1), 0)
    return unit(a - np.where(mask, m1[:, None], m0[:, None]))
bn = {o: centred_unit(Y[o][idx]) for o in ("ycja", "other")}
def boot_diff_p(d):
    return max(2 * min((d <= 0).mean(), (d >= 0).mean()), 1 / B_BOOT)
rows = []
for d in X:
    a, b = t[(t.outcome == "ycja") & (t.driver == d)].iloc[0], t[(t.outcome == "other") & (t.driver == d)].iloc[0]
    diff = boot[("ycja", d)] - boot[("other", d)]
    cx = centred_unit(X[d][idx])
    diff_n = (cx * bn["ycja"]).sum(1) - (cx * bn["other"]).sum(1)
    rows.append(dict(driver=d, label=DRIVERS[d][0], theme=DRIVERS[d][1], rho_ycja=a.rho, rho_other=b.rho, diff=a.rho - b.rho, ci_low=np.percentile(diff, 2.5), ci_high=np.percentile(diff, 97.5),
                     p=boot_diff_p(diff), rho_ycja_north=a.rho_north, rho_other_north=b.rho_north, diff_north=a.rho_north - b.rho_north,
                     ci_low_north=np.percentile(diff_n, 2.5), ci_high_north=np.percentile(diff_n, 97.5), p_north=boot_diff_p(diff_n)))
yv = pd.DataFrame(rows); yv["q"] = bh(yv.p.values); yv["q_north"] = bh(yv.p_north.values)
check("Youth-act comparison reproduces the separate correlations", all(abs(yv.set_index("driver").rho_ycja - t[t.outcome == "ycja"].set_index("driver").rho) < 1e-12))
yv.to_csv(D / "ycja_vs_other.csv", index=False)

# ---------- drivers move together ----------
M = hu[list(X)].corr(method="spearman")
M.rename(index={d: DRIVERS[d][0] for d in X}, columns={d: DRIVERS[d][0] for d in X}).to_csv(D / "driver_matrix.csv")
grp = {d: d for d in X}
def root(d):
    while grp[d] != d: d = grp[d]
    return d
for a in X:
    for b in X:
        if a < b and abs(M.loc[a, b]) >= 0.8: grp[root(a)] = root(b)
pd.DataFrame([dict(driver=d, label=DRIVERS[d][0], cluster=root(d)) for d in X]).to_csv(D / "driver_clusters.csv", index=False)

# ---------- scalars the dashboard quotes ----------
allr = t[t.outcome == "all"].set_index("driver")
summary = dict(
    areas=n, northern_areas=int(north.sum()), north_rate=float(hu.loc[hu.is_north, "cases_received"].sum() / hu.loc[hu.is_north, "children_17_under"].sum() * 1000),
    rest_rate=float(hu.loc[~hu.is_north, "cases_received"].sum() / hu.loc[~hu.is_north, "children_17_under"].sum() * 1000),
    rho_ycja_vs_other_rates=rho(Y["ycja"], Y["other"]),
    trials=int(area.trials.sum()), disposed=int(area.disposed.sum()), chi_square=float(chi_obs), chi_df=n - 1, chi_p=float(chi_p),
    rho_trial_vs_mix=rho(hu.trial_rate.to_numpy(float), hu.trial_expected_rate.to_numpy(float)),
    areas_five_trials_or_fewer=int((area.trials <= 5).sum()), areas_no_trials=int((area.trials == 0).sum()),
    big_cluster=[DRIVERS[d][0] for d in X if root(d) == root("immigrant_pct")],
    min_abs_in_cluster=float(M.loc[[d for d in X if root(d) == root("immigrant_pct")], [d for d in X if root(d) == root("immigrant_pct")]].abs().min().min()),
    rho_north_vs_immigrant_pct=float(hu.is_north.astype(float).corr(hu.immigrant_pct, method="spearman")),
)
json.dump(summary, open(D / "step2_summary.json", "w"), indent=1)
pd.DataFrame(checks).to_csv(D / "step2_checks.csv", index=False)

pd.set_option("display.width", 250, "display.max_columns", 30)
print(pd.DataFrame(checks).to_string(index=False))
for o in ("all", "stock_loss", "ycja", "other", "trial_rate", "trial_ratio"):
    print("\n==", o); print(t[t.outcome == o][["label", "rho", "ci_low", "ci_high", "q", "rho_north", "q_north", "rho_rest", "q_rest", "loo_min", "loo_max"]].round(2).sort_values("rho").to_string(index=False))
print("\n== YCJA vs other"); print(yv[["label", "rho_ycja", "rho_other", "diff", "ci_low", "ci_high", "q", "rho_ycja_north", "rho_other_north", "diff_north", "q_north"]].round(2).to_string(index=False))
print("\n", json.dumps(summary, indent=1))
print(tt.sort_values("trial_rate", ascending=False)[["offence_type", "cases_disposed", "disposed_after_trial", "trial_rate", "ci_low", "ci_high"]].round(3).head(12).to_string(index=False))
print(area.assign(z=(area.trials - area.expected) / np.sqrt(area.expected)).sort_values("z").round(2)[["disposed", "trials", "expected", "z"]].to_string())
print(tt.sort_values("trial_rate", ascending=False)[["offence_type", "cases_disposed", "disposed_after_trial", "trial_rate"]].round(3).tail(20).to_string(index=False))
