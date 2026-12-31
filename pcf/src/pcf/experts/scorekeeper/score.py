"""The no-noise target: a team's next-season road-only rate on each column (approved by the CEO,
2026-12-08). Many crews record it, so no one crew's lean sits in it.

Each team-season's rate is read several ways and scored by its correlation with that target, both
with their season's mean taken out; differences have a 90% interval from resampling teams.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import polars as pl

from pcf.experts.scorekeeper.columns import COLUMNS

c = pl.col
DRAWS = 2000
SHUFFLES = 200
HELD = (2021, 2022, 2023, 2024)  # held-out target seasons (brief)
EARLY = tuple(range(2010, 2021))  # the earlier-seasons check (W14)


@dataclass
class Frame:
    """One column's scored team-seasons: predictors from season y, the target from y + 1."""

    name: str
    keys: pl.DataFrame  # team, season (the predictor's), target_season
    W: np.ndarray  # rows x stadiums: the share of the team-season's plays at each
    Wr: np.ndarray  # the same on road games only
    plain: np.ndarray
    road3: np.ndarray
    road: np.ndarray
    home_s: np.ndarray
    home_n: np.ndarray
    road_s: np.ndarray
    road_n: np.ndarray
    target: np.ndarray  # raw road-only rate of season y + 1
    stadiums: list[str]


def rates(cells: pl.DataFrame, name: str) -> pl.DataFrame:
    """Per team-season: home and road sums for the column's side (neutral games left out)."""
    side = COLUMNS[name].side
    d = cells.filter(c("column") == name, ~c("neutral"))
    d = d.with_columns(team=c(side), home=c(side) == c("home_team"))
    return (
        d.group_by("team", "season")
        .agg(
            sh=c("s").filter(c("home")).sum(), nh=c("n").filter(c("home")).sum(),
            sr=c("s").filter(~c("home")).sum(), nr=c("n").filter(~c("home")).sum(),
        )
        .filter(c("nh") > 0, c("nr") > 0)
        .sort("season", "team")
    )  # fmt: skip


def frame(cells: pl.DataFrame, name: str, first: int = 2009, last_target: int = 2024) -> Frame:
    """Predictor seasons from `first` (three seasons of crew history) whose next season is in."""
    side = COLUMNS[name].side
    r = rates(cells, name)
    nxt = r.select("team", season=c("season") - 1, target=c("sr") / c("nr"))
    j = r.join(nxt, on=["team", "season"]).filter(
        c("season") >= first, c("season") + 1 <= last_target
    )
    d = cells.filter(c("column") == name, ~c("neutral")).with_columns(
        team=c(side), home=c(side) == c("home_team")
    )
    share = d.group_by("team", "season", "stadium_id").agg(
        n=c("n").sum(), nr=c("n").filter(~c("home")).sum()
    )
    stadiums = sorted(share["stadium_id"].unique().to_list())
    keys = j.select("team", "season")
    W = np.zeros((j.height, len(stadiums)))
    Wr = np.zeros_like(W)
    idx = {(t, s): i for i, (t, s) in enumerate(keys.iter_rows())}
    pos = {s: k for k, s in enumerate(stadiums)}
    for t, s, st, n, nr in share.iter_rows():
        i = idx.get((t, s))
        if i is not None:
            W[i, pos[st]] = n
            Wr[i, pos[st]] = nr
    W /= np.maximum(W.sum(1, keepdims=True), 1)
    Wr /= np.maximum(Wr.sum(1, keepdims=True), 1)
    sh, nh, sr, nr = (j[k].to_numpy().astype(float) for k in ("sh", "nh", "sr", "nr"))
    return Frame(
        name,
        keys.with_columns(target_season=c("season") + 1),
        W, Wr,
        (sh + sr) / (nh + nr), (sh + 3 * sr) / (nh + 3 * nr), sr / nr,
        sh, nh, sr, nr, j["target"].to_numpy(), stadiums,
    )  # fmt: skip


