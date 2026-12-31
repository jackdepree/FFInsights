"""Separate rebuild of every deciding number, in pandas/scipy from the raw files where it can be.

It imports nothing from common.py, table.py, value.py, hunches.py or sacks.py. It never
fits a real outcome
on a column whose test was closed by the planted check.
Run from pcf/: python -u projects/war/coverage/rebuild.py > projects/war/coverage/rebuild.txt
"""

import glob
import os

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.sparse import coo_matrix, hstack
from scipy.sparse.linalg import lsqr
from scipy.stats import norm

D = os.environ["PCF_DATA_DIR"]
OUT = f"{D}/interim/coverage"
rng = np.random.default_rng(2024)


def raw(kind, y, cols=None):
    assert y <= 2024
    return pd.read_parquet(
        glob.glob(f"{D}/raw/nflverse/{kind}/season={y}/*.parquet")[0], columns=cols
    )


def pbp(years, cols):
    base = ["season_type", "qb_dropback", "two_point_attempt", "play_type", "game_id", "play_id"]
    out = []
    for y in years:
        p = raw("pbp", y, list(dict.fromkeys(base + cols)))
        p = p[
            (p.season_type == "REG")
            & (p.qb_dropback == 1)
            & (p.two_point_attempt.fillna(0) == 0)
            & p.play_type.isin(["pass", "run"])
        ]
        out.append(p.assign(season=y))
    return pd.concat(out, ignore_index=True)


# ---- I1599


def grade():
    pr = pd.read_parquet(f"{OUT}/probs.parquet").drop(columns=["game_id", "season"])
    t = pd.read_parquet(f"{OUT}/throws.parquet")[["row", "game_id", "play_id", "comp"]]
    ids = ["pass_defense_1_player_id", "pass_defense_2_player_id", "interception_player_id"]
    p = pbp(range(2018, 2025), [*ids, "complete_pass"])
    named = p.melt(id_vars=["game_id", "play_id"], value_vars=ids, value_name="pid").dropna(
        subset=["pid"]
    )
    named = named[["game_id", "play_id", "pid"]].drop_duplicates().assign(pd_raw=True)
    x = pr.merge(t, on="row").merge(named, on=["game_id", "play_id", "pid"], how="left")
    x["pd_raw"] = x.pd_raw.fillna(False).astype(bool) & (x.comp == 0)
    known = x.groupby("row").pd_raw.any()
    top = x.loc[x.groupby("row").p_hidden.idxmax()].set_index("row")
    hit = top.pd_raw[known]
    print(
        f"I1599: {known.sum():,} known throws; top guess right {hit.mean():.1%} (truth re-read "
        f"from the raw play-by-play)"
    )


# ---- corners, rebuilt from raw participation


def corners():
    rows = []
    for y in range(2018, 2025):
        part = raw("participation", y, ["nflverse_game_id", "play_id", "defense_players"]).rename(
            columns={"nflverse_game_id": "game_id"}
        )
        db = pbp([y], [])[["game_id", "play_id"]]
        m = db.merge(part, on=["game_id", "play_id"])
        m = m.assign(pid=m.defense_players.str.split(";")).explode("pid")
        ro = raw("weekly_rosters", y, ["gsis_id", "position", "depth_chart_position"]).dropna(
            subset=["gsis_id"]
        )
        cb = ro.groupby("gsis_id").position.agg(lambda s: s.mode().iat[0])
        g = m.groupby(["pid", "game_id"]).size().rename("snaps").reset_index()
        g = g[g.pid.map(cb).isin(["CB", "DB"])]
        w = raw(
            "pfr_week_def",
            y,
            ["game_id", "game_type", "pfr_player_id", "def_targets", "def_yards_allowed"],
        )
        ids = raw("weekly_rosters", y, ["gsis_id", "pfr_id"]).dropna().drop_duplicates("pfr_id")
        w = w[w.game_type == "REG"].merge(ids, left_on="pfr_player_id", right_on="pfr_id")
        g = g.merge(
            w[["game_id", "gsis_id", "def_targets", "def_yards_allowed"]],
            left_on=["game_id", "pid"],
            right_on=["game_id", "gsis_id"],
            how="left",
        )
        rows.append(
            g.groupby("pid")[["snaps", "def_targets", "def_yards_allowed"]]
            .sum()
            .reset_index()
            .assign(season=y)
        )
    mine = pd.concat(rows)
    theirs = pd.read_parquet(f"{OUT}/corners.parquet")[["pid", "season", "snaps", "tgt", "yds"]]
    j = theirs.merge(mine, on=["pid", "season"], how="left", suffixes=("", "_r"))
    print(
        f"corners: {len(j)} man-seasons; matched {j.snaps_r.notna().mean():.1%}; coverage snaps "
        f"within 2% on {(abs(j.snaps_r / j.snaps - 1) < 0.02).mean():.1%};"
        f" targets equal on {(j.def_targets == j.tgt).mean():.1%}; yards equal on "
        f"{(j.def_yards_allowed == j.yds).mean():.1%}"
    )


