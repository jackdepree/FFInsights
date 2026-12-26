# ruff: noqa: E501
"""H329 and H331: bad running teams that added good linemen. The smallest visible change is worked out first, and
no gap is read if it is above 0.20 yards a carry (RP_rules.md)."""

from __future__ import annotations

import numpy as np
import polars as pl
from rp_common import LAST, OL, RAW, c, franchise, raw, say
from rp_lineman import PEOPLE, cap_share, snaps, ybc_games

BOUND = 0.20


def week_one(season: int) -> pl.DataFrame:
    w = raw("weekly_rosters", season, ["gsis_id", "team", "week", "game_type", "position"]).filter(
        c("game_type") == "REG"
    )
    return w.filter(c("week") == w["week"].min()).with_columns(franchise("team"))


def build() -> pl.DataFrame:
    s = snaps()
    games = ybc_games()
    season_of = s.select("game_id", "season").unique(maintain_order=True)
    team = (
        games.join(season_of, on="game_id")
        .group_by("team", "season")
        .agg(ybc=c("ybc").sum(), n=c("carries").sum())
        .with_columns(ybc=c("ybc") / c("n"))
    )
    team = team.with_columns(
        rank=c("ybc").rank("ordinal").over("season"),
        top_half=c("ybc").rank("ordinal").over("season") > 16,
    )
    # proven: 8+ games at half the offense or more for one team in a season
    started = (
        s.filter(c("position").is_in(OL) & (c("offense_pct") >= 0.5) & c("gsis_id").is_not_null())
        .group_by("gsis_id", "season", "team")
        .agg(g=pl.len())
        .filter(c("g") >= 8)
    )
    pick = (
        PEOPLE.select("gsis_id", pick=c("draft_pick").cast(pl.Float64))
        .drop_nulls("gsis_id")
        .unique("gsis_id", maintain_order=True)
    )
    rows = []
    bad = team.filter((c("rank") <= 11) & (c("season") < LAST))
    for season in sorted(bad["season"].unique()):
        after = season + 1
        now = week_one(after)
        had = (
            pl.concat(
                [
                    raw("weekly_rosters", season, ["gsis_id", "team"]).with_columns(
                        franchise("team")
                    ),
                    s.filter(c("season") == season).select("gsis_id", "team"),
                ],
                how="vertical_relaxed",
            )
            .drop_nulls()
            .unique(maintain_order=True)
        )
        proven = started.filter(c("season").is_in([season, season - 1]))
        caps = cap_share(
            proven.select("gsis_id")
            .unique(maintain_order=True)
            .with_columns(season=pl.lit(after, pl.Int32))
        )
        median_cap = float(caps["cap"].median())
        # the season the claim of "proven" rests on: his latest qualifying one, the most games
        last = (
            proven.sort("gsis_id", "season", "g", "team")
            .group_by("gsis_id", maintain_order=True)
            .last()
        )
        for t in bad.filter(c("season") == season)["team"]:
            line = (
                now.filter((c("team") == t) & c("position").is_in(OL + ["OL"]))
                .select("gsis_id")
                .drop_nulls()
            )
            old = had.filter(c("team") == t)["gsis_id"]
            added = (
                line.filter(~c("gsis_id").is_in(old.implode()))
                .join(last, on="gsis_id", how="inner")
                .filter(c("team") != t)
            )
            added = added.join(caps.select("gsis_id", "cap"), on="gsis_id", how="left").join(
                pick, on="gsis_id", how="left"
            )
            added = added.join(
                team.select("team", "season", "top_half"), on=["team", "season"], how="left"
            )
            good = added.filter(
                (c("cap") >= median_cap).cast(pl.Int8)
                + (c("pick").fill_null(999) <= 32).cast(pl.Int8)
                + c("top_half").fill_null(False).cast(pl.Int8)
                >= 2
            )
            a = team.filter((c("team") == t) & (c("season") == season))["ybc"][0]
            b = team.filter((c("team") == t) & (c("season") == after))["ybc"][0]
            rows.append((t, season, a, b - a, added.height, good.height))
    return pl.DataFrame(
        rows, schema=["team", "season", "level", "change", "proven", "good"], orient="row"
    )


def smallest(t: pl.DataFrame, first: pl.Expr, second: pl.Expr) -> tuple[int, int, float, float]:
    """The smallest gap the comparison could see: residual spread about level and season, pooled, and the
    group sizes. No gap is computed."""
    seasons = sorted(t["season"].unique())
    X = np.column_stack(
        [t["level"].to_numpy()] + [(t["season"].to_numpy() == s).astype(float) for s in seasons]
    )
    y = t["change"].to_numpy()
    res = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
    sd = float(np.sqrt((res**2).sum() / (len(y) - X.shape[1])))
    n1, n0 = t.filter(first).height, t.filter(second).height
    se = sd * np.sqrt(1 / n1 + 1 / n0) if n1 and n0 else float("inf")
    return n1, n0, sd, 2.49 * se


def main() -> None:
    assert RAW
    t = build()
    say(
        "bad running team-seasons:",
        t.height,
        "seasons",
        sorted(t["season"].unique()),
        "-> the season after",
    )
    say(
        "  good proven linemen added (count: teams):",
        dict(t.group_by("good").len().sort("good").iter_rows()),
    )
    say("  any proven linemen added:", dict(t.group_by("proven").len().sort("proven").iter_rows()))
    for label, a, b in [
        ("H329 one or more good against none", c("good") >= 1, c("good") == 0),
        ("H331 two or more good against exactly one", c("good") >= 2, c("good") == 1),
        ("(reading) H329 with any proven lineman", c("proven") >= 1, c("proven") == 0),
        ("(reading) H331 with any proven lineman", c("proven") >= 2, c("proven") == 1),
    ]:
        n1, n0, sd, mde = smallest(t, a, b)
        say(
            f"  {label}: groups {n1} and {n0}; spread of changes {sd:.3f}; smallest visible gap {mde:.3f} yards a carry (bound {BOUND}) -> {'CAN see' if mde <= BOUND else 'CANNOT see: stop, no gap read'}"
        )


if __name__ == "__main__":
    main()
