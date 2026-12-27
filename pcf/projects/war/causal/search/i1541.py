# ruff: noqa: E501
"""I1541 by TESTS_RULES.md. PCF_DATA_DIR=... PYTHONPATH=src python projects/war/causal/search/i1541.py [--open]
Without --open: the ratings, the planted check, and nothing about how well either forecast did."""
import sys

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from common import SIT, YEARS, cross_fit, matrix, plays, rosters

KS = [0, 10, 25, 50, 100, 200, 400, 800]
PREDS = ["raw", "linear", "dml", "mates", "field"]
MIN = 30


def lin_fit(X, y, g):
    X = np.nan_to_num(X, nan=0.0)
    X = np.column_stack([np.ones(len(X)), X, X[:, :3] ** 2 / 100])
    out = np.zeros(len(y))
    for tr, te in GroupKFold(5).split(X, y, g):
        out[te] = X[te] @ np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
    return out


def presence(X, T, g):
    """Chance the man is the one, from the situation, folds by game."""
    Z = np.nan_to_num((X - np.nanmean(X, 0)) / (np.nanstd(X, 0) + 1e-9))
    out = np.full(len(T), T.mean())
    for tr, te in GroupKFold(min(5, len(np.unique(g)))).split(Z, T, g):
        if 0 < T[tr].sum() < len(tr):
            out[te] = LogisticRegression(C=0.05, max_iter=500).fit(Z[tr], T[tr]).predict_proba(Z[te])[:, 1]
    return out


def ratings():
    p, ros = plays(), rosters()
    touch = p.with_columns(pid=pl.when(pl.col("is_run") == 1).then(pl.col("rusher_player_id")).when((pl.col("play_type") == "pass") & (pl.col("qb_scramble") == 0)).then(pl.col("receiver_player_id"))).drop_nulls("pid")
    touch = touch.join(ros.select("season", pl.col("gsis_id").alias("pid"), "position"), on=["season", "pid"]).with_columns(grp=pl.when(pl.col("position").is_in(["RB", "FB"])).then(pl.lit("back")).when((pl.col("position") == "WR") & (pl.col("is_run") == 0)).then(pl.lit("receiver")).when((pl.col("position") == "TE") & (pl.col("is_run") == 0)).then(pl.lit("tight end"))).drop_nulls("grp")
    rows = []
    for y in YEARS:
        allp = p.filter(pl.col("season") == y).sort("game_id", "play_id")
        allr = allp["epa"].to_numpy() - cross_fit(matrix(allp), allp["epa"].to_numpy(), allp["game_id"].to_numpy())
        allX, allg, allteam = matrix(allp), allp["game_id"].to_numpy(), allp["posteam"].to_numpy()
        onf = allp.select(pl.col("offense_players").fill_null("").str.split(";")).to_series().to_list()
        for grp in ["back", "receiver", "tight end"]:
            x = touch.filter((pl.col("season") == y) & (pl.col("grp") == grp)).sort("game_id", "play_id")
            X, Y, g = matrix(x), x["epa"].to_numpy(), x["game_id"].to_numpy()
            R = Y - cross_fit(X, Y, g)
            RL = Y - lin_fit(X, Y, g)
            pid, team = x["pid"].to_numpy(), x["posteam"].to_numpy()
            mean = Y.mean()
            for j, tm, n in x.group_by("pid", "posteam").len().sort("len", descending=True).unique("pid", keep="first", maintain_order=True).iter_rows():
                i = pid == j
                n = int(i.sum())
                if n < MIN:
                    continue
                # against teammates: the team's touches at his position
                t = team == tm
                Tm = i[t].astype(float)
                e = presence(X[t], Tm, g[t]) if Tm.mean() < 1 else Tm
                v = Tm - e
                w_m = float((v**2).sum())
                mates = float((v * R[t]).sum() / w_m) if w_m > 1 else 0.0
                # on the field or off: all the team's plays
                t = allteam == tm
                Tf = np.array([j in o for o, keep in zip(onf, t, strict=True) if keep], dtype=float)
                e = presence(allX[t], Tf, allg[t]) if 0 < Tf.mean() < 1 else Tf
                v = Tf - e
                w_f = float((v**2).sum())
                field = float((v * allr[t]).sum() / w_f) if w_f > 1 else 0.0
                rows.append(dict(season=y, grp=grp, pid=j, team=tm, n=n, n_mates=w_m, n_field=w_f, field_share=float(Tf.mean()), rate=float(Y[i].mean()), raw=float(Y[i].mean() - mean), linear=float(RL[i].mean()), dml=float(R[i].mean()), mates=mates, field=field, var=float(Y.var())))
        print(y, "rated", flush=True)
    return pl.DataFrame(rows)


