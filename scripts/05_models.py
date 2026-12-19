"""Step 3: small explanatory regressions, and a machine-learning cross-check.

Run after 04_correlations.py:  python scripts/05_models.py

Part A, small regressions (the main result)
  Count model   Poisson regression of cases on the predictors, with the number of people aged 17 and under as the
                offset, so coefficients are rate ratios. Larger areas carry more weight.
  Equal weight  The same predictors on log(rate) by least squares, so every area counts equally. If the two agree, the
                result does not depend on a few large areas.
  Predictors    Four models set in advance from the step 2 results (never searched across all combinations):
                M1 north | M2 + immigrant share | M3 + high school completion | M4 + male lone-parent share.
                The immigration measures move together, so immigrant share stands in for the group.
  Choice        A leave-one-area-out check marks the simplest adequate model. It guards against fitting noise and is
                not used as a forecast; the dashboard shows all models.
  Uncertainty   2,000 bootstrap resamples of the areas.
  Trial rate    The same models on trials, with expected trials (from each area's offence mix) as the offset.

Part B, cross-check on which characteristics matter (not the main tool)
  Ridge and lasso regression with all 15 characteristics plus the north indicator competing at once, on log(rate).
  Lasso is re-run on 500 resamples to see which characteristics keep being picked, and ridge gives the direction of
  each. Their error on left-out areas is also measured (tuning done inside each training set) as an overfitting check.

Everything is written in NumPy because SciPy and scikit-learn are blocked on some machines.
"""
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DRIVERS

T0 = time.time()
D = Path(__file__).resolve().parents[1] / "data" / "clean"
N_BOOT, N_BOOT_ML, SEED = 2000, 500, 3
hu = pd.read_csv(D / "health_units.csv")
hu = hu.join(pd.read_csv(D / "trial_area.csv").set_index("health_unit")[["trials", "expected"]], on="health_unit", validate="one_to_one")
n = len(hu)
checks = []
def check(name, ok, detail=""):
    checks.append({"check": name, "result": "Pass" if ok else "FAIL", "detail": detail})

# ---------- inputs ----------
kids = hu.children_17_under.to_numpy(float)
OUT = {"all": "cases_received", "stock_loss": "cases_stock_loss", "store_damage": "cases_store_damage", "safety": "cases_safety", "ycja": "cases_ycja", "other": "cases_non_ycja"}
Y = {o: hu[c].to_numpy(float) for o, c in OUT.items()}
OFF = {o: np.log(kids / 1000) for o in OUT}
Y["trial"], OFF["trial"] = hu.trials.to_numpy(float), np.log(hu.expected.to_numpy(float))
RATE_OUTCOMES = list(OUT)
ALL_OUTCOMES = RATE_OUTCOMES + ["trial"]
LABEL = {"north": "Northern area (against the rest of Ontario)"} | {d: v[0] for d, v in DRIVERS.items()}
MODELS = {"M0": [], "M1": ["north"], "M2": ["north", "immigrant_pct"], "M3": ["north", "immigrant_pct", "hs_grad_pct_25_29"], "M4": ["north", "immigrant_pct", "lone_parent_male_pct"]}
Z, SD, MEAN = {"north": hu.is_north.to_numpy(float)}, {"north": 1.0}, {"north": 0.0}
for d in DRIVERS:
    x = hu[d].to_numpy(float); MEAN[d], SD[d] = x.mean(), x.std(ddof=1); Z[d] = (x - MEAN[d]) / SD[d]
def design(cols):
    return np.column_stack([np.ones(n)] + [Z[c] for c in cols])
def ylog(o):
    return np.log(np.maximum(Y[o], 0.5)) - OFF[o]

