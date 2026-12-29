# ruff: noqa: E501
"""The dropbacks, 2016-2024 regular season, with their three owners: passer, line unit, play caller.

Run from pcf/ with PYTHONPATH=src and PCF_DATA_DIR set. Reads only 2016-2024. Writes
`<data>/interim/sack_share/dropbacks.parquet`. Compares no outcome.

- A dropback: `qb_dropback` = 1, not a spike, kneel or two-point try. The man is the passer, or on a
  scramble the runner.
- Line unit: a team's line stays the same unit from one season to the next while at least 3 of its 5
  most-used linemen (by dropbacks) are among the year before's 5; otherwise a new unit starts.
- Play caller: the offensive coordinator the team opened the season with (the head coach where none
  is listed). Free data doesn't say who holds the call sheet.
"""

from __future__ import annotations

import polars as pl

from pcf.config import get_config
from pcf.experts.coaching_choices import data as CD

c = pl.col
INTERIM = get_config().zone("interim")
TABLES = INTERIM.parent / "tables"
OUT = INTERIM / "sack_share"
SEASONS = range(2016, 2025)
PBP = ["game_id", "play_id", "season", "week", "season_type", "posteam", "qb_dropback", "qb_spike",
       "qb_kneel", "two_point_attempt", "sack", "shotgun", "passer_player_id", "rusher_player_id",
       "down", "ydstogo", "yardline_100", "score_differential", "half_seconds_remaining", "epa"]  # fmt: skip


def season_file(table: str, season: int):
    return next((TABLES / "play" / table / f"season={season}").glob("*.parquet"))


def dropbacks() -> pl.DataFrame:
    parts = []
    for s in SEASONS:
        p = pl.read_parquet(season_file("pbp", s), columns=[x for x in PBP if x != "season"]).with_columns(season=pl.lit(s))
        p = p.filter((c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) == 0)
                     & (c("qb_kneel").fill_null(0) == 0) & (c("two_point_attempt").fill_null(0) == 0))  # fmt: skip
        p = p.with_columns(c("play_id").cast(pl.Int64), qb=pl.coalesce("passer_player_id", "rusher_player_id"),
                           team=c("posteam").replace(CD.FRANCHISE))  # fmt: skip
        if s >= 2022:
            f = pl.read_parquet(season_file("ftn", s), columns=["game_id", "play_id", "is_qb_out_of_pocket", "is_qb_fault_sack"])
            p = p.join(f.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="left")
        a = pl.read_parquet(season_file("participation", s), columns=["game_id", "play_id", "was_pressure"])
        p = p.join(a.with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"], how="left")
        parts.append(p.drop("season_type", "qb_dropback", "qb_spike", "qb_kneel", "two_point_attempt",
                            "passer_player_id", "rusher_player_id", "posteam"))  # fmt: skip
    return pl.concat(parts, how="diagonal_relaxed").drop_nulls("qb")


def line_units(d: pl.DataFrame) -> pl.DataFrame:
    """(team, season) -> line unit id, from who was on the field for the team's dropbacks."""
    lines = pl.read_parquet(INTERIM / "line_play_build" / "play_lines.parquet").filter(c("season").is_between(2016, 2024))
    lines = lines.with_columns(c("play_id").cast(pl.Int64), c("team").replace(CD.FRANCHISE), c("season").cast(pl.Int32))
    on = lines.join(d.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")
    n = on.explode("ids").group_by("team", "season", "ids").len()
    top = (n.sort(["team", "season", "len", "ids"], descending=[False, False, True, False])
           .group_by("team", "season", maintain_order=True).agg(five=c("ids").head(5)).sort("team", "season"))  # fmt: skip
    rows, unit, prev, team = [], 0, set(), None
    for t, s, five in top.iter_rows():
        if t != team or len(prev & set(five)) < 3:
            unit += 1
        rows.append((t, s, unit, len(prev & set(five)) if t == team else None))
        prev, team = set(five), t
    return pl.DataFrame(rows, schema=["team", "season", "line", "kept"], orient="row")


def callers() -> pl.DataFrame:
    t = pl.read_parquet(INTERIM / "coordinators" / "coordinators.parquet").filter(c("season").is_between(2016, 2024))
    key = lambda x: c(x).map_elements(CD.person, return_dtype=pl.String)  # noqa: E731
    return t.select(c("team").replace(CD.FRANCHISE), c("season").cast(pl.Int32),
                    caller=pl.coalesce(key("oc_open"), key("hc_open")), hc=key("hc_open"),
                    no_oc=c("oc_open").is_null(), oc_changed="oc_changed")  # fmt: skip


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    d = dropbacks().with_columns(c("season").cast(pl.Int32))
    d = d.join(line_units(d), on=["team", "season"], how="left").join(callers(), on=["team", "season"], how="left")
    d = d.sort("season", "game_id", "play_id")
    d.write_parquet(OUT / "dropbacks.parquet")
    print(d.height, "dropbacks;", int(d["sack"].sum()), "sacks")
    print("missing line unit:", d["line"].null_count(), " missing caller:", d["caller"].null_count())
    ts = d.unique(["team", "season"])
    print("team-seasons", ts.height, "no OC listed", int(ts["no_oc"].sum()), "OC changed in season", int(ts["oc_changed"].sum()))
    print("line units", d["line"].n_unique(), " callers", d["caller"].n_unique(), " passers", d["qb"].n_unique())
    for k in ("qb", "caller"):
        g = d.group_by(k).agg(n=pl.len(), teams=c("team").n_unique())
        big = g.filter(c("n") >= 200)
        print(f"{k}: {big.height} with 200+ dropbacks, {big.filter(c('teams') > 1).height} of them on 2+ teams")
    q = d.group_by("qb", "team", "season").len().filter(c("len") >= 100)
    print("passer-team-seasons 100+:", q.height)
    print(d.group_by("season").agg(n=pl.len(), sacks=c("sack").sum(), gun=c("shotgun").mean(),
          gun_sacks=c("sack").filter(c("shotgun") == 1).sum(), under_sacks=c("sack").filter(c("shotgun") == 0).sum(),
          under_n=(c("shotgun") == 0).sum()).sort("season"))  # fmt: skip
    s = d.filter((c("sack") == 1) & (c("season") >= 2022))
    print("2022-2024 sacks", s.height, "with a fault flag", s["is_qb_fault_sack"].drop_nulls().len())
    print(s.group_by("season", "is_qb_out_of_pocket", "was_pressure").len().sort("season", "is_qb_out_of_pocket", "was_pressure"))
