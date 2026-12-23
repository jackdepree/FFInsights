# ruff: noqa: E501
"""Group 1a: the two calls (I1117, H313), the pair of calls and the read (I1119).

Rules fixed before any number: a pass is a dropback (throws, sacks, scrambles); points = EPA.
Base = down, distance, field position, fit on all earlier seasons (10 game-resampled tree fits).
Call models fit on earlier charted seasons (2023 from 2022; 2024 from 2022-23). Offense call: play
action, motion, screen, RPO, shotgun/pistol/under center, backfield size. Defense call: blitz,
man or zone, two-high, box. Coverage labels come after the season, so they can't pay.
Found on the first run and fixed: 2022's charting has no coverage label on any sack or scramble, so
2022's coverage gives the outcome away. Coverage terms therefore use 2023-2024 only (fit 2023,
scored 2024, unlabelled dropbacks left out); a second spec drops coverage and keeps all seasons.
Pairings on throws only: deep = 15+ air yards, short = 5 or fewer; soft = zone with deep-shell
coverage (3, 4, 6, 9); run look = zone and 7+ in the box; outside = thrown left or right.
"""

import common as K
import numpy as np
import polars as pl
from common import c, say
from sklearn.ensemble import HistGradientBoostingRegressor as HGB

LAMS = (30.0, 100.0, 300.0, 1000.0, 3000.0, 1e7)
SEASONS = (2022, 2023, 2024)


def base_epa(d_all, d):
    """EPA expected from down, distance and field position, fit on earlier seasons."""
    cols = ["down", "ydstogo", "yardline_100"]
    out = np.full(d.height, np.nan)
    g_all = K.codes(d_all["game_id"])
    for s in SEASONS:
        tr = np.flatnonzero((d_all["season"] < s).to_numpy())
        x, y = d_all.select(cols).to_numpy()[tr], d_all["epa"].to_numpy()[tr]
        gt = K.codes(g_all[tr])
        te = (d["season"] == s).to_numpy()
        pred = 0
        for k in range(10):
            rng = np.random.default_rng(100 + k)
            w = np.bincount(rng.integers(0, gt.max() + 1, gt.max() + 1), minlength=gt.max() + 1)[gt]
            m = HGB(max_iter=120, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=300, early_stopping=False)
            m.fit(x[w > 0], y[w > 0], sample_weight=w[w > 0])
            pred = pred + m.predict(d.filter(pl.Series(te)).select(cols).to_numpy()) / 10
        out[te] = pred
    return out


def calls(d):
    """Offense and defense call dummies."""
    f = lambda e: d.select(e.fill_null(False).cast(pl.Float64)).to_series().to_numpy()  # noqa: E731
    two = c("defense_coverage_type").is_in(["COVER_2", "COVER_4", "COVER_6", "COVER_9", "2_MAN"])
    off = {"play_action": f(c("is_play_action")), "motion": f(c("is_motion")), "screen": f(c("is_screen_pass")),
           "rpo": f(c("is_rpo")), "under_center": f(c("qb_location") == "U"), "pistol": f(c("qb_location") == "P"),
           "empty_backfield": f(c("n_offense_backfield") == 0), "two_backs": f(c("n_offense_backfield") >= 2)}
    dfn = {"blitz": f(c("n_blitzers") > 0), "man": f(c("defense_man_zone_type") == "MAN_COVERAGE"), "two_high": f(two),
           "box5": f(c("n_defense_box") <= 5),
           "box7": f(c("n_defense_box") == 7), "box8": f(c("n_defense_box") >= 8)}
    return off, dfn


def design(off, dfn, which):
    n = len(next(iter(off.values())))
    cols = [np.ones(n)]
    if "off" in which:
        cols += list(off.values())
    if "def" in which:
        cols += list(dfn.values())
    nm = len(cols)
    if "pair" in which:
        cols += [a * b for a in off.values() for b in dfn.values()]
    return np.column_stack(cols), nm


def fit_pred(x, nm, y, tr, te, game):
    """Ridge; mains get a light penalty, pairs a penalty picked by 5-fold game CV inside the training rows."""
    def solve(rows, lam):
        xx, yy = x[rows], y[rows]
        a = xx.T @ xx
        p = np.full(x.shape[1], 1.0)
        p[0] = 0.0
        p[nm:] = lam
        a[np.diag_indices_from(a)] += p
        return np.linalg.solve(a, xx.T @ yy)

    lam = 1.0
    if x.shape[1] > nm:
        fold = game[tr] % 5
        err = [sum(((y[tr[fold == k]] - x[tr[fold == k]] @ solve(tr[fold != k], lm)) ** 2).sum() for k in range(5)) for lm in LAMS]
        lam = LAMS[int(np.argmin(err))]
    return x[te] @ solve(tr, lam)


