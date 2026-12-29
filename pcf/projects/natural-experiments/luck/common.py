"""Tables and the shuffle engine for the five luck comparisons (see RULES.md)."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

DATA = Path(os.environ["PCF_DATA_DIR"]) / "tables" / "play"
YEARS = range(2016, 2025)
B, DRAWS = 2000, 200

PBP = [
    "game_id", "play_id", "season", "week", "season_type", "home_team", "away_team",
    "posteam", "defteam", "play_type", "down", "ydstogo", "yardline_100", "goal_to_go",
    "qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential",
    "fixed_drive", "yards_gained", "air_yards", "pass_location", "shotgun", "qb_dropback",
    "rush_attempt", "pass_attempt", "sack", "complete_pass", "interception", "fumble",
    "fumble_lost", "aborted_play", "fumbled_1_team", "fumbled_1_player_id",
    "passer_player_id", "rusher_player_id", "receiver_player_id", "penalty", "touchdown",
    "epa", "pass_oe", "spread_line", "result",
]  # fmt: skip


def load(table, cols, years=YEARS):
    parts = [
        pq.read_table(DATA / table / f"season={y}" / "data.parquet", columns=cols).to_pandas()
        for y in years
    ]
    out = pd.concat(parts, ignore_index=True)
    if "play_id" in out:
        out["play_id"] = out["play_id"].astype("int64")
    return out


def plays():
    """Every regular-season row, with a team spread."""
    p = load("pbp", PBP)
    p = p[p.season_type == "REG"].sort_values(["game_id", "play_id"]).reset_index(drop=True)
    home = p.posteam == p.home_team
    p["team_spread"] = np.where(home, p.spread_line, -p.spread_line)  # positive = favored
    return p


def with_charting(p):
    f = load("ftn", ["game_id", "play_id", "is_interception_worthy", "n_pass_rushers",
                     "is_play_action"], range(2022, 2025))  # fmt: skip
    a = load("participation", ["game_id", "play_id", "number_of_pass_rushers", "was_pressure"])
    p = p.merge(f, on=["game_id", "play_id"], how="left")
    return p.merge(a, on=["game_id", "play_id"], how="left")


# ---------- adjustments ----------


def design(d):
    """Dummies for the situation a play starts in."""
    cols = {
        "down": d.down.fillna(0),
        "togo": pd.cut(d.ydstogo, [-1, 1, 2, 3, 6, 9, 10, 99], labels=False),
        "field": pd.cut(d.yardline_100, [-1, 3, 10, 20, 35, 50, 65, 80, 90, 100], labels=False),
        "score": pd.cut(
            d.score_differential, [-99, -15, -9, -4, -1, 0, 3, 8, 14, 99], labels=False
        ),
        "clock": d.qtr * 10 + (d.half_seconds_remaining <= 120),
        "season": d.season,
    }
    x = pd.get_dummies(pd.DataFrame(cols).astype("category"), drop_first=True, dtype="float32")
    return np.column_stack([np.ones(len(d), "float32"), x.to_numpy()])


def residual(d, y, mask):
    """y minus what the situation predicts, over the plays in mask."""
    out = np.full(len(d), np.nan)
    m = mask & np.isfinite(y)
    x = design(d[m]).astype("float64")
    beta = np.linalg.solve(x.T @ x + 1e-6 * np.eye(x.shape[1]), x.T @ y[m])
    out[m] = y[m] - x @ beta
    return out


def minus_others(d, r, key):
    """Take off the season average of `key` with the play's own game left out."""
    t = pd.DataFrame({"s": d.season, "k": d[key], "g": d.game_id, "r": r})
    season = t.groupby(["s", "k"]).r.transform("sum"), t.groupby(["s", "k"]).r.transform("count")
    game = (
        t.groupby(["s", "k", "g"]).r.transform("sum"),
        t.groupby(["s", "k", "g"]).r.transform("count"),
    )
    n = season[1] - game[1]
    return (t.r - (season[0] - game[0]) / n.where(n >= 20)).to_numpy()


# ---------- test 1: windows around a bounce ----------


def window_values(p):
    """Per play: depth, calls, rushers (two sources) and interceptable, all adjusted."""
    off = p.play_type.isin(["run", "pass"]).to_numpy()
    drop = off & (p.qb_dropback == 1).to_numpy()
    att = drop & np.isfinite(p.air_yards.to_numpy("float64"))
    v = {}
    v["D"] = minus_others(p, residual(p, p.air_yards.to_numpy("float64"), att), "passer_player_id")
    v["C"] = minus_others(p, np.where(off, p.pass_oe.to_numpy("float64"), np.nan), "posteam")
    for name, col in [("Rf", "n_pass_rushers"), ("Rp", "number_of_pass_rushers")]:
        y = p[col].astype("float64").replace(0, np.nan).to_numpy()
        v[name] = minus_others(p, residual(p, y, drop), "defteam")
    worthy = p.is_interception_worthy.astype("float64").to_numpy() * 100
    v["I"] = minus_others(p, residual(p, worthy, att), "passer_player_id")
    return pd.DataFrame(v)


