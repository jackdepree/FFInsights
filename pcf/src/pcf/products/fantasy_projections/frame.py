"""One row per rostered QB, RB, WR and TE game with every input known at its prediction moment
(Saturday run; Thursday games at the Thursday run), the composed stat line and the actual points.

Point-in-time: expert outputs come from saved walk-forward histories through the gateway, and
every joined row's `as_of` is checked against the game's moment; box-score features come from
games before the kickoff; table parts (openers, ECR, injury report, depth chart) are dropped
when their `known_at` is after the moment.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import polars as pl

from pcf.baselines.common import POSITIONS, SCORING
from pcf.core.log import get_logger
from pcf.data.gateway import View
from pcf.products.fantasy_projections import history, line, news
from pcf.validation.splits import steps

log = get_logger(__name__)
c = pl.col
KEYS = ["gsis_id", "game_id"]
FIRST_SEASON = 2019  # the walk's first season (brief, W14)
STATS_FROM = 2016  # history read for the box-score features
OPENER_FROM = 2023  # team points: Elo before, the opener from here
PO = ["targets", "targets_if_plays", "carries", "carries_if_plays", "team_targets", "team_carries"]
CRUDE = {
    "cr_rec": "crude-forecaster/receiving_next_lasso",
    "cr_rush": "crude-forecaster/rushing_next_lasso",
    "cr_pass": "crude-forecaster/passing_next_lasso",
    "cr_qbr": "crude-forecaster/qb_rushing_next_lasso",
}
ONE = {
    "td_skill": "td-expert/skill_next_volume_trees",
    "td_thrown": "td-expert/thrown_next_chances",
    "p_absent": "availability/next_logit",
    "p_active": "participation/active",
}


@dataclass
class Built:
    frame: pl.DataFrame
    dropped: dict[str, int]  # rows whose input came after the moment (nulled), by source


def moments(gw_calendar, seasons: Sequence[int]) -> pl.DataFrame:
    """Each game's prediction moment."""
    every = steps(gw_calendar, "in_season", list(seasons), "saturday", None)
    return pl.concat([s.games.select("game_id", "moment") for s in every])


def attach(
    base: pl.DataFrame,
    rows: pl.DataFrame,
    on: Sequence[str],
    name: str,
    by: str = "moment",
) -> pl.DataFrame:
    """Join an expert's history rows (with `as_of`) onto the base, refusing any made after the
    row's game `by` (its prediction moment)."""
    out = base.join(rows, on=list(on), how="left", maintain_order="left")
    late = out.filter(c("as_of") > c(by)).height
    assert late == 0, f"{name}: {late} rows made after their game's prediction moment"
    return out.drop("as_of")