# ---------- batched fitters: each row of W is one fit, so leave-one-out and bootstrap are just weights ----------
def poisson(X, y, off, W, iters=60):
    p = X.shape[1]; eye = 1e-9 * np.eye(p)
    e0 = np.log(y + 0.5) - off
    beta = np.linalg.solve(np.einsum("bn,np,nq->bpq", W, X, X) + eye, np.einsum("bn,np,n->bp", W, X, e0)[..., None])[..., 0]
    for _ in range(iters):
        lin = beta @ X.T
        mu = np.exp(np.clip(lin + off, -30, 30))
        z = lin + (y - mu) / mu
        Wm = W * mu
        new = np.linalg.solve(np.einsum("bn,np,nq->bpq", Wm, X, X) + eye, np.einsum("bn,np,bn->bp", Wm, X, z)[..., None])[..., 0]
        done = np.abs(new - beta).max() < 1e-10
        beta = new
        if done:
            break
    return beta
def wls(X, y, W):
    p = X.shape[1]
    return np.linalg.solve(np.einsum("bn,np,nq->bpq", W, X, X) + 1e-9 * np.eye(p), np.einsum("bn,np,n->bp", W, X, y)[..., None])[..., 0]
def ridge(X, y, W, lam):
    p = X.shape[1]; P = np.eye(p); P[0, 0] = 0
    lam = np.broadcast_to(np.asarray(lam, float), (W.shape[0],))
    return np.linalg.solve(np.einsum("bn,np,nq->bpq", W, X, X) + lam[:, None, None] * P, np.einsum("bn,np,n->bp", W, X, y)[..., None])[..., 0]
def lasso(Xs, y, W, lam, sweeps=300, tol=1e-7):
    """Minimises 0.5 * sum(W * (y - b0 - Xs @ b)^2) + lam * sum(|b|), many fits at once."""
    B, p = W.shape[0], Xs.shape[1]
    lam = np.broadcast_to(np.asarray(lam, float), (B,))
    sw = W.sum(1); b0 = (W @ y) / sw; beta = np.zeros((B, p)); r = y[None, :] - b0[:, None]; den = W @ (Xs ** 2)
    for _ in range(sweeps):
        worst = 0.0
        for j in range(p):
            xj = Xs[:, j]
            rj = r + xj[None, :] * beta[:, j:j + 1]
            num = (W * rj) @ xj
            new = np.sign(num) * np.maximum(np.abs(num) - lam, 0) / den[:, j]
            worst = max(worst, np.abs(new - beta[:, j]).max())
            r = rj - xj[None, :] * new[:, None]; beta[:, j] = new
        shift = (W * r).sum(1) / sw
        r -= shift[:, None]; b0 += shift
        if worst < tol:
            break
    return b0, beta

def dev(y, mu):
    return 2 * (np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu))
LOO = 1 - np.eye(n)
def mean_of_rest(v):
    return (v.sum() - v) / (n - 1)

# ---------- Part A: small regressions ----------
rng = np.random.default_rng(SEED)
BW = rng.multinomial(n, np.full(n, 1 / n), size=N_BOOT).astype(float)
rows_cmp, rows_coef, rows_fit = [], [], []
fits_full, fit_ok, kkt = {}, [], []
for o in ALL_OUTCOMES:
    y, off = Y[o], OFF[o]
    null_dev = None
    for m, cols in MODELS.items():
        X = design(cols)
        beta = poisson(X, y, off, np.ones((1, n)))[0]
        mu = np.exp(X @ beta + off)
        fit_ok.append(np.abs(X.T @ (y - mu)).max() < 1e-4 * max(1, y.sum()))
        loo_beta = poisson(X, y, off, LOO)
        mu_loo = np.exp(np.einsum("np,np->n", X, loo_beta) + off)
        loo_dev = dev(y, mu_loo).sum()
        if m == "M0":
            null_dev = loo_dev; null_full = dev(y, mu).sum()
        rate_loo = np.log(np.maximum(mu_loo, 1e-9) / np.exp(off)); rmse = float(np.sqrt(np.mean((rate_loo - ylog(o)) ** 2))) if o != "trial" else np.nan
        rows_cmp.append(dict(outcome=o, model=m, terms=", ".join(LABEL[c] for c in cols) or "None", n_terms=len(cols), dev_explained=1 - dev(y, mu).sum() / null_full,
                             loo_dev_explained=1 - loo_dev / null_dev, loo_rmse_log=rmse))
        fits_full[(o, m)] = (X, beta, mu, mu_loo)
        if m == "M0":
            continue
        for est, fit in (("Count model", lambda W: poisson(X, y, off, W)), ("Equal weight", lambda W: wls(X, ylog(o), W))):
            b_full = beta if est == "Count model" else wls(X, ylog(o), np.ones((1, n)))[0]
            ok = (BW @ Z["north"] > 0) & (BW @ Z["north"] < n) if "north" in cols else np.ones(N_BOOT, bool)
            bb = fit(BW[ok])
            for k, c in enumerate(cols, start=1):
                rows_coef.append(dict(outcome=o, model=m, term=c, label=LABEL[c], estimator=est, rate_ratio=np.exp(b_full[k]), ci_low=np.exp(np.percentile(bb[:, k], 2.5)), ci_high=np.exp(np.percentile(bb[:, k], 97.5)),
                                      share_same_sign=float((np.sign(bb[:, k]) == np.sign(b_full[k])).mean()), unit_size=SD[c], unit="yes or no" if c == "north" else "one standard deviation",
                                      draws_used=int(ok.sum())))