def walk(x, y, season, test):
    pred = np.full(len(y), np.nan)
    for s in test:
        tr, te = season < s, season == s
        b = np.linalg.lstsq(x[tr], y[tr], rcond=None)[0]
        pred[te] = x[te] @ b
    return pred


def plant_nested(y, base, add, season, unit, size, n=150):
    """A new world: baseline fit + the real misses dealt again within season + the added
    column's own part."""
    x = np.column_stack([np.ones(len(y)), base])
    xa = np.column_stack([x, add])
    fitted = x @ np.linalg.lstsq(x, y, rcond=None)[0]
    e = y - fitted
    z = add - x @ np.linalg.lstsq(x, add, rcond=None)[0]
    beta = np.sqrt(size / (1 - size)) * e.std() / z.std()
    u = pd.factorize(unit)[0]
    test = (2020, 2021, 2022, 2023)
    found = 0
    for _ in range(n):
        dealt = e.copy()
        for s in np.unique(season):
            i = np.flatnonzero(season == s)
            dealt[i] = e[rng.permutation(i)]
        yy = fitted + dealt + beta * z
        a, b = walk(x, yy, season, test), walk(xa, yy, season, test)
        m = ~np.isnan(a)
        la, lb = (
            np.bincount(u[m], (yy - a)[m] ** 2, u.max() + 1),
            np.bincount(u[m], (yy - b)[m] ** 2, u.max() + 1),
        )
        keep = np.flatnonzero(np.bincount(u[m], minlength=u.max() + 1))
        pick = keep[rng.integers(0, len(keep), (300, len(keep)))]
        found += np.quantile(1 - lb[pick].sum(1) / la[pick].sum(1), 0.025) > 0
    return found / n


def plant_forecasts(y, a, b, unit, size, n=150):
    """For two forecasts: how often a real `size` gain of b over a clears zero, by the
    gain's own noise."""
    u = pd.factorize(unit)[0]
    step = b - a
    miss = y - a
    miss = miss - step * (miss @ step) / (step @ step)

    def share(w):
        return (2 * w - 1) * (step @ step) / (w * w * (step @ step) + miss @ miss)

    grid = 0.5 + np.logspace(-4, 5, 20000)
    peak = grid[np.argmax(share(grid))]
    assert share(peak) >= size, "no truth on this line gives that gain"
    w = brentq(lambda v: share(v) - size, 0.5, peak)
    found = 0
    for _ in range(n):
        truth = a + w * step + miss * rng.choice([-1.0, 1.0], u.max() + 1)[u]
        la, lb = np.bincount(u, (truth - a) ** 2), np.bincount(u, (truth - b) ** 2)
        pick = rng.integers(0, len(la), (300, len(la)))
        found += np.quantile(1 - lb[pick].sum(1) / la[pick].sum(1), 0.025) > 0
    return found / n


def pairs(s, outcome):
    s = s[s.snaps >= 200]
    nxt = (
        s[["pid", "season", outcome]].assign(season=s.season - 1).rename(columns={outcome: "next"})
    )
    return s.merge(nxt, on=["pid", "season"]).sort_values(["pid", "season"])