def windows(p, v, ev, rush, by_passer, after):
    """Mean of each reading over the team's plays on later (or earlier) drives."""
    off = p[p.play_type.isin(["run", "pass"])]
    groups = {k: g for k, g in off.groupby(["game_id", "posteam"], sort=False)}
    names = ["D", "C", "R"] + (["I"] if by_passer else [])
    out = np.full((len(ev), len(names)), np.nan)
    arr = {n: v[rush if n == "R" else n].to_numpy() for n in names}
    for i, e in enumerate(ev.itertuples()):
        g = groups.get((e.game_id, e.posteam))
        g = g[g.fixed_drive > e.fixed_drive] if after else g[g.fixed_drive < e.fixed_drive]
        d = g[g.qb_dropback == 1]
        if by_passer:
            d = d[d.passer_player_id == e.passer_player_id]
        cut = (lambda f, n: f.index[:n]) if after else (lambda f, n: f.index[-n:])
        drops, calls = cut(d, 10), cut(g, 20)
        for j, n in enumerate(names):
            x = arr[n][calls if n == "C" else drops]
            x = x[np.isfinite(x)]
            if len(x):
                out[i, j] = x.mean()
    return pd.DataFrame(out, columns=names)


def events_interception(p):
    m = (p.play_type == "pass") & (p.season >= 2022) & (p.is_interception_worthy == True)  # noqa: E712
    ev = p[m & p.passer_player_id.notna()].copy()
    ev["T"] = ev.interception.astype(float)
    ev["kind"] = "int"
    return ev


def fumbles(p):
    """Offense's fumbles from scrimmage, by type."""
    m = (p.fumble == 1) & p.play_type.isin(["run", "pass", "qb_kneel", "qb_spike"])
    f = p[m & (p.fumbled_1_team == p.posteam)].copy()
    f["kind"] = np.select(
        [f.aborted_play == 1, f.sack == 1, f.complete_pass == 1, f.rush_attempt == 1],
        ["snap", "sack", "catch", "run"],
        "other",
    )
    f = f[f.kind != "other"]
    f["T"] = f.fumble_lost.astype(float)
    return f


def event_x(ev, extra):
    """Covariates of the event play: situation, strata, and depth or fumble type."""
    cols = [
        np.ones(len(ev)),
        *(ev.down.fillna(0).to_numpy() == k for k in (2, 3, 4)),
        ev.ydstogo,
        ev.yardline_100,
        ev.score_differential,
        ev.game_seconds_remaining / 3600,
        *(ev.season.to_numpy() == s for s in sorted(ev.season.unique())[1:]),
    ]
    if extra == "depth":
        a = ev.air_yards.astype(float)
        cols += [a.fillna(a.median()), a.isna()]
    else:
        cols += [ev.kind.to_numpy() == k for k in ("run", "sack", "snap")]
    return np.column_stack([np.asarray(c, "float64") for c in cols])


# ---------- the shuffle engine ----------


def deals(t, strata, n, seed):
    """n re-deals of the labels t inside strata: an (len(t), n) array."""
    rng = np.random.default_rng(seed)
    out = np.empty((len(t), n))
    for idx in pd.Series(np.arange(len(t))).groupby(np.asarray(strata), sort=False):
        i = idx[1].to_numpy()
        order = rng.random((len(i), n)).argsort(axis=0)
        out[i] = t[i][order]
    return out


def basis(x):
    u, s, _ = np.linalg.svd(x, full_matrices=False)
    return u[:, s > s[0] * 1e-9]


def gap(y, x, t):
    """Slope of y on each column of t with x held, over rows where y exists."""
    m = np.isfinite(y)
    q = basis(x[m])
    yr = y[m] - q @ (q.T @ y[m])
    tt = t[m] if t.ndim == 2 else t[m][:, None]
    tr = tt - q @ (q.T @ tt)
    b = (yr @ tr) / (tr**2).sum(axis=0)
    return b if t.ndim == 2 else b[0]


def cluster_se(y, x, t, game):
    m = np.isfinite(y)
    q = basis(x[m])
    yr = y[m] - q @ (q.T @ y[m])
    tr = t[m] - q @ (q.T @ t[m])
    b = yr @ tr / (tr @ tr)
    score = pd.Series(tr * (yr - b * tr)).groupby(np.asarray(game)[m]).sum()
    g = len(score)
    return float(np.sqrt((score**2).sum() * g / (g - 1)) / (tr @ tr))


def null_and_draws(y, x, t, strata, seed=1):
    """For one reading: the re-dealt slopes (null) and the slopes for the planted draws."""
    null = gap(y, x, deals(t, strata, B, seed))
    draws = gap(y, x, deals(t, strata, DRAWS, seed + 1000))
    return null, draws


def family_bar(nulls):
    """95th percentile of the largest standardised gap over the family."""
    z = np.vstack([np.abs(n) / n.std() for n in nulls])
    return float(np.quantile(z.max(axis=0), 0.95))


def planted(nulls, draws, sizes):
    """Share of draws found per reading, and the false-alarm share."""
    bar = family_bar(nulls)
    found, any_false = [], np.zeros(DRAWS, bool)
    for n, d, size in zip(nulls, draws, sizes, strict=True):
        z = (d + size) / n.std()
        found.append(float(np.mean((np.abs(z) > bar) & (np.sign(z) == np.sign(size)))))
        any_false |= np.abs(d / n.std()) > bar
    return found, float(any_false.mean()), bar
