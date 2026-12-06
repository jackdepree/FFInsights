"""The ball carrier's rating, and the front's run rating net of him (I442, night batch N13;
dline-run's H176, F415, F416; decision 0080).

- **The carrier's rating** as of a kickoff: his outcome over expected, summed over every earlier
  carry known before that kickoff, over (carries + `K_RUSHER`). A carrier never seen rates 0.
- **A run net of the carrier:** the run's residual less his rating as of that game's kickoff.
- **The front's net columns:** v2's run columns (`d_st`, `o_st`, `prior_st`) rebuilt the same way on
  net residuals (`d_sn`, `o_sn`, `prior_sn`). The targets (`st_t`, `fst`) are unchanged.

The candidate didn't replace v2's columns (RESULTS in `projects/retro/batches/N13.md`); the
carrier's rating is here for the models that may want it (I443, I444).
"""

# ruff: noqa: E501
from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.dline_play import frame as F
from pcf.experts.dline_play import ladder as L

c = pl.col
K_RUSHER = 100.0  # carries (dline-run's rule)


def as_of_rating(carries: pl.DataFrame, who: pl.DataFrame, k: float = K_RUSHER) -> pl.DataFrame:
    """`who` (rusher_id, kickoff, any other columns) with `rus` and `rus_n`: the carrier's rating
    over the `carries` (rusher_id, resid, known_at) known strictly before the kickoff."""
    cum = (
        carries.filter(c("rusher_id").is_not_null(), c("resid").is_not_null())
        .group_by("rusher_id", "known_at")
        .agg(s=c("resid").sum(), n=pl.len())
        .sort("known_at")
        .with_columns(cs=c("s").cum_sum().over("rusher_id"), cn=c("n").cum_sum().over("rusher_id"))
        .select("rusher_id", "known_at", "cs", "cn")
    )
    out = who.sort("kickoff").join_asof(
        cum, left_on="kickoff", right_on="known_at", by="rusher_id", strategy="backward",
        allow_exact_matches=False, check_sortedness=False,
    )  # fmt: skip
    return out.with_columns(
        rus=c("cs").fill_null(0.0) / (c("cn").fill_null(0) + k), rus_n=c("cn").fill_null(0)
    ).drop("cs", "cn", "known_at", strict=False)


def net_team_games(
    runs: pl.DataFrame, g: pl.DataFrame, first: int, k: float = K_RUSHER
) -> pl.DataFrame:
    """Per game and offense: `sn_res` (net stuffs over last season's down-and-distance rate, summed)
    and `sn_tt` (over the same season's rate). `runs`: game_id, posteam, season, down, dist, stuff,
    rusher_id, known_at. `g`: game_id, team, kickoff. `first`: the burn-in season (no last season)."""
    cell = runs.group_by("season", "down", "dist").agg(cell=c("stuff").mean())
    r = runs.join(
        cell.with_columns(season=c("season") + 1).rename({"cell": "last"}),
        on=["season", "down", "dist"], how="left",
    ).join(cell, on=["season", "down", "dist"], how="left")  # fmt: skip
    r = r.join(
        g.select("game_id", c("team").alias("posteam"), "kickoff"), on=["game_id", "posteam"]
    )
    r = r.with_columns(resid=c("stuff") - c("last"))
    who = as_of_rating(r, r.select("game_id", "play_id", "rusher_id", "kickoff"), k)
    r = r.join(who.select("game_id", "play_id", "rus"), on=["game_id", "play_id"], how="left")
    return (
        r.group_by("game_id", "posteam")
        .agg(
            sn_res=(c("resid") - c("rus")).sum(),
            sn_tt=(c("stuff") - c("cell") - c("rus")).sum(),
        )
        .with_columns(sn_res=pl.when(~c("game_id").str.starts_with(str(first))).then(c("sn_res")))
        .rename({"posteam": "team"})
    )


def net_columns(g: pl.DataFrame, net: pl.DataFrame) -> pl.DataFrame:
    """`g` (dline-play's features) with `d_sn`, `o_sn`, `prior_sn` and the season sums `fsn`
    (net, the offense's season habit out), built exactly as `d_st`, `o_st`, `prior_st` are."""
    g = g.join(net, on=["game_id", "team"], how="left")
    g = F._habit(g, "team", "sn_res", "r", "r_known", F.K_HAB_RUN, "oh_sn")
    g = F._habit(g, "dft", "sn_res", "r", "r_known", F.K_HAB_RUN, "dh_sn")
    g = g.with_columns(
        da_sn=c("sn_res") - c("r") * c("oh_sn"), oa_sn=c("sn_res") - c("r") * c("dh_sn")
    )
    g = F._window(g, "dft", "da_sn", "r", "r_known", "d_sn")
    g = F._window(g, "team", "oa_sn", "r", "r_known", "o_sn")
    s, m = c("sn_tt").sum().over("team", "season"), c("r").sum().over("team", "season")
    g = g.with_columns(
        fsn=pl.when(c("r") > 0).then(
            c("sn_tt") / c("r") - ((s - c("sn_tt")) / (m - c("r"))).fill_nan(0.0)
        )
    )
    kd = L._k(g.filter(c("da_sn").is_not_null()), "da_sn", "r", "dft", L.FIRSTS["st"])
    ko = L._k(g.filter(c("oa_sn").is_not_null()), "oa_sn", "r", "team", L.FIRSTS["st"])
    kf = L._k(
        g.filter(c("fsn").is_not_null()).with_columns(x=c("fsn") * c("r")), "x", "r", "dft", 2006
    )
    g = g.with_columns(L._kcol(kd).alias("k_d_sn"), L._kcol(ko).alias("k_o_sn"))
    g = g.with_columns(
        d_sn=c("d_sn_x8") / (c("d_sn_n8") + c("k_d_sn")),
        o_sn=c("o_sn_x8") / (c("o_sn_n8") + c("k_o_sn")),
    )
    ts = g.group_by("dft", "season").agg(x=(c("fsn") * c("r")).sum(), r_s=c("r").sum())
    ts = ts.with_columns(
        prior_sn=c("x")
        / (
            c("r_s")
            + c("season").map_elements(lambda t: kf.get(int(t), np.nan), return_dtype=pl.Float64)
        )
    )
    g = g.join(
        ts.select("dft", season=c("season") + 1, prior_sn="prior_sn"),
        on=["dft", "season"],
        how="left",
    )
    return g.sort("kickoff", "dft")
