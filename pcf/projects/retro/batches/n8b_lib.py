# ruff: noqa: E501
"""N8b shared pieces: N8's I81 absence frame (team-season fixed effect, every absence at once) with the
starter's usual snap share kept, and its weighted fit. Reads filter at the read (seal, decision 0079)."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

c = pl.col
LAST = 2024
B = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"
rng = np.random.default_rng(8)


def rd(path: str, col: str = "season") -> pl.DataFrame:
    """A parquet read that stops at LAST at the read."""
    return pl.scan_parquet(path).filter(c(col) <= LAST).collect()


db = rd(B + "interim/line-play/dropbacks.parquet")
frames = {
    "offense": db.group_by("game_id", "season", "week", team="posteam").agg(n=pl.len(), poe=c("poe").sum()),
    "defense": db.group_by("game_id", "season", "week", team="defteam").agg(n=pl.len(), poe=c("poe").sum()),
}
pgs = {
    "offense": rd(B + "interim/line_play_build/player_games.parquet").filter(c("position") == "OL").select("gsis_id", "game_id", "season", "week", "team", snaps=c("offense_snaps").fill_null(0)),
    "defense": rd(B + "interim/dline_play_build/def_player_games.parquet").filter(c("position") == "DL").select("gsis_id", "game_id", "season", "week", "team", "depth_chart_position", snaps=c("defense_snaps").fill_null(0)),
}
CFG = {"offense": (5, 0.5), "defense": (4, 0.4)}


def build(side: str, k: int | None = None, thr: float | None = None):
    k0, t0 = CFG[side]
    k, thr = k or k0, thr or t0
    tg = frames[side].filter(c("season").is_between(2016, LAST))
    p = pgs[side].filter(c("season").is_between(2016, LAST)).join(tg.select("game_id", "team"), on=["game_id", "team"])
    mx = p.group_by("game_id", "team").agg(mx=c("snaps").max())
    p = p.join(mx, on=["game_id", "team"]).with_columns(share=c("snaps") / c("mx").clip(lower_bound=1))
    ps = p.group_by("gsis_id", "team", "season").agg(
        tot=c("snaps").sum(), n_on=(c("share") >= thr).sum(), first=c("week").min(), last=c("week").max(),
        usual=c("share").filter(c("snaps") >= 5).mean())
    reg = ps.filter(c("n_on") >= 6).with_columns(rk=c("tot").rank("ordinal", descending=True).over("team", "season"))
    starters, backups = reg.filter(c("rk") <= k), reg.filter((c("rk") > k) & (c("rk") <= k + 2))

    def miss_table(grp):
        g = grp.select("gsis_id", "team", "season", "first", "last", "usual", "rk").join(tg.select("game_id", "team", "season", "week"), on=["team", "season"]).filter((c("week") >= c("first")) & (c("week") <= c("last")))
        g = g.join(p.select("gsis_id", "game_id", "snaps"), on=["gsis_id", "game_id"], how="left").with_columns(c("snaps").fill_null(0))
        return g.filter(c("snaps") < 5)
    ms, mb = miss_table(starters), miss_table(backups)
    agg = ms.group_by("game_id", "team").agg(xs=pl.len(), xw=c("usual").sum(), xhi=(c("usual") >= 0.75).sum(), xlo=(c("usual") < 0.75).sum())
    f = tg.join(agg, on=["game_id", "team"], how="left").join(mb.group_by("game_id", "team").agg(xb=pl.len()), on=["game_id", "team"], how="left")
    f = f.with_columns(c("xs", "xw", "xhi", "xlo", "xb").fill_null(0), y=c("poe") / c("n"))
    return f, starters, ms


def wfit(f, cols, nboot=1000, nperm=0, seed=8):
    r = np.random.default_rng(seed)
    f = f.with_columns(cl=c("team") + c("season").cast(pl.String))
    d = f.with_columns(*[(c(x) - (c(x) * c("n")).sum().over("cl") / c("n").sum().over("cl")).alias(f"{x}_d") for x in [*cols, "y"]]).sort("cl")
    cl = np.unique(d["cl"].to_numpy(), return_inverse=True)[1]
    X, y, w = d.select([f"{x}_d" for x in cols]).to_numpy(), d["y_d"].to_numpy(), d["n"].to_numpy().astype(float)
    K, G = len(cols), cl.max() + 1

    def stats(X):
        A = np.zeros((G, K, K)); b = np.zeros((G, K))
        for j in range(K):
            b[:, j] = np.bincount(cl, w * X[:, j] * y, G)
            for m in range(K):
                A[:, j, m] = np.bincount(cl, w * X[:, j] * X[:, m], G)
        return A, b
    A, b = stats(X)
    sol = lambda A_, b_: np.linalg.solve(A_ + 1e-12 * np.eye(K), b_)
    beta = sol(A.sum(0), b.sum(0))
    bs = [sol(A[s].sum(0), b[s].sum(0)) for s in (r.integers(0, G, G) for _ in range(nboot))]
    lo, hi = np.percentile(bs, [5, 95], axis=0)
    nl = np.full((2, K), np.nan)
    if nperm:
        order = np.argsort(cl, kind="stable"); starts = np.r_[0, np.flatnonzero(np.diff(cl[order])) + 1, len(cl)]
        nulls = []
        for _ in range(nperm):
            Xp = X.copy()
            for a, z in zip(starts[:-1], starts[1:]):
                idx = order[a:z]; Xp[idx] = X[r.permutation(idx)]
            Ap, bp = stats(Xp)
            nulls.append(sol(Ap.sum(0), bp.sum(0)))
        nl = np.percentile(nulls, [5, 95], axis=0)
    return beta, lo, hi, nl