cmp = pd.DataFrame(rows_cmp)
# choose: simplest model within 0.02 of the best leave-one-out score
cmp["selected"] = False
for o, g in cmp.groupby("outcome"):
    near = g[g.loo_dev_explained >= g.loo_dev_explained.max() - 0.02].sort_values(["n_terms", "model"])
    cmp.loc[near.index[0], "selected"] = True
coef = pd.DataFrame(rows_coef)

# fitted and leave-one-out predicted rates for the chosen model
for o in ALL_OUTCOMES:
    m = cmp[(cmp.outcome == o) & cmp.selected].model.iloc[0]
    X, beta, mu, mu_loo = fits_full[(o, m)]
    scale = 1000 / kids if o != "trial" else 1 / np.exp(OFF[o])
    for i in range(n):
        rows_fit.append(dict(outcome=o, model=m, health_unit=hu.health_unit[i], unit=hu.unit[i], is_north=bool(hu.is_north[i]), observed=Y[o][i], predicted=mu_loo[i], observed_rate=Y[o][i] * scale[i],
                             predicted_rate=mu_loo[i] * scale[i], gap_ratio=(Y[o][i] + 0.5) / (mu_loo[i] + 0.5), gap_z=(Y[o][i] - mu_loo[i]) / np.sqrt(mu_loo[i])))
fit = pd.DataFrame(rows_fit)

# dispersion of trial counts before and after the predictors
disp = []
for m in MODELS:
    X, beta, mu, _ = fits_full[("trial", m)]
    disp.append(dict(model=m, dispersion=float(((Y["trial"] - mu) ** 2 / mu).sum() / (n - X.shape[1])), df=n - X.shape[1]))
disp = pd.DataFrame(disp)

# ---------- Part B: ridge and lasso ----------
cols16 = ["north"] + list(DRIVERS)
SD_N = hu.is_north.std(ddof=1)
Z16 = {c: (Z[c] - Z[c].mean()) / Z[c].std(ddof=1) for c in cols16}
X16 = np.column_stack([Z16[c] for c in cols16]); X16i = np.column_stack([np.ones(n), X16])
PER = {c: (1 / SD_N if c == "north" else 1.0) for c in cols16}  # converts a per-SD coefficient to the unit shown
LAM_R = np.geomspace(0.05, 200, 24)
def ridge_loo_err(y, idx_train=None):
    """Squared leave-one-out error for each ridge penalty, using only rows in idx_train (default all)."""
    idx = np.arange(n) if idx_train is None else idx_train
    errs = []
    for lam in LAM_R:
        W = np.ones((len(idx), n)); W[np.arange(len(idx)), idx] = 0
        if idx_train is not None:
            W[:, np.setdiff1d(np.arange(n), idx)] = 0
        b = ridge(X16i, y, W, lam)
        errs.append(((y[idx] - np.einsum("np,np->n", X16i[idx], b)) ** 2).sum())
    return np.array(errs)
