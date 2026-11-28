"""The ideas aging's build tests (the brief's I157, I158 and I188; decision 0056, calls 21-24).
Writes `projects/aging/build/ideas.txt`, with each idea's start and end time (W18).

Odds are in IDEAS.md, written before the build; the pass rules below were written before the
run (2026-11-27, 22:15 local), and don't change the odds.

**I157, wear in efficiency through rushing mileage after 29.** Rows: QB, RB, WR, TE player-seasons
at age 29+ with 10+ opportunities, 2002-2023 origins; the target is next season's efficiency (EPA
an opportunity) centred on that season's position mean, weighted by next season's opportunities.
A: his pulled efficiency and the two seasons before (0 and a flag when missing), years in the
league (and its square), the cubic in age; B: A plus log rushing mileage. Walk-forward on 29+ rows,
targets 2016-2024. **Pass:** B beats A clearly pooled over the four positions (the mean of their
gains; a 90% interval from resampling players within each position clear of 0). Claude's odds
(IDEAS.md, 2026-11-25): 30%; 0.3-1% of efficiency's error.

**I158, stars keep their jobs beyond their play.** QB and RB touch-share rows; the target is next
season's centred share (0 if he left). The pull-back null (I188) with his pulled share, his last
two seasons, years, the cubic in age **and his pulled efficiency this season** as the level; the
label: star (a top-5 PPR season up to now). **Pass 1:** the beyond effect is positive and clear,
pooled over QB and RB. **Pass 2 (the gap closes):** among stars whose leftover was positive at s,
the leftover at s+1 is negative, clearly. Claude's odds (2026-11-25): 45%; 35%.

**I188, the pull-back null as a shared check** (`pcf.validation.pullback`). Used on: the star
bands (each age band, QB and RB, levels = his pulled share and last two seasons, years, age);
I157 (label = log rushing mileage); I158; and the past "kinds" results it names that aging's data
holds: H117's two ways to decline (does keeping efficiency in a decline season mark a type whose
next efficiency is higher?) and H119's comeback (after a full decline, is next season's efficiency
above expectation?), each read beyond method 1's level (pulled rate and age) and beyond his own
last seasons. H80 (outside linebackers) needs skill-over-expected's tables and is not run here.
**Pass (Claude's 50%, 2026-11-26):** at least one other past held "kinds" result falls under the
pull-back (raw clear, beyond not). **Pass (70%):** it runs in about a minute a claim.
"""

from __future__ import annotations

import time
from datetime import datetime

import numpy as np
import polars as pl

from pcf.experts.aging import common as K
from pcf.experts.aging import frame as F
from pcf.experts.aging import ladder as L
from pcf.validation.pullback import pullback_null

c = pl.col
SKILL = K.SKILL