def pairs(r):
    nxt = r.select("grp", "pid", pl.col("season") - 1, y="raw", ny="n", nteam="team")
    return r.join(nxt, on=["grp", "pid", "season"]).with_columns(mover=pl.col("team") != pl.col("nteam"))


def walk(q, col):
    """Forecast each pair from a, b, k fit on earlier pairs only."""
    n = q[{"mates": "n_mates", "field": "n_field"}.get(col, "n")].to_numpy()
    z, y, w, s = q[col].to_numpy(), q["y"].to_numpy(), q["ny"].to_numpy().astype(float), q["season"].to_numpy()
    f = np.full(len(q), np.nan)
    for yr in range(2017, 2024):
        tr, te = s < yr, s == yr
        best = None
        for k in KS:
            A = np.column_stack([np.ones(len(z)), n / (n + k + 1e-9) * z])
            b = np.linalg.lstsq(A[tr] * np.sqrt(w[tr])[:, None], y[tr] * np.sqrt(w[tr]), rcond=None)[0]
            err = (w[tr] * (A[tr] @ b - y[tr]) ** 2).sum()
            if best is None or err < best[0]:
                best = (err, A[te] @ b)
        f[te] = best[1]
    return f


def gain(y, w, fb, fd, cl, B=2000, seed=3):
    """% less squared error of fd than fb, range by resampling clusters."""
    u, ix = np.unique(cl, return_inverse=True)
    sb, sd = np.bincount(ix, w * (y - fb) ** 2), np.bincount(ix, w * (y - fd) ** 2)
    draw = np.random.default_rng(seed).integers(0, len(u), (B, len(u)))
    boot = 100 * (1 - sd[draw].sum(1) / sb[draw].sum(1))
    return 100 * (1 - sd.sum() / sb.sum()), *np.percentile(boot, [2.5, 97.5])


def planted(q, fb, fd, g, sims=500):
    """Share of synthetic worlds where the test finds fd better, when it truly is by g (g None: equally good)."""
    w = q["ny"].to_numpy().astype(float)
    v = q["var"].to_numpy() / w
    tau = max(float(np.average(q["y"].to_numpy() ** 2 - v, weights=w)), 0.0)
    sig = tau + v
    s2, d2 = float(np.average(sig, weights=w)), float(np.average((fd - fb) ** 2, weights=w))
    if g is None:
        lam = 0.5
    else:
        disc = 4 * d2**2 - 4 * g * d2 * (d2 + g * s2)
        lam = (2 * d2 - np.sqrt(disc)) / (2 * g * d2) if disc >= 0 else 1.0
    rng = np.random.default_rng(11)
    cl = q["nteam"].to_numpy()
    hit = sum(gain(fb + lam * (fd - fb) + rng.normal(0, np.sqrt(sig)), w, fb, fd, cl, B=300)[1] > 0 for _ in range(sims))
    return hit / sims, lam, d2 / (d2 + s2)


