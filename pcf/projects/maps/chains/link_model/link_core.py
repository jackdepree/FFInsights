"""Season rates as player-by-stat tables, and the link arithmetic as matrix products (METHOD.md).

Two kinds of moment are kept apart on purpose:
- `same_season(...)` sees A and B this season and only *which* players have a B next season;
- `link(...)` is the only function that sees B next season's values beside A."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

import link_spec

c = pl.col
HERE = Path(__file__).resolve().parent
MAIN = (2016, 2024)
CHECK = (2006, 2015)
MIN_PAIRS = 60
MIN_REPEAT = 50
DRAWS = 200
MAX_R_AB = 0.98  # r_ab squared above this: A is B's twin and the partial means nothing


def load_players() -> pl.DataFrame:
    players = pl.read_parquet(HERE / "_cache" / "players.parquet")
    assert players["season"].max() <= 2024
    return players


def rush_share(rows: pl.DataFrame) -> pl.DataFrame:
    """A linebacker's season rush share: pressures / (pressures + targets in coverage)."""
    return rows.group_by("gsis_id", "season").agg(
        p=c("pfr_dpress").sum(), t=c("pfr_dtgt").sum()
    ).with_columns(rush=c("p") / (c("p") + c("t"))).select("gsis_id", "season", "rush")


def season_rates(rows: pl.DataFrame, s: dict, halves: bool = False) -> pl.DataFrame:
    """gsis_id, season, v (and odd, even): the season's sum of num over sum of den, kept when the
    denominator (and the CEO stats' gate) reaches its floor."""
    num, den, floor = s["num"], s["den"], float(s["floor"])
    gate = s["gate"]
    f = rows.filter(c(num).is_not_null() & c(den).is_not_null() & c(num).is_finite())
    if int(s["season_from"]):
        f = f.filter(c("season") >= int(s["season_from"]))
    aggs = {"n": c(num).sum(), "d": c(den).sum()}
    if gate:
        aggs["gate"] = c(gate).sum()
    if halves:
        odd = c("week") % 2 == 1
        aggs |= {"n1": c(num).filter(odd).sum(), "d1": c(den).filter(odd).sum(),
                 "n0": c(num).filter(~odd).sum(), "d0": c(den).filter(~odd).sum()}
    g = f.group_by("gsis_id", "season").agg(**aggs).filter((c("d") >= floor) & (c("d") > 0))
    if gate:
        g = g.filter(c("gate") >= float(s["gate_floor"]))
    g = g.with_columns(v=c("n") / c("d"))
    if halves:
        half = max(floor / 5, 1e-9)
        ok = (c("d1") >= half) & (c("d0") >= half)
        g = g.with_columns(odd=pl.when(ok).then(c("n1") / c("d1")),
                           even=pl.when(ok).then(c("n0") / c("d0")))
        return g.select("gsis_id", "season", "v", "odd", "even")
    return g.select("gsis_id", "season", "v")


class Position:
    """One position's season rates: `values[season]` is a players x stats table (NaN when the
    player-season is under the floor). `players` indexes the rows of every season."""

    def __init__(self, players_table: pl.DataFrame, pos: str, stats: list[dict]):
        rows = players_table.filter(c("pos") == pos)
        self.pos = pos
        self.stats = [s for s in stats if pos in s["positions"].split()]
        self.names = [s["stat"] for s in self.stats]
        self.players = sorted(rows["gsis_id"].unique().to_list())
        index = {p: i for i, p in enumerate(self.players)}
        seasons = range(CHECK[0], MAIN[1] + 1)
        shape = (len(self.players), len(self.stats))
        self.values = {y: np.full(shape, np.nan) for y in seasons}
        self.odd = {y: np.full(shape, np.nan) for y in seasons}
        self.even = {y: np.full(shape, np.nan) for y in seasons}
        rush = None
        if pos == "LB":
            rush = rush_share(rows)
        for j, s in enumerate(self.stats):
            g = season_rates(rows, s, halves=True)
            # the CEO's rushers: a linebacker counts only if he mostly rushed that season
            if rush is not None and s["family"] == "ceo":
                g = g.join(rush, on=["gsis_id", "season"], how="left").filter(c("rush") > 0.5)
            for y, sub in g.partition_by("season", as_dict=True).items():
                y = y[0] if isinstance(y, tuple) else y
                i = np.array([index[p] for p in sub["gsis_id"]])
                self.values[y][i, j] = sub["v"].to_numpy()
                self.odd[y][i, j] = sub["odd"].cast(pl.Float64).fill_null(np.nan).to_numpy()
                self.even[y][i, j] = sub["even"].cast(pl.Float64).fill_null(np.nan).to_numpy()
        self._standardise()

    def _standardise(self) -> None:
        """Each stat to mean 0, sd 1 over all its player-seasons (changes no correlation; keeps
        the sums of squares well behaved)."""
        all_v = np.concatenate(list(self.values.values()))
        with np.errstate(invalid="ignore"):
            count = np.isfinite(all_v).sum(0)
            mean = np.nansum(all_v, 0) / np.maximum(count, 1)
            sd = np.sqrt(np.nansum((all_v - mean) ** 2, 0) / np.maximum(count, 1))
        sd = np.where(sd > 1e-12, sd, 1.0)
        for d in (self.values, self.odd, self.even):
            for y in d:
                d[y] = (d[y] - mean) / sd


