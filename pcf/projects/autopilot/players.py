# ruff: noqa: E501
"""The player-season table for the kit's `next_season` cards: one row per man and season, 2016-2023,
with what was known when that season ended and his next season's values (`next_*`).

    PCF_DATA_DIR=<data> PYTHONPATH=src python -X utf8 projects/autopilot/players.py

Seasons through 2024 only (a 2023 row's next season). PFR's columns start in 2018."""

import hashlib
import io

import numpy as np
import polars as pl

from pcf.config import get_config

c = pl.col
BASE_PLAYS = "outputs/autopilot/tables/plays/9524a1ae5f273a34/table.parquet"
BASE_GROUPS = "outputs/autopilot/tables/men/3edeb429baf24816/table.parquet"
SEASONS = range(2016, 2025)
VOE = "dbad2fdd4a5d4363808b90ba7ce8955f"  # job_values v3: run defense counts run plays only
NOISE = 20
PULL_K = 300  # chances at which a quarterback's sack rate counts as half his own; fixed, not fitted


def raw(kind: str, season: int | None = None, columns=None) -> pl.DataFrame:
    base = get_config().zone("raw") / "nflverse" / kind
    path = sorted((base if season is None else base / f"season={season}").glob("*.parquet"))[-1]
    return pl.read_parquet(path, columns=columns)


def on_field(plays: pl.DataFrame) -> pl.DataFrame:
    """season, gsis_id: dropbacks and runs on the field, and the team he played most for."""
    sides = (("defense_players", "defteam"), ("offense_players", "posteam"))
    long = pl.concat(
        [plays.select("season", "dropback", "rush", gsis_id=c(p).str.split(";"), team=c(t)).explode("gsis_id") for p, t in sides]
    ).filter(c("gsis_id").str.len_chars() > 0)  # fmt: skip
    n = long.group_by("season", "gsis_id").agg(db_on=c("dropback").sum(), run_on=c("rush").sum())
    team = (
        long.group_by("season", "gsis_id", "team")
        .len()
        .sort("len", "team", descending=[True, False])
    )
    return n.join(
        team.unique(["season", "gsis_id"], keep="first").drop("len"), on=["season", "gsis_id"]
    )


def credit(p: pl.DataFrame, cols: dict[str, float], name: str) -> pl.DataFrame:
    long = pl.concat([p.select(gsis_id=c(x), w=pl.lit(w)) for x, w in cols.items()])
    return long.drop_nulls("gsis_id").group_by("gsis_id").agg(c("w").sum().alias(name))


def from_pbp(y: int) -> list[pl.DataFrame]:
    p = raw("pbp", y)
    p = p.filter((c("season_type") == "REG") & (c("qb_kneel") == 0) & (c("qb_spike") == 0))
    runs = p.filter((c("play_type") == "run") & (c("qb_scramble") == 0))
    tk = [f"{a}_tackle_{i}_player_id" for a in ("solo", "assist") for i in (1, 2)]
    tackles = pl.concat([runs.select(gsis_id=c(x), yds=c("yards_gained")) for x in tk]).drop_nulls(
        "gsis_id"
    )
    car = runs.filter(c("rusher_player_id").is_not_null()).group_by(gsis_id="rusher_player_id").agg(
        carries=pl.len(), epa_carry=c("epa").mean(), ypc=c("yards_gained").mean()
    )  # fmt: skip
    qb = p.filter((c("qb_dropback") == 1) & c("passer_player_id").is_not_null()).group_by(gsis_id="passer_player_id").agg(
        qb_db=pl.len(), qb_sacks=c("sack").sum(), att=(c("complete_pass") + c("incomplete_pass") + c("interception")).sum(),
        comp=c("complete_pass").sum(), cpoe=c("cpoe").mean(),
    )  # fmt: skip
    # every pass, carry and target of his, and his EPA in close 4th quarters less the rest (F3's stand-in)
    who = [p.filter(c(x).is_not_null() & c("epa").is_not_null()).select(gsis_id=c(x), epa="epa", clutch=(c("qtr") == 4) & (c("score_differential").abs() <= 8))
           for x in ("passer_player_id", "rusher_player_id", "receiver_player_id")]  # fmt: skip
    touch = pl.concat(who).group_by("gsis_id").agg(
        touch_n=pl.len(), touch_epa=c("epa").mean(), clutch_over=c("epa").filter(c("clutch")).mean() - c("epa").filter(~c("clutch")).mean()
    )  # fmt: skip
    tgt = p.filter((c("play_type") == "pass") & c("receiver_player_id").is_not_null())
    tgt = tgt.group_by(gsis_id="receiver_player_id").agg(
        targets=pl.len(), tgt_team=c("posteam").first()
    )
    tgt = tgt.join(tgt.group_by("tgt_team").agg(total=c("targets").sum()), on="tgt_team")
    tgt = tgt.select("gsis_id", tgt_share=c("targets") / c("total"))
    half = {"sack_player_id": 1.0, "half_sack_1_player_id": 0.5, "half_sack_2_player_id": 0.5}
    return [
        credit(p, half, "sacks"),
        credit(
            runs,
            {"tackle_for_loss_1_player_id": 1.0, "tackle_for_loss_2_player_id": 1.0},
            "tfl_run",
        ),
        tackles.group_by("gsis_id").agg(tkl_run=pl.len(), tkl_depth=c("yds").mean()),
        credit(
            p,
            {"forced_fumble_player_1_player_id": 1.0, "forced_fumble_player_2_player_id": 1.0},
            "ff",
        ),
        credit(p, {"pass_defense_1_player_id": 1.0, "pass_defense_2_player_id": 1.0}, "pd"),
        car,
        qb,
        touch,
        tgt,
    ]