if __name__ == "__main__":
    r = ratings()
    r.write_parquet(sys.argv[sys.argv.index("--save") + 1] if "--save" in sys.argv else "i1541_ratings.parquet")
    for grp in ["back", "receiver", "tight end"]:
        x = r.filter(pl.col("grp") == grp)
        q = pairs(x).sort("season", "pid")
        F = {c: walk(q, c) for c in PREDS}
        t = q["season"].to_numpy() >= 2017
        qt = q.filter(pl.col("season") >= 2017)
        fb, fd = F["raw"][t], F["dml"][t]
        print(f"\n== {grp}s: {len(x):,} player-seasons, {len(qt):,} test pairs ({int(qt['mover'].sum())} movers)")
        print(f"rating, DML against raw rate, correlation {np.corrcoef(x['raw'], x['dml'])[0, 1]:.3f}; forecasts {np.corrcoef(fb, fd)[0, 1]:.3f}; men on the field 90%+ of team plays: {(x['field_share'] >= 0.9).sum()}")
        top = planted(qt, fb, fd, None, sims=1)[2]
        print(f"  most DML could gain if its forecast were exactly right: {100 * top:.1f}% less error")
        for label, gg in (("nothing planted", None), ("planted 0.2% (Claude's middle)", 0.002), ("planted 1.5% (top of Claude's range)", 0.015), ("planted: DML exactly right", 0.999 * top), ("planted 3%", 0.03)):
            print(f"  {label}: found {planted(qt, fb, fd, gg)[0]:.0%}")
        if "--open" in sys.argv:
            y, w, cl = qt["y"].to_numpy(), qt["ny"].to_numpy().astype(float), qt["nteam"].to_numpy()
            mv = qt["mover"].to_numpy()
            for c in PREDS[1:]:
                for lab, m in (("all", np.ones(len(y), bool)), ("movers", mv), ("stayers", ~mv)):
                    e, lo, hi = gain(y[m], w[m], fb[m], F[c][t][m], cl[m])
                    print(f"  {c:7s} {lab:8s} {e:+.2f}% ({lo:+.2f} to {hi:+.2f})")
            for yr in range(2017, 2024):
                m = qt["season"].to_numpy() == yr
                print(f"  into {yr + 1}: dml {gain(y[m], w[m], fb[m], fd[m], cl[m])[0]:+.2f}%")
            zero = np.zeros(len(y))
            print(f"  own pulled rate against the position average: {gain(y, w, zero, fb, cl)[0]:+.2f}%")
            fake = []
            rng = np.random.default_rng(5)
            for _ in range(20):
                adj = (q["dml"] - q["raw"]).to_numpy().copy()
                for yr in np.unique(q["season"].to_numpy()):
                    i = np.flatnonzero(q["season"].to_numpy() == yr)
                    adj[i] = adj[rng.permutation(i)]
                ff = walk(q.with_columns(fk=pl.col("raw") + pl.Series(adj)), "fk")[t]
                fake.append(gain(y, w, fb, ff, cl, B=10)[0])
            print(f"  fake change (another man's situation adjustment, 20 times): {np.mean(fake):+.2f}% mean, {min(fake):+.2f} to {max(fake):+.2f}")
    print("\nbacks 2021-2024, points a touch against the position (ratings, not a forecast): raw / DML / against teammates / on-off the field, and rank of N")
    x = r.filter((pl.col("grp") == "back") & (pl.col("season") >= 2021)).group_by("pid").agg(n=pl.col("n").sum(), **{c: (pl.col(c) * pl.col("n")).sum() / pl.col("n").sum() for c in PREDS}).filter(pl.col("n") >= 400)
    x = x.with_columns([pl.col(c).rank("ordinal", descending=True).alias("r_" + c) for c in ["raw", "dml", "mates", "field"]]).join(rosters().select(pl.col("gsis_id").alias("pid"), "full_name").unique("pid"), on="pid")
    print(f"  {len(x)} backs with 400+ touches; DML against raw rank correlation {np.corrcoef(x['r_raw'], x['r_dml'])[0, 1]:.2f}, against teammates {np.corrcoef(x['r_raw'], x['r_mates'])[0, 1]:.2f}, on-off {np.corrcoef(x['r_raw'], x['r_field'])[0, 1]:.2f}")
    for name in ["Derrick Henry", "James Conner", "Saquon Barkley", "Josh Jacobs", "Alvin Kamara", "Austin Ekeler", "Christian McCaffrey"]:
        for q in x.filter(pl.col("full_name") == name).iter_rows(named=True):
            print(f"  {name:20s} {q['n']:5d} " + "  ".join(f"{q[c]:+.3f} ({q['r_' + c]})" for c in ["raw", "dml", "mates", "field"]))
    print("situation:", ", ".join(SIT))
