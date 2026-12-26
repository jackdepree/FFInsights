"""Roster news and newness.

`absences` builds columns from what was known at each game's prediction moment (injury report,
availability, depth chart, vacated-live's expected-absent teammates): model inputs.
`flags` marks what only the inactive list and the game settle (who was newly out, who returned):
for slicing misses and choosing rows, never a model input.
"""

from __future__ import annotations

import polars as pl

from pcf.baselines.common import POSITIONS
from pcf.products.fantasy_projections.history import before

c = pl.col
KEYS = ["gsis_id", "game_id"]
GROUP = ["game_id", "team", "position"]
OUT = ("Out", "Doubtful")
ON_REPORT = ("Questionable", "Doubtful", "Out")
REGULAR = 0.4  # mean snap share over his last four played games
LONG = 3  # team games missed for a "return"
ABSENT_P = 0.5  # availability's chance he misses, above which he counts as absent
OL = ("OL", "T", "G", "C", "OT", "OG", "LS")
VAC_QUANTITIES = ("target_share", "carry_share", "snap_share")
VAC = [f"vac_{k}_{q}" for k in ("mean", "change") for q in VAC_QUANTITIES]
TAKEOVER = ["next_man", "ahead_out", "took_snap", "took_tgt", "took_none"]
QB_ABSENT = ["vac_mate_targets", "vac_ol_snaps"]


def recent_share(pg: pl.DataFrame, sched: pl.DataFrame) -> pl.DataFrame:
    """Each player's mean snap share over his last four played games, after each of them."""
    played = pg.filter(c("offense_snaps") > 0).join(
        sched.select("game_id", "kickoff").unique("game_id"), on="game_id"
    )
    played = played.sort("gsis_id", "kickoff")
    return played.select(
        "gsis_id",
        at="kickoff",
        l4=c("offense_pct").rolling_mean(4, min_samples=1).over("gsis_id"),
    )


def vacated(f: pl.DataFrame, v: pl.DataFrame) -> pl.DataFrame:
    """Vacated-live's forecasts as columns, and each row's expected-absent teammates
    (`drivers`)."""
    v = v.filter(c("quantity").is_in(VAC_QUANTITIES))
    wide = v.pivot("quantity", index=KEYS, values=["mean", "change"])
    wide = wide.rename({n: f"vac_{n}" for n in wide.columns if n not in KEYS})
    drivers = v.unique(KEYS).select(*KEYS, "drivers")
    out = f.join(wide, on=KEYS, how="left", maintain_order="left")
    return out.join(drivers, on=KEYS, how="left", maintain_order="left")


