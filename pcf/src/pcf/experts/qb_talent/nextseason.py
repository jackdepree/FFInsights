"""Next season's EPA per dropback: the ladder (the brief's rungs 1-5; decision 0061, calls 5-8).

Rows are QB season pairs (s, s+1) with `floor`+ dropbacks in both (200; 100 as the second
reading), targets 2007-2024; every fit uses targets before the row's. The target is his season-t
EPA per dropback over the situation less the season's mean over the floor's rows, weighted by his
season-t dropbacks.

1. **Rung 1:** his pulled EPA per dropback (M1, k fit on seasons through s), times the second
   pull's slope.
2. **Rung 2:** rung 1's M1 beside his next team's context (known by the season's first kickoff):
   its receivers' last-season catch and YAC over expected (the receivers on its first-game roster,
   by their last-season targets, each pulled by targets / (targets + 60)), its line (last season's
   hits and sacks per dropback), its run game (non-QB designed-run EPA a carry), its pace (plays a
   game, no-huddle share) and his schedule (next season's opponents at their last-season EPA per
   dropback allowed). One weight each, fit walk-forward.
3. **Rung 3, the credit split (I196):** each season's play-level ridge of EPA over the situation on
   the QB, the targeted receiver, the offense and the defense; his term times one slope. The
   penalty is chosen by an inner walk on earlier test targets.
4. **Rung 4:** rungs 2 and 3 together (his ridge term in place of M1, beside the context).
5. **Rung 5:** the rating at season end (I224), times one slope.
"""

from __future__ import annotations

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import Ridge

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D

c = pl.col
LO = {"how": "left", "maintain_order": "left"}
LAMBDAS = (400, 1600, 6400, 25600, 102400, 409600)
RECV_K = 60.0
CONTEXT = ("recv_coe", "recv_yac", "line", "run", "plays", "no_huddle", "sched")


def pairs(s: pl.DataFrame, pull: K.Pull, floor: int) -> pl.DataFrame:
    """Season pairs with `floor`+ dropbacks in both: M1 at s, the target y at s+1 and its weight."""
    a = s.filter(c("db") >= floor).select("season", "id", c("team").alias("team_a"), c("db").alias("n_a"),
                                           c("epa_x").alias("e_a"), c("n_games").alias("g_a"))  # fmt: skip
    b = s.filter(c("db") >= floor).select((c("season") - 1).alias("season"), "id", c("team").alias("team_b"),
                                           c("db").alias("w"), c("epa_x").alias("e_b"))  # fmt: skip
    p = a.join(b, on=["season", "id"]).with_columns(target=c("season") + 1, mover=c("team_a") != c("team_b"))
    mu_t = s.filter(c("db") >= floor).group_by("season").agg(mu_b=c("epa_x").sum() / c("db").sum())
    p = p.join(mu_t.rename({"season": "target"}), on="target", how="left")
    k = np.array([pull.k(int(t)) for t in p["season"]])
    mu = np.array([pull.mu_of(int(t)) for t in p["season"]])
    n = p["n_a"].to_numpy()
    x = p["e_a"].to_numpy() / n - mu
    p = p.with_columns(k=k, x=x, m1=n / (n + k) * x, y=c("e_b") / c("w") - c("mu_b"))
    return p.sort("target", "id")


