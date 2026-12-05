# ruff: noqa: E501
"""Night batch N5, team ratings: I227, the opponent in every next-game player forecast.

The idea (IDEAS.md I227): qb-talent's next-game gain came mostly from the opponent's allowed rate.
Do the same for receivers and backs: the next opponent's shrunk allowed yards a target (receiving)
and yards a carry (rushing). Seasons stop at 2024.

Odds (early December, before any test): 40% it counts on at least one of the receiving and rushing
boards; about +0.3% (80% between -0.1% and +1.5%).

For each defense and each week W: its allowed yards a target (and yards a carry) over all its games
this season before week W, shrunk toward the league's rate with weight n / (n + 300) for targets and
n / (n + 200) for carries (n = plays seen). Week 1: the league rate. Join to each board row the rate
of the opponent in that row's game: opp_ypt for receiving, opp_ypc for rushing. Score with
`Y.score_input(board, frame, "opp_ypt", copies=19)` (and "opp_ypc" on rushing), as in the template.
Print the gain, its 90% interval, copies_max and counts. Gains per season the same way as the
template; save as the `_seasons.csv`.

Pass rule (written before the run, the yardstick's own): PASS on a board if counts is true (the 90%
interval is above 0 and the gain beats all 19 copies).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n5_i227_opponent.py | Out-File -Encoding utf8 projects/retro/batches/n5_i227_opponent.txt
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.data.tables.store import load

c = pl.col
HERE = Path(__file__).parent
KEYS = ["gsis_id", "game_id"]
T_K, C_K = 300.0, 200.0


def plays(seasons: list[int]) -> pl.DataFrame:
    """Pass targets and rushes with their yards and the defending team."""
    p = load("play", parts=["pbp"], seasons=seasons)
    p = p.filter(c("season_type") == "REG")
    tgt = (
        p.filter(c("pass_attempt") == 1)
        .select("game_id", "season", "week", "defteam",
                yards=c("receiving_yards").cast(pl.Float64))
        .with_columns(kind=pl.lit("tgt"))
    )
    rush = (
        p.filter(c("rush_attempt") == 1)
        .select("game_id", "season", "week", "defteam",
                yards=c("rushing_yards").cast(pl.Float64))
        .with_columns(kind=pl.lit("rush"))
    )
    return pl.concat([tgt, rush]).filter(c("yards").is_not_null())


def allowed_rates(seasons: list[int]) -> pl.DataFrame:
    """Each defense-week: shrunk allowed yards a target and yards a carry."""
    p = plays(seasons)
    sched = load("game", parts=["schedule"], seasons=seasons).select(
        "game_id", "season", "week").unique()
    g = p.join(sched.select("game_id", "season", "week"), on=["game_id"], how="inner",
               suffix="_sched")
    wk = g.group_by("defteam", "season", "week").agg(
        ty=c("yards").filter(c("kind") == "tgt"),
        cy=c("yards").filter(c("kind") == "rush"),
    )
    league = g.group_by("season").agg(
        league_ypt=c("yards").filter(c("kind") == "tgt").mean(),
        league_ypc=c("yards").filter(c("kind") == "rush").mean(),
    )
    wk = wk.sort("defteam", "season", "week").join(league, on="season", how="left")
    wk = wk.with_columns(
        tn=c("ty").list.len().cum_sum().over("defteam", "season") - c("ty").list.len(),
        ts=c("ty").list.sum().cum_sum().over("defteam", "season") - c("ty").list.sum(),
        cn=c("cy").list.len().cum_sum().over("defteam", "season") - c("cy").list.len(),
        cs=c("cy").list.sum().cum_sum().over("defteam", "season") - c("cy").list.sum(),
    )
    return wk.select(
        "defteam", "season", "week", "league_ypt", "league_ypc", "tn", "ts", "cn", "cs",
    ).with_columns(
        ypt=(c("ts") + T_K * c("league_ypt")) / (c("tn") + T_K),
        ypc=(c("cs") + C_K * c("league_ypc")) / (c("cn") + C_K),
    ).select("defteam", "season", "week", "ypt", "ypc")


def pct(x: float) -> str:
    return f"{100 * x:+.3f}%"


def main() -> None:
    bh = load("game", parts=["schedule"], seasons=list(range(2016, 2024 + 1)))
    bh = bh.select("game_id", "home_team", "away_team").unique()
    rates = allowed_rates(list(range(2016, 2024 + 1)))
    print(f"defense-weeks: {rates.height:,}", flush=True)
    out = []
    for target, col in (("receiving", "opp_ypt"), ("rushing", "opp_ypc")):
        board = Y.load_board(target, "next")
        feats = board.features.select(*KEYS, "season", "week", "team").unique()
        feats = feats.join(bh, on="game_id", how="left")
        feats = feats.with_columns(
            opp=pl.when(c("team") == c("home_team")).then(c("away_team"))
            .otherwise(c("home_team"))
        )
        rcol = "ypt" if col == "opp_ypt" else "ypc"
        feats = feats.join(
            rates.select("defteam", "season", "week", rcol),
            left_on=["opp", "season", "week"],
            right_on=["defteam", "season", "week"], how="left",
        ).with_columns(c(rcol).alias(col))
        frame = board.features.select(KEYS).unique().join(
            feats.select(*KEYS, col), on=KEYS, how="left")
        med = float(frame[col].median())
        print(f"\n== {target}, next: rows {frame.height:,}; {col} mean "
              f"{frame[col].mean():+.4f}, median {med:+.4f}, "
              f"nulls {frame[col].null_count()}", flush=True)
        r = Y.score_input(board, frame, col, fill=med, copies=19)
        print(f"  2016-2024: rows {r['rows']:,}: gain {pct(r['alone'])} "
              f"({pct(r['alone_lo'])} to {pct(r['alone_hi'])}); range score "
              f"{pct(r['range_alone'])} ({pct(r['range_lo'])} to {pct(r['range_hi'])}); "
              f"copies' max {pct(r['copies_max'])}; "
              f"counts {'yes' if r['counts'] else 'no'}", flush=True)
        out.append({"target": target, "window": "2016-2024",
                    **{k: r[k] for k in ("alone", "alone_lo", "alone_hi",
                                         "range_alone", "rows")},
                    "copies_max": r["copies_max"], "counts": r["counts"]})
        for s in range(2019, 2024 + 1):
            rows = board.features.filter(c("season") == s).select(KEYS)
            rs = Y.score_input(board, frame, col, fill=med, rows=rows)
            out.append({"target": target, "window": str(s),
                        **{k: rs[k] for k in ("alone", "alone_lo", "alone_hi",
                                              "range_alone", "rows")},
                        "copies_max": None, "counts": None})
            print(f"  {s}: gain {pct(rs['alone'])} ({pct(rs['alone_lo'])} to "
                  f"{pct(rs['alone_hi'])}); {rs['rows']:,} rows", flush=True)
    pl.DataFrame(out).write_csv(HERE / "n5_i227_opponent_seasons.csv")


if __name__ == "__main__":
    _t0 = datetime.now(UTC)
    main()
    print(f"elapsed {(datetime.now(UTC) - _t0).total_seconds():.0f}s", flush=True)
