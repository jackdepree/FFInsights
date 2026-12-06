# ruff: noqa: E501
"""N8 / I81: linemen's absences on pressure, not EPA. I73's design (team-season fixed effect, every
absence at once, shuffled null, non-regular placebo) with pressure over expected (line-play's
`poe` per dropback, from context-live's pressure chances) as the outcome. 2016-2024.
Offense frame: a team's pressure over expected allowed by dropback; x = starting offensive linemen
who missed the whole game. Defense frame: pressure over expected made; x = starting defensive linemen missed.
Starters: a team-season's top 5 OL / top 4 DL by snaps, among players with >= 6 games at 50% (OL) or 40% (DL) of the
team's busiest lineman's snaps. Missed: under 5 snaps in a game of his stint with the team (first to last game)."""

from __future__ import annotations

import numpy as np
import polars as pl

c = pl.col
B = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/"
rng = np.random.default_rng(8)
db = pl.read_parquet(B + "line-play/dropbacks.parquet")
frames = {
    "offense": db.group_by("game_id", "season", "week", team="posteam").agg(n=pl.len(), poe=c("poe").sum()),
    "defense": db.group_by("game_id", "season", "week", team="defteam").agg(n=pl.len(), poe=c("poe").sum()),
}
pgs = {
    "offense": pl.read_parquet(B + "line_play_build/player_games.parquet").filter(c("position") == "OL").select("gsis_id", "game_id", "season", "week", "team", snaps=c("offense_snaps").fill_null(0)),
    "defense": pl.read_parquet(B + "dline_play_build/def_player_games.parquet").filter(c("position") == "DL").select("gsis_id", "game_id", "season", "week", "team", snaps=c("defense_snaps").fill_null(0)),
}
CFG = {"offense": (5, 0.5), "defense": (4, 0.4)}


def build(side: str):
    k, thr = CFG[side]
    tg = frames[side].filter(c("season").is_between(2016, 2024))
    p = pgs[side].filter(c("season").is_between(2016, 2024)).join(tg.select("game_id", "team"), on=["game_id", "team"])
    mx = p.group_by("game_id", "team").agg(mx=c("snaps").max())
    p = p.join(mx, on=["game_id", "team"]).with_columns(share=c("snaps") / c("mx").clip(lower_bound=1))
    ps = p.group_by("gsis_id", "team", "season").agg(
        tot=c("snaps").sum(), n_on=(c("share") >= thr).sum(), first=c("week").min(), last=c("week").max(), prior_dummy=pl.len())
    reg = ps.filter(c("n_on") >= 6).with_columns(rk=c("tot").rank("ordinal", descending=True).over("team", "season"))
    starters, backups = reg.filter(c("rk") <= k), reg.filter((c("rk") > k) & (c("rk") <= k + 2))
    # his own earlier pressure numbers: the team's mean poe per dropback in his earlier games played (shrunk), walk-forward
    played = p.filter(c("share") >= thr).join(tg.select("game_id", "team", "n", "poe"), on=["game_id", "team"]).sort("season", "week")
    def miss_table(grp):
        g = grp.select("gsis_id", "team", "season", "first", "last").join(tg.select("game_id", "team", "season", "week"), on=["team", "season"]).filter((c("week") >= c("first")) & (c("week") <= c("last")))
        g = g.join(p.select("gsis_id", "game_id", "snaps"), on=["gsis_id", "game_id"], how="left").with_columns(c("snaps").fill_null(0))
        return g.filter(c("snaps") < 5)
    ms, mb = miss_table(starters), miss_table(backups)
    # prior: mean poe/n over his earlier played games (any season), shrunk 15 games to 0
    pl_ = played.with_columns(t=c("season") * 100 + c("week")).sort("gsis_id", "t")
    pl_ = pl_.with_columns(
        cs_poe=c("poe").cum_sum().over("gsis_id") - c("poe"), cs_n=c("n").cum_sum().over("gsis_id") - c("n"), cs_g=pl.int_range(pl.len()).over("gsis_id"))
    pri = pl_.select("gsis_id", "season", "week", prior=(c("cs_poe") / (c("cs_n") + 15 * 37).clip(lower_bound=1)))
    # for a missed game use his latest earlier prior
    allg = pri.with_columns(t=c("season") * 100 + c("week")).sort("gsis_id", "t")
    ms = ms.with_columns(t=c("season") * 100 + c("week")).sort("gsis_id", "t").join_asof(allg.select("gsis_id", "t", "prior"), on="t", by="gsis_id", strategy="backward").with_columns(c("prior").fill_null(0.0))
    f = tg.join(ms.group_by("game_id", "team").agg(xs=pl.len(), xp=c("prior").sum()), on=["game_id", "team"], how="left").join(mb.group_by("game_id", "team").agg(xb=pl.len()), on=["game_id", "team"], how="left")
    f = f.with_columns(c("xs", "xp", "xb").fill_null(0), y=c("poe") / c("n"))
    return f, starters, ms