def absences(
    f: pl.DataFrame, pg: pl.DataFrame, sched: pl.DataFrame, moments: pl.DataFrame
) -> pl.DataFrame:
    """Columns about who is missing, from what's known at the game's moment.

    `next_man`: the first healthy teammate on the depth chart behind an absent regular of his
    position; `ahead_out`: absent regulars ahead of him; `took_snap` / `took_tgt`: how much more
    of the snaps and targets he took the last time an expected-absent teammate missed
    (`took_none` when that never happened). For QB rows, `vac_mate_targets` (the targets
    vacated-live moves to teammates) and `vac_ol_snaps` (the snap share of linemen ruled out)."""
    pg = pg.join(moments, on="game_id", how="inner")
    injury = pg.filter(c("injury_known_at") <= c("moment")).select(*KEYS, "report_status")
    depth = pg.filter(c("depth_known_at") <= c("moment")).select(*KEYS, "depth")
    share = recent_share(pg, sched)

    # everyone rostered for these games, with what's known about each
    everyone = pg.select(*KEYS, "team", "position").join(
        sched.select("game_id", "team", "kickoff"), on=["game_id", "team"]
    )
    everyone = before(everyone, share, "gsis_id")
    everyone = everyone.join(injury.unique(KEYS), on=KEYS, how="left")
    everyone = everyone.join(depth.unique(KEYS), on=KEYS, how="left")
    everyone = everyone.join(f.select(*KEYS, "p_absent"), on=KEYS, how="left")
    everyone = everyone.with_columns(
        gone=(c("report_status").is_in(OUT) | (c("p_absent") >= ABSENT_P)).fill_null(False)
    )

    skill = everyone.filter(c("position").is_in(POSITIONS))
    starters = skill.filter(c("gone") & (c("l4") >= REGULAR)).select(
        *GROUP, ahead=c("depth").fill_null(9)
    )
    healthy = skill.filter(~c("gone")).select(
        *KEYS, *GROUP[1:], depth=c("depth").fill_null(9), l4=c("l4")
    )
    behind = healthy.join(starters, on=GROUP, how="inner").filter(c("depth") >= c("ahead"))
    counts = behind.group_by(KEYS).agg(ahead_out=pl.len().cast(pl.Float64))
    first = (
        behind.unique([*KEYS])
        .sort("depth", "l4", "gsis_id", descending=[False, True, False], nulls_last=True)
        .group_by(GROUP, maintain_order=True)
        .first()
        .select(*KEYS, next_man=pl.lit(1.0))
    )
    f = f.join(counts, on=KEYS, how="left", maintain_order="left")
    f = f.join(first, on=KEYS, how="left", maintain_order="left")
    f = f.with_columns(c("next_man").fill_null(0.0), c("ahead_out").fill_null(0.0))

    f = f.join(_took_over(f, pg, sched), on=KEYS, how="left", maintain_order="left")
    f = f.with_columns(
        took_none=c("took_snap").is_null().cast(pl.Float64),
        took_snap=c("took_snap").fill_null(0.0),
        took_tgt=c("took_tgt").fill_null(0.0),
    )

    mates = f.select(*KEYS, "team", add=c("vac_change_target_share").fill_null(0).clip(0))
    mates = mates.group_by("game_id", "team").agg(vac_mate_targets=c("add").sum())
    line = (
        everyone.filter(c("position").is_in(OL) & c("report_status").is_in(OUT))
        .group_by("game_id", "team")
        .agg(vac_ol_snaps=c("l4").fill_null(0).sum())
    )
    f = f.join(mates, on=["game_id", "team"], how="left", maintain_order="left")
    f = f.join(line, on=["game_id", "team"], how="left", maintain_order="left")
    qb = c("position") == "QB"
    return f.with_columns(
        pl.when(qb).then(c(n).fill_null(0.0)).otherwise(0.0).alias(n) for n in QB_ABSENT
    )


def _took_over(f: pl.DataFrame, pg: pl.DataFrame, sched: pl.DataFrame) -> pl.DataFrame:
    """For each row with expected-absent teammates (`drivers`), his snap and target share in the
    last earlier game one of them missed (while he played), less his mean share in the up to four
    earlier games that teammate played. Averaged over the drivers."""
    played = pg.filter(c("offense_snaps") > 0).join(
        sched.select("game_id", "team", "kickoff"), on=["game_id", "team"]
    )
    team_pass = pg.group_by("game_id", "team").agg(passes=c("attempts").sum())
    played = played.join(team_pass, on=["game_id", "team"], how="left").select(
        "gsis_id",
        "game_id",
        "team",
        "kickoff",
        snap="offense_pct",
        tgt=c("targets").fill_null(0) / c("passes").clip(1),
    )
    rows = (
        f.filter(c("drivers").is_not_null() & (c("drivers") != ""))
        .select(*KEYS, "team", "kickoff", driver=c("drivers").str.split(","))
        .explode("driver")
    )
    past = played.select(
        "gsis_id", "team", past_game="game_id", past_kick="kickoff", snap="snap", tgt="tgt"
    )
    x = rows.join(past, on=["gsis_id", "team"], how="inner").filter(c("past_kick") < c("kickoff"))
    there = played.select(driver="gsis_id", past_game="game_id", there=pl.lit(True))
    x = x.join(there, on=["driver", "past_game"], how="left").with_columns(
        c("there").fill_null(False)
    )
    x = x.sort("past_kick")
    key = [*KEYS, "driver"]
    missed = x.filter(~c("there")).group_by(key, maintain_order=True).last()
    usual = (
        x.filter(c("there"))
        .group_by(key, maintain_order=True)
        .agg(u_snap=c("snap").tail(4).mean(), u_tgt=c("tgt").tail(4).mean())
    )
    out = missed.join(usual, on=key, how="inner")
    return out.group_by(KEYS).agg(
        took_snap=(c("snap") - c("u_snap")).mean(), took_tgt=(c("tgt") - c("u_tgt")).mean()
    )


