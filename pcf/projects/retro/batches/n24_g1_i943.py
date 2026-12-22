# ruff: noqa: E501
"""N24 g1, I943 (Sonnet's dream): a job value from the last third of last season. Test: retro/dreams13/sonnet.md as written
(VOE's roster-change test, shipped columns). Bets: N24_g1_bets.md. Run from pcf/: PYTHONPATH=src PCF_DATA_DIR=<main>/pcf/data"""
from __future__ import annotations

import numpy as np
import polars as pl

import n24_g1_common as K  # noqa: F401  (seal)
from n17_common import read_to_last
from pcf.experts.voe import data as D
from pcf.experts.voe import rct
from pcf.experts.voe import values as V

c = pl.col
out = K.Out("n24_g1_i943")
OFF, DEF = ["qb", "back", "receiver"], ["rush", "run_d"]
COLS = {"offense": OFF, "defense": DEF}
HALF_LIFE = 6.0
KEY = ["gsis_id", "season"]

d = D.load()
p = read_to_last(D.cache_dir() / "outcomes.parquet")
on = V.on_with_plays(p, d["on_field"])
info = V.player_info(on)
tr = rct.team_rates(p)
last_week = dict(p.group_by("season").agg(c("week").max()).iter_rows())

# ---- each job's raw (credited, chances) per player-week (offense on EPA; defense over its position group)
weekly = {j: [] for j in OFF + DEF}
for w in sorted(p["week"].unique().to_list()):
    pw, ow = p.filter(c("week") == w), on.filter(c("week") == w)
    for grp, jobs in ((False, OFF), (True, DEF)):
        t = V.job_tables(pw, ow, info, near=False, by_group=grp)
        for j in jobs:
            weekly[j].append(t[j].with_columns(week=pl.lit(int(w))))
weekly = {j: pl.concat(v).with_columns(c("season").cast(pl.Int32)) for j, v in weekly.items()}


def weights(kind: str) -> pl.DataFrame:
    """season, week, w: weights averaging 1 over a season's weeks."""
    rows = []
    for s, L in last_week.items():
        wk = np.arange(1, L + 1)
        if kind == "flat":
            w = np.ones(L)
        elif kind == "half-life 6":
            w = 0.5 ** ((L - wk) / HALF_LIFE)
        else:  # weeks 12 on
            w = (wk >= 12).astype(float)
        w = w / w.mean()
        rows += [(s, int(k), float(v)) for k, v in zip(wk, w, strict=True)]
    return pl.DataFrame(rows, schema=["season", "week", "w"], orient="row").with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def values(kind: str, tables=None, drop=None) -> dict[str, pl.DataFrame]:
    tables = tables or weekly
    wt = weights(kind)
    out_ = {}
    for j, t in tables.items():
        t = t.with_columns(c("week").cast(pl.Int32))
        if drop is not None:
            t = t.join(drop, on=[*KEY, "week"], how="anti")
        t = t.join(wt, on=["season", "week"]).group_by(KEY).agg(x=(c("x") * c("w")).sum(), n=(c("n") * c("w")).sum())
        out_[j] = V.value(t, V.K[j], j in OFF).select(*KEY, "v")
    return out_


def side_gains(vals, seasons=rct.TEST, others=False, truth=None):
    s = rct.sums_of(on, vals).with_columns(c("season").cast(pl.Int32))
    s = s.with_columns(pl.col(pl.Float64).fill_null(0.0))
    return {k: rct.gain(truth if truth is not None else tr, s, k, COLS[k], seasons=seasons, others=others) for k in COLS}


def both_diff(new, base, seed=K.SEED):
    """Mean of the two sides' gain differences (points of last season's error), teams resampled jointly."""
    rng = np.random.default_rng(seed)
    teams = np.unique(np.concatenate([new["offense"].teams, new["defense"].teams]))
    ix = {s: {k: np.flatnonzero(new[s].teams == k) for k in teams} for s in COLS}
    def diff(pick):
        v = []
        for s in COLS:
            i = np.concatenate([ix[s][k] for k in pick])
            v.append((base[s].se1[i].sum() - new[s].se1[i].sum()) / base[s].se0[i].sum())
        return float(np.mean(v))
    bs = [diff(teams[rng.integers(0, len(teams), len(teams))]) for _ in range(1000)]
    lo, hi = np.percentile(bs, [5, 95])
    return diff(teams), float(lo), float(hi)


def t3(x):
    return f"{100 * x[0]:+.2f} ({100 * x[1]:+.2f} to {100 * x[2]:+.2f})"


def seasons_diff(new, base):
    return {s: 100 * np.mean([new[k].by_season[s] - base[k].by_season[s] for k in COLS]) for s in new["offense"].by_season}


out("== N24 g1, I943: last season's job values weighted toward its end, on VOE's roster-change test (2019-2024)")
flat = side_gains(values("flat"))
flat_e = side_gains(values("flat"), seasons=rct.EARLIER, others=True)
for k, g in flat.items():
    out(f"  flat season sum (weekly tallies summed), {k}: gain over last season's rate {100 * g.gain:+.2f}% (F440's shipped: offense +11.85, defense +6.14); earlier {100 * flat_e[k].gain:+.2f}%")
