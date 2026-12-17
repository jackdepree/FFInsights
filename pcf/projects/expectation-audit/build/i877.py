"""I877: do a team's charted call rates from games already two weeks old stand in for this week's
calls? context-live's walk (2023-2024) with the situation, next-day fields, those plus lagged
rates, and the live calls. Survives (BUILD_BETS.md): lagged rates keep a third or more of the
calls' gain over the situation for time to throw or depth of target.

    python projects/expectation-audit/build/i877.py > projects/expectation-audit/build/i877.txt
"""

from __future__ import annotations

from datetime import timedelta

import polars as pl

from pcf.core.seal import seal

seal()

from pcf.experts.context_live import plays, run  # noqa: E402
from pcf.experts.context_live.outcomes import BY_NAME  # noqa: E402

c = pl.col
WINDOW = 6  # games
WAIT = timedelta(days=14)  # FTN's known-at
OFFENSE = ["is_play_action", "is_motion", "is_screen_pass"]
DEFENSE = ["n_defense_box", "n_blitzers", "n_pass_rushers"]
CHECK = ["time_to_throw_exp", "air_yards_exp", "pressure_prob", "completion_prob", "sack_prob"]


def lagged(data: pl.DataFrame) -> pl.DataFrame:
    """Each play's offense and defense call rates over their last `WINDOW` games that were already
    charted and published at its kickoff."""
    out = data
    for side, fields in (("posteam", OFFENSE), ("defteam", DEFENSE)):
        games = (
            data.group_by(c(side).alias("team"), "game_id")
            .agg(known=c("known_at").max(), *[c(x).sum().alias(f"s_{x}") for x in fields],
                 *[c(x).is_not_null().sum().alias(f"n_{x}") for x in fields])  # fmt: skip
            .sort("team", "known")
            .with_columns(
                c(f"{p}_{x}").rolling_sum(WINDOW, min_samples=1).over("team").alias(f"r{p}_{x}")
                for x in fields
                for p in ("s", "n")
            )
        )
        games = games.with_columns(
            (c(f"rs_{x}") / c(f"rn_{x}")).fill_nan(None).alias(f"lag_{x}") for x in fields
        ).select("team", "known", *[f"lag_{x}" for x in fields])
        # a game's own publication is 14 days after its kickoff, so its kickoff is known - 14 days
        rows = data.group_by(c(side).alias("team"), "game_id").agg(kick=c("known_at").max() - WAIT)
        got = rows.sort("kick").join_asof(
            games.sort("known"), left_on="kick", right_on="known", by="team", strategy="backward"
        )
        out = out.join(
            got.drop("kick", "known").rename({"team": side}), on=[side, "game_id"], how="left",
            maintain_order="left",
        )  # fmt: skip
    return out


def main() -> None:
    cols = [f"lag_{x}" for x in OFFENSE + DEFENSE]
    plays.FIELD_SETS["now"] = plays.SITUATION + ["shotgun", "no_huddle"]
    plays.FIELD_SETS["lag"] = plays.FIELD_SETS["now"] + cols
    sets = ("situation", "now", "lag", "live")
    rungs = [run.Rung("0-base", None, "base")] + [
        run.Rung(f"{f}-{m}", f, m) for f in sets for m in ("linear", "trees")
    ]
    data = lagged(run.load([2022, 2023, 2024]))
    share = data.filter(c("season") > 2022).select(c(cols).is_not_null().mean())
    print("share of 2023-2024 plays with lagged rates:", share.row(0, named=True))
    rows = []
    for name in CHECK:
        o = BY_NAME[name]
        frame, _ = run.walk(data, o, [2023, 2024], rungs)
        best = {
            f: min((f"{f}-linear", f"{f}-trees"), key=lambda r: frame[f"{r}:loss"].sum())
            for f in sets
        }
        loss = {f: frame[f"{best[f]}:loss"].sum() for f in sets}
        calls = loss["situation"] - loss["live"]
        row = {
            "outcome": name,
            "n": frame.height,
            "calls_gain_pct": 100 * calls / loss["situation"],
            "kept_now": (loss["situation"] - loss["now"]) / calls,
            "kept_lag": (loss["situation"] - loss["lag"]) / calls,
            "lag_beats_now": run.paired(frame, best["lag"], best["now"]).beats,
        }
        rows.append(row)
        print(row, flush=True)
    with pl.Config(tbl_rows=20, tbl_cols=10, float_precision=3):
        print(pl.DataFrame(rows))


if __name__ == "__main__":
    main()
