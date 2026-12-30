"""RULES.md "New team's rush": does a team's pressure rate move by what the newcomers' ratings promised,
with returners, leavers and last season's rate held? `python .../team.py > .../team.txt` (after analyze.py)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

c = pl.col
MODELS = ["voe", "war", "pair", "bar"]


def frame(model: str, men: pl.DataFrame, team: pl.DataFrame, p: pl.DataFrame, preds: pl.DataFrame) -> pl.DataFrame:
    """One row per team and S+1: the pressure-rate change and what each kind of man promised."""
    col = {"voe": "zv", "war": "zw", "pair": "pair", "bar": "bar"}[model]
    mean = p.with_columns(ex=c("pfr1") - c("pfr1").mean().over("season", "grp"))
    out = []
    for s in core.DEV:
        now = preds.filter(c("season") == s).select("gsis_id", "team", r=col)
        if model == "pair":
            w = preds.filter(c("season") == s)
            # the fold's weights, on every rated man of S
            a = np.linalg.lstsq(w.select("zv", "zw").to_numpy(), w["pair"].to_numpy(), rcond=None)[0]
            now = p.filter(c("season") == s).select("gsis_id", "team", r=c("zv") * float(a[0]) + c("zw") * float(a[1]))
            past = mean.filter(c("season") < s).with_columns(r=c("zv") * float(a[0]) + c("zw") * float(a[1]))
        else:
            now = p.filter(c("season") == s).select("gsis_id", "team", r=col)
            past = mean.filter(c("season") < s).with_columns(r=c(col))
        past = past.drop_nulls(["ex", "r"])
        if past.height == 0:  # S = 2018: no earlier pair with PFR; use 2018's own spread of pressure
            past = mean.filter(c("season") == s).with_columns(r=c("zv"))
        x, y = past["r"].to_numpy(), past["ex"].to_numpy()
        kappa = float(((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum())
        db = dict(team.filter(c("season") == s + 1).select("team", "dropbacks").iter_rows())
        db0 = dict(team.filter(c("season") == s).select("team", "dropbacks").iter_rows())
        nxt = men.filter(c("season") == s + 1).select("gsis_id", team1="team", snaps1="snaps")
        cur = men.filter(c("season") == s).select("gsis_id", snaps0="snaps")
        m = now.join(nxt, on="gsis_id", how="left").join(cur, on="gsis_id", how="left")
        for t, rate0 in team.filter(c("season") == s).select("team", "press").iter_rows():
            new = m.filter((c("team1") == t) & (c("team") != t))
            ret = m.filter((c("team1") == t) & (c("team") == t))
            left = m.filter((c("team") == t) & (c("team1").is_null() | (c("team1") != t)))
            share = lambda d, col_, total: (d[col_].to_numpy() / total, d["r"].to_numpy())  # noqa: E731
            sn, rn = share(new, "snaps1", db[t])
            sr, rr = share(ret, "snaps1", db[t])
            sl, rl = share(left, "snaps0", db0[t])
            rate1 = team.filter((c("season") == s + 1) & (c("team") == t))["press"][0]
            out.append(
                {"season": s, "team": t, "dy": rate1 - rate0, "rate0": rate0, "new": kappa * float(sn @ rn), "ret": kappa * float(sr @ rr),
                 "left": kappa * float(sl @ rl), "share_new": float(sn.sum()), "n_new": new.height}
            )  # fmt: skip
    return pl.DataFrame(out)


def design(d: pl.DataFrame) -> np.ndarray:
    season = d["season"].to_numpy()
    dummies = [(season == s).astype(float) for s in core.DEV]
    return np.column_stack([d["new"], d["ret"], d["left"], d["rate0"], d["share_new"], *dummies])


def slope(X: np.ndarray, y: np.ndarray, weights: np.ndarray) -> np.ndarray:
    return np.array([np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)[0][0] for w in weights])


def main() -> None:
    men, _ = core.load()
    team = pl.read_parquet(core.OUT / "team_2024.parquet")
    r = core.rated(men, _, list(range(core.FIRST, 2024)))
    p = core.pairs(men, r)
    preds, _w = core.predictions(p, core.DEV)
    # every rated man of S, whether or not he qualified in S+1
    full = r.join(p.select("gsis_id", "season", "pfr1"), on=["gsis_id", "season"], how="left")
    for model in MODELS:
        d = frame(model, men, team, full, preds)
        X, y = design(d), d["dy"].to_numpy()
        W = core.draws(d["team"].to_numpy(), 1000)
        b = slope(X, y, np.ones((1, len(y))))[0]
        boot = slope(X, y, W)
        rng = np.random.default_rng(5)
        rest = np.linalg.lstsq(X[:, 1:], y, rcond=None)[0]
        fitted, res = X[:, 1:] @ rest, y - X[:, 1:] @ rest
        found = {0.0: 0, 1.0: 0}
        reps = 200
        for _r in range(reps):
            noise = res.copy()
            for s in core.DEV:
                ix = np.flatnonzero(d["season"].to_numpy() == s)
                noise[ix] = res[rng.permutation(ix)]
            for true in found:
                yy = fitted + true * X[:, 0] + noise
                found[true] += np.quantile(slope(X, yy, W[:300]), 0.05) > 0
        sd = float(d["new"].std())
        print(f"{model:5s} slope of the team's change on the newcomers' promise (1 = delivered): {core.iv(b, boot)}; "
              f"planted slope 1 found {found[1.0] / reps:.0%}, false alarms {found[0.0] / reps:.0%}; "
              f"promise spread {sd * 100:.2f} pressure points over {d.height} team-seasons, {d['n_new'].sum()} newcomers")  # fmt: skip


if __name__ == "__main__":
    main()
