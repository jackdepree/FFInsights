# ruff: noqa: E501
"""The tables for the two H384 cards (rushers on leading teams). Forecasts only: nothing is scored
and no link between leading and snaps is printed.

    PCF_DATA_DIR=<data> PYTHONPATH=src python -X utf8 projects/autopilot/rushers.py

Edge and interior men (that season's roster), 2016-2024. A pass-rush snap is a dropback he was on
the field for (a blitz or a drop into coverage isn't told apart).

(a) `rusher-snaps`: pass-rush snaps a game, forecast from his last season's (`ref`) and from that
plus the share of his team's defensive plays spent ahead by two scores (9+) (`new`). The share is
of the same season, so this says what goes together, not what causes it. `copy_*` hand the share to
another team of the season.
(b) `rusher-next`: next season's WAR, forecast from this season's (`ref`) and from this season's
with his snaps set to an even game script (`new`): value x (1 - p(1 - even/script)), p his dropback
share of snaps, `even` the league's dropback rate within 7 points, `script` the league rate at the
score and quarter of each of his team's defensive plays. `copy_*` hand the factor to another man of
the season and group.
Both are fitted on earlier seasons only, edge and interior apart."""

from datetime import UTC, datetime

import numpy as np
import polars as pl
from tables import save

from pcf.config import get_config

c = pl.col
PLAYS = "outputs/autopilot/tables/plays/9524a1ae5f273a34/table.parquet"
MEN = "outputs/autopilot/tables/men/3edeb429baf24816/table.parquet"
RUN = "512204a58412447b8007a66f7612737f"  # WAR version 6's history: version 7 ships its rates
GROUPS = ["edge", "interior"]
COPIES = 19
LEAD = 9  # points: two scores
MIN_PREV_SNAPS = 100  # pass-rush snaps the season before, (a)
MIN_PLAYS = 200  # snaps, (b)


def stamps(d: pl.DataFrame) -> pl.DataFrame:
    """Known in the March after the row's season; the forecast is for the next September."""
    return d.with_columns(
        as_of=pl.datetime(c("season") + 1, 3, 1, time_zone="UTC"),
        kickoff=pl.datetime(c("season") + 1, 9, 1, time_zone="UTC"),
    )