def walk(y, off, dfn, which, season, game):
    x, nm = design(off, dfn, which)
    out = np.zeros(len(y))
    for s in np.unique(season)[1:]:
        tr, te = np.flatnonzero(season < s), np.flatnonzero(season == s)
        out[te] = fit_pred(x, nm, y, tr, te, game)
    return out


SETS = {"off alone": ("base", "off"), "def alone": ("base", "def"), "both added": ("base", "off+def"), "pairs beyond the sum": ("off+def", "off+def+pair")}


def gains(y, off, dfn, season, game, which=SETS):
    """% of the base squared error each step removes on 2023-2024."""
    keep = season > season.min()
    base = walk(y, off, dfn, "", season, game)
    cache = {"base": base}
    se0 = (y - base) ** 2
    out = {}
    for name, (a, b) in which.items():
        for k in (a, b):
            if k not in cache:
                cache[k] = walk(y, off, dfn, k, season, game)
        diff = (y - cache[a]) ** 2 - (y - cache[b]) ** 2
        out[name] = (100 * diff[keep].sum() / se0[keep].sum(), diff[keep], se0[keep])
    return out


def shuffle_block(block, cells, rng):
    """One side's call shuffled among dropbacks of the same season, down and distance."""
    order = np.lexsort((rng.random(len(cells)), cells))
    src = np.argsort(cells, kind="stable")
    perm = np.empty(len(cells), int)
    perm[src] = order
    return {k: v[perm] for k, v in block.items()}


def report(label, y, off, dfn, season, game, cells, copies=19):
    keep = season > season.min()
    g = K.codes(game[keep])
    real = gains(y, off, dfn, season, game)
    null = {k: [] for k in SETS}
    for i in range(copies):
        rng = np.random.default_rng(500 + i)
        for k in SETS:
            o, df_ = off, dfn
            if k in ("off alone", "both added"):
                o = shuffle_block(off, cells, rng)
            if k in ("def alone", "both added", "pairs beyond the sum"):
                df_ = shuffle_block(dfn, cells, rng)
            null[k].append(gains(y, o, df_, season, game, {k: SETS[k]})[k][0])
    say(f"\n{label}: share of squared error removed, %, {int(season.min()) + 1}-2024, {int(keep.sum()):,} dropbacks")
    for k in SETS:
        v, diff, se0 = real[k]
        lo, hi = K.boot_ratio(diff, se0, g)
        say(f"  {k:<22} {v:6.3f}  90% [{100 * lo:6.3f}, {100 * hi:6.3f}]  copies: max {max(null[k]):6.3f}, mean {np.mean(null[k]):6.3f}")
    return real


def cells_of(d):
    key = d.select(pl.concat_str(["season", "down", pl.col("ydstogo").cut([2, 5, 9, 10, 15]).cast(pl.String)], separator="|")).to_series()
    return K.codes(key)


def pairing(r, a, b, game, cells, sign, label, copies=19, verbose=True, interval=True):
    """Difference in differences of points: (A and B) - (A, not B) - (not A, B) + (neither)."""
    def stat(rows, aa=a):
        m = []
        for i in (1, 0):
            for j in (1, 0):
                sel = (aa[rows] == i) & (b[rows] == j)
                if sel.sum() < 20:
                    return np.nan
                m.append(r[rows][sel].mean())
        return m[0] - m[1] - m[2] + m[3]

    v = stat(np.arange(len(r)))
    lo, hi = K.boot_stat(stat, game) if interval else (np.nan, np.nan)
    null = []
    for i in range(copies):
        aa = shuffle_block({"a": a}, cells, np.random.default_rng(900 + i))["a"]
        null.append(stat(np.arange(len(r)), aa))
    if verbose:
        beyond = sum(sign * v > sign * x for x in null)
        say(f"  {label:<44} {v:+.3f} points a throw, 90% [{lo:+.3f}, {hi:+.3f}], n both {int(((a == 1) & (b == 1)).sum()):,}; "
            f"claimed sign {'+' if sign > 0 else '-'}; beats {beyond}/{copies} copies that way (copies {min(null):+.3f} to {max(null):+.3f})")
    return v, lo, hi


