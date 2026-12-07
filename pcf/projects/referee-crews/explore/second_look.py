# ruff: noqa: E501
"""referee-crews, second look (2026-12-07): reactions within a game. H183 (two DPIs push a defense toward zone), I593 (each DPI
moves it), H184 (a QB throws faster after a roughing call). Way 1 (after against before, minus the same change in games
without the call) and way 3's placebos (the same test on a call that shouldn't matter).
Each play's zone and time to throw are first taken against its situation, by a model fit on earlier seasons only (W27).
Pass rules: BRIEF.md (committed ffefd37, before any run). Discovery only; the 2025 vault is never read.
Run from pcf/:  python projects/referee-crews/explore/second_look.py > projects/referee-crews/explore/second_look.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

sys.path.insert(0, str(Path(__file__).parent))
import common as cm  # noqa: E402

c = pl.col
SIT = ["qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential", "down", "ydstogo", "yardline_100"]


def participation(seasons) -> pl.DataFrame:
    parts = []
    for s in seasons:
        for f in (cm.DATA / "participation").rglob(f"*{s}*.parquet"):
            d = pl.read_parquet(f, columns=["nflverse_game_id", "play_id", "time_to_throw", "defense_man_zone_type"])
            parts.append(d.rename({"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pl.Float64)))
    return pl.concat(parts, how="vertical_relaxed").unique(["game_id", "play_id"])


def resid_earlier(d: pl.DataFrame, y: str, classify: bool, first: int) -> pl.DataFrame:
    """y minus its expectation from the situation, fit on earlier seasons only; seasons before `first` are dropped."""
    X, yy, s = d.select(SIT).to_numpy().astype(float), d[y].to_numpy().astype(float), d["season"].to_numpy()
    out = np.full(len(yy), np.nan)
    for t in sorted(set(s)):
        if t < first:
            continue
        tr, te = s < t, s == t
        if classify:
            m = HistGradientBoostingClassifier(max_iter=150, learning_rate=0.08, min_samples_leaf=200, random_state=0).fit(X[tr], yy[tr])
            out[te] = yy[te] - m.predict_proba(X[te])[:, 1]
        else:
            m = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.08, min_samples_leaf=200, random_state=0).fit(X[tr], yy[tr])
            out[te] = yy[te] - m.predict(X[te])
    return d.with_columns(r=pl.Series(out)).drop_nulls("r").filter(c("r").is_not_nan())


def event_test(plays: pl.DataFrame, unit: str, ev: pl.Expr, need: int, label: str) -> None:
    """plays: one row per outcome play (with `r`, the situation residual), and every play of the unit's games marked by `ev`
    (1 on a flag of the kind). A unit-game is treated once `need` such flags have come; its after-minus-before is compared to
    the same split in untreated unit-games, at split times drawn from the treated ones'."""
    p = plays.sort("game_id", "play_id").with_columns(cnt=c("ev").cum_sum().over("game_id", unit) - c("ev"))  # flags before this play
    p = p.with_columns(post=(c("cnt") >= need).cast(pl.Int32))
    treated = p.group_by("game_id", unit).agg(t=c("post").max()).filter(c("t") == 1).select("game_id", unit)
    tr = p.join(treated, on=["game_id", unit])
    # the moment each treated unit-game crossed: the first post play's game seconds left
    cross = tr.filter(c("post") == 1).group_by("game_id", unit).agg(T=c("game_seconds_remaining").max())
    tg = tr.filter(c("is_out") == 1).group_by("game_id", unit, "post").agg(m=c("r").mean(), n=pl.len()).pivot(on="post", index=["game_id", unit], values="m").drop_nulls()
    tg = tg.with_columns(d=c("1") - c("0"))
    ctrl_units = p.group_by("game_id", unit).agg(t=c("post").max()).filter(c("t") == 0).select("game_id", unit)
    Ts = cross["T"].to_numpy()
    rng = np.random.default_rng(1)
    cu = ctrl_units.with_columns(T=pl.Series(rng.choice(Ts, ctrl_units.height)))
    cp = p.join(cu, on=["game_id", unit]).filter(c("is_out") == 1).with_columns(post=(c("game_seconds_remaining") < c("T")).cast(pl.Int32))
    cg = cp.group_by("game_id", unit, "post").agg(m=c("r").mean()).pivot(on="post", index=["game_id", unit], values="m").drop_nulls().with_columns(d=c("1") - c("0"))
    dt, dc = tg["d"].to_numpy(), cg["d"].to_numpy()
    # bootstrap: resample treated and control unit-games apart
    rng2 = np.random.default_rng(2)
    bs = [rng2.choice(dt, len(dt)).mean() - rng2.choice(dc, len(dc)).mean() for _ in range(2000)]
    lo, hi = np.percentile(bs, [5, 95])
    print(f"  {label}: treated unit-games {len(dt):,} (after minus before {dt.mean():+.4f}); untreated {len(dc):,} ({dc.mean():+.4f}); difference {dt.mean() - dc.mean():+.4f} (90% {lo:+.4f} to {hi:+.4f})")