def corner_gates():
    s = pd.read_parquet(f"{OUT}/corners.parquet")
    pr = pairs(s, "ypt")
    cols = [pr[k].to_numpy() for k in ("next", "ypt", "avoid", "season", "pid")]
    print(f"H400 plant +1%: found {plant_nested(*cols, 0.01):.0%}")
    test = (2020, 2021, 2022, 2023)
    for name, out, ref, new, size in (
        ("H404 plant +0.7%", "def", ["voe", "war"], ["yps", "cpoe"], 0.007),
        ("I1620 plant +0.5%", "rate", ["rate"], ["adj"], 0.005),
    ):
        pr = pairs(s, out)
        y, season = pr.next.to_numpy(), pr.season.to_numpy()
        a, b = (
            walk(np.column_stack([np.ones(len(y)), pr[k].to_numpy()]), y, season, test)
            for k in (ref, new)
        )
        m = ~np.isnan(a)
        print(
            f"{name}: found {plant_forecasts(y[m], a[m], b[m], pr.pid.to_numpy()[m], size):.0%} on "
            f"{m.sum()} tested"
        )


def split_gates():
    """H401 and H403: standard error of a repeat gap when the two kinds are dealt at
    random, from raw coverage calls."""
    pr = pd.read_parquet(f"{OUT}/probs.parquet")[["row", "pid", "season", "p"]]
    t = pd.read_parquet(f"{OUT}/throws.parquet")[
        ["row", "defense_coverage_type", "defense_man_zone_type", "time_to_throw"]
    ]
    s = pd.read_parquet(f"{OUT}/corners.parquet")[["pid", "season", "snaps"]]
    s = s[s.snaps >= 200]
    x = pr.merge(t, on="row").merge(s, on=["pid", "season"])
    cov = x.defense_coverage_type
    kinds = {
        "H401": np.where(
            cov.isin(["COVER_0", "COVER_1"]),
            1,
            np.where(
                cov.isin(["COVER_2", "COVER_4", "COVER_6"])
                & (x.defense_man_zone_type == "ZONE_COVERAGE"),
                0,
                -1,
            ),
        ),
        "H403": np.where(x.time_to_throw >= 3, 0, np.where(x.time_to_throw < 3, 1, -1)),
    }
    for name, k in kinds.items():
        y = x.assign(k=k)[k >= 0].copy()
        share = y.groupby(["pid", "season"]).k.transform("mean")
        ses = []
        for _ in range(60):
            y["f"] = rng.random(len(y)) < share
            r = (
                y.assign(a=y.p * y.f, b=y.p * ~y.f)
                .groupby(["pid", "season"])[["a", "b"]]
                .sum()
                .reset_index()
                .merge(s, on=["pid", "season"])
            )
            r["a"], r["b"] = r.a / r.snaps, r.b / r.snaps
            j = r.merge(r.assign(season=r.season - 1), on=["pid", "season"], suffixes=("", "1"))
            for c_ in ("a", "b", "a1", "b1"):
                j[c_] -= j.groupby("season")[c_].transform("mean")
            v = j[["a", "a1", "b", "b1"]].to_numpy()
            u = pd.factorize(j.pid)[0]
            groups = [np.flatnonzero(u == g) for g in range(u.max() + 1)]
            out = []
            for _ in range(60):
                i = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
                m = np.corrcoef(v[i].T)
                out.append(m[0, 1] - m[2, 3])
            ses.append(np.std(out))
        se = np.mean(ses)
        print(
            f"{name} plant gap 0.05: standard error {se:.3f}, found "
            f"{norm.cdf(0.05 / se - 1.96):.0%} ({len(j)} pairs, shares of all snaps)"
        )


# ---- I1621


