"""Players tied together: roles known before kickoff, each player's miss as a normal score among
past misses (his position and volume tier), correlations between roles from earlier weeks, and
joint draws whose single-player ranges are unchanged."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import od
import polars as pl
from scipy.stats import norm

c = pl.col
KEYS = od.KEYS
ROLES = ["QB1", "RB1", "RB2", "WR1", "WR2", "WR3", "TE1"]
LEVELS_GRID = (np.arange(200) + 0.5) / 200  # quantile grid for a group's past misses


def depth_roles(f: pl.DataFrame) -> pl.DataFrame:
    """QB1, RB1, ... by expected volume among the team's players who played (a DFS user knows the
    inactives); volume itself is the Saturday forecast."""
    vol = (pl.when(c("position") == "QB")
           .then(c("part_share").fill_null(0) * c("p_active").fill_null(0) + 1e-6 * c("att").fill_null(0))
           .when(c("position") == "RB")
           .then(c("po_carries_if_plays").fill_null(0) + c("po_targets_if_plays").fill_null(0))
           .otherwise(c("po_targets_if_plays").fill_null(0)))
    r = f.filter(c("y").is_not_null() & c("y").is_not_nan()).with_columns(_v=vol)
    r = r.with_columns(k=c("_v").rank("ordinal", descending=True).over("game_id", "team", "position"))
    r = r.with_columns(role=c("position") + c("k").cast(pl.String))
    return r.filter(c("role").is_in(ROLES)).select(*KEYS, "role")


def marginals(f: pl.DataFrame, mean: str = "mean", target: str = "y"
              ) -> tuple[pl.DataFrame, dict]:
    """Per row (2020 on): z, the normal score of its miss among earlier weeks' misses in its
    position and tier (recency-weighted); and per (week, position, tier) the past misses'
    quantile grid, used to turn draws back into points."""
    d = od.tiers(f.filter(c("week_id") >= 201901).select(
        *KEYS, "position", "season", "week_id", "team", "opponent", mean=c(mean), y=c(target)))
    d = d.filter(c("y").is_not_null() & c("y").is_not_nan()).sort("week_id", *KEYS)
    weeks = d["week_id"].unique().sort().to_list()
    res = (d["y"] - d["mean"]).to_numpy()
    season, week = d["season"].to_numpy(), d["week_id"].to_numpy()
    group = (d["position"] + d["tier"].cast(pl.String)).to_numpy()
    z = np.full(d.height, np.nan)
    grids: dict[tuple[int, str], np.ndarray] = {}
    order = {g: np.where(group == g)[0] for g in np.unique(group)}
    order = {g: i[np.argsort(res[i], kind="stable")] for g, i in order.items()}
    for step in weeks:
        if step < 202001:
            continue
        for g, i in order.items():
            past = i[week[i] < step]
            if len(past) < 30:
                continue
            w = 0.5 ** ((step // 100 - season[past]) / od.HALF_LIFE)
            cum = np.cumsum(w)
            vals = res[past]
            grids[(step, g)] = vals[np.minimum(np.searchsorted(cum, LEVELS_GRID * cum[-1]), len(vals) - 1)]
            now = i[week[i] == step]
            left = np.concatenate([[0], cum])[np.searchsorted(vals, res[now], "left")]
            right = np.concatenate([[0], cum])[np.searchsorted(vals, res[now], "right")]
            u = (0.5 * (left + right) + 0.5) / (cum[-1] + 1)
            z[now] = norm.ppf(np.clip(u, 0.001, 0.999))
    d = d.with_columns(z=pl.Series(z), group=pl.Series(group))
    return d.filter(c("z").is_not_nan()), grids


def pair_table(z: pl.DataFrame, roles: pl.DataFrame) -> pl.DataFrame:
    """Every ordered pair of rostered roles in a game: same team, and across teams."""
    r = z.join(roles, on=KEYS).select("game_id", "team", "opponent", "week_id", "season", "role", "z")
    same = r.join(r.select("game_id", "team", role_b="role", z_b="z"), on=["game_id", "team"])
    same = same.filter(c("role") < c("role_b")).with_columns(kind=pl.lit("same"))
    opp = r.join(r.select("game_id", team_b="team", role_b="role", z_b="z"), on="game_id")
    opp = opp.filter((c("team") != c("team_b")) & (c("role") <= c("role_b"))).drop("team_b")
    opp = opp.with_columns(kind=pl.lit("opp"))
    cols = ["game_id", "team", "week_id", "season", "kind", "role", "role_b", "z", "z_b"]
    return pl.concat([same.select(cols), opp.select(cols)])


def rho_by_week(pairs: pl.DataFrame, weeks: Sequence[int], half_life: float = od.HALF_LIFE,
                shrink: float = 100.0) -> dict:
    """(week, kind, role, role_b) -> correlation of the two roles' normal scores on earlier weeks,
    shrunk toward zero as if by `shrink` uncorrelated pairs."""
    g = pairs.group_by("kind", "role", "role_b", "week_id", "season").agg(
        n=pl.len(), xy=(c("z") * c("z_b")).sum(), x=c("z").sum(), y=c("z_b").sum(),
        xx=(c("z") ** 2).sum(), yy=(c("z_b") ** 2).sum())
    out = {}
    for (kind, a, b), part in g.partition_by(["kind", "role", "role_b"], as_dict=True).items():
        m = part.select("week_id", "season", "n", "xy", "x", "y", "xx", "yy").to_numpy().astype(float)
        for step in weeks:
            p = m[m[:, 0] < step]
            if not len(p):
                continue
            w = 0.5 ** ((step // 100 - p[:, 1]) / half_life)
            n, xy, x, y, xx, yy = (w @ p[:, i] for i in range(2, 8))
            if n < 20:
                continue
            cov = xy / n - x * y / n**2
            sd = np.sqrt((xx / n - (x / n) ** 2) * (yy / n - (y / n) ** 2))
            out[(step, kind, a, b)] = float(cov / sd * n / (n + shrink))
    return out


def shuffle_partner(pairs: pl.DataFrame, seed: int) -> pl.DataFrame:
    """Signal-free pairs: the second player of each pair comes from another game of the same week."""
    rng = np.random.default_rng(seed)
    g = pairs.with_columns(_r=pl.Series(rng.random(pairs.height))).with_row_index("_i")
    slots = g.sort("kind", "role", "role_b", "week_id", "_i")
    order = g.sort("kind", "role", "role_b", "week_id", "_r")
    moved = order.select("z_b").with_columns(slots["_i"]).sort("_i")
    return pairs.with_columns(moved["z_b"])


def nearest_corr(r: np.ndarray) -> np.ndarray:
    vals, vecs = np.linalg.eigh(r)
    out = vecs @ np.diag(np.clip(vals, 1e-3, None)) @ vecs.T
    s = np.sqrt(np.diag(out))
    return out / np.outer(s, s)


def units(z: pl.DataFrame, roles: pl.DataFrame, combos: dict[str, list[tuple[str, int]]],
          rows: pl.DataFrame) -> list[dict]:
    """Every team-game (or game) where all of a combo's players are on the scoring rows. A member
    is (role, side): side 0 the team, 1 the opponent."""
    r = z.join(roles, on=KEYS).join(rows.select(KEYS), on=KEYS, how="semi")
    look = {(g, t, role): (mean, grp, y) for g, t, role, mean, grp, y in r.select(
        "game_id", "team", "role", "mean", "group", "y").rows()}
    sides = r.select("game_id", "team", "opponent", "week_id", "season").unique().sort(
        "week_id", "game_id", "team")
    out = []
    for game, team, opp, week, season in sides.rows():
        for name, members in combos.items():
            keys = [(game, team if side == 0 else opp, role) for role, side in members]
            if all(k in look for k in keys):
                got = [look[k] for k in keys]
                out.append({"combo": name, "game_id": game, "team": team, "week_id": week,
                            "season": season, "members": members, "mean": [x[0] for x in got],
                            "group": [x[1] for x in got], "y": sum(x[2] for x in got)})
    return out


def rho_of(rhos: dict, week: int, a: tuple[str, int], b: tuple[str, int]) -> float:
    kind = "same" if a[1] == b[1] else "opp"
    lo, hi = sorted((a[0], b[0]))
    return rhos.get((week, kind, lo, hi), 0.0)


def draw_sums(us: list[dict], grids: dict, rhos: dict | None, draws: int = 8000, seed: int = 0
              ) -> pl.DataFrame:
    """q10, q50, q90 of each unit's summed points; rhos=None draws players independently. The same
    base normals are used whatever the correlation."""
    rng = np.random.default_rng(seed)
    base = {k: rng.standard_normal((k, draws)) for k in range(2, 7)}
    out = []
    for u in us:
        k = len(u["members"])
        e = base[k]
        if rhos is not None:
            r = np.eye(k)
            for i in range(k):
                for j in range(i + 1, k):
                    r[i, j] = r[j, i] = rho_of(rhos, u["week_id"], u["members"][i], u["members"][j])
            e = np.linalg.cholesky(nearest_corr(r)) @ e
        idx = np.minimum((norm.cdf(e) * len(LEVELS_GRID)).astype(int), len(LEVELS_GRID) - 1)
        total = sum(u["mean"][i] + grids[(u["week_id"], u["group"][i])][idx[i]] for i in range(k))
        q = np.quantile(total, od.LEVELS)
        out.append((u["combo"], u["game_id"], u["team"], u["week_id"], u["season"], u["y"], *q))
    return pl.DataFrame(out, schema=["combo", "game_id", "team", "week_id", "season", "y", "q10",
                                     "q50", "q90"], orient="row")


def as_scored(sums: pl.DataFrame) -> pl.DataFrame:
    """Unit rows in the shape `od.compare` reads."""
    return od.with_loss(sums.with_columns(gsis_id=c("combo") + "|" + c("team")))