def dose(plays: pl.DataFrame, unit: str, label: str) -> None:
    """I593: within each unit-game, the outcome's residual against the number of such flags so far (both demeaned in the game)."""
    p = plays.sort("game_id", "play_id").with_columns(cnt=(c("ev").cum_sum().over("game_id", unit) - c("ev")).clip(0, 3))
    p = p.filter(c("is_out") == 1).with_columns(rd=c("r") - c("r").mean().over("game_id", unit), cd=c("cnt") - c("cnt").mean().over("game_id", unit))
    g = p["game_id"].to_numpy()
    rd, cd = p["rd"].to_numpy(), p["cd"].to_numpy()
    t = cm.boot(lambda ix: float((rd[ix] * cd[ix]).sum() / (cd[ix] ** 2).sum()), g, n=500)
    print(f"  {label}: each flag so far moves it {cm.fmt(t, d=4)} (plays {len(rd):,})")


def main() -> None:
    p = cm.plays().filter(c("season_type") == "REG")
    p = p.with_columns(c("play_id").cast(pl.Float64))
    part = participation(range(2016, 2025))
    p = p.join(part, on=["game_id", "play_id"], how="left")

    # ---- H183 and I593: the defense's zone rate on its later dropbacks
    print("== H183 / I593: COVERAGE AFTER PASS INTERFERENCE (man or zone: participation, 2018-2024; tested 2019-2024, fit on earlier seasons) ==")
    db = p.filter((c("qb_dropback") == 1) & c("defense_man_zone_type").is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]) & (c("season") >= 2018))
    db = db.with_columns(zone=(c("defense_man_zone_type") == "ZONE_COVERAGE").cast(pl.Float64)).drop_nulls(SIT)
    print(f"  dropbacks with man or zone {db.height:,}; zone share {db['zone'].mean():.3f}")
    dbr = resid_earlier(db, "zone", True, 2019).select("game_id", "play_id", "r")
    # every play of the defense's games, so flags on non-dropback plays count too
    allp = p.filter(c("season") >= 2019).drop_nulls("defteam").select("game_id", "play_id", "defteam", "posteam", "game_seconds_remaining", "penalty_team", "penalty_type", "penalty")
    allp = allp.join(dbr, on=["game_id", "play_id"], how="left").with_columns(is_out=c("r").is_not_null().cast(pl.Int32))
    on_def = (c("penalty") == 1) & (c("penalty_team") == c("defteam"))
    for kind, lab in [("Defensive Pass Interference", "H183: 2nd DPI"), ("Defensive Holding", "placebo: 2nd defensive holding"),
                      ("Defensive Offside", "placebo: 2nd defensive offside")]:  # fmt: skip
        x = allp.with_columns(ev=(on_def & (c("penalty_type") == kind)).fill_null(False).cast(pl.Int32))
        event_test(x, "defteam", c("ev"), 2, f"{lab} -> zone (share points)")
    for kind, lab in [("Defensive Pass Interference", "I593: each DPI so far -> zone"), ("Defensive Holding", "placebo: each defensive holding -> zone")]:
        x = allp.with_columns(ev=(on_def & (c("penalty_type") == kind)).fill_null(False).cast(pl.Int32))
        dose(x, "defteam", lab)
    x = allp.with_columns(ev=(on_def & (c("penalty_type") == "Defensive Pass Interference")).fill_null(False).cast(pl.Int32))
    event_test(x, "defteam", c("ev"), 1, "side: 1st DPI -> zone (share points)")

    # ---- H184: time to throw after roughing the passer
    print("\n== H184: TIME TO THROW AFTER ROUGHING THE PASSER (participation, 2016-2024; tested 2017-2024, fit on earlier seasons) ==")
    tt = p.filter((c("qb_dropback") == 1) & c("time_to_throw").is_not_null() & (c("time_to_throw") > 0) & (c("time_to_throw") < 10)).drop_nulls(SIT)
    print(f"  dropbacks with a time to throw {tt.height:,}; mean {tt['time_to_throw'].mean():.2f} s")
    ttr = resid_earlier(tt, "time_to_throw", False, 2017).select("game_id", "play_id", "r")
    allq = p.filter(c("season") >= 2017).drop_nulls("posteam").select("game_id", "play_id", "defteam", "posteam", "game_seconds_remaining", "penalty_team", "penalty_type", "penalty")
    allq = allq.join(ttr, on=["game_id", "play_id"], how="left").with_columns(is_out=c("r").is_not_null().cast(pl.Int32))
    on_d = (c("penalty") == 1) & (c("penalty_team") == c("defteam"))
    for kind, lab in [("Roughing the Passer", "H184: roughing the passer"), ("Defensive Offside", "placebo: defensive offside"),
                      ("Defensive Holding", "placebo: defensive holding")]:  # fmt: skip
        x = allq.with_columns(ev=(on_d & (c("penalty_type") == kind)).fill_null(False).cast(pl.Int32))
        event_test(x, "posteam", c("ev"), 1, f"{lab} -> time to throw (s)")


if __name__ == "__main__":
    main()
