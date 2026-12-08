"""dline-play's team-game frame (decision 0065, calls 7-20): one row per game and offense, read from the
defense's side (`dft`), with both sides' live effects as they stood before the kickoff, last
season's retrospective prior, the expected front, and the targets.

**The base** is line-play's team-game frame (`pcf.experts.line_play.frame.team_games`): the offense's
dropbacks, sacks and hits over expected against last season's cell, PFR's pressures and yards
before contact with the league's live means, and the offense's own adjusted windows. This module
adds the defense's side and the runs.

**The live effects** (each over the side's previous 8 games whose input was known before this
kickoff, opponent-adjusted, pulled toward 0 by k):
- the offense's (`o_*`): its residual less the defense's habit before each of those games;
- the defense's (`d_*`): its residual allowed less the **offense's** habit before each of those
  games (I260's adjustment, the additive fit's one step); `d_*_raw` is the same window unadjusted;
- for sacks and hits (`sh`), PFR's pressures (`pf`), sacks (`sk`), stuffs (`st`) and PFR's yards
  before contact (`yb`).

**Targets** (outcomes, so they may use the whole season):
- the matchup's (next game): `pr_oe` pressure (participation's flag or a sack, 2016 on) less the
  league's rate in its season x down x distance x shotgun cell; `sh_t` sacks and hits the same way;
  `sk_t` sacks; `st_t` stuffs a designed run (season x down x distance); `yba` yards before contact
  a carry allowed less the season's league average (2018 on);
- the front's own (rest of season, next season): the same less the offense's season habit with
  this game left out (`fpoe`, `fst`).
"""

# ruff: noqa: E501

from __future__ import annotations

import polars as pl

from pcf.experts.dline_play import data as D
from pcf.experts.line_play import frame as LF

c = pl.col
K_HAB, K_HAB_RUN = LF.K_HABIT, LF.K_HABIT_RUN
SIDES = {  # name: (residual, count, known, the habit's pull)
    "sh": ("sh_res", "n", "db_known", K_HAB),
    "sk": ("sk_res", "n", "db_known", K_HAB),
    "pf": ("pf_res", "pf_n", "pfr_known", K_HAB),
    "st": ("st_res", "r", "r_known", K_HAB_RUN),
    "yb": ("yb_res", "car", "pfr_known", K_HAB_RUN),
}


def _habit(
    g: pl.DataFrame, by: str, res: str, n: str, known: str, k: float, out: str
) -> pl.DataFrame:
    """`by`'s habit before each game: its previous 16 known games' residual over their count plus k."""
    rows = g.filter(c(res).is_not_null()).select(
        c(by).alias("who"), "game_id", "kickoff", res, n, known
    )
    w = LF.prior_window(rows, "who", [res, n], known, LF.HAB_WINDOW, LF.HAB_LOOKBACK, "_h")
    w = w.select(c("who").alias(by), "game_id", (c(f"{res}_h") / (c(f"{n}_h") + k)).alias(out))
    return g.join(w, on=[by, "game_id"], how="left").with_columns(c(out).fill_null(0.0))


def _window(g: pl.DataFrame, by: str, x: str, n: str, known: str, tag: str) -> pl.DataFrame:
    rows = g.filter(c(x).is_not_null()).select(
        c(by).alias("who"), "game_id", "kickoff", x, n, known
    )
    w = LF.prior_window(rows, "who", [x, n], known)
    w = w.select(c("who").alias(by), "game_id", c(f"{x}_p8").alias(f"{tag}_x8"), c(f"{n}_p8").alias(f"{tag}_n8"),
                 c("n_prior").alias(f"{tag}_games"), c("known_max").alias(f"{tag}_known_max"))  # fmt: skip
    return g.join(w, on=[by, "game_id"], how="left")


