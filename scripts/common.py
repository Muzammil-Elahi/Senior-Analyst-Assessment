"""Names shared by the analysis scripts."""
DRIVERS = {  # column in health_units.csv: (label, theme)
    "lone_parent_female_pct": ("Female lone-parent families (% of families)", "Family"),
    "lone_parent_pct": ("Lone-parent families (% of families)", "Family"),
    "lone_parent_male_pct": ("Male lone-parent families (% of families)", "Family"),
    "avg_income_2010": ("Average income, 15 and over", "Income and work"),
    "employment_rate_25_54": ("Employment rate, 25 to 54", "Income and work"),
    "unemployment_rate": ("Unemployment rate", "Income and work"),
    "lt_unemployment_rate": ("Long-term unemployment rate", "Income and work"),
    "low_income_family_pct": ("Families in low income", "Income and work"),
    "child_low_income_pct": ("Children in low-income families", "Income and work"),
    "hs_grad_pct_25_29": ("High school graduates, 25 to 29", "Education"),
    "postsec_pct_25_54": ("Post-secondary graduates, 25 to 54", "Education"),
    "immigrant_pct": ("Immigrants (% of population)", "Immigration and diversity"),
    "recent_imm_pct_of_pop": ("Recent immigrants (% of population)", "Immigration and diversity"),
    "recent_imm_pct_of_imm": ("Recent arrivals (% of immigrants)", "Immigration and diversity"),
    "visible_minority_pct": ("Visible minority (% of population)", "Immigration and diversity"),
}


# ---------- shared statistics helpers (NumPy only: SciPy is blocked on some machines) ----------
import numpy as np
import pandas as pd

def ranks(a):
    return pd.DataFrame(np.atleast_2d(a)).rank(axis=1).to_numpy()

def unit(r):
    r = r - r.mean(axis=-1, keepdims=True)
    return r / np.sqrt((r ** 2).sum(axis=-1, keepdims=True))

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

def poisson_fit(X, y, off, W, iters=60):
    """Poisson regression with an offset. Each row of W (batch, n) is one fit, so bootstraps are just weights."""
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

def wls_fit(X, y, W):
    p = X.shape[1]
    return np.linalg.solve(np.einsum("bn,np,nq->bpq", W, X, X) + 1e-9 * np.eye(p), np.einsum("bn,np,n->bp", W, X, y)[..., None])[..., 0]

def byar(o, e, z=1.96):
    """Approximate 95% interval for the ratio of observed to expected counts."""
    o = np.asarray(o, float)
    lo = np.where(o > 0, o * (1 - 1 / (9 * np.maximum(o, 1)) - z / (3 * np.sqrt(np.maximum(o, 1)))) ** 3, 0.0)
    hi = (o + 1) * (1 - 1 / (9 * (o + 1)) + z / (3 * np.sqrt(o + 1))) ** 3
    return lo / e, hi / e
