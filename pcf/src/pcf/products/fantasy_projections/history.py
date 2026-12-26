"""Features from the box score and the schedule, each from games before the row's kickoff only
(strict as-of joins), and the ECR columns of this week and earlier ones."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.baselines.common import POSITIONS

c = pl.col
KEYS = ["gsis_id", "game_id"]
# name: (numerator, denominator, shrinkage k in denominator units, half-life in games)
RATES = {
    "catch": ("receptions", "targets", 30, 16),
    "ypt": ("receiving_yards", "targets", 50, 16),
    "ypc": ("rushing_yards", "carries", 50, 16),
    "ypa": ("passing_yards", "attempts", 150, 16),
    "intr": ("passing_interceptions", "attempts", 300, 24),
    "fumr": ("fum_lost", "touches", 300, 24),
    "two": ("two_pt", "one", 30, 24),
    "att": ("attempts", "one", 1, 4),
    "qcar": ("carries", "one", 1, 4),
}
PRIOR_THROUGH = 2018  # the position priors the rates shrink to come from these seasons
DEF_HALF_LIFE = 8


def zero(*names: str) -> pl.Expr:
    return pl.sum_horizontal(c(n).fill_null(0) for n in names)


def decayed(num: np.ndarray, den: np.ndarray, groups: np.ndarray, half_life: float):
    """Running decayed sums of num and den per group (rows in time order within group)."""
    keep = 0.5 ** (1 / half_life)
    a, b = np.empty_like(num), np.empty_like(den)
    sa = sb = 0.0
    prev = None
    for i, g in enumerate(groups):
        if g != prev:
            sa = sb = 0.0
            prev = g
        sa = sa * keep + num[i]
        sb = sb * keep + den[i]
        a[i], b[i] = sa, sb
    return a, b


def played_stats(pg: pl.DataFrame, sched: pl.DataFrame) -> pl.DataFrame:
    """One row per played skill player-game with its box score, opponent and kickoff."""
    st = pg.filter(c("stats_known_at").is_not_null() & c("fantasy_points").is_not_null())
    st = st.filter(c("position").is_in(POSITIONS)).with_columns(
        half=(c("fantasy_points") + c("fantasy_points_ppr")) / 2,
        fum_lost=zero("rushing_fumbles_lost", "receiving_fumbles_lost", "sack_fumbles_lost"),
        two_pt=zero(
            "passing_2pt_conversions", "rushing_2pt_conversions", "receiving_2pt_conversions"
        ),
        td_all=zero("rushing_tds", "receiving_tds"),
        touches=zero("receptions", "carries", "attempts"),
        one=pl.lit(1.0),
    )
    cols = sched.select("game_id", "team", "kickoff", sched_opp="opponent")
    return (
        st.join(cols, on=["game_id", "team"], how="inner")
        .drop("opponent")
        .rename({"sched_opp": "opponent"})
    )


def player_rates(st: pl.DataFrame) -> pl.DataFrame:
    """Each player's shrunk, decayed rates after each game he played."""
    priors = (
        st.filter(c("season") <= PRIOR_THROUGH)
        .group_by("position")
        .agg([(c(n).sum() / c(d).sum()).alias(r) for r, (n, d, _, _) in RATES.items()])
    )
    g = st.sort("gsis_id", "kickoff")
    ids = g["gsis_id"].to_numpy()
    out = g.select("gsis_id", at="kickoff")
    for r, (n, d, k, hl) in RATES.items():
        prior = (
            g.join(
                priors.select("position", p=r), on="position", how="left", maintain_order="left"
            )["p"]
            .fill_null(0)
            .to_numpy()
        )
        a, b = decayed(
            g[n].fill_null(0).to_numpy().astype(float),
            g[d].fill_null(0).to_numpy().astype(float),
            ids,
            hl,
        )
        out = out.with_columns(pl.Series(r, (a + k * prior) / (b + k)))
    return out


