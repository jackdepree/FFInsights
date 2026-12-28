# ruff: noqa: E501
"""war's board (the CEO's outputs): each player's points over replacement and wins beside VOE's,
a stabilization grade, next season's range, and kickers and punters as the gut check."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.experts.war import ratings as R
from pcf.experts.war.data import Frames

c = pl.col
LOW_SNAPS = (100, 400)  # the plus-minus groups' replacement: the 25th percentile of these
PLUS_MINUS = (*R.ONE_SEASON, *R.POOLED)


def points_per_win(games: pl.DataFrame, before: int) -> float:
    """1 / the slope of a team's wins on its season point differential, in seasons before."""
    g = games.filter((c("game_type") == "REG") & (c("season") < before) & c("margin").is_not_null())
    t = g.group_by("team", "season").agg(
        wins=(c("margin") > 0).sum() + 0.5 * (c("margin") == 0).sum(), diff=c("margin").sum()
    )
    slope = np.polyfit(t["diff"].to_numpy(), t["wins"].to_numpy(), 1)[0]
    return float(1 / slope)


def replacement(rates: pl.DataFrame) -> pl.DataFrame:
    """Each row's `repl`: 0 for the touch groups (their rate is already over replacement), the
    25th percentile of the group's low-snap players otherwise."""
    q = rates.filter(c("grp").is_in(list(PLUS_MINUS)) & c("n").is_between(*LOW_SNAPS))
    q = q.group_by("season", "grp").agg(repl=c("rate").quantile(R.REPL_Q))
    return rates.join(q, on=["season", "grp"], how="left").with_columns(c("repl").fill_null(0))


def volume(
    plays: pl.DataFrame, rates: pl.DataFrame, counted: pl.DataFrame | None = None
) -> pl.DataFrame:
    """Each row's `vol`, the plays its rate stands on: touches for the touch groups, plays on the
    field otherwise."""
    t = (R.involvements(plays) if counted is None else counted).group_by("pid", "season", "grp").agg(k=pl.len())
    x = rates.join(t, on=["pid", "season", "grp"], how="left")
    return x.with_columns(
        vol=pl.when(c("grp").is_in(list(R.TOUCH))).then(c("k").fill_null(0)).otherwise(c("n"))
    ).drop("k")


