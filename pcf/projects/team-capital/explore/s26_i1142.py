"""I1142: two veterans at one position with the same last season: does the higher paid get more snaps than his play
that season earns, and does he also play better a snap? Matched pairs; players resampled. Planted check first."""
import numpy as np, pandas as pd, common as C, s20_lib as L
B = 2000


def panel(first):
    x = L.vet_panel(range(first, 2025))
    x = x[x.share_1 > 0].reset_index(drop=True)
    t = L.season_table()
    sd = t[t.n >= 100].groupby(["pos", "season"]).rate.std()
    for lag, s in [(0, ""), (1, "_1")]:
        key = pd.MultiIndex.from_arrays([x.pos, x.season - lag])
        x["ps" + s] = x["rate" + s] / sd.reindex(key).values        # value a snap in position sd
    g = x.groupby(["pos", "season"]).cap_pct
    x["z"] = (x.cap_pct - g.transform("mean")) / g.transform("std")
    return x.dropna(subset=["z", "age"]).reset_index(drop=True)


def match(x, z, value=True, two=False):
    """greedy nearest pairs inside position and season; calipers: age 2 years, snap share 0.10, value 0.5 sd"""
    hi, lo = [], []
    for _, i in x.groupby(["pos", "season"]).indices.items():
        a = x.age.values[i]; s = x.share_1.values[i]
        d = (np.abs(a[:, None] - a[None, :]) / 2) ** 2 + (np.abs(s[:, None] - s[None, :]) / 0.10) ** 2
        ok = (np.abs(a[:, None] - a[None, :]) <= 2) & (np.abs(s[:, None] - s[None, :]) <= 0.10)
        if value:
            v = x.val_1.values[i]; dv = np.abs(v[:, None] - v[None, :]); ok &= dv <= 0.5; d += (dv / 0.5) ** 2
        if two:
            s2 = x.share_2.values[i]; ok &= np.abs(s2[:, None] - s2[None, :]) <= 0.20
        zz = z[i]; ok &= np.triu(np.ones_like(ok), 1).astype(bool) & (zz[:, None] != zz[None, :])
        r, c = np.nonzero(ok); order = np.argsort(d[r, c], kind="stable"); used = np.zeros(len(i), bool)
        for k in order:
            p, q = r[k], c[k]
            if used[p] or used[q]:
                continue
            used[p] = used[q] = True
            if zz[p] < zz[q]:
                p, q = q, p
            hi.append(i[p]); lo.append(i[q])
    return np.array(hi), np.array(lo)


def slope(dy, dz, w, ctl=None):
    X = dz[:, None] if ctl is None else np.column_stack([dz, ctl])
    A = X.T @ (X * w[:, None])
    return np.linalg.solve(A, X.T @ (w * dy))[0]


def boot(x, hi, lo, dy, dz, ctl=None, seed=0):
    ids = x.gsis_id.values
    u = np.unique(ids); a = np.searchsorted(u, ids[hi]); b = np.searchsorted(u, ids[lo]); r = np.random.default_rng(seed); out = []
    for _ in range(B):
        w = np.bincount(r.integers(0, len(u), len(u)), minlength=len(u))
        out.append(slope(dy, dz, (w[a] + w[b]) / 2.0, ctl))
    return np.array(out)


def effects(x, z, hi, lo, y, mask_played=False, ctl_col=None, ci=True):
    keep = np.ones(len(hi), bool)
    for col in [y] + ([ctl_col] if ctl_col else []):
        keep &= np.isfinite(x[col].values[hi]) & np.isfinite(x[col].values[lo])
    if mask_played:
        keep &= (x.n.values[hi] >= 100) & (x.n.values[lo] >= 100)
    h, l = hi[keep], lo[keep]
    dy = x[y].values[h] - x[y].values[l]; dz = z[h] - z[l]
    ctl = (x[ctl_col].values[h] - x[ctl_col].values[l])[:, None] if ctl_col else None
    pt = slope(dy, dz, np.ones(len(h)), ctl)
    if not ci:
        return pt
    d = boot(x, h, l, dy, dz, ctl)
    return pt, np.quantile(d, .05), np.quantile(d, .95), np.quantile(d, .1), np.quantile(d, .9), len(h), d.std(), dy.mean(), dz.mean()


def shuffle_z(x, seed):
    r = np.random.default_rng(seed); z = x.z.values.copy()
    for _, i in x.groupby(["pos", "season"]).indices.items():
        z[i] = z[r.permutation(i)]
    return z


