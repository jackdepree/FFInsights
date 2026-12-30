"""RULES.md "Where they disagree": who was nearer the next season when VOE and WAR differ most.
Descriptive, after the fact. `python .../disagree.py > .../disagree.txt` (after analyze.py)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

c = pl.col


def main() -> None:
    men, games = core.load()
    preds = pl.read_parquet(core.OUT / "preds.parquet")
    war = pl.read_parquet(core.reader.DATA / f"outputs/war/{core.WAR_RUN}/history.parquet", columns=["gsis_id", "season", "side", "group", "team", "plays", "forward_points"])
    # the secondary behind him: his team's DBs' saved WAR per snap that season
    db = war.filter((c("side") == "d") & (c("group") == "DB") & (c("plays") > 0))
    db = db.group_by("team", season=c("season").cast(pl.Int64)).agg(secondary=c("forward_points").sum() / c("plays").sum())
    teams = men.group_by("team", "season").agg(dropsum=c("snaps").sum())
    x = preds.join(men.select("gsis_id", "season", "sacks", "hs", "pfr", "hurries"), on=["gsis_id", "season"])
    x = x.join(db, on=["team", "season"], how="left").join(teams, on=["team", "season"])
    share = games.group_by("season", "team", "game_id").agg(n=c("snaps").max()).group_by("season", "team").agg(team_db=c("n").sum())
    x = x.join(share, on=["season", "team"], how="left")
    x = x.with_columns(
        sack_share=c("sacks") / c("hs"), hurry_share=c("hurries") / c("pfr"), snap_share=c("snaps") / c("team_db"),
        gap=c("zv") - c("zw"),
        err_v=(c("zv") * 0.45 - c("y")).abs(), err_w=(c("zw") * 0.45 - c("y")).abs(),
    ).with_columns(voe_nearer=(c("err_v") < c("err_w")))  # fmt: skip
    big = x.filter(c("gap").abs() >= x["gap"].abs().quantile(0.80))
    print(f"the fifth of rushers they differ most on: {big.height} of {x.height}; |zVOE - zWAR| >= {x['gap'].abs().quantile(0.80):.2f}")
    for name, d in (("VOE higher", big.filter(c("gap") > 0)), ("WAR higher", big.filter(c("gap") < 0))):
        print(f"\n## {name}: {d.height} men")
        print(f"  VOE's z nearer the next season in {d['voe_nearer'].mean():.0%}; mean next season {d['y'].mean():+.2f} (VOE said {d['zv'].mean():+.2f}, WAR {d['zw'].mean():+.2f}, bar {d['bar'].mean():+.2f})")
    print("\n## By trait, among the big disagreements (next season against each rating; correlation within the fifth)")
    for t in ("sack_share", "hurry_share", "snap_share", "secondary"):
        d = big.drop_nulls(t).filter(c(t).is_finite())
        med = d[t].median()
        for half, dd in (("high", d.filter(c(t) > med)), ("low", d.filter(c(t) <= med))):
            r = {m: np.corrcoef(dd[m], dd["y"])[0, 1] for m in ("zv", "zw", "bar")}
            print(f"  {t:11s} {half:4s} (n {dd.height}): VOE nearer {dd['voe_nearer'].mean():.0%}; r VOE {r['zv']:.2f}, WAR {r['zw']:.2f}, bar {r['bar']:.2f}")
    print("\n## What makes the gap (correlation of zVOE - zWAR with the man's season-S traits, all rated men)")
    for t in ("sack_share", "hurry_share", "snap_share", "secondary"):
        d = x.drop_nulls(t).filter(c(t).is_finite())
        print(f"  {t}: {np.corrcoef(d['gap'], d[t])[0, 1]:+.2f}")
    cols = ["name", "season", "grp", "team", "team1", "voe_rank", "war_rank", "bar_rank", "next_rank", "of", "sack_share", "snap_share"]
    ranked = x.with_columns(
        voe_rank=c("zv").rank("ordinal", descending=True).over("season", "grp"),
        war_rank=c("zw").rank("ordinal", descending=True).over("season", "grp"),
        bar_rank=c("bar").rank("ordinal", descending=True).over("season", "grp"),
        next_rank=c("y").rank("ordinal", descending=True).over("season", "grp"),
        of=pl.len().over("season", "grp"),
    )
    top = ranked.sort("gap", descending=True)
    print("\n## Named, the biggest gaps (rank 1 = best among that season's scored men in his group; S then S+1)")
    pl.Config.set_tbl_rows(40).set_tbl_cols(20).set_tbl_width_chars(200).set_float_precision(2)
    for name, d in (("VOE much higher", top.head(12)), ("WAR much higher", top.tail(12).reverse()), ("movers", ranked.filter(c("mover")).sort(c("gap").abs(), descending=True).head(14))):
        print(f"\n### {name}")
        for row in d.select(cols).iter_rows(named=True):
            print(f"  {row['name']} ({row['season']}, {row['grp']}, {row['team']}->{row['team1']}): VOE {row['voe_rank']}, WAR {row['war_rank']}, plain stats {row['bar_rank']} of {row['of']}; next season {row['next_rank']} (sack share {row['sack_share']:.2f}, snap share {row['snap_share']:.2f})")


if __name__ == "__main__":
    main()