def defense_rates(st: pl.DataFrame) -> pl.DataFrame:
    """What each defense allowed after each of its games: per target (WR, TE, RB), per carry
    (RB), per attempt (QB), touchdowns and half points per game by position; decayed (8 games)
    and shrunk (4 games) to the mean of the prior seasons."""
    g = st.group_by("opponent", "game_id", "kickoff", "position").agg(
        [
            c(x).sum()
            for x in (
                "receiving_yards",
                "targets",
                "rushing_yards",
                "carries",
                "passing_yards",
                "attempts",
                "td_all",
                "passing_tds",
                "half",
            )
        ]
    )
    wide = g.select("opponent", "game_id", "kickoff").unique()
    specs = [(f"d_ypt_{p}", p, "receiving_yards", "targets", 25) for p in ("WR", "TE", "RB")]
    specs += [
        ("d_ypc_RB", "RB", "rushing_yards", "carries", 80),
        ("d_ypa_QB", "QB", "passing_yards", "attempts", 120),
        ("d_ptd_QB", "QB", "passing_tds", None, 4),
    ]
    for p in POSITIONS:
        specs.append((f"d_pts_{p}", p, "half", None, 4))
        specs.append((f"d_td_{p}", p, "td_all", None, 4))
    for name, pos, num, den, k in specs:
        part = g.filter(c("position") == pos).select(
            "opponent", "game_id", num=c(num), den=c(den) if den else pl.lit(1.0)
        )
        x = wide.join(part, on=["opponent", "game_id"], how="left").sort("opponent", "kickoff")
        early = part.join(
            wide.filter(c("kickoff").dt.year() <= PRIOR_THROUGH),
            on=["opponent", "game_id"],
            how="semi",
        )
        prior = early["num"].sum() / early["den"].sum()
        a, b = decayed(
            x["num"].fill_null(0).to_numpy().astype(float),
            x["den"].fill_null(0).to_numpy().astype(float),
            x["opponent"].to_numpy(),
            DEF_HALF_LIFE,
        )
        wide = x.drop("num", "den").with_columns(pl.Series(name, (a + k * prior) / (b + k)))
    return wide.drop("game_id").rename({"kickoff": "at"})


def before(left: pl.DataFrame, right: pl.DataFrame, by: str) -> pl.DataFrame:
    """Each left row with the latest right row (`at`) strictly before its kickoff."""
    out = left.with_columns(_t=c("kickoff") - pl.duration(seconds=1)).sort("_t")
    out = out.join_asof(right.sort("at"), left_on="_t", right_on="at", by=by, strategy="backward")
    return out.drop("_t", "at")


def ecr_columns(pg: pl.DataFrame, sched: pl.DataFrame) -> pl.DataFrame:
    """This week's ECR, last week's, the 3-week mean and the season's running expert spread."""
    e = pg.filter(c("ecr_known_at").is_not_null()).select(
        *KEYS, "season", "ecr_rank", "ecr_sd", "ecr_best", "ecr_worst", "ecr_known_at"
    )
    e = e.join(sched.select("game_id", "kickoff").unique(), on="game_id").sort("gsis_id", "kickoff")
    over = ["gsis_id", "season"]
    past_sd = c("ecr_sd").shift(1)
    e = e.with_columns(
        ecr_prev=c("ecr_rank").shift(1).over(over),
        ecr_prev3=c("ecr_rank").shift(1).rolling_mean(3, min_samples=1).over(over),
        sd_prev=past_sd.over(over),
        sd_sum=past_sd.cum_sum().over(over),
        sd_mean_past=(past_sd.cum_sum() / past_sd.cum_count()).over(over),
    )
    return e.drop("season", "kickoff")


def ecr_derived(f: pl.DataFrame) -> pl.DataFrame:
    return f.with_columns(
        ecr_log=c("ecr_rank").log(),
        ecr_inv=1 / c("ecr_rank"),
        ecr_move=c("ecr_rank") - c("ecr_prev"),
        ecr_new=c("ecr_prev").is_null().cast(pl.Float64),
        ecr_prev=c("ecr_prev").fill_null(c("ecr_rank")),
        ecr_prev3=c("ecr_prev3").fill_null(c("ecr_rank")),
    )
