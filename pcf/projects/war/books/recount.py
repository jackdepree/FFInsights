# ruff: noqa: E501
"""The key counts again, sharing no code with `count.py` or with `pcf`: the built play table (what
both experts read) and the raw weekly rosters, read straight off disk. `python projects/war/books/recount.py`
(set PCF_DATA_DIR). Writes `out/recount.csv` beside what `count.py` said."""

from __future__ import annotations

import os
from pathlib import Path

import polars as pl

c = pl.col
DATA = Path(os.environ["PCF_DATA_DIR"])
ROSTERS = DATA / "raw" / "nflverse" / "weekly_rosters"
PBP = DATA / "tables" / "play" / "pbp"
OUT = Path(__file__).resolve().parent / "out"
YEARS = (2021, 2022, 2023, 2024)


def read(folder: Path, cols: list[str]) -> pl.DataFrame:
    parts = []
    for s in YEARS:
        x = pl.read_parquet(sorted((folder / f"season={s}").glob("*.parquet")))
        parts.append(x.select(cols))
    return pl.concat(parts, how="vertical_relaxed")


def positions() -> pl.DataFrame:
    """(id, season, pos): a player's most common weekly roster position; fullbacks are backs."""
    r = read(ROSTERS, ["season", "gsis_id", "position"]).drop_nulls()
    r = r.with_columns(
        c("season").cast(pl.Int32), pos=c("position").replace({"FB": "RB", "HB": "RB"})
    )
    return (
        r.group_by("gsis_id", "season")
        .agg(pos=c("pos").mode().sort().first())
        .rename({"gsis_id": "id"})
    )


def plays() -> pl.DataFrame:
    x = read(PBP, ["game_id", "play_id", "season", "season_type", "posteam", "play_type", "epa", "two_point_attempt",
                     "qb_kneel", "qb_spike", "qb_scramble", "qb_dropback", "pass", "sack", "interception", "complete_pass",
                     "aborted_play", "penalty", "passer_player_id", "receiver_player_id", "rusher_player_id",
                     "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id",
                     "qb_hit_2_player_id"])  # fmt: skip
    x = x.filter((c("season_type") == "REG") & c("posteam").is_not_null()).with_columns(
        c("season").cast(pl.Int32), c("epa").fill_nan(None)
    )
    keep = (
        c("play_type").is_in(["pass", "run", "qb_kneel", "qb_spike"])
        | ((c("play_type") == "no_play") & (c("penalty") == 1))
        | (c("two_point_attempt") == 1)
    )
    x = x.filter(keep.fill_null(False))
    p = positions()
    for who, col in (("passer", "qpos"), ("receiver", "rpos"), ("rusher", "upos")):
        x = x.join(
            p.rename({"id": f"{who}_player_id", "pos": col}),
            on=[f"{who}_player_id", "season"],
            how="left",
        )
    return x.with_columns(c("qpos", "rpos", "upos").fill_null("none"))


def on(name: str) -> pl.Expr:
    return c(name).fill_null(0) == 1


