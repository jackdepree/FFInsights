"""R1: the composed stat line, then the team-points anchor (I990) and the starter fix.

Nothing is fitted per player. `compose` multiplies the experts' forecasts out. `anchor` gives each
team the touchdowns, scrimmage yards and passing touchdowns its implied points call for (slopes
fit on earlier seasons' team-games) and splits them by the players' expected shares. The starter
fix gives the expected starting QB his team's implied passing touchdowns times his forecast snap
share, in place of a split across every rostered QB (which gave him about 61% of them).
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.products.fantasy_projections.scoring import STATS, preset

c = pl.col
TEAM_KEYS = ["game_id", "team"]
YARD_SCALE = (0.7, 1.3)  # the anchor's yard scaling is held to this range
MIN_FIT_ROWS = 100


def compose(f: pl.DataFrame) -> pl.DataFrame:
    """The unanchored line (`l_*`), conditional on playing."""
    qb = c("position") == "QB"

    def z(x: str) -> pl.Expr:
        return c(x).fill_null(0.0)

    f = f.with_columns(
        l_targets=pl.when(qb).then(0.0).otherwise(z("po_targets_if_plays")),
        l_carries=pl.when(qb).then(z("qcar")).otherwise(z("po_carries_if_plays")),
        l_att=pl.when(qb).then(z("att")).otherwise(0.0),
    )
    rush = c("l_carries") * z("ypc")
    f = f.with_columns(
        l_rec=c("l_targets") * z("catch"),
        l_rec_yds=pl.when(qb).then(0.0).otherwise(c("cr_rec").fill_null(c("l_targets") * z("ypt"))),
        l_rush_yds=pl.when(qb)
        .then(c("cr_qbr").fill_null(rush))
        .otherwise(c("cr_rush").fill_null(rush)),
        l_pass_yds=pl.when(qb).then(c("cr_pass").fill_null(c("l_att") * z("ypa"))).otherwise(0.0),
        l_td=z("td_skill"),
        l_pass_td=pl.when(qb).then(z("td_thrown")).otherwise(0.0),
        l_int=c("l_att") * z("intr"),
        l_two=z("two"),
    )
    return f.with_columns(l_fum=(c("l_rec") + c("l_carries") + c("l_att")) * z("fumr"))


def team_fits(f: pl.DataFrame, imp: str, seasons: Sequence[int]) -> pl.DataFrame:
    """Per season, the slope and intercept of team TDs, passing TDs and scrimmage yards on the
    implied points `imp`, from earlier seasons' team-games. Seasons with too little history are
    left out (their rows stay unanchored)."""
    teams = f.group_by(*TEAM_KEYS, "season").agg(
        td=c("a_td").sum(),
        ptd=c("a_pass_td").sum(),
        yds=(c("a_rec_yds") + c("a_rush_yds")).sum(),
        imp=c(imp).first(),
    )
    fits = []
    for season in seasons:
        past = teams.filter((c("season") < season) & c("imp").is_not_null() & (c("yds") > 0))
        if past.height < MIN_FIT_ROWS:
            continue
        row = {"season": season}
        for col in ("td", "ptd", "yds"):
            slope, icpt = np.polyfit(past["imp"].to_numpy(), past[col].to_numpy().astype(float), 1)
            row[f"slope_{col}"], row[f"icpt_{col}"] = float(slope), float(icpt)
        fits.append(row)
    schema = {"season": f.schema["season"]} | {
        f"{k}_{col}": pl.Float64 for col in ("td", "ptd", "yds") for k in ("slope", "icpt")
    }
    return pl.DataFrame(fits, schema=schema)


def starter() -> pl.Expr:
    """The team's expected starting QB: the highest Saturday forecast of snap share x active."""
    w = (
        pl.when(c("position") == "QB")
        .then(c("part_share").fill_null(0) * c("p_active").fill_null(0))
        .otherwise(0.0)
    )
    return (c("position") == "QB") & (w > 0) & (w == w.max().over(TEAM_KEYS))


def anchor(f: pl.DataFrame, imp: str, fix_starter: bool = True, prefix: str = "m_") -> pl.DataFrame:
    """The anchored line in `prefix` columns (`m_*`): each stat of `STATS`."""
    fits = team_fits(f, imp, sorted(f["season"].unique().to_list()))
    clash = set(fits.columns) - {"season"}
    # A fitted column named like an outcome once replaced it (a leak); never again.
    assert not clash & set(f.columns), f"fit columns collide: {sorted(clash & set(f.columns))}"
    x = f.join(fits, on="season", how="left", maintain_order="left")
    yds = (c("l_rec_yds") + c("l_rush_yds")) * c("p_active").fill_null(0)
    x = x.with_columns(_yds=yds).with_columns(
        s_td=c("td_skill").sum().over(TEAM_KEYS),
        s_ptd=c("td_thrown").sum().over(TEAM_KEYS),
        s_yds=c("_yds").sum().over(TEAM_KEYS),
    )
    has = c(imp).is_not_null() & c("slope_td").is_not_null()
    scale = (
        pl.when(has)
        .then(((c("icpt_yds") + c("slope_yds") * c(imp)) / c("s_yds")).clip(*YARD_SCALE))
        .otherwise(1.0)
    )
    team_ptd = c("icpt_ptd") + c("slope_ptd") * c(imp)
    pass_td = (
        pl.when(has & (c("l_pass_td") > 0))
        .then(c("l_pass_td") / c("s_ptd") * team_ptd)
        .otherwise(c("l_pass_td"))
    )
    if fix_starter:
        x = x.with_columns(_starter=starter())
        pass_td = (
            pl.when(has & c("_starter") & (c("l_pass_td") > 0))
            .then(team_ptd * c("part_share"))
            .otherwise(pass_td)
        )
    x = x.with_columns(
        **{
            prefix + "td": pl.when(has)
            .then(c("l_td") / c("s_td") * (c("icpt_td") + c("slope_td") * c(imp)))
            .otherwise(c("l_td")),
            prefix + "pass_td": pass_td,
            prefix + "rec_yds": c("l_rec_yds") * scale,
            prefix + "rush_yds": c("l_rush_yds") * scale,
            prefix + "pass_yds": c("l_pass_yds") * scale,
            prefix + "rec": c("l_rec"),
            prefix + "int": c("l_int"),
            prefix + "fum": c("l_fum"),
            prefix + "two": c("l_two"),
        }
    )
    return f.with_columns(x.select(prefix + s for s in STATS))


def points(f: pl.DataFrame, fmt: str, prefix: str = "m_") -> pl.Series:
    return f.select(preset(fmt).points(prefix).alias("p"))["p"]
