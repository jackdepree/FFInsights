"""I1141: beside two seasons of snaps, age, position and draft slot, does pay improve the forecast of next season's
snap share? Scored on 2014-2017 (seasons the first look never used), fitted on earlier seasons only (2013 on)."""
import numpy as np, pandas as pd, common as C, s20_lib as L, fitlib as F, dealprep as D
from concurrent.futures import ProcessPoolExecutor
TEST = [2014, 2015, 2016, 2017]
PAY = ["lpay", "payrank"]


def data(in_force=True):
    x = L.vet_panel(range(2013, 2018), in_force=in_force)
    for c in ["share", "games", "val"]:      # 2013's season before last is 2011, before snap counts: repeat 2012 and flag it
        x.loc[x.season == 2013, c + "_2"] = x.loc[x.season == 2013, c + "_1"]
    x["payrank"] = x.groupby(["pos", "season"]).cap_pct.rank(pct=True)
    x["lpay"] = np.log(x.cap_pct.clip(lower=0.05))
    P = pd.get_dummies(x.pos, prefix="p", dtype=float)
    x = pd.concat([x, P], axis=1).rename(columns={"season": "Y"}).reset_index(drop=True)
    base = list(P.columns) + ["share_1", "share_2", "age", "draft_overall"]
    x["games_1"] = x.games_1.fillna(0); x["games_2"] = x.games_2.fillna(0); x["has_2"] = (x.Y > 2013).astype(float)
    x["lvl_lpay"] = x.groupby(["pos", "Y"]).lpay.transform("mean"); x["lvl_n"] = np.log(x.groupby("Y").gsis_id.transform("size"))
    ix = []
    for p in P.columns:
        x["ix_" + p] = x[p] * x.share_1; ix.append("ix_" + p)
    rich = base + ["games_1", "games_2", "has_2", "val_1", "val_2", "lvl_lpay", "lvl_n"] + ix
    return x, base, rich


LVL = ["lvl_lpay", "lvl_n"]      # the season's level: average log pay at the position and the size of the pool, no player's own pay


def fit(x, cols, y, kind):
    return F.walk(x, cols, y, "Y", TEST, kind)


def shuffle(x, cols, seed):
    r = np.random.default_rng(seed); x = x.copy()
    for _, i in x.groupby(["pos", "Y"]).groups.items():
        i = np.asarray(i); x.loc[i, cols] = x.loc[r.permutation(i), cols].values
    return x


def job(a):
    kind, lvl, plant, shuf = a
    x, base, _ = data()
    base = base + LVL if lvl else base
    y = "share"
    if plant:
        res = x.payrank - np.polyval(np.polyfit(x.share_1, x.payrank, 1), x.share_1)
        x["yp"] = x.share + plant * res / res.std(); y = "yp"
    if shuf is not None:
        x = shuffle(x, PAY, shuf)
    pa = fit(x, base, y, kind); pb = fit(x, base + PAY, y, kind)
    return D.cgain(x, pa, pb, target=y, B=5)[0]


def job_fake(a):
    kind, d, shuf = a
    x, base, _ = data(); base = base + LVL
    x = shuffle(x, PAY, shuf)
    res = x.payrank - np.polyval(np.polyfit(x.share_1, x.payrank, 1), x.share_1)
    x["yp"] = x.share + d * res / res.std()
    pa = fit(x, base, "yp", kind); pb = fit(x, base + PAY, "yp", kind)
    return D.cgain(x, pa, pb, target="yp", B=5)[0]


def mse(x, p, y="share"):
    ok = p.notna()
    return float(((x[y] - p) ** 2)[ok].mean())


def show(lab, g):
    p, lo, hi, by, ra, rb = g
    print(f"  {lab}: {p:+.2f}% of squared error (90% {lo:+.2f} to {hi:+.2f}); RMSE {ra:.4f} -> {rb:.4f} of season snaps; by season " + ", ".join(f"{k}:{v:+.1f}" for k, v in by.items()))