def ratings_table(
    f: Frames,
    on,
    m,
    raw_gate: pl.DataFrame,
    voe_raw: pl.DataFrame,
    k: pl.DataFrame,
    names: pl.DataFrame | None = None,
    counted: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """Per player-season: rate, replacement, points, the stabilization grade, the group's mean rate
    and VOE's points over its own replacement."""
    x = raw_gate.select("pid", "season", "side", "grp", "n", "rate", "team")
    x = replacement(x)
    x = volume(f.plays, x, counted)
    x = x.with_columns(
        points=(c("rate") - c("repl")) * c("n"), gmean=c("rate").mean().over("season", "grp")
    )
    kk = k.filter(c("grp") != "hits").select("season", "grp", "k")
    x = x.join(kk, on=["season", "grp"], how="left").with_columns(
        grade=c("vol") / (c("vol") + c("k"))
    )
    v = replacement(voe_raw.rename({"v": "rate"}).filter(c("grp").is_not_null()))
    v = v.select("pid", "season", "side", voe_points=(c("rate") - c("repl")) * c("n"))
    return x.join(v, on=["pid", "season", "side"], how="left").drop("k")


FLAG_GAP = 0.4  # percentile points within the position group


def flags(board: pl.DataFrame) -> pl.DataFrame:
    """`disagree`: his percentile by `war_season` within his group less his percentile by `voe_war`;
    `flag`: 40+ points apart. Run it on the FINAL `war_season` (decision 0150). Both values are read
    at the board's three printed decimals, so the flags can be recomputed from the file."""
    pct = {
        k: c(k).round(3).rank("average").over("grp") / pl.len().over("grp")
        for k in ("war_season", "voe_war")
    }
    x = board.with_columns(disagree=pct["war_season"] - pct["voe_war"])
    # rounded, so exactly 40 points (0.39999999999999997 in floats) counts
    return x.with_columns(flag=c("disagree").abs().round(9) >= FLAG_GAP)


PRIORS = ("plain", "intercept", "contract")


def _prior(x: pl.DataFrame, pairs: pl.DataFrame, form: str, min_rows: int) -> pl.DataFrame:
    """Each row's prior (a + b x contract percentile), a and b fit by group on the season pairs
    before its season: next rate = grade x this rate + (1 - grade) x prior."""
    out = []
    for (s, g), rows in x.group_by("season", "grp"):
        past = pairs.filter((c("season") < s - 1) & (c("grp") == g))
        a = b = 0.0
        if form != "plain" and past.height >= min_rows:
            w = 1 - past["grade"].fill_null(0).to_numpy()
            cols = [w, w * past["pct"].to_numpy()] if form == "contract" else [w]
            y = past["y"].to_numpy() - past["grade"].fill_null(0).to_numpy() * past["cr"].to_numpy()
            fit = np.linalg.lstsq(np.column_stack(cols), y, rcond=None)[0]
            a, b = float(fit[0]), float(fit[1]) if form == "contract" else 0.0
        out.append(rows.with_columns(prior=a + b * c("pct")))
    return pl.concat(out)


def next_ranges(
    t: pl.DataFrame,
    tests: Sequence[int],
    min_rows: int = 100,
    contracts: pl.DataFrame | None = None,
    form: str = "plain",
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Next season's rate, centred on the group: mean = grade x this season's centred rate, the
    range from the errors of earlier season pairs in the same group (decision 0098). Returns
    (the rows with mean/q10/q50/q90, the out-of-sample pairs for coverage)."""
    x = t.with_columns(cr=c("rate") - c("gmean"))
    if contracts is None:
        x = x.with_columns(pct=pl.lit(0.0))
    else:
        x = x.join(
            contracts.select("pid", "side", "season", pct="x"),
            on=["pid", "side", "season"],
            how="left",
        )
        x = x.with_columns(c("pct").fill_null(0.0))
    nxt = t.select("pid", "side", season=c("season") - 1, y=c("rate") - c("gmean"), n_next=c("n"))
    pairs = x.join(nxt, on=["pid", "side", "season"]).filter(c("n_next") >= 100)
    x = _prior(x, pairs, form, min_rows)
    x = x.with_columns(mean=c("grade") * c("cr") + (1 - c("grade").fill_null(0)) * c("prior"))
    pairs = (
        x.join(nxt, on=["pid", "side", "season"])
        .filter(c("n_next") >= 100)
        .with_columns(err=c("y") - c("mean"))
    )
    bands = []
    for s in sorted({*tests, *t["season"].unique().to_list()}):
        past = pairs.filter(c("season") < s - 1) if s - 1 > t["season"].min() else pairs.head(0)
        if past.height < min_rows:
            past = (
                pairs.filter(c("season") < s)
                if pairs.filter(c("season") < s).height >= min_rows
                else pairs.head(0)
            )
        if past.height:
            bands.append(
                past.group_by("grp")
                .agg(
                    e10=c("err").quantile(0.1),
                    e50=c("err").quantile(0.5),
                    e90=c("err").quantile(0.9),
                )
                .with_columns(season=pl.lit(s, pl.Int32))
            )
    b = pl.concat(bands)
    out = x.join(b, on=["grp", "season"], how="left").with_columns(
        q10=c("mean") + c("e10"), q50=c("mean") + c("e50"), q90=c("mean") + c("e90")
    )
    out = out.drop("e10", "e50", "e90", "cr", "pct", "prior")
    scored = (
        pairs.filter(c("season").is_in(list(tests)))
        .join(
            out.select("pid", "side", "season", "q10", "q50", "q90"), on=["pid", "side", "season"]
        )
        .drop_nulls("q10")
    )
    return out, scored


# ---------------------------------------------------------------- the special-teams gut check
def specialists(kicks: pl.DataFrame, season: int, ppw: float) -> pl.DataFrame:
    """Kickers' points over expected (field goals by distance, extra points at the earlier rate)
    and punters' EPA over the earlier average punt from the same yard line, in one season."""
    past, now = kicks.filter(c("season") < season), kicks.filter(c("season") == season)
    fg = past.filter((c("play_type") == "field_goal") & c("kick_distance").is_not_null())
    model = LogisticRegression(C=1e6).fit(
        fg["kick_distance"].to_numpy().reshape(-1, 1),
        (fg["field_goal_result"] == "made").to_numpy(),
    )
    xp_rate = float(
        (past.filter(c("play_type") == "extra_point")["extra_point_result"] == "good").mean()
    )
    f_ = now.filter((c("play_type") == "field_goal") & c("kick_distance").is_not_null())
    p = model.predict_proba(f_["kick_distance"].to_numpy().reshape(-1, 1))[:, 1]
    f_ = f_.select(
        pid="kicker_player_id",
        pts=3 * ((c("field_goal_result") == "made").cast(pl.Float64) - pl.Series(p)),
        chances=pl.lit(1),
        worth=pl.lit(3.0),
    )
    x_ = now.filter(c("play_type") == "extra_point").select(
        pid="kicker_player_id",
        pts=(c("extra_point_result") == "good").cast(pl.Float64) - xp_rate,
        chances=pl.lit(1),
        worth=pl.lit(1.0),
    )
    kick = (
        pl.concat([f_, x_], how="vertical_relaxed").drop_nulls("pid").with_columns(grp=pl.lit("K"))
    )
    yl = (c("yardline_100") // 10).alias("yl")
    base = (
        past.filter((c("play_type") == "punt") & c("epa").is_not_null())
        .group_by(yl)
        .agg(mu=c("epa").mean())
    )
    pu = (
        now.filter(
            (c("play_type") == "punt")
            & c("epa").is_not_null()
            & c("punter_player_id").is_not_null()
        )
        .with_columns(yl)
        .join(base, on="yl", how="left")
    )
    punt = pu.select(
        pid="punter_player_id",
        pts=c("epa") - c("mu").fill_null(0),
        chances=pl.lit(1),
        worth=c("epa").abs(),
        grp=pl.lit("P"),
    )
    out = (
        pl.concat([kick, punt], how="diagonal_relaxed")
        .group_by("pid", "grp")
        .agg(points=c("pts").sum(), chances=c("chances").sum(), worth=c("worth").sum())
    )
    return out.with_columns(wins=c("points") / ppw, season=pl.lit(season))
