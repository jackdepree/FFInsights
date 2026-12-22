import numpy as np, pandas as pd, common as C, fitlib as F
T = "cap_pct"; TEST = [2020, 2021, 2022, 2023, 2024]

def load():
    v = pd.read_pickle(C.OUT + "/deal_panel.pkl"); v = v[v.position.notna()].copy()
    v["pos"] = v.position.replace({"FB": "RB"})
    P = pd.get_dummies(v.pos, prefix="p", dtype=float); v = pd.concat([v, P], axis=1); pcols = list(P.columns)
    v["z_1"] = v.z_1.fillna(0); v["age2"] = v.age ** 2; v["lplays_1"] = np.log1p(v.plays_1)
    v["role_missing"] = v.role.isna().astype(float)
    R = pd.get_dummies(v.role, prefix="role", dtype=float); v = pd.concat([v, R], axis=1); rcols = list(R.columns)
    rc = ["r0", "r1", "r2", "r3", "r4", "r5"]
    for c in rc: v[c] = v[c].astype(float)
    v = v.reset_index(drop=True)
    base = pcols + ["age", "age2", "z_1", "lplays_1"]
    strong = base + ["undrafted", "draft_overall", "prior_cap"]
    return v, pcols, rcols, rc, base, strong

def cgain(df, pa, pb, target=T, B=600, seed=0, mask=None):
    """squared-error gain of b over a (percent), player-clustered bootstrap, by signing year"""
    ok = pa.notna() & pb.notna()
    if mask is not None: ok &= mask
    x = df[ok]; ea = ((x[target] - pa[ok]) ** 2).values; eb = ((x[target] - pb[ok]) ** 2).values
    ug, inv = np.unique(x.gsis_id.values, return_inverse=True)
    sa = np.bincount(inv, ea, len(ug)); sb = np.bincount(inv, eb, len(ug)); r = np.random.default_rng(seed); out = []
    for _ in range(B):
        i = r.integers(0, len(ug), len(ug)); out.append(100 * (sa[i].sum() - sb[i].sum()) / sa[i].sum())
    yrs = x.Y.values
    by = {int(k): float(100 * (ea[yrs == k].sum() - eb[yrs == k].sum()) / ea[yrs == k].sum()) for k in sorted(set(yrs))}
    return float(100 * (ea.sum() - eb.sum()) / ea.sum()), float(np.quantile(out, .05)), float(np.quantile(out, .95)), by, float(np.sqrt(ea.mean())), float(np.sqrt(eb.mean()))

def fg(g):
    p, lo, hi, by, ra, rb = g
    return f"{p:+.2f}% (90% {lo:+.2f} to {hi:+.2f}); RMSE {ra:.3f} -> {rb:.3f} cap pts; by year " + ", ".join(f"{k}:{v:+.1f}" for k, v in by.items())

def shuffle_within(df, cols, seed):
    """permute the rows of `cols` among players of the same position and signing year"""
    r = np.random.default_rng(seed); x = df.copy()
    for _, idx in x.groupby(["pos", "Y"]).groups.items():
        idx = np.array(idx); perm = r.permutation(idx)
        x.loc[idx, cols] = x.loc[perm, cols].values
    return x


def wls_boot(X, y, pid, fn, B=400, seed=0):
    """Fast player-clustered bootstrap: resample players with replacement, refit weighted least squares with multiplicity weights.
    X: (n,p) array without intercept; fn(beta) -> the statistic (beta includes the intercept in position 0). Returns the B statistics."""
    import numpy as np
    X1 = np.column_stack([np.ones(len(X)), X]); u, inv = np.unique(pid, return_inverse=True); r = np.random.default_rng(seed); out = []
    for _ in range(B):
        w = np.bincount(r.integers(0, len(u), len(u)), minlength=len(u))[inv].astype(float)
        A = X1.T @ (X1 * w[:, None]) + 1e-8 * np.eye(X1.shape[1]); b = np.linalg.solve(A, X1.T @ (w * y)); out.append(fn(b))
    return np.array(out)