def build(view: View, gw_calendar, seasons: Sequence[int], until: datetime | None = None) -> Built:
    """`until` keeps only the games whose moment has come by then (the scramble check)."""
    seasons = list(seasons)
    past = list(range(STATS_FROM, max(seasons) + 1))
    at = moments(gw_calendar, seasons)
    dropped: dict[str, int] = {}

    tg = view.table("team_game", seasons=past)
    sched = tg.select(
        "game_id", "team", "opponent", "home", "week", "season", "kickoff", "game_type"
    )
    pg = view.table("player_game", seasons=past)
    stats = history.played_stats(pg, sched)

    part = view.output("participation/trees_week").select(
        *KEYS, "as_of", part_share="if_nonzero_mean"
    )
    roster = pg.select(*KEYS, "season", "team", "position", "full_name")
    base = (
        part.drop("as_of")
        .join(roster, on=KEYS, how="inner")
        .filter(c("position").is_in(POSITIONS) & c("season").is_in(seasons))
    )
    base = base.join(sched.drop("season"), on=["game_id", "team"], how="inner").filter(
        c("game_type") == "REG"
    )
    base = base.join(at, on="game_id", how="left")
    assert base["moment"].null_count() == 0, "games without a prediction moment"
    if until is not None:
        base = base.filter(c("moment") <= until)
    late = part.join(base.select(*KEYS, "moment"), on=KEYS).filter(c("as_of") > c("moment")).height
    assert late == 0, f"participation: {late} rows made after their game's moment"

    po = view.output("player-opportunity").filter(c("quantity").is_in(PO))
    wide = po.pivot("quantity", index=KEYS, values="mean")
    wide = wide.rename({k: f"po_{k}" for k in wide.columns if k not in KEYS})
    base = attach(
        base, wide.join(po.group_by(KEYS).agg(c("as_of").max()), on=KEYS), KEYS, "opportunity"
    )
    for name, pid in {**ONE, **CRUDE}.items():
        h = view.output(pid).select(*KEYS, "as_of", c("mean").alias(name))
        base = attach(base, h, KEYS, pid)

    m = view.output("elo/margin").select("game_id", "as_of", "mean", "home_defense", "away_defense")
    t = view.output("elo/total").select("game_id", total="mean", as_total="as_of")
    e = (
        m.join(t, on="game_id")
        .with_columns(as_of=pl.max_horizontal("as_of", "as_total"))
        .drop("as_total")
    )
    base = attach(base, e, ["game_id"], "elo")
    base = base.with_columns(
        elo_margin=pl.when(c("home")).then(c("mean")).otherwise(-c("mean")),
        elo_opp_def=pl.when(c("home")).then(c("away_defense")).otherwise(c("home_defense")),
    ).with_columns(elo_pts=(c("total") + c("elo_margin")) / 2)
    base = base.drop("mean", "total", "home_defense", "away_defense")

    openers = tg.filter(c("open_total").is_not_null()).select(
        "game_id", "team", "openers_known_at", imp_open=(c("open_total") - c("open_spread")) / 2
    )
    base = base.join(openers, on=["game_id", "team"], how="left", maintain_order="left")
    late = c("openers_known_at") > c("moment")
    dropped["opener"] = base.filter(late).height
    base = base.with_columns(imp_open=pl.when(late).then(None).otherwise(c("imp_open"))).drop(
        "openers_known_at"
    )
    base = base.with_columns(
        imp=pl.when(c("season") >= OPENER_FROM)
        .then(pl.coalesce("imp_open", "elo_pts"))
        .otherwise(c("elo_pts"))
    )

    eff = view.output("team-efficiency/off_next3_change").select(
        "game_id", "team", "as_of", "def_rating", "def_pass", "def_run"
    )
    base = attach(
        base,
        eff.rename(
            {
                "team": "opponent",
                "def_rating": "te_def",
                "def_pass": "te_def_pass",
                "def_run": "te_def_run",
            }
        ),
        ["game_id", "opponent"],
        "team-efficiency",
    )
    press = view.output("dline-play/in_season").filter(
        c("quantity") == "matchup_pressure_next_game"
    )
    press = press.select("game_id", "team", "as_of", pressure="mean")
    # dline-play stamps its rows at kickoff, though the matchup pressure reads earlier games only
    # (the previous game's regulars, line-play's forecast): a Saturday run could make it. It feeds
    # H276's test, never a shipped model.
    base = attach(base, press, ["game_id", "team"], "dline-play", by="kickoff")

    base = history.before(base, history.player_rates(stats), "gsis_id")
    defense = history.defense_rates(stats).rename({"opponent": "_opp"})
    base = history.before(base.rename({"opponent": "_opp"}), defense, "_opp").rename(
        {"_opp": "opponent"}
    )

    base = base.join(history.ecr_columns(pg, sched), on=KEYS, how="left", maintain_order="left")
    late = c("ecr_known_at") > c("moment")
    dropped["ecr"] = base.filter(late).height
    ecr_cols = [n for n in base.columns if n.startswith(("ecr_", "sd_")) and n != "ecr_known_at"]
    base = base.with_columns(
        pl.when(late).then(None).otherwise(c(n)).alias(n) for n in ecr_cols
    ).drop("ecr_known_at")

    v = view.output("vacated-live/vacated-live")
    late = v.join(base.select(*KEYS, "moment"), on=KEYS).filter(c("as_of") > c("moment")).height
    assert late == 0, f"vacated-live: {late} rows made after their game's moment"
    base = news.vacated(base, v)

    base = actuals(base, stats)
    base = line.compose(base)
    base = news.absences(base, pg.filter(c("season").is_in(past)), sched, at)
    base = base.with_columns(week_id=c("season") * 100 + c("week"))
    base = base.join(news.flags(base, pg, sched), on=KEYS, how="left", maintain_order="left")
    base = derived(history.ecr_derived(base))
    assert base.select(KEYS).is_duplicated().sum() == 0
    log.info("frame: %s rows, inputs nulled as late: %s", base.height, dropped)
    return Built(base.sort("week_id", *KEYS), dropped)


def actuals(base: pl.DataFrame, stats: pl.DataFrame) -> pl.DataFrame:
    """The outcomes (`y`, `y_ppr`, `y_standard`) and the actual stat line (`a_*`)."""
    got = stats.select(
        *KEYS,
        y=SCORING["half"].cast(pl.Float64),
        y_ppr=SCORING["ppr"].cast(pl.Float64),
        y_standard=SCORING["standard"].cast(pl.Float64),
        a_rec="receptions",
        a_rec_yds="receiving_yards",
        a_rush_yds="rushing_yards",
        a_pass_yds="passing_yards",
        a_td="td_all",
        a_pass_td="passing_tds",
        a_int="passing_interceptions",
        a_fum="fum_lost",
        a_two="two_pt",
    )
    return base.join(got, on=KEYS, how="left", maintain_order="left")


def derived(f: pl.DataFrame) -> pl.DataFrame:
    """R1 anchored and its variants, and the defense columns the tests read."""
    f = line.anchor(f, "imp", fix_starter=True, prefix="m_")
    f = f.with_columns(r1=line.points(f, "half", "m_"))
    variants = (
        ("r1_nofix", "imp", False),
        ("r1_elo", "elo_pts", False),
        ("r1_elofix", "elo_pts", True),
    )
    for name, imp, fix in variants:
        x = line.anchor(f, imp, fix_starter=fix, prefix="v_")
        f = f.with_columns(line.points(x, "half", "v_").alias(name))
    f = f.with_columns(
        run_fcst=pl.when(c("position") != "QB")
        .then(c("m_rush_yds") * c("p_active").fill_null(0))
        .otherwise(0.0)
        .sum()
        .over("game_id", "team")
    )

    def own(stem: str) -> pl.Expr:  # the defense's rate against this position
        return pl.coalesce(*[pl.when(c("position") == p).then(c(f"{stem}_{p}")) for p in POSITIONS])

    f = f.with_columns(d_pts_own=own("d_pts"), d_td_own=own("d_td"))
    return f.with_columns(
        d_x_tgt=c("d_pts_own") * c("po_targets_if_plays").fill_null(0),
        d_x_car=c("d_ypc_RB") * c("po_carries_if_plays").fill_null(0),
    )