NO_COVERAGE = ("man", "two_high")


def specs(d, off, dfn, y, season, game, cells):
    lab = (season >= 2023) & d["defense_coverage_type"].is_not_null().to_numpy()
    sub = lambda b, m: {k: v[m] for k, v in b.items()}  # noqa: E731
    yield "all calls (fit 2023, scored 2024)", lab, sub(off, lab), sub(dfn, lab)
    every = np.ones(len(y), bool)
    yield "without coverage (scored 2023-2024)", every, off, {k: v for k, v in dfn.items() if k not in NO_COVERAGE}


def calls_tests(y, off, dfn, season, game, cells):
    say("\n== Planted check: a fake effect is added to EPA, then found ==")
    say("(the pair check runs on a shuffled defense call, so nothing planted means no real pairing is left)")
    real_dfn, dfn = dfn, shuffle_block(dfn, cells, np.random.default_rng(77))
    fake = off["motion"] * dfn["blitz"]
    say(f"Planted on motion against a blitz ({int(fake[season > season.min()].sum()):,} scored dropbacks). Gain of pairs beyond the sum:")
    for size in (0.0, 0.05, 0.10, 0.20, 0.35):
        yp = y + size * fake
        g = gains(yp, off, dfn, season, game, {"p": SETS["pairs beyond the sum"]})["p"]
        lo, hi = K.boot_ratio(g[1], g[2], K.codes(game[season > season.min()]))
        null = [gains(yp, off, shuffle_block(dfn, cells, np.random.default_rng(500 + i)), season, game, {"p": SETS["pairs beyond the sum"]})["p"][0] for i in range(19)]
        say(f"  +{size:.2f} points: {g[0]:6.3f}% [{100 * lo:6.3f}, {100 * hi:6.3f}], copies max {max(null):6.3f}")
    say("Planted main effect on a shuffled 'blitz' flag (defense alone):")
    for size in (0.0, 0.05, 0.10):
        fk = shuffle_block(dfn, cells, np.random.default_rng(3))
        g = gains(y + size * fk["blitz"], off, fk, season, game, {"d": SETS["def alone"]})["d"]
        lo, hi = K.boot_ratio(g[1], g[2], K.codes(game[season > season.min()]))
        say(f"  +{size:.2f} points: {g[0]:6.3f}% [{100 * lo:6.3f}, {100 * hi:6.3f}]")

    dfn = real_dfn
    say("\n== I1117 and H313: points on a dropback ==")
    report("EPA", y, off, dfn, season, game, cells)


