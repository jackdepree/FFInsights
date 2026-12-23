"""H290 by the kickoff's three parts. 1: do corners repeat less, as a share of what the stat allows?
2: does a point of the cap buy less next season at corner than at every other position without QBs?
3: give corners the average repeat and see how much of the gap goes. Planted checks first. Players are resampled."""
import warnings
import numpy as np, pandas as pd, common as C, s20_lib as L
warnings.filterwarnings("ignore", message="Mean of empty slice")
pd.set_option("display.width", 250)
B = 1000
CB = "CB"

# ------------------------------------------------ part 1: tables
T = L.season_table()


def coverage_table():
    cv = pd.read_pickle(C.OUT + "/s20_coverage.pkl")
    cv["half"] = np.where(cv.week % 2 == 1, "odd", "even")
    out = None
    for half in ["all", "odd", "even"]:
        x = cv if half == "all" else cv[cv.half == half]
        g = x.groupby(["gsis_id", "season"])[["cov", "def_targets", "def_completions_allowed", "def_yards_allowed"]].sum()
        s = "" if half == "all" else "_" + half
        y = pd.DataFrame({"tgt" + s: g.def_targets / g["cov"], "catch" + s: g.def_completions_allowed / g.def_targets.where(g.def_targets >= (10 if half == "all" else 5)),
                          "ypt" + s: g.def_yards_allowed / g.def_targets.where(g.def_targets >= (10 if half == "all" else 5))})
        out = y if out is None else out.join(y, how="left")
    return out.reset_index()


T = T.merge(coverage_table(), on=["gsis_id", "season"], how="left")
MEAS = {"value a snap": ("rate", "rate_odd", "rate_even"), "snap share": ("pct", "pct_odd", "pct_even"),
        "targets a coverage snap": ("tgt", "tgt_odd", "tgt_even"), "catch rate allowed": ("catch", "catch_odd", "catch_even"),
        "yards a target": ("ypt", "ypt_odd", "ypt_even")}


def pairs(t, m):
    a, o, e = MEAS[m]
    q = t[t.qual].dropna(subset=[a, o, e])
    if m in ("targets a coverage snap", "catch rate allowed", "yards a target"):
        q = q[q.season >= 2018]
    q = q[["gsis_id", "season", "pos", a, o, e]].rename(columns={a: "x", o: "o", e: "e"}).copy()
    nxt = q.copy(); nxt["season"] -= 1
    return q.merge(nxt[["gsis_id", "season", "x", "o", "e"]], on=["gsis_id", "season"], suffixes=("", "1"))


def wcorr(x, y, w):
    W = w.sum()
    x = x - (w * x).sum() / W; y = y - (w * y).sum() / W
    return (w * x * y).sum() / np.sqrt((w * x * x).sum() * (w * y * y).sum())


def demean(p):
    p = p.copy()
    for c in ["x", "o", "e", "x1", "o1", "e1"]:
        p[c] = p[c] - p.groupby(["pos", "season"])[c].transform("mean")
    return p


def rep(q, w):
    """repeat, ceiling (full-season reliability from odd/even, Spearman-Brown), share"""
    r = wcorr(q.x.values, q.x1.values, w)
    rh = wcorr(np.concatenate([q.o.values, q.o1.values]), np.concatenate([q.e.values, q.e1.values]), np.concatenate([w, w]))
    rel = 2 * rh / (1 + rh) if rh > -0.9 else np.nan
    return r, rel, r / rel if rel > 0.05 else np.nan


def table(p, positions, boot=B, seed=0):
    p = demean(p)
    u, inv = np.unique(p.gsis_id.values, return_inverse=True)
    idx = {k: np.flatnonzero(p.pos.values == k) for k in positions}
    sub = {k: p.iloc[idx[k]] for k in positions}
    point = {k: rep(sub[k], np.ones(len(idx[k]))) for k in positions}
    r = np.random.default_rng(seed); draws = np.full((boot, len(positions), 3), np.nan)
    for b in range(boot):
        w = np.bincount(r.integers(0, len(u), len(u)), minlength=len(u))[inv].astype(float)
        for j, k in enumerate(positions):
            draws[b, j] = rep(sub[k], w[idx[k]])
    return point, draws, {k: len(idx[k]) for k in positions}