def flags(f: pl.DataFrame, pg: pl.DataFrame, sched: pl.DataFrame) -> pl.DataFrame:
    """The week's news for each row and his position group, as the games settled it."""
    base = f.select(*KEYS, "position", "season", "week", "team", "kickoff", "part_share")
    order = sched.sort("team", "kickoff").with_columns(
        no=pl.int_range(pl.len()).over("team", "season")
    )
    snaps = pg.select(*KEYS, "team", "season", "position", "offense_snaps", "offense_pct")
    played = snaps.filter(c("offense_snaps") > 0).join(
        order.select("game_id", "team", "kickoff", "no"), on=["game_id", "team"]
    )
    played = played.sort("gsis_id", "kickoff").with_columns(
        l4=c("offense_pct").rolling_mean(4, min_samples=1).over("gsis_id"),
        best=c("offense_pct").cum_max().over("gsis_id"),
    )
    state = played.select(
        "gsis_id", at="kickoff", l4="l4", best="best", last_season="season", last_team="team"
    )
    x = before(base, state, "gsis_id")
    last = played.select("gsis_id", "season", "team", at="kickoff", last_no="no")
    x = before_by(x, last, ["gsis_id", "season", "team"])
    x = x.join(order.select("game_id", "team", "no"), on=["game_id", "team"], how="left")
    x = x.with_columns(
        missed=pl.when(c("last_no").is_not_null())
        .then(c("no") - c("last_no") - 1)
        .otherwise(c("no"))
    )
    x = x.join(snaps.select(*KEYS, "offense_snaps"), on=KEYS, how="left")
    x = x.with_columns(
        plays=c("offense_snaps").fill_null(0) > 0, regular=(c("l4") >= REGULAR).fill_null(False)
    )
    prev = order.with_columns(prev_game=c("game_id").shift(1).over("team", "season"))
    x = x.join(prev.select("game_id", "team", "prev_game"), on=["game_id", "team"], how="left")
    x = x.join(
        snaps.select("gsis_id", prev_game="game_id", prev_snaps="offense_snaps"),
        on=["gsis_id", "prev_game"],
        how="left",
    )
    x = x.with_columns(
        newly_out=c("regular") & ~c("plays") & (c("prev_snaps").fill_null(0) > 0),
        returned=c("regular") & c("plays") & (c("missed") >= LONG),
        first_start=((c("part_share") >= 0.5) & (c("best").fill_null(0) < 0.5)).fill_null(False),
    )
    x = x.with_columns(
        (c("newly_out").cast(pl.Int32).sum().over(GROUP) - c("newly_out").cast(pl.Int32)).alias(
            "t_out"
        ),
        g_return=c("returned").any().over(GROUP),
        g_depart=c("newly_out").any().over(GROUP),
    )
    rookie = pg.select(*KEYS, "rookie_year")
    x = x.join(rookie, on=KEYS, how="left")
    x = x.with_columns(
        rookie=(c("rookie_year") == c("season")).fill_null(False),
        mover=((c("last_season") < c("season")) & (c("last_team") != c("team"))).fill_null(False),
    )
    x = x.with_columns(mover=c("mover").any().over("gsis_id", "season", "team"))
    return x.select(
        *KEYS,
        "mover",
        "rookie",
        "first_start",
        mate_out=c("t_out") > 0,
        g_return="g_return",
        g_depart="g_depart",
    )


def before_by(left: pl.DataFrame, right: pl.DataFrame, by: list[str]) -> pl.DataFrame:
    out = left.with_columns(_t=c("kickoff") - pl.duration(seconds=1)).sort("_t")
    out = out.join_asof(right.sort("at"), left_on="_t", right_on="at", by=by, strategy="backward")
    return out.drop("_t", "at")