rng_ml = np.random.default_rng(SEED + 1)
rows_ml, rows_terms, honest = [], [], {}
for o in RATE_OUTCOMES:
    y = ylog(o)
    sst = ((y - mean_of_rest(y)) ** 2).sum()
    # small regression: nested choice among M0..M4 inside each training set
    pred_small = np.zeros(n)
    Xm = {m: design(c) for m, c in MODELS.items()}
    for i in range(n):
        others = np.array([j for j in range(n) if j != i])
        W = np.ones((n - 1, n)); W[:, i] = 0; W[np.arange(n - 1), others] = 0
        inner = {}
        for m, X in Xm.items():
            b = poisson(X, Y[o], OFF[o], W)
            mu_j = np.exp(np.einsum("np,np->n", X[others], b) + OFF[o][others])
            inner[m] = dev(Y[o][others], mu_j).sum()
        tol = 0.02 * inner["M0"]
        order = sorted(MODELS, key=lambda m: (len(MODELS[m]), m))
        best = min(inner.values()); pick = next(m for m in order if inner[m] <= best + tol)
        w = np.ones((1, n)); w[0, i] = 0
        b = poisson(Xm[pick], Y[o], OFF[o], w)[0]
        pred_small[i] = Xm[pick][i] @ b  # log rate per 1,000 (or log ratio to expected trials)
    honest[(o, "Small regression")] = pred_small
    # ridge: choose the penalty inside each training set
    pred_r = np.zeros(n)
    for i in range(n):
        idx = np.array([j for j in range(n) if j != i])
        lam = LAM_R[ridge_loo_err(y, idx).argmin()]
        w = np.ones((1, n)); w[0, i] = 0
        pred_r[i] = X16i[i] @ ridge(X16i, y, w, lam)[0]
    honest[(o, "Ridge")] = pred_r
    # lasso: choose the penalty by 5-fold inside each training set
    lam_max = np.abs(X16.T @ (y - y.mean())).max(); LAM_L = lam_max * np.geomspace(1, 0.02, 14)
    Wall, Hall = [], []
    for i in range(n):
        others = np.array([j for j in range(n) if j != i]); folds = np.array_split(rng_ml.permutation(others), 5)
        for f in folds:
            w = np.ones(n); w[i] = 0; w[f] = 0; h = np.zeros(n); h[f] = 1; Wall.append(w); Hall.append(h)
    Wall, Hall = np.array(Wall), np.array(Hall)
    err = np.zeros((len(LAM_L), n))
    for li, lam in enumerate(LAM_L):
        b0, bt = lasso(X16, y, Wall, lam)
        err[li] = (Hall * (y[None, :] - (b0[:, None] + bt @ X16.T)) ** 2).sum(1).reshape(n, 5).sum(1)
    b0, bt = lasso(X16, y, LOO, LAM_L[err.argmin(0)])
    honest[(o, "Lasso")] = b0 + np.einsum("np,np->n", X16, bt)
    honest[(o, "No predictors")] = mean_of_rest(y)
    for meth in ("No predictors", "Small regression", "Ridge", "Lasso"):
        p_ = honest[(o, meth)] if meth != "No predictors" else mean_of_rest(y)
        sse = ((y - p_) ** 2).sum()
        rows_ml.append(dict(outcome=o, method=meth, loo_r2=1 - sse / sst, loo_rmse_log=float(np.sqrt(sse / n))))
    # whole-sample ridge and lasso: coefficients and stability
    lam_r = LAM_R[ridge_loo_err(y).argmin()]
    br = ridge(X16i, y, np.ones((1, n)), lam_r)[0]
    wb = rng_ml.multinomial(n, np.full(n, 1 / n), size=1000).astype(float)
    brb = ridge(X16i, y, wb, lam_r)
    reps = []
    for _ in range(3):
        perm = rng_ml.permutation(n); fold = np.array_split(perm, 5)
        Wf = np.ones((5, n)); Hf = np.zeros((5, n))
        for k, f in enumerate(fold): Wf[k, f] = 0; Hf[k, f] = 1
        one = []
        for lam in LAM_L:
            c0, ct = lasso(X16, y, Wf, lam)
            one.append((Hf * (y[None, :] - (c0[:, None] + ct @ X16.T)) ** 2).sum())
        reps.append(np.array(one))
    lam_cv = LAM_L[np.mean(reps, 0).argmin()]
    # stability selection: fix the penalty so that about four characteristics are picked on the full data
    counts = (np.abs(lasso(X16, y, np.ones((len(LAM_L), n)), LAM_L)[1]) > 1e-9).sum(1)
    lam_l = LAM_L[min(range(len(LAM_L)), key=lambda k: (abs(counts[k] - 4), k))]
    b0f, btf = lasso(X16, y, np.ones((1, n)), lam_l)
    wl = rng_ml.multinomial(n, np.full(n, 1 / n), size=N_BOOT_ML).astype(float)
    _, btb = lasso(X16, y, wl, lam_l)
    kkt.append(np.abs((X16.T @ (y - b0f[0] - X16 @ btf[0]))[np.abs(btf[0]) > 1e-9] - lam_l * np.sign(btf[0][np.abs(btf[0]) > 1e-9])).max() < 1e-3 * lam_l
               and (np.abs(X16.T @ (y - b0f[0] - X16 @ btf[0]))[np.abs(btf[0]) <= 1e-9] <= lam_l * (1 + 1e-3)).all())
    for k, c in enumerate(cols16):
        rows_terms.append(dict(outcome=o, term=c, label=LABEL[c], ridge_effect=np.exp(br[k + 1] * PER[c]) - 1, ridge_low=np.exp(np.percentile(brb[:, k + 1], 2.5) * PER[c]) - 1, ridge_high=np.exp(np.percentile(brb[:, k + 1], 97.5) * PER[c]) - 1,
                               ridge_same_sign=float((np.sign(brb[:, k + 1]) == np.sign(br[k + 1])).mean()), lasso_effect=np.exp(btf[0][k] * PER[c]) - 1 if abs(btf[0][k]) > 1e-9 else 0.0,
                               lasso_picked=float((np.abs(btb[:, k]) > 1e-9).mean()), lasso_lambda_share=lam_l / lam_max, lasso_cv_lambda_share=lam_cv / lam_max, ridge_lambda=lam_r))
