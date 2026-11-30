"""The style ability (method 3's one latent ability) as an output, and I197: does it forecast what
style should drive? (decision 0061, calls 28-30). Writes `style.txt`.

- **The answers** on each dropback (2016-2024, participation's pressure and time to throw through
  the retrospective view): sacked, scrambled, out in under 2.5 seconds, past the sticks, deep,
  completed, intercepted, pressured. **Each item's difficulty** is a per-season logistic on the
  situation's cell, the pressure (not for the pressure item), the coverage and shotgun.
- **One ability per QB season**, logit = difficulty + loading x ability, abilities N(0, 1).
  **Point in time:** the loadings are fit once on 2016-2017 and frozen; each season's abilities
  are then fit with the loadings fixed (each QB season's own answers only). Its posterior sd
  comes from the curvature at the fit.
- **I197:** last season's ability beside each outcome's own baseline, walk-forward, targets
  2018-2024 (200+ dropbacks both seasons): next season's sack rate (beside his pulled sack rate),
  his rushing yards a game (beside last season's), and his next team's pass rate over expected
  (beside that team's last-season rate).
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl
import torch
from sklearn.linear_model import LogisticRegression

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import nextseason as N
from pcf.experts.qb_talent import report as Rp

c = pl.col
ITEMS = ["sacked", "scrambled", "out_quickly", "past_sticks", "deep", "completed", "intercepted", "pressured"]
FIRST = 2016
LOAD_SEASONS = (2016, 2017)


def answers() -> pl.DataFrame:
    path = D.cache_dir() / "style_answers.parquet"
    if path.exists():
        return pl.read_parquet(path)
    d = D.load("dropbacks").filter(c("season") >= FIRST)
    v = D.view("retrospective")
    pp = pl.concat([v.table("play", seasons=[s]).select("game_id", "play_id", "was_pressure", "time_to_throw", "defense_man_zone_type").unique(["game_id", "play_id"])
                    for s in range(FIRST, D.LAST + 1)], how="diagonal_relaxed")  # fmt: skip
    d = d.join(pp, on=["game_id", "play_id"], how="left")
    mz = c("defense_man_zone_type")
    d = d.with_columns(
        dn=c("down").cast(pl.Int8),
        dist=pl.when(c("ydstogo") <= 2).then(0).when(c("ydstogo") <= 6).then(1).when(c("ydstogo") <= 10).then(2).otherwise(3),
        fld=pl.when(c("yardline_100") >= 81).then(0).when(c("yardline_100") >= 51).then(1).when(c("yardline_100") >= 21).then(2).otherwise(3),
        scr=pl.when(c("score_differential") <= -9).then(0).when(c("score_differential") >= 9).then(2).otherwise(1),
        cov=pl.when(mz == "MAN_COVERAGE").then(1).when(mz == "ZONE_COVERAGE").then(2).otherwise(0),
        prs=pl.when(c("was_pressure").is_null()).then(0).when(c("was_pressure")).then(1).otherwise(2),
        has_ttt=c("time_to_throw").is_not_null() & (c("time_to_throw") > 0),
    )  # fmt: skip
    ans = {
        "sacked": (pl.lit(True), c("sack")),
        "scrambled": (pl.lit(True), c("qb_scramble")),
        "out_quickly": ((c("att") == 1) & c("has_ttt"), (c("time_to_throw") < 2.5).cast(pl.Float64)),
        "past_sticks": (c("att_air") == 1, c("past_sticks")),
        "deep": (c("att_air") == 1, c("deep")),
        "completed": (c("att") == 1, c("complete_pass")),
        "intercepted": (c("att") == 1, c("interception")),
        "pressured": (c("was_pressure").is_not_null(), c("was_pressure").cast(pl.Float64)),
    }
    rows = []
    for i, it in enumerate(ITEMS):
        m, yv = ans[it]
        f = d.filter(m).with_columns(y=yv.cast(pl.Float64))
        for s_ in range(FIRST, D.LAST + 1):
            fs = f.filter(c("season") == s_)
            X = _onehots(fs, it != "pressured")
            lr = LogisticRegression(C=100.0, max_iter=2000).fit(X, fs["y"].to_numpy())
            rows.append(fs.select("season", "week", "id", "y").with_columns(k=pl.lit(i), off=pl.Series(lr.decision_function(X))))
    R = pl.concat(rows)
    R.write_parquet(path)
    return R


def _onehots(f: pl.DataFrame, with_pressure: bool) -> np.ndarray:
    cols = []
    spec = [("dn", 4, 1), ("dist", 4, 0), ("fld", 4, 0), ("scr", 3, 0), ("cov", 3, 0)] + ([("prs", 3, 0)] if with_pressure else [])
    for name, k, lo in spec:
        v = f[name].to_numpy().astype(int) - lo
        cols.append(np.eye(k)[np.clip(v, 0, k - 1)][:, 1:])
    cols.append(f["shotgun"].fill_null(0).to_numpy()[:, None])
    return np.hstack(cols)


def _fit(R: pl.DataFrame, n_j: int, A0: np.ndarray | None = None, iters: int = 200):
    torch.manual_seed(0)
    k = torch.tensor(R["k"].to_numpy().astype(np.int64))
    j = torch.tensor(R["j"].to_numpy().astype(np.int64))
    off = torch.tensor(R["off"].to_numpy(), dtype=torch.float64)
    y = torch.tensor(R["y"].to_numpy(), dtype=torch.float64)
    T = (0.1 * torch.randn(n_j, dtype=torch.float64)).requires_grad_()
    if A0 is None:
        A = (0.1 * torch.randn(len(ITEMS), dtype=torch.float64)).requires_grad_()
        params = [A, T]
    else:
        A = torch.tensor(A0, dtype=torch.float64)
        params = [T]
    opt = torch.optim.LBFGS(params, lr=1, max_iter=iters, line_search_fn="strong_wolfe", tolerance_grad=1e-7)
    bce = torch.nn.BCEWithLogitsLoss(reduction="sum")

    def closure():
        opt.zero_grad()
        loss = bce(off + A[k] * T[j], y) + 0.5 * (T**2).sum() + (0.5 * (A**2).sum() / 4.0 if A0 is None else 0.0)
        loss.backward()
        return loss

    opt.step(closure)
    A_, T_ = A.detach().numpy(), T.detach().numpy()
    # posterior sd from the curvature: 1 / (1 + sum over answers of p(1-p) a_k^2)
    z = R["off"].to_numpy() + A_[R["k"].to_numpy()] * T_[R["j"].to_numpy()]
    p = 1 / (1 + np.exp(-z))
    info = np.bincount(R["j"].to_numpy(), p * (1 - p) * A_[R["k"].to_numpy()] ** 2, minlength=n_j)
    return A_, T_, 1 / np.sqrt(1 + info)


def abilities() -> tuple[pl.DataFrame, np.ndarray]:
    R = answers()
    QS = R.select("season", "id").unique().sort("season", "id").with_row_index("j")
    R = R.join(QS, on=["season", "id"])
    Rl = R.filter(c("season").is_in(list(LOAD_SEASONS)))
    ql = Rl.select("j").unique().sort("j").with_row_index("jj")
    Rl = Rl.join(ql, on="j").with_columns(c("jj").alias("j"))
    A, _, _ = _fit(Rl, ql.height)
    # sign: scrambling positive
    if A[1] < 0:
        A = -A
    out = []
    for s_ in range(FIRST, D.LAST + 1):
        Rs = R.filter(c("season") == s_)
        qs = Rs.select("j").unique().sort("j").with_row_index("jj")
        Rs = Rs.join(qs, on="j").with_columns(c("jj").alias("j"))
        _, T, sd = _fit(Rs, qs.height, A0=A)
        out.append(QS.join(qs, on="j").sort("jj").with_columns(ability=pl.Series(T), ability_sd=pl.Series(sd)).select("season", "id", "ability", "ability_sd"))
    return pl.concat(out), A


def report() -> dict:
    out = K.Report("style")
    out("# qb-talent build: the style ability and I197", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.")
    ab, A = abilities()
    ab.write_parquet(D.cache_dir() / "style.parquet")
    out("  the loadings (fit on 2016-2017, frozen): " + ", ".join(f"{it} {a:+.2f}" for it, a in zip(ITEMS, A, strict=True)))
    g = D.qb_games()
    s = D.qb_seasons(g)
    s200 = s.filter(c("db") >= K.FLOOR).join(ab, on=["season", "id"], how="left")
    pr = s200.select("season", "id", "team", "ability").join(s200.select(c("season") - 1, "id", team_b="team", ability_b="ability"), on=["season", "id"])
    st_, mv = pr.filter(c("team") == c("team_b")), pr.filter(c("team") != c("team_b"))
    out(f"  the ability's season-to-season r: stayers {K.r(st_['ability'], st_['ability_b']):+.2f} (n {st_.height}), movers {K.r(mv['ability'], mv['ability_b']):+.2f} (n {mv.height})")
    out(f"  its r with his season EPA per dropback: {K.r(s200['ability'], s200['epa_x'] / s200['db']):+.2f}")
    nm = D.names()
    for lab, desc in (("the most scrambling styles", True), ("the most pocket styles", False)):
        t = s200.filter(c("season") == D.LAST).join(nm, on="id", how="left").sort("ability", descending=desc).head(6)
        out(f"  2024, {lab}: " + ", ".join(f"{n_} {a:+.2f}" for n_, a in zip(t["name"], t["ability"], strict=True)))
    # I197: three outcomes
    pull_s = K.Pull(g, s, "sack", "db", K.FLOOR)
    pa = N.pairs(s, K.Pull(g, s, "epa_x", "db", K.FLOOR), K.FLOOR).select("season", "id", "target", "mover", "w")
    pa = pa.join(ab.select("season", "id", "ability"), on=["season", "id"], how="left").filter(c("ability").is_not_null(), c("target") >= 2017)
    # sack rate
    S_a = s.select("season", "id", sk_a=c("sack") / c("db"), n_a=c("db"))
    S_b = s.select(c("season") - 1, "id", sk_b=c("sack") / c("db"))
    q = pa.join(S_a, on=["season", "id"]).join(S_b, on=["season", "id"])
    k = np.array([pull_s.k(int(t)) for t in q["season"]])
    mu = np.array([pull_s.mu_of(int(t)) for t in q["season"]])
    mub = np.array([pull_s.mu_of(int(t)) for t in q["target"]])
    n = q["n_a"].to_numpy()
    m1 = n / (n + k) * (q["sk_a"].to_numpy() - mu)
    res = {}
    rows = []

    def test(name, base_x, y, w, tgt, ids, ab_):
        b0 = K.walk_ols(base_x, y, w, tgt)
        b1 = K.walk_ols(np.column_stack([base_x, ab_]), y, w, tgt)
        m = np.isin(tgt, K.TEST) & np.isfinite(b0) & np.isfinite(b1)
        gd = K.gain(y[m], w[m], b0[m], b1[m], ids[m])
        cps = [K.gain(y[m], w[m], b0[m], K.walk_ols(np.column_stack([base_x, z]), y, w, tgt)[m], ids[m], draws=10)["gain"]
               for z in K.shuffled_copies(ab_, tgt, seed=3)]  # fmt: skip
        ps = K.per_season(y[m], w[m], b0[m], b1[m], tgt[m])
        Rp.line(out, f"I197, {name}: the ability beside the baseline", gd, ps)
        out(f"      the 19 shuffled copies' best {100 * max(cps):+.2f}%")
        res[name] = gd | {"copies_max": max(cps)}
        for t, v in ps.items():
            rows.append({"section": "style_i197", "floor": K.FLOOR, "rung": name, "against": "baseline", "season": t, "gain": v})

    out("", "## I197 (targets 2018-2024, 200+ dropbacks both seasons)")
    test("next season's sack rate", m1, q["sk_b"].to_numpy() - mub, q["w"].to_numpy().astype(float), q["target"].to_numpy(), q["id"].to_numpy(), q["ability"].to_numpy())
    # rushing yards a game (designed runs and scrambles)
    v = D.view("in_season")
    ry = pl.concat([v.table("play", seasons=[t]).filter(c("season_type") == "REG", c("rusher_player_id").is_not_null())
                    .group_by("season", c("rusher_player_id").alias("id")).agg(ryds=c("rushing_yards").fill_null(0).sum()) for t in range(FIRST, D.LAST + 1)])  # fmt: skip
    gs = s.select("season", "id", "n_games")
    ry = ry.join(gs, on=["season", "id"]).with_columns(ryg=c("ryds") / c("n_games"))
    q2 = pa.join(ry.select("season", "id", ry_a="ryg"), on=["season", "id"]).join(ry.select(c("season") - 1, "id", ry_b="ryg"), on=["season", "id"])
    yb = q2["ry_b"].to_numpy()
    mu2 = q2.group_by("target").agg(m=c("ry_b").mean())
    q2 = q2.join(mu2, on="target").with_columns(xa=c("ry_a") - c("ry_a").mean().over("season"))
    test("his rushing yards a game", q2["xa"].to_numpy(), yb - q2["m"].to_numpy(), q2["w"].to_numpy().astype(float), q2["target"].to_numpy(), q2["id"].to_numpy(), q2["ability"].to_numpy())
    # his next team's pass rate over expected
    tg = v.table("team_game").filter(c("game_type") == "REG", c("season").is_between(FIRST, D.LAST)).group_by("season", "team").agg(proe=c("proe").mean())
    nt = N.next_team(s)
    q3 = pa.join(nt.rename({"season": "target"}), on=["target", "id"]).join(tg.rename({"season": "target", "team": "team_t"}), on=["target", "team_t"])
    q3 = q3.join(tg.with_columns(c("season") + 1).rename({"season": "target", "team": "team_t", "proe": "proe_last"}), on=["target", "team_t"])
    q3 = q3.with_columns(yc=c("proe") - c("proe").mean().over("target"), xc=c("proe_last") - c("proe_last").mean().over("target"))
    test("his next team's pass rate over expected", q3["xc"].to_numpy(), q3["yc"].to_numpy(), np.ones(q3.height), q3["target"].to_numpy(), q3["id"].to_numpy(), q3["ability"].to_numpy())
    Rp.save_gains(rows, "style_i197")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    Rp.save_verdicts({"i197": res})
    return res