def effect_matrix(f: Frame, effects: pl.DataFrame, rung: int) -> dict[int, np.ndarray]:
    """season -> the effect of each of the frame's stadiums (0 where none)."""
    pos = {s: k for k, s in enumerate(f.stadiums)}
    out = {int(s): np.zeros(len(f.stadiums)) for s in f.keys["season"].unique()}
    for season, st, e in (
        effects.filter(c("column") == f.name, c("rung") == rung)
        .select("season", "stadium_id", "e")
        .iter_rows()
    ):
        if season in out and st in pos:
            out[season][pos[st]] = e
    return out


def cleaned(f: Frame, E: dict[int, np.ndarray]) -> dict[str, np.ndarray]:
    """The rate with the stadiums' effects taken out: all games, and road x3 on cleaned plays."""
    seasons = f.keys["season"].to_numpy()
    e = np.stack([E[int(s)] for s in seasons])
    all_e = (f.W * e).sum(1)
    road_e = (f.Wr * e).sum(1)
    home_e = all_e * (f.home_n + f.road_n) - road_e * f.road_n
    home_s = f.home_s - home_e
    road_s = f.road_s - road_e * f.road_n
    return {
        "clean": f.plain - all_e,
        "clean_road3": (home_s + 3 * road_s) / (f.home_n + 3 * f.road_n),
    }


def demean(x: np.ndarray, seasons: np.ndarray) -> np.ndarray:
    out = x.astype(float).copy()
    for s in np.unique(seasons):
        m = seasons == s
        out[m] -= out[m].mean()
    return out


def team_weights(teams: np.ndarray, draws: int = DRAWS, seed: int = 0) -> np.ndarray:
    """draws x rows: how often each row's team was drawn."""
    u, inv = np.unique(teams, return_inverse=True)
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(len(u), np.full(len(u), 1 / len(u)), size=draws)
    return counts[:, inv].astype(float)


