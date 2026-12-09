"""Season sums, pairs and the sort: which cells follow the player (decision 0093, calls 2-3).

`follows` is the movers design of `pcf.validation.owners` (stayers repeat >= 0.2, movers keep
>= half of it, movers' repeat has its 90% interval above zero), with the movers' interval from a
light 300-draw resample of players so the walk can re-sort every season. `sort_walk` gives, for each
season S, the list of portable cells from pairs whose next season is S or earlier (rule e).
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.player_style.measures import CELLS, FIRST_PART, FIRST_PBP, MEASURES
from pcf.validation import owners

c = pl.col
DRAWS = 300
MIN_MOVERS = 8


def season_sums(g: pl.DataFrame, pos: pl.DataFrame, roles: pl.DataFrame) -> pl.DataFrame:
    """One row per player-season: every sum, his main team (most snaps from 2016, most games before;
    ties alphabetical), position group and fine role (roles-archetypes, 'none' without one)."""
    skip = ("gsis_id", "game_id", "season", "week", "team", "half")
    sums = [k for k in g.columns if k not in skip]
    wt = pl.when(c("season") >= FIRST_PART).then(c("snaps")).otherwise(1.0)
    team = (g.filter(c("team").is_not_null()).group_by("gsis_id", "season", "team").agg(n=wt.sum())
            .sort(["gsis_id", "season", "n", "team"], descending=[False, False, True, False])
            .unique(["gsis_id", "season"], keep="first", maintain_order=True).select("gsis_id", "season", "team"))  # fmt: skip
    s = g.group_by("gsis_id", "season").agg(*[c(k).sum() for k in sums], games=pl.len())
    s = s.join(pos, on=["gsis_id", "season"], how="inner").join(team, on=["gsis_id", "season"], how="left")
    return s.join(roles.select("gsis_id", "season", "role"), on=["gsis_id", "season"], how="left").with_columns(c("role").fill_null("none"))


def halves(g: pl.DataFrame) -> pl.DataFrame:
    """Per player-season-half (odd and even weeks) sums, for the noise ceiling and the shrinkage."""
    skip = ("gsis_id", "game_id", "season", "week", "team", "half")
    return g.group_by("gsis_id", "season", "half").agg(*[c(k).sum() for k in g.columns if k not in skip])


def cell_rows(s: pl.DataFrame, m: str, grp: str, floor_scale: float = 1.0) -> pl.DataFrame:
    """The cell's player-seasons (floor met, `floor_scale` thins the floor for the table's rows)
    with rate and den; seasons before the measure's data starts are dropped."""
    num, den, _, fcol, floor, part = MEASURES[m]
    first = FIRST_PART if part else FIRST_PBP
    return s.filter((c("group") == grp) & (c("season") >= first) & (c(fcol) >= floor * floor_scale) & (c(den) > 0)).select(
        "gsis_id", "season", "team", "role", rate=c(num) / c(den), den=c(den))


def pairs(a: pl.DataFrame) -> pl.DataFrame:
    """The cell's season pairs: rate, next season's rate and team, `moved`; rates centred by season."""
    nx = a.select("gsis_id", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
    p = a.join(nx, on=["gsis_id", "season"]).with_columns(moved=(c("team") != c("team_n")).fill_null(False))
    return p.with_columns(c("rate") - c("rate").mean().over("season"), c("rate_n") - c("rate_n").mean().over("season"))


def _boot_r(pid: np.ndarray, x: np.ndarray, y: np.ndarray, seed: int, draws: int) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    u, inv = np.unique(pid, return_inverse=True)
    out = []
    for _ in range(draws):
        w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
        idx = np.repeat(np.arange(len(pid)), w)
        out.append(owners.r(x[idx], y[idx]))
    lo, hi = np.nanquantile(out, [0.05, 0.95])
    return float(lo), float(hi)


def follows(p: pl.DataFrame, draws: int = DRAWS, seed: int = 0) -> dict:
    """The movers design on one cell's pairs (centred by season already): stayers' and movers' repeat,
    the share kept, the movers' interval and the verdict. `follows` is False below `MIN_MOVERS`."""
    mv, st = p.filter(c("moved")), p.filter(~c("moved"))
    out = {"pairs": p.height, "movers": mv.height, "stayers": float("nan"), "movers_r": float("nan"),
           "kept": float("nan"), "mv_lo": float("nan"), "follows": False}  # fmt: skip
    if mv.height < MIN_MOVERS or st.height < 20:
        return out
    rs, rm = owners.r(st["rate"], st["rate_n"]), owners.r(mv["rate"], mv["rate_n"])
    lo, _ = _boot_r(mv["gsis_id"].to_numpy(), mv["rate"].to_numpy(), mv["rate_n"].to_numpy(), seed, draws)
    kept = rm / rs if np.isfinite(rs) and rs != 0 else float("nan")
    out.update(stayers=rs, movers_r=rm, kept=kept, mv_lo=lo,
               follows=bool(np.isfinite(kept) and rs >= owners.REPEAT_BAR and kept >= owners.KEPT_BAR and lo > 0))  # fmt: skip
    return out


def pair_tables(s: pl.DataFrame) -> dict[tuple[str, str], pl.DataFrame]:
    """Every cell's pair table (all seasons), built once."""
    return {(m, g): pairs(cell_rows(s, m, g)) for m, g in CELLS}


def sort_walk(tables: dict[tuple[str, str], pl.DataFrame], seasons: range, draws: int = DRAWS) -> pl.DataFrame:
    """For each season S in `seasons`, every cell's verdict from pairs whose next season is <= S."""
    rows = []
    for S in seasons:
        for (m, g), p in tables.items():
            q = p.filter(c("season") + 1 <= S)
            rows.append({"as_of_season": S, "measure": m, "group": g, **follows(q, draws)})
    return pl.DataFrame(rows)