def cb_gap(point, draws, positions, col, drop=()):
    others = [j for j, k in enumerate(positions) if k != CB and k not in drop]
    j = positions.index(CB)
    pt = point[CB][col] - np.nanmean([point[positions[i]][col] for i in others])
    d = draws[:, j, col] - np.nanmean(draws[:, others, col], axis=1)
    lo, hi = L.q90(d)
    return pt, lo, hi, np.nanstd(d)


def shuffle_labels(p, seed):
    r = np.random.default_rng(seed)
    pl = p[["gsis_id", "pos"]].drop_duplicates("gsis_id")
    m = dict(zip(pl.gsis_id, r.permutation(pl.pos.values)))
    return p.assign(pos=p.gsis_id.map(m))


def plant_unstable(p, f, seed, pos=CB):
    """a share f of corners' next seasons is swapped for another corner's next season (same year): the repeat
    falls by about f, the odd/even ceiling doesn't move."""
    r = np.random.default_rng(seed); p = p.copy()
    for _, i in p[p.pos == pos].groupby("season").groups.items():
        i = np.asarray(i); k = r.choice(i, int(round(f * len(i))), replace=False)
        p.loc[k, ["x1", "o1", "e1"]] = p.loc[r.permutation(k), ["x1", "o1", "e1"]].values
    return p


def gap_only(p, col):
    p = demean(p)
    v = {k: rep(q, np.ones(len(q)))[col] for k, q in p.groupby("pos")}
    return v[CB] - np.nanmean([v[k] for k in v if k != CB]), v


print("================ PART 1: planted checks (first) ================")
for m in ["value a snap", "snap share"]:
    p = pairs(T, m).reset_index(drop=True)
    for col, lab in [(0, "raw repeat"), (2, "share of ceiling")]:
        real, v = gap_only(p, col)
        for f in [0.25, 0.5]:
            got = np.mean([gap_only(plant_unstable(p, f, s), col)[0] for s in range(19)])
            print(f"  [{m}, {lab}] planted: {f:.0%} of corners' next seasons swapped: corner-less-others {real:+.3f} -> {got:+.3f}; expected {real - f * v[CB]:+.3f}")
        sh = [gap_only(shuffle_labels(p, s), col)[0] for s in range(19)]
        print(f"  [{m}, {lab}] nothing planted (position labels shuffled over players, 19): mean {np.mean(sh):+.3f}, range {min(sh):+.3f} to {max(sh):+.3f}; real {real:+.3f}")

print("\n================ PART 1: repeat by position (players with half their side's snaps in 8+ games, both seasons) ================")
for m in MEAS:
    p = pairs(T, m)
    positions = L.POS if m in ("value a snap", "snap share") else [k for k in ["CB", "S", "LB"]]
    point, draws, n = table(p, positions)
    print(f"\n--- {m} (season pairs {int(p.season.min())}->{int(p.season.max()) + 1}) ---")
    tab = []
    for j, k in enumerate(positions):
        r, rel, sh = point[k]
        lo, hi = L.q90(draws[:, j, 0]); slo, shi = L.q90(draws[:, j, 2])
        tab.append({"pos": k, "pairs": n[k], "repeat": r, "90%": f"{lo:+.2f} to {hi:+.2f}", "ceiling": rel, "share": sh, "share 90%": f"{slo:+.2f} to {shi:+.2f}"})
    print(pd.DataFrame(tab).sort_values("share").round(2).to_string(index=False))
    for col, lab in [(2, "share of ceiling"), (0, "raw repeat")]:
        for drop, dl in [((), "all other positions"), (("QB",), "without QB")]:
            if len(positions) < 14 and drop:
                continue
            g, lo, hi, sd = cb_gap(point, draws, positions, col, drop)
            print(f"  corner less the average of {dl if len(positions) == 14 else 'S and LB'}, {lab}: {g:+.3f} (90% {lo:+.3f} to {hi:+.3f}); "
                  f"a 90% interval would clear zero from about {1.645 * sd:.2f}, 80% power at about {2.49 * sd:.2f}")
