# ruff: noqa: E501
"""voe, sixth look continued (2026-12-03): I450-I454 against I449 (2019-2024, the roster-change test).
Pass rules committed before the run (EXPLORATION.md, "I450-I454"). Discovery only; the 2025 vault not read.
Run from pcf/:  python projects/voe/explore/eleventh_look.py > projects/voe/explore/eleventh_look.txt 2> projects/voe/explore/eleventh_look.log
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

sys.path.insert(0, str(Path(__file__).parent))
import eighth_look as el  # noqa: E402
import first_look as fl  # noqa: E402
import seventh_look as sv  # noqa: E402
import sixth_look as sx  # noqa: E402

c = pl.col
TACK = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id"]
W3 = {0: 1.0, 1: 0.5, 2: 0.25}


def epa_xn(p, idcol, val):
    return p.drop_nulls(idcol).group_by(gsis_id=c(idcol), season=c("season")).agg(x=c(val).sum(), n=pl.len())


def credit(p, cols, w):
    parts = [p.select("season", gsis_id=c(k), cr=pl.lit(float(x))) for k, x in zip(cols, w, strict=True)]
    return pl.concat(parts).drop_nulls("gsis_id").group_by("gsis_id", "season").agg(cr=c("cr").sum())


def rate_xn(on, info, cr, play_type, by_group):
    snaps = on.filter((c("side") == "defense") & (c("play_type") == play_type)).group_by("gsis_id", "season").agg(n=pl.len())
    x = snaps.join(cr, on=["gsis_id", "season"], how="left").with_columns(c("cr").fill_null(0.0)).join(info.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left")
    keys = ["season", "group"] if by_group else ["season"]
    lg = x.group_by(keys).agg(lr=c("cr").sum() / c("n").sum())
    return x.join(lg, on=keys).select("gsis_id", "season", x=c("cr") - c("lr") * c("n"), n=c("n").cast(pl.Float64))


def value(t, k, pooled=False):
    if pooled:
        t = pl.concat([t.with_columns(season=c("season") + b, x=c("x") * w, n=c("n") * w) for b, w in W3.items()]).group_by("gsis_id", "season").agg(c("x").sum(), c("n").sum())
    return t.select("gsis_id", "season", v=c("x") / (c("n") + k))


def sums_of(on, vals: dict) -> pl.DataFrame:
    out = None
    for job, v in vals.items():
        rs = fl.roster_sum(on, v, "v").select("team", "season", "side", c("roster").alias(job))
        out = rs if out is None else out.join(rs, on=["team", "season", "side"], how="full", coalesce=True)
    return out


def outcomes_earlier(p: pl.DataFrame) -> pl.DataFrame:
    """sv.outcomes' smoothed EPA, fit on earlier seasons only; 2016 (nothing earlier here) left raw."""
    sm = p["epa"].to_numpy().copy()
    s = p["season"].to_numpy()
    for flag, parts in [(1.0, sv.PASS_P), (0.0, sv.RUN_P)]:
        m = (p["pass"] == flag).to_numpy()
        X = p.select(*parts, *fl.SIT).to_numpy()
        y = p["epa"].to_numpy()
        for t in np.unique(s):
            tr, te = m & (s < t), m & (s == t)
            if tr.sum() == 0:
                continue
            mod = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, max_leaf_nodes=31, min_samples_leaf=200, random_state=0)
            sm[te] = mod.fit(X[tr], y[tr]).predict(X[te])
    return p.with_columns(smoothed=pl.Series(sm))


