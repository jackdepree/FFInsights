"""I1089: the surprise in a deal (its cap share less B's walk-forward forecast) against next season's snaps and value,
beside everything B read plus last season's snaps; split by the deal's age. Nothing from A goes back into B."""
import numpy as np, pandas as pd, common as C, s20_lib as L, fitlib as F, dealprep as D
from concurrent.futures import ProcessPoolExecutor
TEST = [2021, 2022, 2023, 2024]
OUTS = {"snap share": "share", "value (position sd)": "val"}


def data(in_force=True):
    b = pd.read_pickle(C.OUT + "/s24_b.pkl"); v, cols = b["v"], b["B_cols"]
    v = v[["gsis_id", "Y", "cap_pct", "B"] + cols].dropna(subset=["B"]).copy()
    v["sur"] = v.cap_pct - v.B
    bc = ["b_" + c for c in cols]
    v = v.rename(columns={c: "b_" + c for c in cols}).rename(columns={"Y": "year_signed", "cap_pct": "cap_b"})
    x = L.vet_panel(range(2020, 2025), in_force=in_force)
    x = x.merge(v, on=["gsis_id", "year_signed"], how="inner").rename(columns={"season": "Y"}).reset_index(drop=True)
    x["deal_age"] = x.Y - x.year_signed
    rival = bc + ["B", "share_1", "deal_age"]
    return x, rival


def shuffle(x, seed):
    r = np.random.default_rng(seed); x = x.copy()
    for _, i in x.groupby(["pos", "Y"]).groups.items():
        i = np.asarray(i); x.loc[i, "sur"] = x.loc[r.permutation(i), "sur"].values
    return x


def preds(x, rival, y, kind):
    return F.walk(x, rival, y, "Y", TEST, kind), F.walk(x, rival + ["sur"], y, "Y", TEST, kind)


def pooled(x, pa, pb, y, m):
    ok = pa.notna() & m
    ea = ((x[y] - pa) ** 2)[ok].sum(); eb = ((x[y] - pb) ** 2)[ok].sum()
    return 100 * (ea - eb) / ea


def stale(x, pa, pb, y, B=1000):
    ok = pa.notna(); z = x[ok]; ea = ((z[y] - pa[ok]) ** 2).values; eb = ((z[y] - pb[ok]) ** 2).values
    u, inv = np.unique(z.gsis_id.values, return_inverse=True); r = np.random.default_rng(0); one = (z.deal_age == 1).values
    g = lambda w, m: 100 * (w[m] * (ea - eb)[m]).sum() / (w[m] * ea[m]).sum()
    pt = g(np.ones(len(z)), one) - g(np.ones(len(z)), ~one); d = []
    for _ in range(B):
        w = np.bincount(r.integers(0, len(u), len(u)), minlength=len(u))[inv].astype(float)
        d.append(g(w, one) - g(w, ~one))
    return pt, np.quantile(d, .05), np.quantile(d, .95)


def job(a):
    kind, y, seed, plant, only1 = a
    x, rival = data()
    if seed is not None:
        x = shuffle(x, seed)
    if plant:
        add = plant * x.sur / x.sur.std() * ((x.deal_age == 1) if only1 else 1)
        x["yp"] = x[y] + add; y = "yp"
    pa, pb = preds(x, rival, y, kind)
    one = x.deal_age == 1
    return pooled(x, pa, pb, y, True), pooled(x, pa, pb, y, one), pooled(x, pa, pb, y, ~one)