# by season pair
print("\nby season (corner less the average of the other 13), share of ceiling / raw repeat")
for m in ["value a snap", "snap share"]:
    p = demean(pairs(T, m))
    out = []
    for s, q in p.groupby("season"):
        v = {k: rep(x, np.ones(len(x))) for k, x in q.groupby("pos")}
        sh = f"{v[CB][2] - np.nanmean([v[k][2] for k in v if k != CB]):+.2f}" if np.isfinite(v[CB][2]) else "no ceiling"
        out.append(f"{s}->{s + 1}: {sh}/{v[CB][0] - np.mean([v[k][0] for k in v if k != CB]):+.2f}")
    print(f"  {m}: " + ", ".join(out))

# ------------------------------------------------ part 2
P = L.vet_panel()
OUT = {"snap share": ("share", 2013), "value (position sd)": ("val", 2018)}


def slopes(x, y, w, pos, season, positions):
    """OLS slope of y on x inside each position, seasons demeaned, weights w"""
    res = []
    for k in positions:
        i = pos == k
        xx, yy, ww, ss = x[i], y[i], w[i], season[i]
        u, inv = np.unique(ss, return_inverse=True)
        W = np.bincount(inv, ww); W = np.where(W > 0, W, 1)
        xd = xx - (np.bincount(inv, ww * xx) / W)[inv]; yd = yy - (np.bincount(inv, ww * yy) / W)[inv]
        den = (ww * xd * xd).sum()
        res.append((ww * xd * yd).sum() / den if den > 0 else np.nan)
    return np.array(res)


def run_slopes(q, ycol, xcol="cap_pct", positions=L.NONQB + ["QB"], boot=B, seed=0):
    x, y, pos, se = q[xcol].values.astype(float), q[ycol].values.astype(float), q.pos.values, q.season.values
    pt = slopes(x, y, np.ones(len(q)), pos, se, positions)
    d = np.array([slopes(x, y, w, pos, se, positions) for w in L.pboot(q.gsis_id.values, boot, seed)])
    return pt, d, positions


def gap_stats(pt, d, positions):
    j = positions.index(CB)
    others = [i for i, k in enumerate(positions) if k not in (CB, "QB")]
    nq = [i for i, k in enumerate(positions) if k != "QB"]
    g = pt[j] - pt[others].mean(); dd = d[:, j] - np.nanmean(d[:, others], axis=1)
    lowest = pt[j] <= np.nanmin(pt[nq]); plow = np.mean(d[:, j] <= np.nanmin(d[:, nq], axis=1))
    return g, *L.q90(dd), lowest, plow, int((pt[nq] < pt[j]).sum()), np.nanstd(dd)


def rank_pay(q):
    return q.assign(payrank=q.groupby(["pos", "season"]).cap_pct.rank(pct=True))


print("\n================ PART 2: planted checks (first) ================")
for lab, (yc, first) in OUT.items():
    q = P[P.season >= first].reset_index(drop=True)
    base = gap_stats(*run_slopes(q, yc, boot=2))[0]
    avg = slopes(q.cap_pct.values, q[yc].values, np.ones(len(q)), q.pos.values, q.season.values, L.NONQB).mean()
    d = avg / 2
    cm = q.cap_pct - q.groupby(["pos", "season"]).cap_pct.transform("mean")
    qp = q.assign(**{yc: q[yc] - np.where(q.pos == CB, d * cm, 0)})
    got = gap_stats(*run_slopes(qp, yc, boot=200))
    print(f"  [{lab}] planted: corners' slope lowered by {d:.4f}: gap {base:+.4f} -> {got[0]:+.4f} (90% {got[1]:+.4f} to {got[2]:+.4f}); expected {base - d:+.4f}")
    sh = [gap_stats(*run_slopes(shuffle_labels(q, s), yc, boot=2))[0] for s in range(19)]
    print(f"  [{lab}] nothing planted (position labels shuffled over players, 19): gap mean {np.mean(sh):+.4f}, range {min(sh):+.4f} to {max(sh):+.4f}; real {base:+.4f}")