def main() -> None:
    x = plays()
    kind = (
        pl.when(on("two_point_attempt")).then(pl.lit("two-point try"))
        .when(c("play_type") == "no_play").then(pl.lit("penalty, no play"))
        .when((c("play_type") == "qb_kneel") | on("qb_kneel")).then(pl.lit("kneel"))
        .when((c("play_type") == "qb_spike") | on("qb_spike")).then(pl.lit("spike"))
        .when(on("aborted_play")).then(pl.lit("aborted snap"))
        .when(on("qb_scramble")).then(pl.lit("scramble"))
        .when(on("sack")).then(pl.lit("sack"))
        .when(on("interception")).then(pl.lit("interception"))
        .when(c("play_type") == "pass").then(
            pl.when(c("receiver_player_id").is_null()).then(pl.lit("throwaway or no target")).otherwise(pl.lit("targeted pass"))
        )
        .when(c("upos") == "QB").then(pl.lit("designed quarterback run"))
        .when(c("upos") == "RB").then(pl.lit("back run"))
        .when(c("upos").is_in(["WR", "TE"])).then(pl.lit("receiver run"))
        .otherwise(pl.lit("other run"))
    )  # fmt: skip
    live = (
        c("play_type").is_in(["pass", "run"])
        & ~on("two_point_attempt")
        & c("epa").is_not_null()
        & ~on("qb_kneel")
        & ~on("qb_spike")
    )
    db = on("qb_dropback")
    back = (c("rpos") == "RB") & c("receiver_player_id").is_not_null()
    qb_pass = db & c("passer_player_id").is_not_null() & (c("qpos") == "QB")
    wr = db & c("receiver_player_id").is_not_null() & c("rpos").is_in(["WR", "TE"])
    rb_target = db & back
    rb_run = ~db & c("rusher_player_id").is_not_null() & (c("upos") == "RB")
    qb_own = (
        c("passer_player_id").is_null()
        & c("rusher_player_id").is_not_null()
        & (c("upos") == "QB")
        & ~on("aborted_play")
    )

    def f(cond: pl.Expr, w) -> pl.Expr:
        return pl.when(cond).then(w).otherwise(0.0)

    hist = (
        f(qb_pass, pl.when(back).then(0.5).otherwise(1.0))
        + f(wr, 1.0)
        + f(rb_target, 0.5)
        + f(rb_run, 1.0)
    )
    forecast = f(qb_pass, 1.0) + f(wr, 1.0) + f(rb_run, 1.0)
    board = (
        f(qb_pass, pl.when(c("receiver_player_id").is_not_null()).then(0.5).otherwise(1.0))
        + f(wr, 0.5)
        + f(rb_target, 0.5)
        + f(rb_run, 1.0)
        + f(qb_own, 0.5)
    )
    threw = c("play_type") == "pass"  # VOE's own "pass" flag: a scramble is a run to it
    voe = (
        f(threw & c("passer_player_id").is_not_null(), 1.0)
        + f(threw & c("receiver_player_id").is_not_null(), 1.0)
        + f(~threw & c("rusher_player_id").is_not_null(), 1.0)
    )
    x = x.with_columns(
        type=kind,
        voe=f(live, voe),
        war_season=f(live, board),
        war_history=f(live, hist),
        war_forecast=f(live, forecast),
    )

    facts = {"plays": x.height, "points": float(x["epa"].sum())}
    for view in ("voe", "war_season", "war_history", "war_forecast"):
        s = c(view)
        row = x.select(
            once=((s - 1).abs() < 1e-9).mean(),
            more=(s > 1 + 1e-9).mean(),
            part=((s > 1e-9) & (s < 1 - 1e-9)).mean(),
            nobody=(s <= 1e-9).mean(),
        ).row(0, named=True)
        facts |= {f"{view} {k}": v for k, v in row.items()}
    for t, n in x.group_by("type").len().sort("type").iter_rows():
        facts[f"plays: {t}"] = n
    d = x.filter(live)
    names = [
        "sack_player_id",
        "half_sack_1_player_id",
        "half_sack_2_player_id",
        "qb_hit_1_player_id",
        "qb_hit_2_player_id",
    ]
    ev = pl.concat(
        [
            d.select("game_id", "play_id", pid=k, sack=pl.lit("sack" in k)).drop_nulls("pid")
            for k in names
        ]
    )
    per = ev.group_by("game_id", "play_id", "pid").agg(
        names=pl.len(), sack=c("sack").any(), hit=(~c("sack")).any()
    )
    facts["sack man-plays"] = per.filter(c("sack")).height
    facts["sack man-plays also credited as a hit"] = per.filter(c("sack") & c("hit")).height

    # beside count.py's figures
    theirs = {"plays": None, "points": None}
    tot = pl.read_csv(OUT / "offense_total.csv")
    for row in tot.iter_rows(named=True):
        theirs |= {f"{row['view']} {k}": row[k] for k in ("once", "more", "part", "nobody")}
        theirs["plays"], theirs["points"] = row["plays"], row["points"]
    types = pl.read_csv(OUT / "offense_by_type.csv").filter(c("view") == "voe")
    for t, n in types.select("type", "plays").iter_rows():
        key = "targeted pass" if " to " in t else t
        theirs[f"plays: {key}"] = theirs.get(f"plays: {key}", 0) + n
    said = dict(pl.read_csv(OUT / "facts.csv").iter_rows())
    theirs["sack man-plays"] = float(said["sack man-plays (full or half)"])
    theirs["sack man-plays also credited as a hit"] = float(
        said["sack man-plays that also carry his quarterback hit"]
    )
    out = pl.DataFrame(
        {
            "count": list(facts),
            "recount": [float(v) for v in facts.values()],
            "count_py": [None if theirs.get(k) is None else float(theirs[k]) for k in facts],
        }
    )
    out = out.with_columns(gap=(c("recount") - c("count_py")).abs())
    out.write_csv(OUT / "recount.csv", float_precision=4)
    with pl.Config(tbl_rows=60, fmt_str_lengths=50, float_precision=4):
        print(out)


if __name__ == "__main__":
    main()
