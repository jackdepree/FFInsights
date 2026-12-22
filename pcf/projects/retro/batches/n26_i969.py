# ruff: noqa: E501
"""N26, I969: a starting lineman leaving early as an update to second-half pressure. Only first-half plays say who left.
Rules: N26_bets.md. Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data python projects/retro/batches/n26_i969.py"""

from __future__ import annotations

import glob
import re

import numpy as np
import polars as pl

import n26_common as N  # noqa: F401  (seal)

c = pl.col
FIRST, TESTS, DRAWS, AWAY, BACK = 2016, list(range(2018, N.LAST + 1)), 2000, 5, 16
NOTE = re.compile(r"-([A-Z][A-Za-z]*\.[ ]?[A-Za-z'\-\. ]+?) was injured during the play")
out = N.Out("n26_i969")
out(f"== N26, I969. Started {N.now()}")
RAW = N.data_dir() / "raw" / "nflverse"


def read(table, season, cols):
    return pl.read_parquet(glob.glob(str(RAW / table / f"season={season}" / "*.parquet")), columns=cols)


rows, seen = [], {"games": 0, "no_five": 0}
for season in range(FIRST, N.LAST + 1):
    part = read("participation", season, ["nflverse_game_id", "play_id", "offense_players", "was_pressure"])
    pbp = read("pbp", season, ["game_id", "play_id", "qtr", "posteam", "defteam", "qb_dropback", "season_type", "play_type", "week", "desc"])
    pbp = pbp.filter(c("season_type") == "REG").join(part.with_columns(c("play_id").cast(pbp["play_id"].dtype)), left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "play_id"], how="left").sort("game_id", "play_id")
    ros = read("rosters", season, ["gsis_id", "position", "last_name"]).filter(c("position") == "OL")
    ol = {g: (ln or "").lower() for g, ln in ros.select("gsis_id", "last_name").iter_rows() if g}
    for (game, team), g in pbp.filter(c("posteam").is_not_null() & (c("posteam") != "")).group_by(["game_id", "posteam"], maintain_order=True):
        h1 = g.filter(c("qtr") <= 2)
        offense = h1.filter(c("play_type").is_in(["pass", "run"]) & (c("offense_players").str.len_chars() > 0))
        on = [set(s.split(";")) for s in offense["offense_players"]]
        starters = next((s & ol.keys() for s in on if len(s & ol.keys()) == 5), None)
        seen["games"] += 1
        if starters is None:
            seen["no_five"] += 1
        left = []
        for p in starters or ():
            last = max(i for i, s in enumerate(on) if p in s) if any(p in s for s in on) else -1
            if len(on) - 1 - last >= AWAY:
                left.append(p)
        noted = set()
        for desc in h1["desc"].drop_nulls():
            for m in NOTE.finditer(desc):
                token = m.group(1).split(".", 1)[1].strip().lower()
                noted |= {p for p in (starters or ()) if ol[p] and token.startswith(ol[p])}
        db = g.filter((c("qb_dropback") == 1) & c("was_pressure").is_not_null()).with_columns(p=c("was_pressure").cast(pl.Float64))
        a, b = db.filter(c("qtr") <= 2), db.filter((c("qtr") >= 3) & (c("qtr") <= 4))
        rows.append((season, int(g["week"][0]), game, team, g["defteam"].drop_nulls()[0], a.height, float(a["p"].sum()), b.height, float(b["p"].sum()),
                     len(left), len(noted), len(noted & set(left)), starters is not None))

t = pl.DataFrame(rows, schema=["season", "week", "game_id", "off", "def", "db1", "pr1", "db2", "pr2", "left", "noted", "both", "five"], orient="row").sort("season", "week", "game_id", "off")
out(f"  team-games {t.height:,} ({FIRST}-{N.LAST}); no first-half play with five listed linemen: {seen['no_five']}")

# ---- the league's rate from earlier weeks of the season (week 1: the season before; 2016 week 1: its own week)
wk = t.group_by("season", "week").agg(pr=(c("pr1") + c("pr2")).sum(), db=(c("db1") + c("db2")).sum()).sort("season", "week")
whole = {s: p / d for s, p, d in wk.group_by("season").agg(c("pr").sum(), c("db").sum()).iter_rows()}
lg = []
for s, w, _, _ in wk.iter_rows():
    e = wk.filter((c("season") == s) & (c("week") < w))
    lg.append((s, w, e["pr"].sum() / e["db"].sum() if e.height else whole.get(s - 1)))
lg = pl.DataFrame(lg, schema=["season", "week", "lg"], orient="row")
lg = lg.with_columns(c("lg").fill_null(float(wk.filter((c("season") == FIRST) & (c("week") == 1)).select(c("pr").sum() / c("db").sum()).item())))
t = t.join(lg, on=["season", "week"], how="left", maintain_order="left")
db1, db2, pr1, pr2, league = (t[k].to_numpy().astype(float) for k in ("db1", "db2", "pr1", "pr2", "lg"))
season, week = t["season"].to_numpy(), t["week"].to_numpy()


def earlier(unit):
    """The unit's pressure over league in its previous 16 games."""
    ex, n = pr1 + pr2 - league * (db1 + db2), db1 + db2
    res, past = np.zeros(len(unit)), {}
    for i, u in enumerate(unit):  # rows are in time order and a unit plays once a week
        h = past.setdefault(u, [])
        if h:
            res[i] = sum(x for x, _ in h[-BACK:]) / max(sum(d for _, d in h[-BACK:]), 1)
        h.append((ex[i], n[i]))
    return res