print("\n================ PART 2: what a point of the cap buys next season (veterans, deal signed in an earlier year and in force) ================")
S = {}
for lab, (yc, first) in OUT.items():
    q = P[P.season >= first].reset_index(drop=True)
    print(f"\n--- {lab}, seasons {first}-2024: {len(q)} player-seasons, {q.gsis_id.nunique()} players; corners {int((q.pos == CB).sum())} rows, {q[q.pos == CB].gsis_id.nunique()} players")
    variants = [("all deals, slope per cap point", q, "cap_pct"), ("deals of 3% of the cap or more", q[q.cap_pct >= 3].reset_index(drop=True), "cap_pct"),
                ("pay ranked within position (bottom to top)", rank_pay(q), "payrank")]
    for vl, qq, xc in variants:
        pt, d, pos = run_slopes(qq, yc, xc)
        S[(lab, vl)] = (pt, d, pos)
        lo_, hi_ = np.nanquantile(d, [0.05, 0.95], axis=0)
        print(f"  [{vl}]")
        print(pd.DataFrame({"pos": pos, "rows": [int((qq.pos == k).sum()) for k in pos], "slope": pt, "lo": lo_, "hi": hi_}).sort_values("slope").round(4).to_string(index=False))
        g, lo, hi, lowest, plow, below, sd = gap_stats(pt, d, pos)
        print(f"    corner less the average of the other 12 non-QB positions: {g:+.4f} (90% {lo:+.4f} to {hi:+.4f}); corner lowest of 13: {'yes' if lowest else 'no'} "
              f"({below} positions below it), lowest in {plow:.0%} of resamples; detectable gap (80% power) about {2.49 * sd:.4f}")
    # by season
    by = []
    for s in sorted(q.season.unique()):
        qq = q[q.season == s]
        v = slopes(qq.cap_pct.values, qq[yc].values, np.ones(len(qq)), qq.pos.values, qq.season.values, L.NONQB)
        by.append(f"{s}: {v[L.NONQB.index(CB)] - np.mean([v[i] for i, k in enumerate(L.NONQB) if k != CB]):+.4f}")
    print("  corner gap by season: " + ", ".join(by))
    # movers and stayers: the deal's team against his main team the season before it was signed
    t = T[["gsis_id", "season", "team"]].rename(columns={"season": "year_signed", "team": "team_before"}).copy(); t["year_signed"] += 1
    qm = q.merge(t, on=["gsis_id", "year_signed"], how="left")
    norm = qm.team_before.replace(C.NICK)
    qm["mover"] = np.where(qm.team_before.isna(), np.nan, (norm != qm.team_ab).astype(float))
    for mv, nm in [(1, "movers"), (0, "stayers")]:
        qq = qm[qm.mover == mv].reset_index(drop=True)
        pt, d, pos = run_slopes(qq, yc, boot=500)
        g, lo, hi, lowest, plow, below, sd = gap_stats(pt, d, pos)
        print(f"  {nm}: corner slope {pt[pos.index(CB)]:+.4f}, gap {g:+.4f} (90% {lo:+.4f} to {hi:+.4f}), {below} positions below; corner rows {int((qq.pos == CB).sum())}")

# ------------------------------------------------ part 3
print("\n================ PART 3: give corners the average position's repeat ================")


