"""Team room: a rank-1 SVD of each team's teammates' target and carry shares over its last 6 games; each player's loading on that one team axis."""

import numpy as np
import polars as pl

c = pl.col
G = 6


def loadings(rows: pl.DataFrame, col: str, win: pl.DataFrame, name: str) -> pl.DataFrame:
    out = []
    for g in rows.partition_by("team"):
        team = g["team"][0]
        games = win.filter(c("team") == team)["game_id"].to_list()
        players = g["gsis_id"].unique(maintain_order=True).to_list()
        pi = {p: i for i, p in enumerate(players)}
        gi = {gm: j for j, gm in enumerate(games)}
        M = np.zeros((len(players), len(games)))
        for p, gm, v in zip(g["gsis_id"].to_list(), g["game_id"].to_list(), g[col].to_list()):
            if gm in gi:
                M[pi[p], gi[gm]] = v
        u, sv, _ = np.linalg.svd(M, full_matrices=False)
        load = u[:, 0] * sv[0]
        if load.sum() < 0:
            load = -load  # the sign of an SVD axis is arbitrary; make a bigger loading mean a bigger role
        out.append(pl.DataFrame({"gsis_id": players, "team": [team] * len(players), name: load}))
    return pl.concat(out)


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    s = past.filter(c("played")).with_columns(
        t_sh=(c("targets") / c("team_targets").clip(1)).fill_null(0),
        c_sh=(c("carries") / c("team_carries").clip(1)).fill_null(0),
    )
    games = s.select("team", "game_id").unique(maintain_order=True).group_by("team").agg(
        c("game_id").tail(G))
    win = games.explode("game_id")
    rows = s.join(win, on=["team", "game_id"])
    lt = loadings(rows, "t_sh", win, "t_load")
    lc = loadings(rows, "c_sh", win, "c_load")
    r = now.join(lt, on=["gsis_id", "team"], how="left", maintain_order="left").join(
        lc, on=["gsis_id", "team"], how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", "t_load", "c_load")