def eff_rows(inp: L.Inputs, before: int = K.TEST[0]) -> pl.DataFrame:
    """Skill player-seasons with efficiency: pe (centred, pulled by k fit before `before`), its
    last two seasons, next season's centred efficiency (`ye`) and opportunities (`n2`), plus his
    touch-share row's columns (x, l1, l2, y, yrs, age, mileage, star)."""
    s = inp.seasons.filter(c("pos").is_in(list(SKILL)) & (c("season") >= K.FIRST))
    s = s.with_columns(e=pl.when(c("e_den") > 0).then(c("e_num") / c("e_den")))
    mu = s.filter(c("e_den") >= 10).group_by("pos", "season").agg(me=c("e_num").sum() / c("e_den").sum())
    s = s.join(mu, on=["pos", "season"], how="left")
    ks = {p: F.k_fit(inp.games, inp.seasons, "eff", p, before) for p in SKILL}
    kk = c("pos").replace_strict(ks, return_dtype=pl.Float64)
    s = s.with_columns(pe=c("e_den") / (c("e_den") + kk) * (c("e") - c("me")))
    lag = s.select("gsis_id", "season", "pe")
    s = s.join(lag.select("gsis_id", season=c("season") + 1, pe1="pe"), on=["gsis_id", "season"], how="left")
    s = s.join(lag.select("gsis_id", season=c("season") + 2, pe2="pe"), on=["gsis_id", "season"], how="left")
    nx = s.select("gsis_id", season=c("season") - 1, ye=c("e") - c("me"), n2="e_den")
    s = s.join(nx, on=["gsis_id", "season"], how="left")
    t = inp.base["touch"]
    P = pl.concat([F.pulled(t.filter(c("pos") == p), {p: inp.k("touch", p, before)}) for p in SKILL])
    keep = ["gsis_id", "season", "x", "l1", "l2", "y", "u", "yrs", "star", "gone", "T", "w"]
    s = s.join(P.select(keep), on=["gsis_id", "season"], how="left")
    s = s.join(s.select("gsis_id", season=c("season") + 1, u1="u"), on=["gsis_id", "season"], how="left")
    z = (np.clip(s["age"].fill_null(27).to_numpy(), 21, 38) - 27) / 5
    return s.with_columns(a1=pl.Series(z), a2=pl.Series(z**2), a3=pl.Series(z**3),
                          yrs2=c("yrs") ** 2, lrush=np.log1p(c("cm_rush")).cast(pl.Float64),
                          T=c("season") + 1)  # fmt: skip


def _walk_gain(d: pl.DataFrame, base: list[str], add: list[str], y: str, w: str):
    """A (base) against B (base + add), walk-forward by target season, scored 2016-2024: each
    row's squared error, weighted."""
    ea, eb, ids, Ts = [], [], [], []
    for T in K.TEST:
        tr = d.filter((c("T") < T) & c(y).is_not_null())
        te = d.filter((c("T") == T) & c(y).is_not_null())
        if tr.height < 100 or te.height == 0:
            continue
        res = []
        for cols in (base, base + add):
            A = tr.select([c(x).cast(pl.Float64).fill_null(0) for x in cols]).to_numpy()
            B = te.select([c(x).cast(pl.Float64).fill_null(0) for x in cols]).to_numpy()
            sc = F.Scaler(A)
            b = F.wls(sc(A), tr[y].to_numpy(), tr[w].to_numpy())
            res.append(F.apply(b, sc(B)))
        yy, ww = te[y].to_numpy(), te[w].to_numpy()
        ea.append(ww * (yy - res[0]) ** 2)
        eb.append(ww * (yy - res[1]) ** 2)
        ids.append(te["gsis_id"].to_numpy())
        Ts.append(te["T"].to_numpy())
    return np.concatenate(ea), np.concatenate(eb), np.concatenate(ids), np.concatenate(Ts)


def _pooled(parts: dict, draws: int = 1000):
    """The mean over positions of each position's gain, players resampled within each."""
    per, mats = {}, []
    for pos, (ea, eb, ids, _) in parts.items():
        _, inv = np.unique(ids, return_inverse=True)
        a, b = np.bincount(inv, eb), np.bincount(inv, ea)
        idx = K.rng(len(pos)).integers(0, len(a), (draws, len(a)))
        g = 1 - a[idx].sum(1) / b[idx].sum(1)
        per[pos] = (float(1 - a.sum() / b.sum()), float(np.quantile(g, 0.05)), float(np.quantile(g, 0.95)))
        mats.append(g)
    G = np.mean(mats, 0)
    return (float(np.mean([v[0] for v in per.values()])), float(np.quantile(G, 0.05)), float(np.quantile(G, 0.95))), per