def main():
    all_db = K.dropbacks(range(2006, 2022)).select("game_id", "season", "down", "ydstogo", "yardline_100", "epa")
    d = K.dropbacks(SEASONS)
    all_db = pl.concat([all_db, d.select(all_db.columns)])
    d = d.filter(c("is_play_action").is_not_null(), c("n_defense_box").is_not_null())
    say(f"Charted dropbacks 2022-2024: {d.height:,}; with no coverage label: {d['defense_coverage_type'].is_null().sum():,}")
    base = base_epa(all_db, d)
    y = d["epa"].to_numpy() - base
    season, game, cells = d["season"].to_numpy(), K.codes(d["game_id"]), cells_of(d)
    off, dfn = calls(d)

    for name, m, o, df_ in specs(d, off, dfn, y, season, game, cells):
        say(f"\n######## {name}: {int(m.sum()):,} dropbacks")
        calls_tests(y[m], o, df_, season[m], game[m], cells[m])
    say("\nIn football units: average points a dropback by call, 2022-2024, over down, distance and field position")
    for side, block in (("offense", off), ("defense", dfn)):
        for k, v in block.items():
            say(f"  {side:<8}{k:<16} used on {100 * v.mean():5.1f}%   {y[v == 1].mean() - y[v == 0].mean():+.3f}")

    say("\n== I1117 in football units: each call against not making it, 90% over games ==")
    for side, block in (("offense", off), ("defense", dfn)):
        for k, v in block.items():
            def diff(rows, v=v):
                return y[rows][v[rows] == 1].mean() - y[rows][v[rows] == 0].mean()
            lo, hi = K.boot_stat(diff, game, 500)
            sh = [shuffle_block({"a": v}, cells, np.random.default_rng(1300 + i))["a"] for i in range(19)]
            null = [abs(y[a == 1].mean() - y[a == 0].mean()) for a in sh]
            now = diff(np.arange(len(y)))
            say(f"  {side:<8}{k:<16}{now:+.3f} [{lo:+.3f}, {hi:+.3f}] points a dropback; beats {sum(abs(now) > x for x in null)}/19 copies")
    say("\n== H313: the CEO's three pairings, throws only ==")
    th = d.with_columns(pl.Series("r", y), pl.Series("blitz", dfn["blitz"]), pl.Series("cell", cells)).filter(c("thrown"), c("air_yards").is_not_null())
    f = lambda e: th.select(e.fill_null(False).cast(pl.Float64)).to_series().to_numpy()  # noqa: E731
    zone = c("defense_man_zone_type") == "ZONE_COVERAGE"
    soft = zone & c("defense_coverage_type").is_in(["COVER_3", "COVER_4", "COVER_6", "COVER_9"])
    tests = [("blitz against a deep throw (helps defense)", f(c("n_blitzers") > 0), f(c("air_yards") >= 15), -1),
             ("soft coverage against a short throw (offense)", f(soft), f(c("air_yards") <= 5), 1),
             ("run look against an outside throw (offense)", f(zone & (c("n_defense_box") >= 7)), f(c("pass_location").is_in(["left", "right"])), 1),
             ("  variant: any zone against a short throw", f(zone), f(c("air_yards") <= 5), 1)]
    r, gm, cl = th["r"].to_numpy(), th["game_id"].to_numpy(), th["cell"].to_numpy()
    for label, a, b, sign in tests:
        pairing(r, a, b, gm, cl, sign, label)
        v0, v1 = [], []
        for i in range(19):
            sh = shuffle_block({"a": a}, cl, np.random.default_rng(1100 + i))["a"]
            v0.append(pairing(r, sh, b, gm, cl, sign, "", copies=0, verbose=False, interval=False)[0])
            v1.append(pairing(r + sign * 0.15 * sh * b, sh, b, gm, cl, sign, "", copies=0, verbose=False, interval=False)[0])
        say(f"      planted check over 19 shuffles: nothing planted averages {np.mean(v0):+.3f} (spread {np.std(v0):.3f}); {sign * 0.15:+.2f} planted averages {np.mean(v1):+.3f}")
    lab = (season >= 2023) & d["defense_coverage_type"].is_not_null().to_numpy()
    say("\n== H313 again with trees (H65's way): gain of both calls minus each alone, EPA, 10 game-resampled fits ==")
    ya, sa, ga = y[lab], season[lab], game[lab]
    xo, xd = np.column_stack([v[lab] for v in off.values()]), np.column_stack([v[lab] for v in dfn.values()])
    preds = {}
    for name, x in (("base", None), ("off", xo), ("def", xd), ("both", np.column_stack([xo, xd]))):
        p = np.zeros(len(ya))
        if x is not None:
            for s in (2024,):
                tr, te = np.flatnonzero(sa < s), sa == s
                gt = K.codes(ga[tr])
                for k in range(10):
                    w = np.bincount(np.random.default_rng(k).integers(0, gt.max() + 1, gt.max() + 1), minlength=gt.max() + 1)[gt]
                    m = HGB(max_iter=60, learning_rate=0.03, max_leaf_nodes=7, min_samples_leaf=200, early_stopping=False)
                    m.fit(x[tr][w > 0], ya[tr][w > 0], sample_weight=w[w > 0])
                    p[te] += m.predict(x[te]) / 10
        else:
            for s in (2024,):
                p[sa == s] = ya[sa < s].mean()
        preds[name] = (ya - p) ** 2
    keep = sa > sa.min()
    g = K.codes(ga[keep])
    for label, diff in (("off alone", preds["base"] - preds["off"]), ("def alone", preds["base"] - preds["def"]),
                        ("both beyond the sum", preds["off"] + preds["def"] - preds["base"] - preds["both"])):
        lo, hi = K.boot_ratio(diff[keep], preds["base"][keep], g)
        say(f"  {label:<22}{100 * diff[keep].sum() / preds['base'][keep].sum():7.3f}%  [{100 * lo:6.3f}, {100 * hi:6.3f}]")

    say("\n== I1119: the pair of calls and the read (first read or designed; sacks and scrambles count as no; screens left out) ==")
    nsc0 = (off["screen"] == 0)
    for name, nsc, cov in (("all calls (fit 2023, scored 2024)", nsc0 & lab, True), ("without coverage (scored 2023-2024)", nsc0, False)):
        say(f"\n######## {name}")
        read_tests(d, off, dfn, season, game, cells, nsc, cov)