def wfit(f, cols, nboot=1000, nperm=300):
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
    beta = np.linalg.solve(A.sum(0) + 1e-12 * np.eye(K), b.sum(0))
    bs = []
    for _ in range(nboot):
        s = rng.integers(0, G, G)
        bs.append(np.linalg.solve(A[s].sum(0) + 1e-12 * np.eye(K), b[s].sum(0)))
    lo, hi = np.percentile(bs, [5, 95], axis=0)
    # shuffled null: permute the whole x rows among games within each team-season
    order = np.argsort(cl, kind="stable"); starts = np.r_[0, np.flatnonzero(np.diff(cl[order])) + 1, len(cl)]
    nulls = []
    for _ in range(nperm):
        Xp = X.copy()
        for a, z in zip(starts[:-1], starts[1:]):
            idx = order[a:z]; Xp[idx] = X[rng.permutation(idx)]
        Ap, bp = stats(Xp)
        nulls.append(np.linalg.solve(Ap.sum(0) + 1e-12 * np.eye(K), bp.sum(0)))
    nl = np.percentile(nulls, [5, 95], axis=0) if nulls else np.full((2, K), np.nan)
    return beta, lo, hi, nl, d, X, y, w


out = []
for side in ("offense", "defense"):
    f, starters, ms = build(side)
    seasons = f.filter(c("xs") > 0).group_by("season").agg(pl.len()).sort("season")
    tag = "OL allowed" if side == "offense" else "DL made"
    print(f"\n=== {side}: {f.height} team-games; starters {starters.height}; starter-misses {int(f['xs'].sum())}; team-games with a miss {f.filter(c('xs')>0).height}; mean {f['y'].mean()*100:+.3f} pts")
    beta, lo, hi, nl, d, X, y, w = wfit(f, ["xs", "xb"])
    for i, nm in enumerate(["starter missing (per man)", "backup (rank 6-7) missing, placebo"]):
        print(f"  {nm}: {100*beta[i]:+.3f} pts of pressure rate (90% {100*lo[i]:+.3f} to {100*hi[i]:+.3f}); shuffled null 90% {100*nl[0][i]:+.3f} to {100*nl[1][i]:+.3f}")
        out.append({"side": side, "term": nm, "season": "pooled", "beta_pts": 100 * beta[i], "lo": 100 * lo[i], "hi": 100 * hi[i], "null_lo": 100 * nl[0][i], "null_hi": 100 * nl[1][i]})
    # does the size follow his earlier numbers (pressure rate of his team in his earlier games)?
    beta2, lo2, hi2, nl2, *_ = wfit(f, ["xs", "xp"], nperm=200)
    sgn = -1 if side == "offense" else 1  # a good protector has a low prior poe; a good rusher a high one; sign-flip OL so + = follows the player
    print(f"  size follows his own earlier pressure number (sign set so + means follows): {sgn*beta2[1]:+.3f} per unit of summed prior (90% {sgn*(hi2[1] if sgn<0 else lo2[1]):+.3f} to {sgn*(lo2[1] if sgn<0 else hi2[1]):+.3f}); the flat part {100*beta2[0]:+.3f} pts")
    out.append({"side": side, "term": "follows prior (sign set +)", "season": "pooled", "beta_pts": sgn * beta2[1], "lo": min(sgn * lo2[1], sgn * hi2[1]), "hi": max(sgn * lo2[1], sgn * hi2[1]), "null_lo": np.nan, "null_hi": np.nan})
    f = f.with_columns(ydm=c("y") - (c("y") * c("n")).sum().over("team", "season") / c("n").sum().over("team", "season"))
    msk = f.filter(c("xs") > 0)
    r = float(np.corrcoef(msk["ydm"].to_numpy(), (msk["xp"] / msk["xs"]).to_numpy())[0, 1])
    print(f"  r of absence games' pressure (team-season mean out) with the missed men's mean prior: {sgn*r:+.3f} (+ means follows), {msk.height} games")
    for s in sorted(f["season"].unique().to_list()):
        try:
            bs_, lo_, hi_, *_ = wfit(f.filter(c("season") == s), ["xs"], nboot=300, nperm=0)
            out.append({"side": side, "term": "starter missing (per man)", "season": s, "beta_pts": 100 * bs_[0], "lo": 100 * lo_[0], "hi": 100 * hi_[0], "null_lo": np.nan, "null_hi": np.nan})
        except Exception as e:  # noqa: BLE001
            print("   season", s, "skipped", e)
    print("  per season, starter missing:", ", ".join(f"{o['season']}: {o['beta_pts']:+.2f}" for o in out if o["side"] == side and o["season"] != "pooled" and o["term"].startswith("starter")))
pl.DataFrame(out, schema_overrides={"season": pl.String}).write_csv("projects/retro/batches/n8_i81_absences_seasons.csv")
