"""The build's ladder (decision 0093, calls 6-9): rung 2's forecasts of each measure, the target walk
for rungs 1, 3 and 4 with their shuffled nulls, and the held-out re-check of the portable cells."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.experts.player_style import cells as C
from pcf.experts.player_style import target as T
from pcf.experts.player_style.measures import CELLS, OFF

c = pl.col
Cell = tuple[str, str]


def portable_lists(sort: pl.DataFrame) -> dict[int, list[Cell]]:
    """Season -> the cells that follow, from the sort walk (rows `as_of_season`, measure, group, follows)."""
    out = {}
    for S in sorted(sort["as_of_season"].unique().to_list()):
        q = sort.filter((c("as_of_season") == S) & c("follows"))
        out[S] = [(m, g) for m, g in q.select("measure", "group").iter_rows()]
    return out


# ---------------------------------------------------------------- rung 2: each measure's own next season
def rate_forecasts(tbl: pl.DataFrame, s: pl.DataFrame, cells: Sequence[Cell], first_next: int = 2021) -> pl.DataFrame:
    """For each cell and pair with next season >= `first_next` (both seasons over the cell's floor):
    next season's centred rate against forecasts from last season: the raw rate, the shrunk rate, the
    position-and-role mean (`role_c`) and the group's mean (0). Weighted by next season's chances."""
    out = []
    for m, g in cells:
        a = C.cell_rows(s, m, g)
        mu = a.group_by("season").agg(mu=c("rate").mean())
        nx = a.join(mu, on="season").select("gsis_id", season=c("season") - 1, y=c("rate") - c("mu"), w=c("den"), team_n=c("team"))
        t = tbl.filter((c("measure") == m) & (c("group") == g)).select("gsis_id", "season", "team", "rate_c", "shrunk_c", "role_c")
        p = t.join(nx, on=["gsis_id", "season"]).filter(c("season") + 1 >= first_next)
        out.append(p.with_columns(measure=pl.lit(m), group=pl.lit(g), moved=(c("team") != c("team_n"))))
    return pl.concat(out)


def gain_vs(p: pl.DataFrame, forecast: str, against: str, draws: int = 500, seed: int = 0) -> tuple[float, float, float]:
    """Share of `against`'s weighted squared error that `forecast` removes, with a 90% interval (players resampled)."""
    y, w = p["y"].to_numpy(), p["w"].to_numpy()
    a, b = p[against].to_numpy(), p[forecast].to_numpy()
    pid = p["gsis_id"].to_numpy()

    def g(idx):
        ea = np.sum(w[idx] * (y[idx] - a[idx]) ** 2)
        return 100 * (ea - np.sum(w[idx] * (y[idx] - b[idx]) ** 2)) / ea

    allidx = np.arange(len(y))
    u, inv = np.unique(pid, return_inverse=True)
    rng = np.random.default_rng(seed)
    ds = []
    for _ in range(draws):
        k = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
        ds.append(g(np.repeat(allidx, k)))
    lo, hi = np.quantile(ds, [0.05, 0.95])
    return g(allidx), float(lo), float(hi)


# ---------------------------------------------------------------- the target walk
def shuffled_ids(tbl: pl.DataFrame, seed: int) -> pl.DataFrame:
    """The table with each player's whole row set handed to another player of the same group and
    season (a joint shuffle: a player's measures stay together, the player changes)."""
    keys = tbl.select("gsis_id", "group", "season").unique().sort("gsis_id", "group", "season")
    rng = np.random.default_rng(seed)
    new = keys["gsis_id"].to_numpy().copy()
    for grp, ssn, idx in keys.with_row_index().group_by("group", "season").agg(c("index")).iter_rows():
        i = np.array(idx)
        new[i] = new[i][rng.permutation(len(i))]
    mp = keys.with_columns(new_id=pl.Series(new)).select("gsis_id", "group", "season", "new_id")
    return tbl.join(mp, on=["gsis_id", "group", "season"]).drop("gsis_id").rename({"new_id": "gsis_id"})


def zprime(feats: pl.DataFrame, tbl: pl.DataFrame, cells: Sequence[Cell], seasons: Sequence[int], with_table: bool) -> pl.DataFrame:
    """roles-archetypes' offensive space refit season by season (its own walk, `space.walk`) with the
    table's shrunk centred rates of `cells` as extra columns (zero for a player without the cell);
    per player-season the coordinates `oz0`-`oz5` renamed z0-z5."""
    from pcf.experts.roles_archetypes import features as RF
    from pcf.experts.roles_archetypes import space as RS

    off = [(m, g) for m, g in cells if g in OFF]
    cols = [f"{m}__{g}" for m, g in off] if with_table else []
    f = feats.filter(c("side") == "offense")
    if with_table and off:
        t = tbl.filter(pl.struct("measure", "group").is_in([{"measure": m, "group": g} for m, g in off]))
        t = t.with_columns(col=c("measure") + pl.lit("__") + c("group")).pivot(on="col", index=["gsis_id", "season"], values="shrunk_c")
        for k in cols:
            if k not in t.columns:
                t = t.with_columns(pl.lit(None, pl.Float64).alias(k))
        f = f.join(t.select("gsis_id", "season", *cols), on=["gsis_id", "season"], how="left").with_columns(*[c(k).fill_null(0.0) for k in cols])
    placed, _ = RS.walk(f, "offense", [*RF.SPACE["offense"], *cols], list(seasons), first_fit=min(seasons))
    z = placed.filter(c("half") == "all").sort(["gsis_id", "season", "snaps"], descending=[False, False, True])
    z = z.unique(["gsis_id", "season"], keep="first", maintain_order=True)
    return z.select("gsis_id", "season", **{f"z{i}": c(f"oz{i}") for i in range(6)})


def make_designs(p: pl.DataFrame, tbl: pl.DataFrame, cells: Sequence[Cell], feats: pl.DataFrame, zctrl: pl.DataFrame | None,
                 struct: bool = True, seasons: Sequence[int] = range(2016, 2025)):
    """The designs of `target.walk` for `p`, the table `tbl` and the cell list `cells`."""
    zs = zprime(feats, tbl, cells, seasons, True) if struct else None

    def base(grp):
        q = p.filter(c("group") == grp)
        return q.select("eff_c", *T.TCOLS, *T.ZCOLS).to_numpy()

    def with_z(grp, z):
        q = p.filter(c("group") == grp).select("gsis_id", "season", "eff_c", *T.TCOLS).join(z, on=["gsis_id", "season"], how="left")
        return q.select("eff_c", *T.TCOLS, *[c(k).fill_null(0.0) for k in T.ZCOLS]).to_numpy()

    d = {
        "base": base,
        "raw": lambda grp: np.hstack([base(grp), T.table_block(p.filter(c("group") == grp), tbl, cells, grp, "rate_c")]),
        "shr": lambda grp: np.hstack([base(grp), T.table_block(p.filter(c("group") == grp), tbl, cells, grp, "shrunk_c")]),
    }
    if struct:
        d["ctrl"] = lambda grp: with_z(grp, zctrl)
        d["struct"] = lambda grp: with_z(grp, zs)
    return d


def no_table_designs(p: pl.DataFrame):
    """Designs for a table with no cells: only the baseline (used for stayers' scoring on an empty list)."""
    return {"base": lambda grp: p.filter(c("group") == grp).select("eff_c", *T.TCOLS, *T.ZCOLS).to_numpy()}


def recheck(tables: dict[Cell, pl.DataFrame], cells: Sequence[Cell], first_next: int = 2021) -> pl.DataFrame:
    """Each portable cell's movers design on pairs whose next season is `first_next` or later."""
    rows = []
    for m, g in cells:
        q = tables[(m, g)].filter(c("season") + 1 >= first_next)
        rows.append({"measure": m, "group": g, **C.follows(q, draws=1000)})
    return pl.DataFrame(rows)


__all__ = ["CELLS", "portable_lists", "rate_forecasts", "gain_vs", "shuffled_ids", "zprime", "make_designs", "recheck"]