def raw_inputs() -> pl.DataFrame:
    """Each game-offense row's own sums: line-play's offense frame, plus sacks' residuals, the
    matchup's pressure residual and the designed runs."""
    base = LF.team_games()
    d = LF.dropback_frame()
    cell = ["down", "dist", "shotgun"]
    sk = d.group_by("season", *cell).agg(sk_cell=c("sack").mean())
    d = d.join(
        sk.with_columns(season=c("season") + 1).rename({"sk_cell": "sk_last"}),
        on=["season", *cell],
        how="left",
    )
    d = d.join(sk, on=["season", *cell], how="left").with_columns(
        pr_exp=c("pres").mean().over("season", *cell)
    )  # fmt: skip
    a = d.group_by("game_id", "posteam").agg(
        sk_res=(c("sack") - c("sk_last")).sum(), sk_t=(c("sack") - c("sk_cell")).sum(),
        pr_r=(c("pres") - c("pr_exp")).sum(),
    ).rename({"posteam": "team"})  # fmt: skip
    r = D.load("runs")
    rc = r.group_by("season", "down", "dist").agg(st_cell=c("stuff").mean())
    r = r.join(
        rc.with_columns(season=c("season") + 1).rename({"st_cell": "st_last"}),
        on=["season", "down", "dist"],
        how="left",
    )
    r = r.join(rc, on=["season", "down", "dist"], how="left")
    ra = r.group_by("game_id", "posteam").agg(
        r=pl.len().cast(pl.Float64), stuffs=c("stuff").sum(), st_res=(c("stuff") - c("st_last")).sum(),
        st_tt=(c("stuff") - c("st_cell")).sum(), r_known=c("known_at").max(),
    ).rename({"posteam": "team"})  # fmt: skip
    keep = ["game_id", "team", "defteam", "season", "week", "kickoff", "qb_id", "n", "sh", "sacks", "sh_res", "sh_res_t",
            "pn", "db_known", "pf", "pf_n", "pf_res", "pfr_known", "car", "ybc", "yb_res", "yb_mu", "sh_adj", "sh_adj_p8", "n_p8"]  # fmt: skip
    g = (
        base.select(keep)
        .join(a, on=["game_id", "team"], how="left")
        .join(ra, on=["game_id", "team"], how="left")
    )
    # the season x down x distance rates need every season's own runs; a season without last season's cells is burn-in
    g = g.with_columns(
        sk_res=pl.when(c("season") > D.FIRST).then(c("sk_res")),
        st_res=pl.when(c("season") > D.FIRST).then(c("st_res")),
    )
    # a team-game still to be played (a live run): empty sums, so it gets its windows (n 0 only there)
    ahead = c("n") == 0
    g = g.with_columns(
        pl.when(ahead).then(0.0).otherwise(c(x)).alias(x)
        for x in ("sk_res", "sk_t", "pr_r", "r", "stuffs", "st_res", "st_tt")
    )
    return g.rename({"defteam": "dft"})


def derive(g: pl.DataFrame) -> pl.DataFrame:
    """The habits, both sides' adjusted windows, the targets. Every live column reads only rows
    known before its kickoff (the future-deletion check recomputes this on truncated rows)."""
    for s, (res, n, known, k) in SIDES.items():
        g = _habit(
            g, "team", res, n, known, k, f"oh_{s}"
        )  # the offense's habit (adjusts the defense)
        g = _habit(
            g, "dft", res, n, known, k, f"dh_{s}"
        )  # the defense's habit (adjusts the offense)
        g = g.with_columns(
            (c(res) - c(n) * c(f"oh_{s}")).alias(f"da_{s}"),
            (c(res) - c(n) * c(f"dh_{s}")).alias(f"oa_{s}"),
        )
        g = _window(g, "dft", f"da_{s}", n, known, f"d_{s}")
        g = _window(g, "dft", res, n, known, f"draw_{s}")
        g = _window(g, "team", f"oa_{s}", n, known, f"o_{s}")
    # targets
    g = g.with_columns(
        pr_oe=pl.when(c("pn") > 0).then(c("pr_r") / c("pn")), sh_t=c("sh_res_t") / c("n"), sk_tr=c("sk_t") / c("n"),
        st_t=pl.when(c("r") > 0).then(c("st_tt") / c("r")), yba=pl.when(c("car") > 0).then(c("ybc") / c("car") - c("yb_mu")),
    )  # fmt: skip
    for res, n, out in (("pr_r", "pn", "pr_loo"), ("st_tt", "r", "st_loo")):
        s, m = c(res).sum().over("team", "season"), c(n).sum().over("team", "season")
        g = g.with_columns(
            pl.when(c(n) > 0).then(((s - c(res)) / (m - c(n))).fill_nan(0.0)).alias(out)
        )
    return g.with_columns(fpoe=c("pr_oe") - c("pr_loo"), fst=c("st_t") - c("st_loo"))


def team_games(refresh: bool = False) -> pl.DataFrame:
    path = D.cache_dir() / "frame.parquet"
    if path.exists() and not refresh:
        return pl.read_parquet(path)
    g = derive(raw_inputs()).sort("kickoff", "team")
    g.write_parquet(path)
    return g