# ---------------------------------------------------------------- the next-season context
def context(s: pl.DataFrame) -> pl.DataFrame:
    """Per team and season t: its context as known by t's first kickoff (centred by season)."""
    d = D.load("dropbacks")
    ro = D.load("roster")
    tg = D.load("team_games")
    # receivers: last season's catch and YAC over expected per target, pulled
    rec = (
        d.filter(c("att") == 1, c("receiver_player_id").is_not_null())
        .group_by("season", c("receiver_player_id").alias("gsis_id"))
        .agg(t=pl.len().cast(pl.Float64), coe=c("cp_resid").sum(), yac=c("yacoe_n").sum(),
             nyac=c("has_xyac").sum())  # fmt: skip
        .with_columns(coe=c("coe") / (c("t") + RECV_K), yac=c("yac") / (c("nyac") + RECV_K))
    )
    first = tg.group_by("season", "team").agg(wk=c("week").min())
    on = ro.join(first, on=["season", "team"]).filter(c("week") == c("wk"))
    on = on.filter(c("position").is_in(["WR", "TE", "RB", "FB"])).select("season", "team", "gsis_id")
    rv = on.join(rec.with_columns(c("season") + 1), on=["season", "gsis_id"], how="inner")
    rv = rv.group_by("season", "team").agg(
        recv_coe=(c("t") * c("coe")).sum() / c("t").sum(), recv_yac=(c("t") * c("yac")).sum() / c("t").sum()
    )
    # the line, last season: hits and sacks per dropback
    line = d.with_columns(hit=((c("qb_hit") == 1) | (c("sack") == 1)).cast(pl.Float64)).group_by(
        "season", c("posteam").alias("team")).agg(line=c("hit").mean())  # fmt: skip
    line = line.with_columns(c("season") + 1)
    run = D.load("team_runs").select(c("season") + 1, c("posteam").alias("team"),
                                     run=c("t_run_epa") / c("t_run_n"))  # fmt: skip
    pace = tg.group_by("season", "team").agg(plays=c("plays").mean(), no_huddle=c("no_huddle").mean())
    pace = pace.with_columns(c("season") + 1)
    # the schedule: next season's opponents at their last-season EPA per dropback allowed
    allowed = d.group_by("season", c("defteam").alias("opponent")).agg(a=c("epa_x").mean())
    sched = tg.select("season", "team", "opponent").join(
        allowed.with_columns(c("season") + 1), on=["season", "opponent"], how="left"
    ).group_by("season", "team").agg(sched=c("a").mean())
    teams = tg.select("season", "team").unique()
    out = teams
    for f in (rv, line, run, pace, sched):
        out = out.join(f, on=["season", "team"], how="left")
    out = out.with_columns([(c(x) - c(x).mean().over("season")).fill_null(0.0).fill_nan(0.0) for x in CONTEXT])
    return out


def next_team(s: pl.DataFrame) -> pl.DataFrame:
    """His team at season t's first game he's on a roster for (known by kickoff), else his main team."""
    ro = D.load("roster")
    first = ro.sort("week").group_by("season", "gsis_id").agg(team_r=c("team").first())
    return s.select("season", "id", "team").join(
        first.rename({"gsis_id": "id"}), on=["season", "id"], how="left"
    ).select("season", "id", team_t=pl.coalesce("team_r", "team"))


# ---------------------------------------------------------------- the credit split
def ridge_terms(season: int, lam: float, d: pl.DataFrame) -> pl.DataFrame:
    p = d.filter(c("season") == season)
    cols, names = [], []
    for col, key in (("id", "q"), ("receiver_player_id", "r"), ("posteam", "o"), ("defteam", "d")):
        v = p[col].fill_null("none").to_list()
        u = sorted(set(v))
        ix = {k: i for i, k in enumerate(u)}
        cols.append(sp.csr_matrix((np.ones(len(v)), (np.arange(len(v)), [ix[k] for k in v])), shape=(len(v), len(u))))
        names += [(key, k) for k in u]
    X = sp.hstack(cols).tocsr()
    m = Ridge(alpha=lam, fit_intercept=True, solver="sparse_cg", max_iter=5000, tol=1e-6).fit(X, p["epa_x"].to_numpy())
    q = [(k, b) for (kk, k), b in zip(names, m.coef_, strict=True) if kk == "q"]
    return pl.DataFrame({"id": [a for a, _ in q], "q": [b for _, b in q]}).with_columns(season=pl.lit(season, pl.Int32))