def fmt(e, unit=100, u="points of snap share"):
    pt, lo, hi, lo8, hi8, n, sd, dy, dz = e
    return f"{unit * pt:+.2f} {u} per sd of pay (90% {unit * lo:+.2f} to {unit * hi:+.2f}; 80% {unit * lo8:+.2f} to {unit * hi8:+.2f}), {n} pairs"


def report(label, x, value, two=False):
    z = x.z.values
    hi, lo = match(x, z, value, two)
    print(f"\n=== {label}: {len(x)} veteran seasons, {len(hi)} matched pairs ===")
    print(f"  match quality, higher less lower paid: age {np.mean(x.age.values[hi] - x.age.values[lo]):+.2f}, last snap share {np.mean(x.share_1.values[hi] - x.share_1.values[lo]):+.3f}, "
          f"last value {np.mean(x.val_1.values[hi] - x.val_1.values[lo]):+.3f} sd, pay gap {np.mean(z[hi] - z[lo]):.2f} sd of pay (mean cap share {x.cap_pct.values[hi].mean():.2f} against {x.cap_pct.values[lo].mean():.2f})")
    e = effects(x, z, hi, lo, "share"); print(f"  snaps next season: {fmt(e)}; the higher paid average {100 * e[7]:+.1f} points more")
    e2 = effects(x, z, hi, lo, "share", mask_played=True, ctl_col="ps"); print(f"  snaps beyond his play a snap that season (both played 100+ plays): {fmt(e2)}")
    e3 = effects(x, z, hi, lo, "ps", mask_played=True); print(f"  play a snap that season, in position sd (both played 100+): {fmt(e3, 1, 'sd')}; detectable at 80% power about {2.49 * e3[6]:.3f} sd")
    e4 = effects(x, z, hi, lo, "val"); print(f"  total value that season, in position sd (a missed season = replacement): {fmt(e4, 1, 'sd')}")
    k = (x.n.values[hi] >= 100) & (x.n.values[lo] >= 100)
    print(f"  played 100+ plays: higher paid {(x.n.values[hi] >= 100).mean():.1%}, lower paid {(x.n.values[lo] >= 100).mean():.1%}")
    return hi, lo


X = panel(2018)
print("================ planted checks (first) ================")
z = X.z.values; hi, lo = match(X, z)
real = effects(X, z, hi, lo, "share", ci=False)
for d in [0.02, 0.05]:
    xp = X.assign(yp=X.share + d * X.z)
    print(f"  planted +{d} of season snaps per sd of pay: {100 * real:+.2f} -> {100 * effects(xp, z, hi, lo, 'yp', ci=False):+.2f} points (expected {100 * (real + d):+.2f})")
null, pl = [], []
for s in range(19):
    zs = shuffle_z(X, s); h, l = match(X, zs)
    null.append(100 * effects(X, zs, h, l, "share", ci=False))
    xp = X.assign(yp=X.share + 0.02 * zs); pl.append(100 * effects(xp, zs, h, l, "yp", ci=False))
print(f"  nothing planted, pay shuffled within position and season and re-matched (19): mean {np.mean(null):+.2f}, range {min(null):+.2f} to {max(null):+.2f}; real {100 * real:+.2f}")
print(f"  +0.02 planted on the shuffled pay: mean {np.mean(pl):+.2f} (expected {np.mean(null) + 2:+.2f})")

hi, lo = report("seasons 2018-2024, matched on position, age, last season's snaps and value (the rule)", X, True)
print("  by season, snaps next season (points per sd): " + ", ".join(f"{s}: {100 * effects(X, X.z.values, hi[X.season.values[hi] == s], lo[X.season.values[hi] == s], 'share', ci=False):+.1f}" for s in range(2018, 2025)))
print("  by position: " + ", ".join(f"{p} {100 * effects(X, X.z.values, hi[X.pos.values[hi] == p], lo[X.pos.values[hi] == p], 'share', ci=False):+.1f} ({int((X.pos.values[hi] == p).sum())})" for p in L.POS if (X.pos.values[hi] == p).sum() >= 20))
top = X.cap_pct.values[hi] >= 3
print(f"  pairs where the higher paid earns 3% of the cap or more: {fmt(effects(X, X.z.values, hi[top], lo[top], 'share'))}")
report("same, also matched on the season before last's snaps (stricter)", X, True, two=True)
report("seasons 2013-2024, matched on position, age and last season's snaps only", panel(2013), False)