def main() -> None:
    raw = fl.plays()
    tr = fl.team_rates(raw.filter(c("season").is_in(fl.SEASONS)))
    full = sv.outcomes(raw)
    ids = fl.part("play", "pbp", range(2016, 2025), ["game_id", "play_id", "xyac_mean_yardage", *el.IDS, *TACK]).with_columns(c("play_id").cast(pl.Int64))
    p = sv.resid_for(full.drop("resid"), "smoothed").join(ids, on=["game_id", "play_id"], how="left")
    on = fl.on_field(p)
    info = fl.player_info(on)
    pa, ru = p.filter(c("pass") == 1), p.filter(c("pass") == 0)

    T = {
        "qb": (epa_xn(pa, "passer_player_id", "resid"), 200), "back": (epa_xn(ru, "rusher_player_id", "resid"), 100),
        "receiver": (epa_xn(pa, "receiver_player_id", "resid"), 60),
        "rush": (rate_xn(on, info, credit(p, el.IDS[3:8], [1, 0.5, 0.5, 1, 1]), "pass", False), 300),
        "cover": (rate_xn(on, info, credit(p, el.IDS[8:11], [1, 1, 1]), "pass", False), 300),
        "run_d": (rate_xn(on, info, credit(p, el.IDS[11:13], [1, 1]), "run", False), 300),
    }
    pm = sx.arm(on, info, pooled=False, group_prior=False)
    base = sums_of(on, {j: value(t, k) for j, (t, k) in T.items()}).join(fl.roster_sum(on, pm, "pm").select("team", "season", "side", pm=c("roster")), on=["team", "season", "side"], how="full", coalesce=True)
    OFF, DEF = [*el.OFF, "pm"], el.DEF

    def run(label, sums, cols):
        print(f"== {label} ==")
        g = el.travel_multi(tr, sums, cols)
        m = (g["offense"] + g["defense"]) / 2
        print(f"  mean {100 * m:+.2f}%")
        return g, m

    ref, mref = run("I449 (reference)", base, {"offense": OFF, "defense": DEF})

    # I450: pooled job values
    pooled = sums_of(on, {j: value(t, k, pooled=True) for j, (t, k) in T.items()}).join(base.select("team", "season", "side", "pm"), on=["team", "season", "side"], how="full", coalesce=True)
    _, m = run("I450 (job values pooled over three seasons)", pooled, {"offense": OFF, "defense": DEF})
    print(f"  I450: mean {100 * (m - mref):+.2f} points (pass +1)")

    # I451: stuffs beside tackles for loss
    stuffs = ru.filter(c("yards_gained") <= 0)
    st = rate_xn(on, info, credit(stuffs, TACK, [1, 1, 0.5, 0.5]), "run", False)
    s451 = base.join(sums_of(on, {"stuff": value(st, 300)}), on=["team", "season", "side"], how="full", coalesce=True)
    g, _ = run("I451 (stuffs beside tackles for loss)", s451, {"offense": OFF, "defense": [*DEF, "stuff"]})
    print(f"  I451: defense {100 * (g['defense'] - ref['defense']):+.2f} points (pass +1)")

    # I452: offense's jobs nearer the job
    pa2 = pa.with_columns(yacoe=pl.when(c("complete_pass") == 1).then(c("yards_after_catch") - c("xyac_mean_yardage")).otherwise(0.0).fill_null(0.0))
    ru2 = ru.with_columns(db=c("ydstogo").clip(1, 15) // 3, fb=c("yardline_100") // 20)
    ru2 = ru2.with_columns(yoe=c("yards_gained") - c("yards_gained").mean().over("season", "down", "db", "fb"))
    near = sums_of(on, {"qb": value(epa_xn(pa, "passer_player_id", "cpoe_"), 200), "receiver": value(epa_xn(pa2, "receiver_player_id", "yacoe"), 60),
                        "back": value(epa_xn(ru2, "rusher_player_id", "yoe"), 100)})
    s452 = base.drop(el.OFF).join(near, on=["team", "season", "side"], how="full", coalesce=True)
    g, _ = run("I452 (offense's jobs nearer the job)", s452, {"offense": OFF, "defense": DEF})
    print(f"  I452: offense {100 * (g['offense'] - ref['offense']):+.2f} points (pass +1)")

    # I454: defensive rates over the player's position group's rate
    grp = sums_of(on, {"rush": value(rate_xn(on, info, credit(p, el.IDS[3:8], [1, 0.5, 0.5, 1, 1]), "pass", True), 300),
                       "cover": value(rate_xn(on, info, credit(p, el.IDS[8:11], [1, 1, 1]), "pass", True), 300),
                       "run_d": value(rate_xn(on, info, credit(p, el.IDS[11:13], [1, 1]), "run", True), 300)})
    s454 = base.drop(DEF).join(grp, on=["team", "season", "side"], how="full", coalesce=True)
    g, _ = run("I454 (defense over the position group's rate)", s454, {"offense": OFF, "defense": DEF})
    print(f"  I454: defense {100 * (g['defense'] - ref['defense']):+.2f} points (pass +1)")

    # I453: smoothing fit on earlier seasons only, plus-minus alone (H178's frame)
    pe = sv.resid_for(outcomes_earlier(full).drop("resid"), "smoothed")
    one = fl.on_field(pe)
    v = sx.arm(one, fl.player_info(one), pooled=False, group_prior=False)
    print("== I453 (smoothing fit on earlier seasons only; plus-minus alone) ==")
    g = fl.travel(tr, fl.roster_sum(one, v, "pm"), "I453")
    m = (g["offense"] + g["defense"]) / 2
    print(f"  I453: mean {100 * m:+.2f}% against raw EPA plus-minus's +1.10% and smoothed (other seasons) +2.29% (pass: above +1.10%)")


if __name__ == "__main__":
    main()