def season_rows(
    y: int, plays: pl.DataFrame, groups: pl.DataFrame, pfr_ids: pl.DataFrame, pfr_def, pfr_rush, voe
) -> pl.DataFrame:
    r = raw(
        "rosters", y, ["gsis_id", "weight", "height", "years_exp", "draft_number", "birth_date"]
    )
    r = r.drop_nulls("gsis_id").sort("gsis_id").unique("gsis_id", keep="first", maintain_order=True)
    d = on_field(plays.filter(c("season") == y)).join(r, on="gsis_id", how="left")
    d = d.join(
        groups.filter(c("season") == y).select("gsis_id", position="pos"), on="gsis_id", how="left"
    )
    for part in from_pbp(y):
        d = d.join(part, on="gsis_id", how="left")
    for src in (pfr_def, pfr_rush):
        if src is None:
            continue
        x = src.filter(c("season") == y).join(pfr_ids, on="pfr_id").drop("pfr_id", "season")
        d = d.join(x.unique("gsis_id", keep="none"), on="gsis_id", how="left")
    for job in ("cover", "run_d", "rush", "back"):
        v = voe.filter((c("season") == y) & (c("job") == job)).group_by("gsis_id").agg(
            (c("value") * c("chances")).sum().truediv(c("chances").sum()).alias(job), c("chances").sum().alias(f"{job}_chances")
        )  # fmt: skip
        d = d.join(v, on="gsis_id", how="left")
    return d.with_columns(season=pl.lit(y, pl.Int64))


def rates(d: pl.DataFrame) -> pl.DataFrame:
    per = lambda a, b: pl.when(c(b) > 0).then(c(a).fill_null(0) / c(b))  # noqa: E731
    zero = lambda a, b: pl.when(c(b) > 0).then(c(a) / c(b))  # noqa: E731
    d = d.with_columns(
        age=c("season") - c("birth_date").cast(pl.String).str.slice(0, 4).cast(pl.Int64, strict=False),
        draft=c("draft_number").cast(pl.Float64).fill_null(300),
        sack_rate=per("sacks", "db_on"), press_rate=zero("prss", "db_on"),
        tfl_rate=per("tfl_run", "run_on"), tkl_rate=per("tkl_run", "run_on"), ff_rate=per("ff", "run_on"),
        run_share=c("run_on") / c("run_on").max().over("season", "team"),
        snap_share=(c("db_on") + c("run_on")) / (c("db_on") + c("run_on")).max().over("season", "team"),
        tgt_rate=zero("tgt", "db_on"), cmp_rate=zero("cmp", "tgt"), yds_tgt=zero("yds", "tgt"), int_rate=zero("int", "tgt"),
        pd_rate=per("pd", "tgt"), pd_db=per("pd", "db_on"), yac_cmp=zero("yac", "cmp"),
        comp_rate=zero("comp", "att"), qb_sack_rate=zero("qb_sacks", "qb_db"),
    )  # fmt: skip
    league = (c("qb_sacks").sum() / c("qb_db").sum()).over("season")
    return d.with_columns(qb_sack_pulled=(c("qb_sacks") + PULL_K * league) / (c("qb_db") + PULL_K))


NEXT = [
    "sack_rate",
    "comp_rate",
    "qb_sack_rate",
    "cover",
    "cover_chances",
    "run_d",
    "run_d_chances",
    "epa_carry",
    "carries",
    "db_on",
    "run_on",
    "qb_db",
    "att",
    "snap_share",
    "touch_epa",
    "touch_n",
    "tgt_share",
    "team",
]