def pair_seasons(era: tuple[int, int]) -> range:
    return range(era[0], era[1])


def _fill(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m = np.isfinite(x)
    return m.astype(float), np.where(m, x, 0.0)


def same_season(xs: list, zs: list, has_next: list) -> dict:
    """Pooled season-centred moments of A (x) and B (z) this season over the pairs of each link:
    A present, B present, and B present next season (`has_next`, a yes/no table: no values).
    Returns stats x stats tables: n (pairs), cxx, czz, cxz (rows A, columns B)."""
    out = None
    for x, z, nxt in zip(xs, zs, has_next):
        ma, x0 = _fill(x)
        mz, z0 = _fill(z)
        mb = mz * nxt
        z0 = z0 * mb
        n = ma.T @ mb
        sx, sz = x0.T @ mb, ma.T @ z0
        sxx, szz, sxz = (x0 * x0).T @ mb, ma.T @ (z0 * z0), x0.T @ z0
        inv = np.divide(1.0, n, out=np.zeros_like(n), where=n > 0)
        got = {"n": n, "cxx": sxx - sx * sx * inv, "czz": szz - sz * sz * inv,
               "cxz": sxz - sx * sz * inv}
        out = got if out is None else {k: out[k] + got[k] for k in out}
    return out


def link(xs: list, zs: list, ys: list, w: np.ndarray | None = None) -> dict:
    """The links: partial correlation of A this season with B next season, B this season held,
    every variable centred by season within the link's pairs. `w` is each player's bootstrap
    count. Returns stats x stats tables r (rows A, columns B), n and r_ab."""
    tot = None
    for x, z, y in zip(xs, zs, ys):
        ma, x0 = _fill(x)
        mb = (np.isfinite(z) & np.isfinite(y)).astype(float)
        z0 = np.where(mb > 0, z, 0.0)
        y0 = np.where(mb > 0, y, 0.0)
        u = np.ones((x.shape[0], 1)) if w is None else w[:, None]
        wa, wx, wxx = ma * u, x0 * u, x0 * x0 * u
        n = wa.T @ mb
        inv = np.divide(1.0, n, out=np.zeros_like(n), where=n > 0)
        sx, sz, sy = wx.T @ mb, wa.T @ z0, wa.T @ y0
        got = {
            "n": n,
            "cxx": wxx.T @ mb - sx * sx * inv,
            "czz": wa.T @ (z0 * z0) - sz * sz * inv,
            "cyy": wa.T @ (y0 * y0) - sy * sy * inv,
            "cxz": wx.T @ z0 - sx * sz * inv,
            "cxy": wx.T @ y0 - sx * sy * inv,
            "czy": wa.T @ (z0 * y0) - sz * sy * inv,
        }
        tot = got if tot is None else {k: tot[k] + got[k] for k in tot}
    with np.errstate(invalid="ignore", divide="ignore"):
        rab = tot["cxz"] / np.sqrt(tot["cxx"] * tot["czz"])
        rxy = tot["cxy"] / np.sqrt(tot["cxx"] * tot["cyy"])
        rzy = tot["czy"] / np.sqrt(tot["czz"] * tot["cyy"])
        r = (rxy - rab * rzy) / np.sqrt((1 - rab**2) * (1 - rzy**2))
    return {"r": r, "n": tot["n"], "r_ab": rab}


def bootstrap_se(xs, zs, ys, draws: int = DRAWS, seed: int = 2026) -> np.ndarray:
    """Standard error of every link from draws of whole players (NaN when under 3/4 of the draws
    give a number)."""
    rng = np.random.default_rng(seed)
    k = xs[0].shape[0]
    out = []
    for _ in range(draws):
        w = rng.multinomial(k, np.full(k, 1 / k)).astype(float)
        out.append(link(xs, zs, ys, w)["r"].astype(np.float32))
    boot = np.stack(out)
    good = np.isfinite(boot)
    count = good.sum(0)
    boot = np.where(good, boot, 0.0)
    mean = boot.sum(0) / np.maximum(count, 1)
    var = (np.where(good, boot - mean, 0.0) ** 2).sum(0) / np.maximum(count, 1)
    return np.where(count >= 0.75 * draws, np.sqrt(var), np.nan)


def tables_for(p: Position, era: tuple[int, int]) -> tuple[list, list, list]:
    """A this season, B this season, B next season, one table per pair of seasons."""
    years = list(pair_seasons(era))
    return ([p.values[y] for y in years], [p.values[y] for y in years],
            [p.values[y + 1] for y in years])


def planned() -> list[dict]:
    return link_spec.read(HERE / "links_planned.csv")


def read_stats() -> list[dict]:
    return link_spec.read(HERE / "stats.csv")