def pair_detail(dd, yr, hit, o2, d2, se_, gm_, cl_):
    """Where the pair's part comes from, and whether it survives leaving out RPOs and counting throws only."""
    say("  Sensitivity of the pair's part (gain beyond the sum):")
    thr = dd["thrown"].to_numpy() & dd["read_thrown"].is_in(["1", "2", "CHK", "SD", "DES"]).fill_null(False).to_numpy()
    for label, m in (("no RPOs", o2["rpo"] == 0), ("labelled throws only (no sacks or scrambles)", thr)):
        cl2 = K.codes(cl_[m])
        y2 = hit[m] - (np.bincount(cl2, hit[m]) / np.maximum(np.bincount(cl2), 1))[cl2]
        o3, d3 = {k: v[m] for k, v in o2.items() if not (label == "no RPOs" and k == "rpo")}, {k: v[m] for k, v in d2.items()}
        g = gains(y2, o3, d3, se_[m], gm_[m], {"p": SETS["pairs beyond the sum"]})["p"]
        lo, hi = K.boot_ratio(g[1], g[2], K.codes(gm_[m][se_[m] > se_[m].min()]))
        say(f"    {label:<46}{g[0]:6.3f}% [{100 * lo:6.3f}, {100 * hi:6.3f}]")
    res = []
    for a, va in o2.items():
        for b, vb in d2.items():
            n = int(((va == 1) & (vb == 1)).sum())
            if n < 300:
                continue
            m = [yr[(va == i) & (vb == j)].mean() for i in (1, 0) for j in (1, 0)]
            res.append((m[0] - m[1] - m[2] + m[3], a, b, n))
    say("  The four largest pairings, share points beyond the two calls added (all seasons in this spec):")
    for v, a, b, n in sorted(res, key=lambda t: -abs(t[0]))[:4]:
        say(f"    {a} x {b}: {100 * v:+.1f} (n {n:,})")


def read_tests(d, off, dfn, season, game, cells, nsc, cov):
    dd = d.filter(pl.Series(nsc))
    hit = dd.select(c("read_thrown").is_in(["1", "DES"]) & c("thrown")).to_series().fill_null(False).cast(pl.Float64).to_numpy()
    se_, gm_, cl_ = season[nsc], game[nsc], cells[nsc]
    for s in np.unique(se_):
        say(f"  {s}: share to the first read or designed {100 * hit[se_ == s].mean():.1f}%")
    # Shares are compared within a season: each situation cell's season mean comes off (cells hold the season).
    yr = hit - (np.bincount(cl_, hit) / np.maximum(np.bincount(cl_), 1))[cl_]
    o2 = {k: v[nsc] for k, v in off.items() if k != "screen"}
    d2 = {k: v[nsc] for k, v in dfn.items() if cov or k not in NO_COVERAGE}
    real_d2, d2 = d2, shuffle_block(d2, cl_, np.random.default_rng(77))
    fake = o2["motion"] * d2["blitz"]
    say("  Planted check (share of motion-against-blitz dropbacks moved by the amount shown):")
    for size in (0.0, 0.05, 0.10, 0.20):
        g = gains(yr + size * fake, o2, d2, se_, gm_, {"p": SETS["pairs beyond the sum"]})["p"]
        lo, hi = K.boot_ratio(g[1], g[2], K.codes(gm_[se_ > se_.min()]))
        say(f"    {size:+.2f}: {g[0]:6.3f}% [{100 * lo:6.3f}, {100 * hi:6.3f}]")
    d2 = real_d2
    report("First read or designed", yr, o2, d2, se_, gm_, cl_)
    pair_detail(dd, yr, hit, o2, d2, se_, gm_, cl_)
    say("  Share points moved by each call (within season, down and distance):")
    for side, block in (("offense", o2), ("defense", d2)):
        for k, v in block.items():
            say(f"    {side:<8}{k:<16} {100 * (yr[v == 1].mean() - yr[v == 0].mean()):+.1f}")


if __name__ == "__main__":
    main()