def main():
    x, base, rich = data()
    t = x[x.Y.isin(TEST)]
    print("how thin the contracts are (veterans on a deal signed earlier and still in force):")
    sn = L.season_table()
    for s in range(2013, 2018):
        q = x[x.Y == s]
        print(f"  {s}: {len(q)} players ({(q.share > 0).sum()} played), against {sn[sn.season == s].gsis_id.nunique()} players with a snap that season")
    print("\nplanted checks (first)")
    with ProcessPoolExecutor(4) as ex:
        for kind in ["ridge", "gbm"]:
            for lvl, ln in [(0, "as written"), (1, "with the season's level")]:
                real = job((kind, lvl, 0, None))
                sh = list(ex.map(job, [(kind, lvl, 0, s) for s in range(19)]))
                print(f"  [{kind}, {ln}] nothing planted (pay shuffled within position and season, 19): mean {np.mean(sh):+.2f}%, range {min(sh):+.2f} to {max(sh):+.2f}; real {real:+.2f}% beats {sum(real > v for v in sh)} of 19")
            for d in [0.05, 0.10]:
                sh0 = np.mean(list(ex.map(job, [(kind, 1, 0, s) for s in range(5)])))
                sh_p = list(ex.map(job, [(kind, 1, -d, s) for s in range(5)]))
                got = job((kind, 1, d, None)); real = job((kind, 1, 0, None))
                e = mse(t, fit(x, base + LVL, "share", kind)[t.index])
                # an effect planted on SHUFFLED pay: shuffle first, then plant on the shuffled pay, so the test has to find it and nothing else
                fake = np.mean(list(ex.map(job_fake, [(kind, d, s) for s in range(5)])))
                print(f"  [{kind}] planted +{d} of season snaps per sd of pay unexplained by last season's snaps: on the real pay {real:+.2f}% -> {got:+.2f}%; "
                      f"on shuffled pay (real effect removed) {sh0:+.2f}% -> {fake:+.2f}%; the planted part is worth about {100 * d * d / (e + d * d):+.1f}%")
    print("\nI1141 (pass: interval above zero, beyond shuffled pay; judged on the fit with the lower baseline error)")
    errs = {}
    for kind in ["ridge", "gbm"]:
        for bl, cols in [("as written", base), ("with the season's level", base + LVL), ("richer: + games, both seasons' value, snaps by position", rich)]:
            pa = fit(x, cols, "share", kind); pb = fit(x, cols + PAY, "share", kind)
            errs[(kind, bl)] = mse(x, pa)
            r2 = 1 - errs[(kind, bl)] / t.share.var(ddof=0)
            show(f"[{kind}] baseline {bl} (R2 {r2:.3f}, {int(pa.notna().sum())} rows)", D.cgain(x, pa, pb, target="share", B=1000))
            for lab, m in [("played last season", x.share_1 > 0), ("corners", x.pos == "CB")]:
                g = D.cgain(x, pa, pb, target="share", B=600, mask=m); print(f"      {lab}: {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f})")
    best = min([k for k in errs if k[1] == "as written"], key=errs.get)
    print("  judged fit (lower error on the as-written baseline):", best[0])
    print("  by season's contract pool: " + "; ".join(f"{s}: mean share {x[x.Y == s].share.mean():.2f}, played {(x[x.Y == s].share > 0).mean():.0%}, median cap share {x[x.Y == s].cap_pct.median():.2f}" for s in range(2013, 2018)))
    # where the gain comes from
    pa = fit(x, base + LVL, "share", "gbm"); pb = fit(x, base + LVL + PAY, "share", "gbm")
    for lab, m in [("deals under 1% of the cap", x.cap_pct < 1), ("1% to 3%", (x.cap_pct >= 1) & (x.cap_pct < 3)), ("3% or more", x.cap_pct >= 3)]:
        g = D.cgain(x, pa, pb, target="share", B=600, mask=m); print(f"  [gbm, level] {lab}: {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}), {int((m & x.Y.isin(TEST)).sum())} rows")
    x2, base2, _ = data(in_force=False)
    base2 = base2 + LVL
    for kind in ["ridge", "gbm"]:
        pa = fit(x2, base2, "share", kind); pb = fit(x2, base2 + PAY, "share", kind)
        show(f"[{kind}] variant: latest earlier deal even if it has run out", D.cgain(x2, pa, pb, target="share", B=600))


if __name__ == "__main__":
    main()