def persistence(q, yc, w, positions=L.NONQB):
    """correlation of the same outcome one season apart, inside position, seasons demeaned, among these veterans"""
    lag = yc + "_1"; out = []
    for k in positions:
        i = q.pos.values == k
        u, inv = np.unique(q.season.values[i], return_inverse=True)
        ww = w[i]; W = np.bincount(inv, ww); W = np.where(W > 0, W, 1)
        a = q[yc].values[i]; b = q[lag].values[i]
        a = a - (np.bincount(inv, ww * a) / W)[inv]; b = b - (np.bincount(inv, ww * b) / W)[inv]
        out.append((ww * a * b).sum() / np.sqrt((ww * a * a).sum() * (ww * b * b).sum()))
    return np.array(out)


def whatif(q, yc, w):
    s = slopes(q.cap_pct.values, q[yc].values, w, q.pos.values, q.season.values, L.NONQB)
    r = persistence(q, yc, w)
    j = L.NONQB.index(CB); o = [i for i in range(len(L.NONQB)) if i != j]
    gap = s[j] - s[o].mean()
    scaled = s[j] * r[o].mean() / r[j] - s[j]
    b = np.polyfit(r[o], s[o], 1)[0]; line = b * (r[o].mean() - r[j])
    return np.array([gap, r[j], r[o].mean(), scaled, -scaled / gap if gap < 0 else np.nan, line, -line / gap if gap < 0 else np.nan])


for lab, (yc, first) in OUT.items():
    q = P[P.season >= first].reset_index(drop=True)
    # planted check: swap a share of corners' outcomes among corners of the season (slope and repeat fall together)
    base = whatif(q, yc, np.ones(len(q)))
    res = []
    for sd in range(19):
        r = np.random.default_rng(sd); qp = q.copy()
        for _, i in qp[qp.pos == CB].groupby("season").groups.items():
            i = np.asarray(i); k = r.choice(i, len(i) // 2, replace=False)
            qp.loc[k, yc] = qp.loc[r.permutation(k), yc].values
        res.append(whatif(qp, yc, np.ones(len(qp))))
    res = np.mean(res, axis=0)
    print(f"\n--- {lab} ---")
    print(f"  planted (half of corners' outcomes swapped among corners): gap {base[0]:+.4f} -> {res[0]:+.4f}; corner repeat {base[1]:+.2f} -> {res[1]:+.2f}; "
          f"the what-if gives back {res[3]:+.4f} against a planted drop of {res[0] - base[0]:+.4f}")
    d = np.array([whatif(q, yc, w) for w in L.pboot(q.gsis_id.values, 500)])
    print(f"  the real result: gap {base[0]:+.4f}; repeat corners {base[1]:+.2f} against the other 12's average {base[2]:+.2f} (difference 90% {np.quantile(d[:,1]-d[:,2], .05):+.2f} to {np.quantile(d[:,1]-d[:,2], .95):+.2f})")
    lo, hi = L.q90(d[:, 3]); lo2, hi2 = L.q90(d[:, 5])
    print(f"  what-if A (slope scaled by the average repeat over corners'): adds {base[3]:+.4f} (90% {lo:+.4f} to {hi:+.4f}) to corners' slope; share of the gap closed {base[4]:.0%}" if base[0] < 0 else
          f"  what-if A: adds {base[3]:+.4f} (90% {lo:+.4f} to {hi:+.4f}); there is no gap below the average to close")
    print(f"  what-if B (the line of slope on repeat across the other 12 positions): adds {base[5]:+.4f} (90% {lo2:+.4f} to {hi2:+.4f})" + (f"; share of the gap closed {base[6]:.0%}" if base[0] < 0 else ""))
    print("  repeat of this outcome by position: " + ", ".join(f"{k} {v:+.2f}" for k, v in sorted(zip(L.NONQB, persistence(q, yc, np.ones(len(q)))), key=lambda z: z[1])))
pd.to_pickle(S, C.OUT + "/s21_slopes.pkl")