ml = pd.DataFrame(rows_ml); terms = pd.DataFrame(rows_terms)

# ---------- checks ----------
check("Count-model fits satisfy their score equations", all(fit_ok), f"{len(fit_ok)} fits")
check("Lasso solutions satisfy their optimality conditions", all(kkt), f"{len(kkt)} fits")
chk_o, chk_m = "all", "M3"
Xc = design(MODELS[chk_m]); brute = []
for i in range(n):
    keep = np.arange(n) != i
    brute.append(np.exp(Xc[i] @ poisson(Xc[keep], Y[chk_o][keep], OFF[chk_o][keep], np.ones((1, n - 1)))[0] + OFF[chk_o][i]))
check("Leave-one-out by weights equals refitting without the row", np.allclose(brute, fits_full[(chk_o, chk_m)][3], rtol=1e-6), "all areas, model M3")
Xa = X16i; lam0 = 3.0; yy = ylog("all"); aug = np.vstack([Xa, np.sqrt(lam0) * np.eye(Xa.shape[1])[1:]]); ya = np.concatenate([yy, np.zeros(Xa.shape[1] - 1)])
check("Ridge matches the augmented least-squares solution", np.allclose(ridge(Xa, yy, np.ones((1, n)), lam0)[0], np.linalg.lstsq(aug, ya, rcond=None)[0]))
check("Bootstrap draws without any northern area are rare", (1 - ((BW @ Z["north"] > 0) & (BW @ Z["north"] < n)).mean()) < 0.01, f"{(~((BW @ Z['north'] > 0) & (BW @ Z['north'] < n))).sum()} of {N_BOOT} drawn out")
sel = cmp[cmp.selected]
vif = []
for _, r_ in sel.iterrows():
    cols = MODELS[r_.model]
    if len(cols) > 1:
        C = np.corrcoef(np.column_stack([Z[c] for c in cols]).T); vif.append(np.diag(np.linalg.inv(C)).max())