def weighted_r(W: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    n = W.sum(1)
    mx, my = W @ x / n, W @ y / n
    cov = W @ (x * y) / n - mx * my
    vx = W @ (x * x) / n - mx**2
    vy = W @ (y * y) / n - my**2
    return cov / np.sqrt(vx * vy)


def compare(
    frames: list[Frame],
    versions: list[dict[str, np.ndarray]],
    pairs: list[tuple[str, str]],
    target_seasons: tuple[int, ...],
    seed: int = 0,
) -> dict:
    """For each column and each (a, b) pair: r(a) - r(b) with its 90% interval, and the mean over
    the columns (the same teams drawn for every column). Also each version's r."""
    teams_all = sorted({t for f in frames for t in f.keys["team"].to_list()})
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(
        len(teams_all), np.full(len(teams_all), 1 / len(teams_all)), size=DRAWS
    )
    pos = {t: i for i, t in enumerate(teams_all)}
    r_est: dict[str, dict] = {}
    boots: dict[tuple, list] = {p: [] for p in pairs}
    out: dict = {"columns": {}, "mean": {}}
    for f, v in zip(frames, versions, strict=True):
        mask = np.isin(f.keys["target_season"].to_numpy(), target_seasons)
        seasons = f.keys["season"].to_numpy()[mask]
        y = demean(f.target[mask], seasons)
        W = counts[:, [pos[t] for t in f.keys["team"].to_numpy()[mask]]].astype(float)
        one = np.ones((1, mask.sum()))
        need = sorted({k for p in pairs for k in p})
        xs = {k: demean(v[k][mask], seasons) for k in need}
        est = {k: float(weighted_r(one, x, y)[0]) for k, x in xs.items()}
        bs = {k: weighted_r(W, x, y) for k, x in xs.items()}
        r_est[f.name] = est
        col = {"n": int(mask.sum()), "r": est}
        for a, b in pairs:
            d = bs[a] - bs[b]
            boots[(a, b)].append(d)
            lo, hi = np.nanquantile(d, [0.05, 0.95])
            col[f"{a}-{b}"] = (est[a] - est[b], float(lo), float(hi))
        out["columns"][f.name] = col
    for (a, b), ds in boots.items():
        d = np.nanmean(np.stack(ds), axis=0)
        lo, hi = np.nanquantile(d, [0.05, 0.95])
        out["mean"][f"{a}-{b}"] = (
            float(np.mean([r_est[f.name][a] - r_est[f.name][b] for f in frames])),
            float(lo),
            float(hi),
        )
    return out


def shuffled(
    f: Frame,
    E: dict[int, np.ndarray],
    target_seasons: tuple[int, ...],
    draws: int = SHUFFLES,
    seed: int = 0,
) -> dict:
    """The cleaned rate against the same effects given to random stadiums (within each season,
    among the stadiums that have one). Share of the shuffles the real effects beat."""
    mask = np.isin(f.keys["target_season"].to_numpy(), target_seasons)
    seasons = f.keys["season"].to_numpy()[mask]
    y = demean(f.target[mask], seasons)
    one = np.ones((1, mask.sum()))

    def r(Ex):
        return float(weighted_r(one, demean(cleaned(f, Ex)["clean"][mask], seasons), y)[0])

    real = r(E)
    rng = np.random.default_rng(seed)
    null = []
    for _ in range(draws):
        sh = {}
        for s, e in E.items():
            used = np.flatnonzero(e != 0)
            x = e.copy()
            x[used] = e[rng.permutation(used)]
            sh[s] = x
        null.append(r(sh))
    null = np.array(null)
    return {"r": real, "beats": float((real > null).mean()), "null_mean": float(null.mean())}


def per_season(f: Frame, v: dict[str, np.ndarray], a: str, b: str) -> list[dict]:
    """r(a) - r(b) by target season."""
    out = []
    ts = f.keys["target_season"].to_numpy()
    for s in np.unique(ts):
        m = ts == s
        one = np.ones((1, m.sum()))
        y = f.target[m] - f.target[m].mean()
        ra, rb = (float(weighted_r(one, v[k][m] - v[k][m].mean(), y)[0]) for k in (a, b))
        out.append({"column": f.name, "target_season": int(s), a: ra, b: rb, "gain": ra - rb})
    return out


def reliability(cells: pl.DataFrame, effects: pl.DataFrame, name: str, rung: int) -> pl.DataFrame:
    """Per season: the share of a team-season rate's spread that isn't the crew's. The crew's part
    is the team's average effect over its games, squared (season mean out), plus that average's
    own uncertainty."""
    side = COLUMNS[name].side
    d = cells.filter(c("column") == name, ~c("neutral")).with_columns(team=c(side))
    eff = effects.filter(c("column") == name, c("rung") == rung)
    d = d.join(eff.select("season", "stadium_id", "e", "var"), on=["season", "stadium_id"],
               how="left")  # fmt: skip
    have = eff["season"].unique().to_list()
    d = d.filter(c("season").is_in(have)).with_columns(c("e").fill_null(0.0))
    new = c("var").is_null()
    d = d.with_columns(var=pl.when(new).then(c("var").mean().over("season")).otherwise(c("var")))
    st = d.group_by("season", "team", "stadium_id").agg(
        s=c("s").sum(), n=c("n").sum(), e=c("e").first(), var=c("var").first()
    )
    st = st.with_columns(w=c("n") / c("n").sum().over("season", "team"))
    ts = st.group_by("season", "team").agg(
        rate=c("s").sum() / c("n").sum(),
        e=(c("w") * c("e")).sum(),
        v=(c("w") ** 2 * c("var")).sum(),
    )
    return (
        ts.group_by("season")
        .agg(
            rate_var=((c("rate") - c("rate").mean()) ** 2).mean(),
            crew_var=((c("e") - c("e").mean()) ** 2).mean() + c("v").mean(),
        )
        .with_columns(
            column=pl.lit(name),
            reliability=(1 - c("crew_var") / c("rate_var")).clip(0, 1),
        )
        .sort("season")
    )