def value_of_accuracy():
    pr = pd.read_parquet(f"{OUT}/probs.parquet").sort_values(["row", "pid"]).reset_index(drop=True)
    t = pd.read_parquet(f"{OUT}/throws.parquet")[["row", "comp", "yards"]]
    pr = pr.merge(t, on="row")
    pr["named"] = np.where(pr.comp == 0, pr.pd, pr.solo).astype(bool)
    pr = pr[pr.groupby("row").named.transform("any")].reset_index(drop=True)
    s = pd.read_parquet(f"{OUT}/corners.parquet")[["pid", "season", "snaps"]]
    s = s[s.snaps >= 200].reset_index(drop=True)
    s["i"] = s.index
    j = s.merge(s.assign(season=s.season - 1), on=["pid", "season"], suffixes=("", "1"))
    pr = pr.merge(s[["pid", "season", "i"]], on=["pid", "season"], how="left")
    code = pr.i.fillna(-1).to_numpy().astype(int)
    truth = pr[pr.named].groupby("row").head(1)
    rows = pr.row.to_numpy()
    w = np.where(pr.named, 0, pr.p_hidden.clip(1e-9))
    other = {r: g for r, g in pd.DataFrame({"row": rows, "w": w}).groupby("row").indices.items()}
    wide = max(len(g) for g in other.values())  # a few throws list 10 or 12 men
    idx = np.array([np.pad(other[r], (0, wide - len(other[r])), mode="edge") for r in truth.row])
    size = np.array([len(other[r]) for r in truth.row])
    weights = np.where(np.arange(wide) < size[:, None], w[idx], 0)
    cum = np.cumsum(weights / weights.sum(1, keepdims=True), 1)
    true_i, yards = truth.index.to_numpy(), truth.yards.to_numpy()

    def rates(level):
        pick = idx[
            np.arange(len(idx)),
            np.minimum((cum < rng.random(len(idx))[:, None]).sum(1), idx.shape[1] - 1),
        ]
        at = np.where(rng.random(len(idx)) > level, pick, true_i)
        k = code[at]
        m = k >= 0
        return (
            np.bincount(k[m], minlength=len(s)) / s.snaps.to_numpy(),
            np.bincount(k[m], yards[m], len(s)) / s.snaps.to_numpy(),
        )

    def repeat(v, sel):
        a, b = v[j.i.to_numpy()], v[j.i1.to_numpy()]
        d = pd.DataFrame({"s": j.season, "a": a, "b": b})
        d[["a", "b"]] -= d.groupby("s")[["a", "b"]].transform("mean")
        return np.corrcoef(d.a.to_numpy()[sel], d.b.to_numpy()[sel])[0, 1]

    lv = {a: [rates(a) for _ in range(200)] for a in (0.7, 0.9)}
    u = pd.factorize(j.pid)[0]
    groups = [np.flatnonzero(u == g) for g in range(u.max() + 1)]
    for m, name in enumerate(("target rate", "yards a coverage snap")):
        est = np.mean(
            [
                repeat(lv[0.9][d][m], slice(None)) - repeat(lv[0.7][d][m], slice(None))
                for d in range(200)
            ]
        )
        out = []
        for _ in range(200):
            i = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
            out.append(
                np.mean(
                    [repeat(lv[0.9][d][m], i) - repeat(lv[0.7][d][m], i) for d in range(0, 200, 10)]
                )
            )
        se = np.std(out)
        print(
            f"I1621 {name}: lift 70->90 {est:+.3f}, 95% about {est - 1.96 * se:+.3f} to "
            f"{est + 1.96 * se:+.3f}; plant +0.04 found {norm.cdf(0.04 / se - 1.96):.0%}"
        )


# ---- sacks


def h394():
    p = pbp(range(2016, 2025), ["passer_player_id", "rusher_player_id", "defteam", "sack", "xpass"])
    p["qb"] = p.passer_player_id.fillna(p.rusher_player_id)
    p = p.dropna(subset=["qb", "xpass"]).reset_index(drop=True)
    n = len(p)

    def dummies(a):
        k = pd.factorize(a)[0]
        return coo_matrix((np.ones(n), (np.arange(n), k)), shape=(n, k.max() + 1))

    fe = hstack(
        [dummies(p.season.astype(str) + p.qb), dummies(p.season.astype(str) + p.defteam)]
    ).tocsr()

    def resid(v):
        return v - fe @ lsqr(fe, v, atol=1e-10, btol=1e-10, iter_lim=2000)[0]

    g = pd.factorize(p.game_id)[0]
    for line in (0.8, 0.86):
        rx, ry = resid((p.xpass >= line).to_numpy(float)), resid(p.sack.fillna(0).to_numpy(float))
        sxy, sxx = np.bincount(g, rx * ry), np.bincount(g, rx * rx)
        pick = rng.integers(0, len(sxy), (2000, len(sxy)))
        b = 100 * sxy[pick].sum(1) / sxx[pick].sum(1)
        print(
            f"H394 at {line:.0%}: {100 * sxy.sum() / sxx.sum():+.2f} sacks per 100; 95% "
            f"{np.quantile(b, 0.025):+.2f} to {np.quantile(b, 0.975):+.2f}"
        )


if __name__ == "__main__":
    grade()
    corners()
    corner_gates()
    split_gates()
    value_of_accuracy()
    h394()