check("Selected models have low overlap between predictors (variance inflation under 5)", (np.array(vif) < 5).all(), f"worst {max(vif):.2f}")
rs = np.random.default_rng(SEED + 7); shuffled = []
for _ in range(5):
    ys = rs.permutation(ylog("all")); sst_ = ((ys - mean_of_rest(ys)) ** 2).sum(); pr = np.zeros(n)
    for i in range(n):
        idx = np.array([j for j in range(n) if j != i]); lam = LAM_R[ridge_loo_err(ys, idx).argmin()]
        w = np.ones((1, n)); w[0, i] = 0; pr[i] = X16i[i] @ ridge(X16i, ys, w, lam)[0]
    shuffled.append(1 - ((ys - pr) ** 2).sum() / sst_)
check("Ridge cannot predict shuffled outcomes (honest cross-validation)", np.mean(shuffled) < 0.05, f"average R-squared {np.mean(shuffled):.2f} over 5 shuffles")
rng2 = np.random.default_rng(SEED + 50)
bw2 = rng2.multinomial(n, np.full(n, 1 / n), size=N_BOOT).astype(float)
Xs_, ys_, os_ = design(MODELS["M2"]), Y["all"], OFF["all"]
a1 = np.exp(np.percentile(poisson(Xs_, ys_, os_, BW)[:, 2], [2.5, 97.5])); a2 = np.exp(np.percentile(poisson(Xs_, ys_, os_, bw2)[:, 2], [2.5, 97.5]))
check("Bootstrap intervals are stable across two seeds", np.abs(a1 - a2).max() < 0.03, f"largest gap {np.abs(a1 - a2).max():.3f} in rate ratio")
check("No blanks in the model tables", coef.notna().all().all() and ml.notna().all().all() and terms.notna().all().all())

cmp.to_csv(D / "model_comparison.csv", index=False)
coef.to_csv(D / "model_coefficients.csv", index=False)
fit.to_csv(D / "model_fit_areas.csv", index=False)
disp.to_csv(D / "model_trial_dispersion.csv", index=False)
ml.to_csv(D / "ml_performance.csv", index=False)
terms.to_csv(D / "ml_terms.csv", index=False)
pd.DataFrame(checks).to_csv(D / "step3_checks.csv", index=False)

pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 60)
print(pd.DataFrame(checks).to_string(index=False))
print("\nmodel comparison (leave-one-out deviance explained)")
print(cmp.pivot(index="outcome", columns="model", values="loo_dev_explained").round(2).to_string())
print("selected:", cmp[cmp.selected][["outcome", "model"]].values.tolist())
print("\ncoefficients of selected models (rate ratio per unit, 95% interval, same sign share)")
s = coef.merge(cmp[cmp.selected][["outcome", "model"]], on=["outcome", "model"])
print(s[["outcome", "model", "estimator", "label", "rate_ratio", "ci_low", "ci_high", "share_same_sign"]].round(2).to_string(index=False))
print("\ntrial dispersion"); print(disp.round(2).to_string(index=False))
print("\nhonest comparison with machine learning"); print(ml.pivot(index="outcome", columns="method", values="loo_r2").round(2).to_string())
print("\nlasso picked share and ridge effect, top by picked"); print(terms.sort_values(["outcome", "lasso_picked"], ascending=[True, False]).groupby("outcome").head(4)[["outcome", "label", "lasso_picked", "lasso_effect", "ridge_effect", "ridge_same_sign"]].round(2).to_string(index=False))
print(f"\n{time.time() - T0:.0f} seconds")
