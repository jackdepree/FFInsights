"""The strategy chat's checks on the second look. (1) H290 another way: how often do top players stay good, and what a doubling
of pay buys. (2) Do the small tree gains survive ten refits? (3) I1141 without 2014. (4) I1142 without QBs, and by regression."""
import sys, numpy as np, pandas as pd, common as C, s20_lib as L, fitlib as F, dealprep as D
from concurrent.futures import ProcessPoolExecutor

def gain(x, y, a, b, kind, tests, seed):
    pa = F.walk(x, a, y, "Y", tests, kind, seed); pb = F.walk(x, b, y, "Y", tests, kind, seed); return pa, pb

def j(a):
    what, seed = a
    if what.startswith("I1140"):
        import s24_b_i1140 as S
        x, full, _ = S.data(); e = ["years_in"] if "years" in what else []; y, a_, b_, t = D.T, full + e, full + e + S.WEAR, S.TEST
    elif what.startswith("I1089"):
        import s25_i1089 as S
        x, riv = S.data(); riv = riv + ["val_1", "age"]; y = "share"; a_, b_, t = riv, riv + ["sur"], S.TEST
        if "plain" in what: b_ = riv + ["cap_pct"]
    else:
        import s23_i1141 as S
        x, base, rich = S.data(); y, a_, b_, t = "share", rich, rich + S.PAY, S.TEST
    pa, pb = gain(x, y, a_, b_, "gbm", t, seed); return what, pa, pb

def main():
    T = L.season_table(); q = T[T.qual].copy()
    print("(1a) top quarter at his position one season (half his side's snaps in 8+ games): what happens next")
    q["pr"] = q.groupby(["pos", "season"]).rate.rank(pct=True)
    n = T[["gsis_id", "season", "share", "qual"]].assign(season=T.season - 1); m = q[["gsis_id", "season", "pr"]].assign(season=q.season - 1)
    z = q[(q.season.between(2016, 2023)) & q.pr.notna()].merge(n, on=["gsis_id", "season"], how="left", suffixes=("", "_n")).merge(m, on=["gsis_id", "season"], how="left", suffixes=("", "_n"))
    z["still"] = (z.qual_n == True).astype(float); z["bad"] = np.where(z.pr_n.notna(), (z.pr_n <= .5).astype(float), np.nan)
    top = z[z.pr > .75]; r = top.groupby("pos").agg(n=("pr", "size"), still_starts=("still", "mean"), below_middle_if_starts=("bad", "mean"))
    print(r.sort_values("below_middle_if_starts").round(2).to_string())
    o = [p for p in L.NONQB if p != "CB"]
    for c in ["still", "bad"]:
        f = lambda t, w: np.nanmean([]) if 0 else None
        d = []; tt = top.dropna(subset=[c]); P = {p: g for p, g in tt.groupby("pos")}
        for s in range(1000):
            rg = np.random.default_rng(s); v = {p: g[c].values[rg.integers(0, len(g), len(g))].mean() for p, g in P.items()}; d.append(v["CB"] - np.mean([v[k] for k in o]))
        print(f"  corner less the other 12, {c}: {P['CB'][c].mean() - np.mean([P[k][c].mean() for k in o]):+.3f} (90% {np.quantile(d,.05):+.3f} to {np.quantile(d,.95):+.3f})")
    print("(1b) what doubling his pay buys next season (slope on log2 pay, season means out)")
    x = L.vet_panel(); x["l2"] = np.log2(x.cap_pct.clip(lower=.05))
    for y, s0 in [("share", 2013), ("val", 2018)]:
        w = x[x.season >= s0].copy(); g = w.groupby(["pos", "season"]); w["a"] = w.l2 - g.l2.transform("mean"); w["b"] = w[y] - g[y].transform("mean")
        s = w.groupby("pos").apply(lambda k: (k.a * k.b).sum() / (k.a ** 2).sum(), include_groups=False); nq = s.drop("QB").sort_values()
        print(f"  {y}: " + ", ".join(f"{k} {v:.3f}" for k, v in nq.items()) + f"; corner less others {s['CB'] - nq.drop('CB').mean():+.3f}")
    print("(2, 3) trees, ten refits with different random draws")
    jobs = [(w, s) for w in ["I1140", "I1140 beside years in the league", "I1089 surprise", "I1089 plain pay instead", "I1141 rich"] for s in range(10)]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(j, jobs))
    for w in dict.fromkeys(a for a, _ in jobs):
        import s24_b_i1140 as S4, s25_i1089 as S5, s23_i1141 as S3
        x, y = (S4.data()[0], D.T) if w.startswith("I1140") else (S5.data()[0], "share") if w.startswith("I1089") else (S3.data()[0], "share")
        rr = [(a, b) for k, a, b in R if k == w]; one = [D.cgain(x, a, b, target=y, B=2)[0] for a, b in rr]
        A = sum(a for a, _ in rr) / 10; B = sum(b for _, b in rr) / 10; g = D.cgain(x, A, B, target=y, B=1000)
        print(f"  {w}: single refits {min(one):+.2f} to {max(one):+.2f}; averaged forecasts {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}); " + ", ".join(f"{k}:{v:+.1f}" for k, v in g[3].items()))
        if w.startswith("I1141"):
            g = D.cgain(x, A, B, target=y, B=1000, mask=x.Y > 2014); print(f"    without 2014: {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f})")
        if w == "I1140":
            g = D.cgain(x, A, B, target=y, B=1000, mask=x.Y != 2023); print(f"    without 2023: {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f})")
    print("(4) I1142: points of snap share per sd of pay, everything known before the season held fixed (straight-line, players resampled)")
    P = L.vet_panel(range(2018, 2025)); P = P[P.share_1 > 0].copy(); g = P.groupby(["pos", "season"]).cap_pct; P["z"] = (P.cap_pct - g.transform("mean")) / g.transform("std")
    P["games_1"] = P.games_1.fillna(0); P["age"] = P.age.fillna(P.age.median()); P["yrs"] = P.season - P.year_signed
    for lab, mk in [("all", P.pos != ""), ("without QB", P.pos != "QB"), ("corners", P.pos == "CB")]:
        w = P[mk].reset_index(drop=True); G = w.pos + w.season.astype(str)
        for cl, ctl in [("last season", ["share_1", "val_1", "age"]), ("+ the season before, games, draft slot, deal's age, curves", ["share_1", "val_1", "age", "share_2", "val_2", "games_1", "draft_overall", "yrs", "s2", "a2", "sa"])]:
            w["s2"] = w.share_1 ** 2; w["a2"] = w.age ** 2; w["sa"] = w.share_1 * w.age
            M = w[["z"] + ctl + ["share"]].astype(float); M = (M - M.groupby(G).transform("mean")).values; X, y = M[:, :-1], M[:, -1]
            b = lambda k: np.linalg.lstsq(X * np.sqrt(k)[:, None], y * np.sqrt(k), rcond=None)[0][0]; d = [b(k) for k in L.pboot(w.gsis_id.values, 300)]
            print(f"  {lab}, {cl}: {100*b(np.ones(len(w))):+.1f} ({100*np.quantile(d,.05):+.1f} to {100*np.quantile(d,.95):+.1f}), n {len(w)}")
if __name__ == "__main__": main()