h1 = np.where(db1 > 0, pr1 / np.maximum(db1, 1) - league, 0.0)
X = np.column_stack([np.ones(t.height), h1, db1, earlier(t["off"].to_list()), earlier(t["def"].to_list())])
use = db2 >= 8
y = np.where(db2 > 0, pr2 / np.maximum(db2, 1) - league, 0.0)
left, noted = t["left"].to_numpy().astype(float), t["noted"].to_numpy().astype(float)
five = t["five"].to_numpy()
test = use & np.isin(season, TESTS)
block = t["game_id"].to_numpy()
out(f"  rows with 8+ second-half dropbacks {int(use.sum()):,}; of them with a starting lineman gone early {float((left[use] > 0).mean()):.3f} ({int(left[use].sum())} men), noted as injured {float((noted[use] > 0).mean()):.3f} ({int(noted[use].sum())} men)")
out(f"  of the men gone early, noted as injured in the first half: {int(t['both'].to_numpy()[use].sum())} of {int(left[use].sum())}")
out(f"  second-half pressure over league, mean: none gone {100 * np.average(y[use & (left == 0)], weights=db2[use & (left == 0)]):+.2f} points, one or more gone {100 * np.average(y[use & (left > 0)], weights=db2[use & (left > 0)]):+.2f}")


def walk(extra, target):
    pred, coef = np.full(t.height, np.nan), {}
    A = X if extra is None else np.column_stack([X, extra])
    for s in TESTS:
        tr, te = use & (season < s), use & (season == s)
        w = np.sqrt(db2[tr])
        b = np.linalg.lstsq(A[tr] * w[:, None], target[tr] * w, rcond=None)[0]
        pred[te], coef[s] = A[te] @ b, b[-1]
    return pred, coef


def score(extra, target=y, keep=None):
    a, coef = walk(extra, target)
    b, _ = walk(None, target)
    ea, eb = db2[test] * (a[test] - target[test]) ** 2, db2[test] * (b[test] - target[test]) ** 2
    _, inv = np.unique(block[test], return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    w = np.random.default_rng(N.SEED).multinomial(len(sa), np.full(len(sa), 1 / len(sa)), size=DRAWS)
    lo, hi = np.quantile(1 - (w @ sa) / (w @ sb), [0.05, 0.95])
    by = {int(s): float(1 - ea[season[test] == s].sum() / eb[season[test] == s].sum()) for s in TESTS}
    g = (float(1 - ea.sum() / eb.sum()), float(lo), float(hi), by)
    if keep:
        N.keep(out, keep, g)
    return g, coef


def moved(x, seed):
    rng, v = np.random.default_rng(seed), x.copy()
    for s in np.unique(season):
        ix = np.flatnonzero(use & (season == s))
        v[ix] = x[rng.permutation(ix)]
    return v


out("\n== the rule: the number of starting linemen gone early, added to the base (test 2018-2024)")
g, coef = score(left, keep="I969 gone early")
out(f"  squared error gain {N.txt(g)}; {N.seas(g[3])}")
out("  fitted points of pressure a man, by season: " + ", ".join(f"{s} {100 * v:+.2f}" for s, v in coef.items()))
copies = [score(moved(left, N.SEED + k))[0][0] for k in range(N.COPIES)]
pos = sum(v > 0 for v in g[3].values())
out(f"  19 copies: best {N.pct(max(copies))}, mean {N.pct(float(np.mean(copies)))}")
out(f"  RULE: gain>0 with interval>0: {g[0] > 0 and g[1] > 0}; above copies: {g[0] > max(copies)}; {pos} of 7 seasons positive (5 needed) -> {'PASS' if g[1] > 0 and g[0] > max(copies) and pos >= 5 else 'FAIL'}")

# the effect itself: all test-and-earlier rows, games resampled
ix_all = np.flatnonzero(use)
A = np.column_stack([X, left])
_, inv = np.unique(block[ix_all], return_inverse=True)
members = [ix_all[inv == k] for k in range(inv.max() + 1)]
rng, draws = np.random.default_rng(N.SEED), []
for _ in range(500):
    ix = np.concatenate([members[k] for k in rng.integers(0, len(members), len(members))])
    w = np.sqrt(db2[ix])
    draws.append(np.linalg.lstsq(A[ix] * w[:, None], y[ix] * w, rcond=None)[0][-1])
w = np.sqrt(db2[ix_all])
out(f"  reading: one fit on all seasons, points of second-half pressure a man gone: {100 * np.linalg.lstsq(A[ix_all] * w[:, None], y[ix_all] * w, rcond=None)[0][-1]:+.2f} (90% {100 * np.quantile(draws, 0.05):+.2f} to {100 * np.quantile(draws, 0.95):+.2f}; F900 found +0.83 a dressed lineman missing)")

out("\n== planted: points a man added to the second half of the flagged rows")
for pts in (0.83, 2, 4, 8, 12):
    g2, _ = score(left, y + pts / 100 * left)
    out(f"  +{pts} points: gain {N.txt(g2)}" + ("  <- found" if g2[1] > 0 else ""))

out("\n== reading: the play-by-play injury note in the first half (what a live feed would have)")
g3, coef3 = score(noted, keep="I969 noted")
out(f"  squared error gain {N.txt(g3)}; {N.seas(g3[3])}")
out("  fitted points of pressure a man, by season: " + ", ".join(f"{s} {100 * v:+.2f}" for s, v in coef3.items()))
out(f"\n== Finished {N.now()}")
out.save()
