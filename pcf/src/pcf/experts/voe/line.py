# ruff: noqa: E501
"""Each lineman (the CEO's H180, H182, I456; decision 0072 calls 8-10).

- Run credit follows the run's gap and direction to a primary spot (off left tackle: the left
  tackle); schemes split a play's credit between the primary spot and the other four:
  `even` (0.2 each), `p50` (0.5 / 0.125), `p80` (0.8 / 0.05). Pass plays are credited evenly (the
  unit). A stand-in is credited only for the plays he plays.
- A lineman's value is the credited smoothed outcome over his credited plays, shrunk (`K_OL`).
- `knockout`: the linear play model's knockout for each player (his coefficient is the expected
  cell; the realized cell adds his plays' leftover): the old VOE's four cells, ridge only.
"""

from __future__ import annotations

import polars as pl

from pcf.experts.voe import values as V

c = pl.col
SPOTS = ["LT", "LG", "C", "RG", "RT"]
SCHEMES = {"even": None, "p50": 0.5, "p80": 0.8}


def primary(gap: pl.Expr, loc: pl.Expr) -> pl.Expr:
    return (
        pl.when(loc == "left").then(pl.when(gap == "guard").then(pl.lit("LG")).otherwise(pl.lit("LT")))
        .when(loc == "right").then(pl.when(gap == "guard").then(pl.lit("RG")).otherwise(pl.lit("RT")))
        .when(loc == "middle").then(pl.lit("C"))
        .otherwise(pl.lit(None, dtype=pl.String))
    )  # fmt: skip


def linemen(p: pl.DataFrame, on: pl.DataFrame) -> pl.DataFrame:
    """One row per offensive lineman and play: his spot, whether the run's primary spot is his."""
    ol = on.filter((c("group") == "OL") & (c("side") == "offense") & c("position").is_in(SPOTS))
    q = p.select("game_id", "play_id", "pass", "sresid", "run_gap", "run_location")
    q = q.with_columns(prim=primary(c("run_gap"), c("run_location")))
    return ol.select("game_id", "play_id", "gsis_id", "season", "team", spot="position").join(
        q, on=["game_id", "play_id"])  # fmt: skip


def credited(lm: pl.DataFrame, scheme: str, runs_only: bool = False) -> pl.DataFrame:
    """gsis_id, season, x, n: credited outcome and credited plays (weights)."""
    q = c("prim")
    if scheme == "even":
        w_run = pl.lit(0.2)
    else:
        a = SCHEMES[scheme]
        w_run = pl.when(q.is_null()).then(0.2).when(q == c("spot")).then(a).otherwise((1 - a) / 4)
    w = pl.when(c("pass") == 1).then(0.2).otherwise(w_run)
    d = lm.filter(c("pass") == 0) if runs_only else lm
    d = d.with_columns(w=w)
    return d.group_by("gsis_id", "season").agg(x=(c("w") * c("sresid")).sum(), n=c("w").sum())


def value(t: pl.DataFrame, k: float = V.K_OL, pooled: bool = False) -> pl.DataFrame:
    return V.value(t, k, pooled).select("gsis_id", "season", "v")


def team_of(lm: pl.DataFrame) -> pl.DataFrame:
    return (lm.group_by("gsis_id", "season", "team").agg(n=pl.len())
            .sort(["n", "team"], descending=[True, False]).group_by("gsis_id", "season", maintain_order=True).first()
            .select("gsis_id", "season", "team"))  # fmt: skip


def kept_pairs(lm: pl.DataFrame, scheme: str, floor_plays: int = 200) -> pl.DataFrame:
    """Season pairs of a lineman's run credit per credited play (pcf.validation.owners' shape)."""
    t = credited(lm, scheme, runs_only=True).filter(
        c("n") >= floor_plays * (0.2 if scheme == "even" else 0.2)
    )
    t = t.with_columns(rate=c("x") / c("n")).join(team_of(lm), on=["gsis_id", "season"])
    nxt = t.select("gsis_id", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
    p = t.join(nxt, on=["gsis_id", "season"])
    return p.select(
        pid="gsis_id", season="season", rate="rate", rate_n="rate_n", moved=c("team") != c("team_n")
    )


def knockout(on: pl.DataFrame, pm: pl.DataFrame, col: str = "sresid") -> pl.DataFrame:
    """Per player-season the ridge play model's two cells (his own season's fit, so a value for
    season s uses plays of s only): `ko_exp` = his coefficient (with him less without him on
    every play he is on); `ko_real` = that plus his plays' leftover (what happened less the model
    without him), shrunk by n / (n + 300)."""
    b = pm.select("gsis_id", "season", "pm")
    x = on.select("game_id", "play_id", "gsis_id", "season", "side", col).join(
        b, on=["gsis_id", "season"], how="left"
    )
    x = x.with_columns(sg=pl.when(c("side") == "offense").then(1.0).otherwise(-1.0)).with_columns(
        term=c("sg") * c("pm").fill_null(0.0)
    )
    pred = x.group_by("game_id", "play_id").agg(pred=c("term").sum(), y=c(col).first())
    pred = pred.with_columns(left=c("y") - c("y").mean().over(pl.lit(1)) - c("pred"))
    j = x.select("game_id", "play_id", "gsis_id", "season", "sg").join(
        pred.select("game_id", "play_id", "left"), on=["game_id", "play_id"]
    )
    g = j.group_by("gsis_id", "season").agg(m=(c("sg") * c("left")).mean(), n=pl.len())
    return g.join(b, on=["gsis_id", "season"]).select(
        "gsis_id", "season", ko_exp=c("pm"), ko_real=c("pm") + c("m") * c("n") / (c("n") + 300.0))  # fmt: skip