def ridge_table() -> pl.DataFrame:
    path = D.cache_dir() / "ridge_terms.parquet"
    if path.exists():
        return pl.read_parquet(path)
    d = D.load("dropbacks")
    out = []
    for lam in LAMBDAS:
        for s_ in D.SEASONS:
            out.append(ridge_terms(s_, lam, d).with_columns(lam=pl.lit(lam)))
    t = pl.concat(out)
    t.write_parquet(path)
    return t


def inner_walk(cands: dict, y, w, tgt, order, first_test: int) -> tuple[np.ndarray, dict]:
    """Per target t: the candidate whose walked forecast had the least error on targets from
    `first_test`... before t (the middle of `order` where there are none)."""
    fc = np.full(len(y), np.nan)
    pick = {}
    for t in np.unique(tgt):
        prev = (tgt < t) & (tgt >= first_test)
        ok = prev & np.all([np.isfinite(cands[k]) for k in order], axis=0)
        if ok.sum() < K.MIN_FIT:
            key = order[len(order) // 2]
        else:
            key = min(order, key=lambda k: float(np.sum(w[ok] * (y[ok] - cands[k][ok]) ** 2)))
        pick[int(t)] = key
        fc[tgt == t] = cands[key][tgt == t]
    return fc, pick


# ---------------------------------------------------------------- the ladder
def ladder(floor: int = K.FLOOR, ends: dict | None = None) -> dict:
    """Every rung's walked forecast on the pairs, with the pairs frame."""
    g = D.qb_games()
    s = D.qb_seasons(g)
    pull = K.Pull(g, s, "epa_x", "db", floor)
    p = pairs(s, pull, floor)
    nt = next_team(s)
    ctx = context(s)
    p = p.join(nt.rename({"season": "target"}), on=["target", "id"], **LO)
    p = p.join(ctx.rename({"season": "target", "team": "team_t"}), on=["target", "team_t"], **LO)
    p = p.with_columns([c(x).fill_null(0.0) for x in CONTEXT])
    rt = ridge_table()
    for lam in LAMBDAS:
        p = p.join(rt.filter(c("lam") == lam).select("season", "id", c("q").alias(f"q{lam}")), on=["season", "id"], **LO)
    if ends is not None:
        p = p.with_columns(rating=pl.Series([ends.get((int(a), b), (np.nan, np.nan))[0] for a, b in zip(p["season"], p["id"], strict=True)]))
    y, w, tgt = p["y"].to_numpy(), p["w"].to_numpy().astype(float), p["target"].to_numpy()
    m1 = p["m1"].to_numpy()
    X2 = np.column_stack([m1, *[p[x].to_numpy() for x in CONTEXT]])
    out = {"pairs": p, "y": y, "w": w, "tgt": tgt, "ids": p["id"].to_numpy(), "mover": p["mover"].to_numpy(), "pull": pull}
    out["r1"] = K.walk_ols(m1, y, w, tgt)
    out["r2"] = K.walk_ols(X2, y, w, tgt)
    out["r2_coefs"] = K.walk_coefs(X2, y, w, tgt)
    lam_fc = {lam: K.walk_ols(np.nan_to_num(p[f"q{lam}"].to_numpy()), y, w, tgt) for lam in LAMBDAS}
    first_test = int(min(t for t in np.unique(tgt) if np.isfinite(out["r1"][tgt == t]).all()))
    out["r3"], out["r3_pick"] = inner_walk(lam_fc, y, w, tgt, list(LAMBDAS), first_test)
    out["r3_by_lam"] = lam_fc
    lam4 = {}
    for lam in LAMBDAS:
        X4 = np.column_stack([np.nan_to_num(p[f"q{lam}"].to_numpy()), *[p[x].to_numpy() for x in CONTEXT]])
        lam4[lam] = K.walk_ols(X4, y, w, tgt)
    out["r4"], out["r4_pick"] = inner_walk(lam4, y, w, tgt, list(LAMBDAS), first_test)
    if ends is not None:
        out["r5"] = K.walk_ols(np.nan_to_num(p["rating"].to_numpy()), y, w, tgt)
    out["first_test"] = first_test
    return out