def main():
    x, rival = data()
    t = x[x.Y.isin(TEST)]
    print("veteran seasons on a deal signed earlier, in force, with a B forecast:", len(x), "| test seasons 2021-2024:", len(t))
    print("  by season and deal age (1, 2, 3+):", {int(s): [int((q.deal_age == 1).sum()), int((q.deal_age == 2).sum()), int((q.deal_age >= 3).sum())] for s, q in x.groupby("Y")})
    print(f"  surprise: sd {x.sur.std():.2f} cap points, mean {x.sur.mean():+.2f}; correlation with last season's snaps {x.sur.corr(x.share_1):+.2f}")
    print("\nplanted checks (first): [all, one-season-old, older] gains in % of squared error")
    with ProcessPoolExecutor(4) as ex:
        for kind in ["ridge", "gbm"]:
            for lab, y in OUTS.items():
                real = job((kind, y, None, 0, False))
                sh = np.array(list(ex.map(job, [(kind, y, s, 0, False) for s in range(19)])))
                d = 0.1 * x[y].std()
                flat = job((kind, y, 0, d, False)); only = job((kind, y, 0, d, True))
                print(f"  [{kind}, {lab}] nothing planted (surprise shuffled within position and season, 19): all mean {sh[:,0].mean():+.2f}% range {sh[:,0].min():+.2f} to {sh[:,0].max():+.2f}; real {real[0]:+.2f}% beats {int((real[0] > sh[:,0]).sum())} of 19; "
                      f"one-season-old beats {int((real[1] > sh[:,1]).sum())} of 19")
                print(f"      planted on shuffled surprise (+0.1 sd of the outcome per sd of surprise): all ages {flat[0]:+.2f} / {flat[1]:+.2f} / {flat[2]:+.2f}; one-season-old deals only {only[0]:+.2f} / {only[1]:+.2f} / {only[2]:+.2f}")
    print("\nI1089 (pass: the surprise adds, interval above zero and beyond shuffled; stale: one-season-old gain above older, interval above zero)")
    for kind in ["ridge", "gbm"]:
        for lab, y in OUTS.items():
            for rl, rv in [("as written", rival), ("stricter: + last season's value and age now", rival + ["val_1", "age"])]:
                pa, pb = preds(x, rv, y, kind)
                ok = pa.notna()
                r2 = 1 - ((x[y] - pa)[ok] ** 2).sum() / ((x[y][ok] - x[y][ok].mean()) ** 2).sum()
                g = D.cgain(x, pa, pb, target=y, B=1000)
                print(f"\n  [{kind}, {lab}, rival {rl}; R2 {r2:.3f}] all: {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}); by season " + ", ".join(f"{k}:{v:+.1f}" for k, v in g[3].items()))
                for al, m in [("one season old", x.deal_age == 1), ("two", x.deal_age == 2), ("three or more", x.deal_age >= 3)]:
                    h = D.cgain(x, pa, pb, target=y, B=600, mask=m); print(f"      {al}: {h[0]:+.2f}% ({h[1]:+.2f} to {h[2]:+.2f}), n {int((m & ok).sum())}")
                s = stale(x, pa, pb, y); print(f"      stale test, one-season-old gain less older: {s[0]:+.2f} points ({s[1]:+.2f} to {s[2]:+.2f})")
    x2, rv2 = data(in_force=False)
    print("\nvariant: latest earlier deal even if it has run out (a one-year deal counts as one season old)")
    for kind in ["ridge", "gbm"]:
        for lab, y in OUTS.items():
            pa, pb = preds(x2, rv2, y, kind)
            g = D.cgain(x2, pa, pb, target=y, B=600); s = stale(x2, pa, pb, y)
            h = D.cgain(x2, pa, pb, target=y, B=600, mask=x2.deal_age == 1)
            print(f"  [{kind}, {lab}] all {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}); one-season-old {h[0]:+.2f}% ({h[1]:+.2f} to {h[2]:+.2f}); stale {s[0]:+.2f} ({s[1]:+.2f} to {s[2]:+.2f}); rows {int(pa.notna().sum())}")
    # which way the surprise points
    pa, pb = preds(x, rival, "share", "gbm")
    q = t.assign(q=pd.qcut(t.sur, 5, labels=False), miss=(t.share - pa[t.index]))
    print("\nsnap share above the rival's forecast, by fifth of the surprise (low to high):", q.groupby("q").miss.mean().round(3).tolist(), "| mean surprise", q.groupby("q").sur.mean().round(2).tolist())


if __name__ == "__main__":
    main()