res = {}
for kind in ("half-life 6", "weeks 12 on"):
    new = side_gains(values(kind))
    early = side_gains(values(kind), seasons=rct.EARLIER, others=True)
    out(f"\n== {kind} against the flat sum (points of last season's error)")
    for k in COLS:
        dv = rct.versus(new[k], flat[k])
        out(f"  {k}: {t3(dv)}; earlier 2017-18 {t3(rct.versus(early[k], flat_e[k]))}")
    bd = both_diff(new, flat)
    be = both_diff(early, flat_e)
    out(f"  both sides (mean): {t3(bd)}; by season {', '.join(f'{s} {v:+.2f}' for s, v in sorted(seasons_diff(new, flat).items()))}; earlier {t3(be)}")
    out.season(kind, seasons_diff(new, flat))
    res[kind] = (new, bd, be)

# the added third reading (bets file): week 18 dropped for every team, since which teams had nothing to play for is not rebuilt here
new18 = side_gains(values("half-life 6", {j: t.filter(c("week") < 18) for j, t in weekly.items()}))
flat18 = side_gains(values("flat", {j: t.filter(c("week") < 18) for j, t in weekly.items()}))
out(f"\n== week 18 dropped for every team (added reading): half-life 6 against flat, both sides {t3(both_diff(new18, flat18))}")

# ---- null: the same weights on a player's own weeks in shuffled order
out("\n-- 19 copies: week order shuffled inside each player-season")
cop = []
for i in range(K.COPIES):
    rng = np.random.default_rng(K.SEED + i)
    sh = {}
    for j, t in weekly.items():
        t = t.sort(*KEY, "week")
        order = np.lexsort((rng.random(t.height), t["season"].to_numpy(), t["gsis_id"].rank("dense").to_numpy()))
        sh[j] = t.with_columns(week=pl.Series(t["week"].to_numpy()[order]))
    cop.append(both_diff(side_gains(values("half-life 6", sh)), flat)[0])
out(f"  copies' gain over flat (both sides): best {100 * max(cop):+.2f}, mean {100 * np.mean(cop):+.2f}; real {100 * res['half-life 6'][1][0]:+.2f}")

# ---- planted: next season's rate gets +0.1 sd (of values) per player whose last six games beat his season
out("\n== W37 planted check: a fake +0.1 sd added to next season's rate for players whose last six weeks beat their season")
flags = []
for j in OFF + DEF:
    t = weekly[j].with_columns(L=c("season").replace_strict(last_week, return_dtype=pl.Int64))
    a = t.group_by(KEY).agg(all_=c("x").sum() / c("n").sum(), late=c("x").filter(c("week") > c("L") - 6).sum() / c("n").filter(c("week") > c("L") - 6).sum())
    flags.append(a.with_columns(job=pl.lit(j), flag=(c("late") > c("all_")).fill_null(False).cast(pl.Float64)))
flags = pl.concat(flags)
flat_vals = values("flat")
sds = {j: float(flat_vals[j]["v"].std()) for j in flat_vals}
fvals = {j: flags.filter(c("job") == j).select(*KEY, v=c("flag") * sds[j]) for j in OFF + DEF}
fs = rct.sums_of(on, fvals).with_columns(c("season").cast(pl.Int32)).with_columns(pl.col(pl.Float64).fill_null(0.0))
for amount, tag in ((0.1, "planted"), (0.0, "nothing planted")):
    tp = []
    for k in COLS:
        extra = fs.filter(c("side") == k).select("team", "season", "side", e=sum(c(j) for j in COLS[k]) * amount)
        tp.append(tr.filter(c("side") == k).join(extra, on=["team", "season", "side"], how="left").with_columns(rate=c("rate") + c("e").fill_null(0.0)).drop("e"))
    tp = pl.concat(tp)
    a = side_gains(flat_vals, truth=tp)
    b = side_gains(values("half-life 6"), truth=tp)
    oracle = side_gains({**flat_vals}, truth=tp)
    s = rct.sums_of(on, flat_vals).with_columns(c("season").cast(pl.Int32))
    s = s.join(fs.rename({j: f"f_{j}" for j in OFF + DEF}), on=["team", "season", "side"], how="left").with_columns(pl.col(pl.Float64).fill_null(0.0))
    o = {k: rct.gain(tp, s, k, COLS[k] + [f"f_{j}" for j in COLS[k]]) for k in COLS}
    out(f"  {tag}: half-life 6 over flat {t3(both_diff(b, a))}; the flag itself beside flat (what there is to find) {t3(both_diff(o, a))}")

bd, be = res["half-life 6"][1], res["half-life 6"][2]
ok = bd[0] >= 0.005 and bd[1] > 0 and bd[0] > max(cop) and be[2] > 0
out("\n== Verdict against the dream's pass rule (>= +0.5 points over flat, 90% above zero, beats shuffled week order, no reversal on 2017-18)")
out(f"  half-life 6, both sides: {t3(bd)}; copies' best {100 * max(cop):+.2f}; earlier {t3(be)} -> {'PASS' if ok else 'does not pass'}")
out.save()