def teams_and_men(plays: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(season, team: lead share and script factor's parts), (season, gsis_id: snaps and team)."""
    p = plays.filter(c("dropback") | c("rush")).with_columns(
        diff=(c("score") * 10).round().cast(pl.Int64),  # the offense's lead
        quarter=(5 - c("clock").ceil()).clip(1, 4).cast(pl.Int64),  # clock: quarters left
    )
    p = p.with_columns(state=c("diff").cut([-17, -9, -1, 0, 8, 16]).cast(pl.String))
    rate = p.group_by("season", "state", "quarter").agg(state_rate=c("dropback").cast(pl.Float64).mean())
    even = p.filter(c("diff").abs() <= 7).group_by("season").agg(even_rate=c("dropback").cast(pl.Float64).mean())
    p = p.join(rate, on=["season", "state", "quarter"], how="left")
    team = p.group_by("season", team="defteam").agg(
        lead_share=(c("diff") <= -LEAD).cast(pl.Float64).mean(), script_rate=c("state_rate").mean()
    ).join(even, on="season")  # fmt: skip
    long = p.select("season", "game_id", "dropback", team="defteam", gsis_id=c("defense_players").str.split(";")).explode("gsis_id")
    long = long.filter(c("gsis_id").str.len_chars() > 0)
    man = long.group_by("season", "gsis_id").agg(
        pass_snaps=c("dropback").sum(), snaps=pl.len(), games=c("game_id").n_unique()
    )
    home = long.group_by("season", "gsis_id", "team").len().sort("len", "team", descending=[True, False])
    man = man.join(home.unique(["season", "gsis_id"], keep="first").drop("len"), on=["season", "gsis_id"])
    return team, man


def walk(d: pl.DataFrame, cols: list[str], y: str, seasons: range, gap: int) -> np.ndarray:
    """Least squares by group on rows whose outcome was known before season `s` is forecast:
    seasons up to `s - gap`."""
    season, group = d["season"].to_numpy(), d["group"].to_numpy()
    X = np.column_stack([np.ones(d.height), *[d[k].to_numpy().astype(float) for k in cols]])
    t = d[y].to_numpy().astype(float)
    pred = np.full(d.height, np.nan)
    for g in GROUPS:
        for s in seasons:
            tr, te = (group == g) & (season <= s - gap), (group == g) & (season == s)
            if tr.sum() >= 50 and te.any():
                pred[te] = X[te] @ np.linalg.lstsq(X[tr], t[tr], rcond=None)[0]
    return pred


def shuffled(d: pl.DataFrame, col: str, within: list[str], seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = d[col].to_numpy().copy()
    groups = d.select(pl.concat_str([c(k).cast(pl.String) for k in within], separator="_")).to_series().to_numpy()
    for g in np.unique(groups):
        q = np.flatnonzero(groups == g)
        v[q] = v[rng.permutation(q)]
    return v


def forecasts(d: pl.DataFrame, y: str, base: list[str], new: list[str], seasons: range, gap: int, fake) -> pl.DataFrame:
    cols = {"ref": walk(d, base, y, seasons, gap), "new": walk(d, new, y, seasons, gap)}
    for i in range(1, COPIES + 1):
        cols[f"copy_{i:02d}"] = walk(fake(i), new, y, seasons, gap)
    out = d.with_columns([pl.Series(k, v).fill_nan(None) for k, v in cols.items()])
    return out.drop_nulls(list(cols))


def main() -> None:
    root = get_config().zone("outputs").parent
    plays = pl.read_parquet(root / PLAYS, columns=["season", "game_id", "defteam", "defense_players", "dropback", "rush", "score", "clock"])
    plays = plays.with_columns(c("season").cast(pl.Int64), c("dropback", "rush").cast(pl.Boolean))
    team, man = teams_and_men(plays)
    men = pl.read_parquet(root / MEN, columns=["season", "gsis_id", "group"]).with_columns(c("season").cast(pl.Int64))
    men = men.filter(c("group").is_in(GROUPS)).unique(["season", "gsis_id"])
    # his last season needs no group of its own
    prev = man.select(c("season") + 1, "gsis_id", prev_snaps="pass_snaps", prev_pg=c("pass_snaps") / c("games"))
    man = man.join(men, on=["season", "gsis_id"]).sort("season", "gsis_id")
    a = man.join(prev, on=["season", "gsis_id"]).filter((c("prev_snaps") >= MIN_PREV_SNAPS) & (c("games") >= 4))
    a = a.with_columns(pass_pg=c("pass_snaps") / c("games")).join(team, on=["season", "team"], how="left").sort("season", "gsis_id")
    teams = a.select("season", "team", "lead_share").unique(["season", "team"]).sort("season", "team")

    def fake_a(i: int) -> pl.DataFrame:
        t = teams.with_columns(pl.Series("lead_share", shuffled(teams, "lead_share", ["season"], i)))
        return a.drop("lead_share").join(t, on=["season", "team"], how="left", maintain_order="left")

    out = forecasts(a, "pass_pg", ["prev_pg"], ["prev_pg", "lead_share"], range(2018, 2025), 1, fake_a)
    save("rusher-snaps", stamps(out), noise=False)

    hist = pl.read_parquet(root / "outputs" / "war" / RUN / "history.parquet")
    hist = hist.filter((c("side") == "d") & (c("group") == "DL")).select(c("season").cast(pl.Int64), "gsis_id", value="season_points")
    b = man.join(hist, on=["season", "gsis_id"]).filter(c("snaps") >= MIN_PLAYS).join(team, on=["season", "team"], how="left")
    b = b.with_columns(factor=1 - c("pass_snaps") / c("snaps") * (1 - c("even_rate") / c("script_rate")))
    b = b.join(hist.select(c("season") - 1, "gsis_id", next_value="value"), on=["season", "gsis_id"])
    b = b.with_columns(value_even=c("value") * c("factor")).sort("season", "gsis_id")

    def fake_b(i: int) -> pl.DataFrame:
        f = shuffled(b, "factor", ["season", "group"], i)
        return b.with_columns(value_even=c("value") * pl.Series(f))

    # season s's outcome is season s+1's, so a fit for s learns from seasons up to s-1
    out = forecasts(b, "next_value", ["value"], ["value_even"], range(2019, 2024), 1, lambda i: fake_b(i))
    save("rusher-next", stamps(out), noise=False)
    print(f"(a) {a.height:,} rusher-seasons, (b) {b.height:,}; adjustment factor {b['factor'].min():.3f} to {b['factor'].max():.3f}")


if __name__ == "__main__":
    main()