def report(inp: L.Inputs | None = None) -> dict:
    inp = inp or L.Inputs()
    out = K.Report("ideas")
    out("# Aging's build: the ideas (I157, I158, I188)", "", "Pass rules: `pcf/src/pcf/experts/aging/ideas.py`'s header, written before the run.", "")
    d = eff_rows(inp)
    res: dict = {}
    hist = ["pe", "pe1", "pe2", "yrs", "yrs2", "a1", "a2", "a3"]
    d = d.with_columns(pe1_na=c("pe1").is_null().cast(pl.Float64), pe2_na=c("pe2").is_null().cast(pl.Float64))
    hist_f = [*hist, "pe1_na", "pe2_na"]
    times = {}

    # ---------------- I157
    t0 = datetime.now()
    old = d.filter((c("age") >= 29) & (c("e_den") >= 10) & c("ye").is_not_null() & (c("n2") > 0) & c("pe").is_not_null())
    parts = {p: _walk_gain(old.filter(c("pos") == p), hist_f, ["lrush"], "ye", "n2") for p in SKILL}
    pooled, per = _pooled(parts)
    out("## I157: wear in efficiency through rushing mileage after 29", "")
    for p, g in per.items():
        out(f"- {p}: B (with rushing mileage) against A {K.fmt(g)} ({len(parts[p][0]):,} rows)")
    out(f"- **pooled: {K.fmt(pooled)} -> {'held' if pooled[1] > 0 else 'failed'}** (Claude 30%; size 0.3-1%)")
    seasons_g = {}
    for p, (ea, eb, ids, Ts) in parts.items():
        for T in np.unique(Ts):
            m = Ts == T
            seasons_g[(p, int(T))] = float(1 - eb[m].sum() / ea[m].sum())
    pb = pullback_null(old.with_columns(w2=c("n2").cast(pl.Float64)), "ye", "lrush", hist_f, claim="I157 rushing mileage (29+)", weight="w2")
    out(f"- the pull-back null (I188): {pb.line()}", "")
    res["I157"] = {"pooled": pooled, "per": per, "pullback": pb.verdict}
    times["I157"] = (t0, datetime.now())

    # ---------------- I158
    t0 = datetime.now()
    u = d.filter(c("pos").is_in(["QB", "RB"]) & c("y").is_not_null() & c("x").is_not_null())
    lev = ["x", "l1", "l2", "yrs", "yrs2", "a1", "a2", "a3", "pe"]
    out("## I158: stars keep their jobs beyond their play", "")
    rows_all = []
    for p in ("QB", "RB"):
        t1 = time.time()
        pb = pullback_null(u.filter(c("pos") == p), "y", "star", lev, claim=f"I158 star, {p}", weight="w")
        out(f"- {pb.line(100, ' pts')} ({time.time() - t1:.0f}s)")
        res[f"I158_{p}"] = pb.verdict
    # pooled: leftovers per position, then one effect over both
    from pcf.validation.pullback import effect_interval, leftovers

    lefts = pl.concat([leftovers(u.filter(c("pos") == p), "y", lev, "w") for p in ("QB", "RB")], how="diagonal_relaxed")
    lefts = lefts.filter(c("star").is_not_null())
    eff = effect_interval(lefts["_left"].to_numpy(), lefts["star"].cast(pl.Float64).to_numpy(), lefts["_w"].to_numpy(), lefts["gsis_id"].to_numpy(), True, seed=3)
    p1 = eff[1] > 0
    out(f"- **pooled QB and RB: stars' leftover beyond their level and efficiency {100 * eff[0]:+.2f} pts of share ({100 * eff[1]:+.2f} to {100 * eff[2]:+.2f}) -> pass 1 {'held' if p1 else 'failed'}** (Claude 45%)")
    st = lefts.filter(c("star") == 1).select("gsis_id", "season", "_left")
    nx = st.join(st.select("gsis_id", season=c("season") - 1, nl="_left"), on=["gsis_id", "season"]).filter(c("_left") > 0)
    if nx.height > 10:
        v = nx["nl"].to_numpy()
        ids = nx["gsis_id"].to_numpy()
        uq, inv = np.unique(ids, return_inverse=True)
        bs = []
        g = K.rng(9)
        for _ in range(1000):
            pick = g.integers(0, len(uq), len(uq))
            bs.append(np.concatenate([v[inv == i] for i in pick]).mean())
        lo, hi = np.quantile(bs, [0.05, 0.95])
        p2 = hi < 0
        out(f"- stars with a positive leftover at s ({nx.height} seasons): their leftover at s+1 {100 * v.mean():+.2f} pts ({100 * lo:+.2f} to {100 * hi:+.2f}) -> pass 2 {'held' if p2 else 'failed'} (Claude 35%)", "")
    else:
        p2 = False
        out("- too few stars with two seasons for pass 2", "")
    res["I158"] = {"pass1": bool(p1), "pass2": bool(p2), "effect": eff}
    times["I158"] = (t0, datetime.now())

    # ---------------- I188 on the star bands and the past kinds
    t0 = datetime.now()
    out("## I188: the pull-back null as a shared check", "")
    lev_s = ["x", "l1", "l2", "yrs", "yrs2", "a1", "a2", "a3"]
    tt = []
    for p in ("QB", "RB"):
        for lo, hi, nm in ((0, 26, "under 26"), (26, 30, "26-29"), (30, 99, "30+")):
            t1 = time.time()
            x = u.filter(c("pos") == p)
            pb = pullback_null(x, "y", "star", lev_s, claim=f"star band {p} {nm}", weight="w",
                               rows=(c("age") >= lo) & (c("age") < hi))  # fmt: skip
            tt.append(time.time() - t1)
            out(f"- {pb.line(100, ' pts')}")
            res[f"band_{p}_{nm}"] = pb.verdict
    # H119: after a full decline (usage and efficiency both down, 27+), next efficiency
    e = d.filter(c("e_den") >= 10).with_columns(
        full=((c("u") < c("u1")) & (c("pe") < c("pe1")) & (c("age") >= 27)).cast(pl.Float64),
        keep=(c("pe") >= c("pe1")).cast(pl.Float64),
        decl=(c("u") <= (2 / 3) * c("u1")) & (c("age") >= 27),
        w2=c("n2").cast(pl.Float64),
    ).filter(c("ye").is_not_null() & (c("n2") > 0) & c("pe1").is_not_null())
    m1 = ["pe", "a1", "a2", "a3"]
    own = ["pe", "pe1", "pe2", "a1", "a2", "a3", "yrs", "yrs2"]
    for claim, lab, rows in (("H119 comeback after a full decline", "full", None),
                             ("H117 kept efficiency in a usage decline", "keep", c("decl"))):
        for nm, lv in (("beyond method 1 (pulled rate, age)", m1), ("beyond his own last seasons", own)):
            t1 = time.time()
            pb = pullback_null(e, "ye", lab, lv, claim=f"{claim}, {nm}", weight="w2", rows=rows)
            tt.append(time.time() - t1)
            out(f"- {pb.line(1000, ' mEPA')}")
            res[f"{claim}|{nm}"] = pb.verdict
    under = [cl for cl in ("H119 comeback after a full decline", "H117 kept efficiency in a usage decline")
             if res[f"{cl}|beyond method 1 (pulled rate, age)"] == "beyond the pull-back"
             and res[f"{cl}|beyond his own last seasons"] != "beyond the pull-back"]
    out("", "Re-runs of the exploration's kinds (their own rules read beyond method 1's level): falling under the pull-back "
        f"(clear beyond method 1, not beyond his own seasons): {', '.join(under) or 'none'}. The bet itself (50%) is on another past "
        "kinds result, H80, which needs skill-over-expected's tables: not scored here. "
        f"Seconds a claim: median {np.median(tt):.1f}, max {np.max(tt):.1f} -> {'held' if np.median(tt) <= 90 else 'failed'} (Claude 70%: about a minute).", "")
    res["I188_under"] = under
    times["I188"] = (t0, datetime.now())
    out("Times (W18):")
    for k, (a, b) in times.items():
        out(f"- {k}: {a:%H:%M:%S} to {b:%H:%M:%S}")
    pl.DataFrame([{"idea": "I157", "pos": p, "season": T, "gain": g} for (p, T), g in seasons_g.items()]).write_csv(
        K.report_dir() / "ideas_gains_per_season.csv")
    out.save()
    return res