def main() -> None:
    root = get_config().zone("outputs").parent
    plays = pl.read_parquet(root / BASE_PLAYS)
    groups = pl.read_parquet(root / BASE_GROUPS).select(
        c("season").cast(pl.Int64), "gsis_id", pos="group"
    )
    ids = raw("players", columns=["gsis_id", "pfr_id"]).drop_nulls().unique("pfr_id", keep="none")
    pfr_def = raw(
        "pfr_season_def",
        columns=[
            "season",
            "pfr_id",
            "int",
            "tgt",
            "cmp",
            "yds",
            "dadot",
            "yac",
            "prss",
            "bltz",
            "m_tkl_percent",
        ],
    )
    pfr_rush = raw(
        "pfr_season_rush", columns=["season", "pfr_id", "att", "ybc_att", "yac_att", "att_br"]
    ).rename({"att": "pfr_carries"})
    pfr = [
        x.filter(c("season") <= 2024)
        .with_columns(c("season").cast(pl.Int64))
        .unique(["season", "pfr_id"], keep="none")
        for x in (pfr_def, pfr_rush)
    ]
    voe = pl.read_parquet(root / "outputs" / "voe" / VOE / "history.parquet").with_columns(
        c("season").cast(pl.Int64)
    )
    d = pl.concat(
        [season_rows(y, plays, groups, ids, *pfr, voe) for y in SEASONS], how="diagonal_relaxed"
    )
    d = rates(d)
    # last season's snap share, and the snaps he played from 2016 through this season (F143's mileage)
    prev = d.select(c("season") + 1, "gsis_id", share_prev="snap_share")
    d = d.join(prev, on=["season", "gsis_id"], how="left").sort("gsis_id", "season")
    d = d.with_columns(mileage=(c("db_on") + c("run_on")).cum_sum().over("gsis_id") / 1000)
    nxt = d.select(c("season") - 1, "gsis_id", *[c(x).alias(f"next_{x}") for x in NEXT])
    d = d.filter(c("season") < max(SEASONS)).join(nxt, on=["season", "gsis_id"], how="left")
    d = d.with_columns(moved=(c("team") != c("next_team")).cast(pl.Int8))
    # a new head coach: next season's team opens with a coach it didn't finish this season under
    games = raw(
        "schedules",
        columns=[
            "season",
            "game_type",
            "gameday",
            "home_team",
            "away_team",
            "home_coach",
            "away_coach",
        ],
    )
    games = games.filter((c("game_type") == "REG") & (c("season") <= 2024))
    coach = pl.concat(
        [
            games.select("season", "gameday", team=f"{a}_team", coach=f"{a}_coach")
            for a in ("home", "away")
        ]
    ).sort("gameday")
    coach = coach.with_columns(c("season").cast(pl.Int64))
    last = coach.group_by("season", "team").agg(coach=c("coach").last())
    first = (
        coach.group_by("season", "team")
        .agg(next_coach=c("coach").first())
        .with_columns(c("season") - 1)
    )
    d = d.join(last, left_on=["season", "next_team"], right_on=["season", "team"], how="left").join(
        first, left_on=["season", "next_team"], right_on=["season", "team"], how="left"
    )
    d = d.with_columns(new_hc=(c("coach") != c("next_coach")).cast(pl.Int8))
    # known when the season ended; the forecast is for the next season's first kickoff
    sch = raw("schedules", columns=["season", "game_type", "gameday"]).filter(
        (c("game_type") == "REG") & (c("season") <= 2024)
    )
    day = c("gameday").cast(pl.String).str.to_date()
    ends = (
        sch.group_by("season")
        .agg(first=day.min(), last=day.max())
        .with_columns(c("season").cast(pl.Int64))
    )
    d = d.join(ends.select("season", as_of=c("last").dt.offset_by("1d")), on="season", how="left")
    d = d.join(ends.select(c("season") - 1, kickoff=c("first")), on="season", how="left")
    d = d.sort("season", "gsis_id")
    men = d["gsis_id"].unique().sort()
    rng = np.random.default_rng(20261227)
    draws = pl.DataFrame(
        {"gsis_id": men, **{f"noise{i:02d}": rng.random(len(men)) for i in range(1, NOISE + 1)}}
    )
    d = d.join(draws, on="gsis_id", how="left", maintain_order="left")
    buf = io.BytesIO()
    d.write_parquet(buf)
    digest = hashlib.sha1(buf.getvalue()).hexdigest()[:16]
    folder = root / "outputs" / "autopilot" / "tables" / "players" / digest
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "table.parquet").write_bytes(buf.getvalue())
    print(folder.relative_to(root).as_posix() + "/table.parquet", d.height, "rows")
    print(
        d.group_by("season")
        .agg(
            pl.len(),
            c("prss").count(),
            c("cover").count(),
            c("run_d").count(),
            c("carries").count(),
            c("moved").mean(),
            c("position").count(),
        )
        .sort("season")
    )


if __name__ == "__main__":
    main()
