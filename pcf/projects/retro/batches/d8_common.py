"""Night batch D8: shared loaders and the walk-forward scorer. Odds and pass rules are in
D8_bets.md (committed first). Every season stops at 2024 (decision 0079)."""

# ruff: noqa: E501, I001

from __future__ import annotations

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import TableSource  # noqa: E402
from pcf.experts.voe import data as D  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from n10b_i410 import person  # noqa: E402,F401
from n17_common import Out, seasons_txt  # noqa: E402,F401

c = pl.col
LAST = 2024
TEST = tuple(range(2019, 2025))
SEASONS = tuple(range(2016, LAST + 1))
# each team-efficiency and Elo history the registry names (decision 0037)
TE_RUN = "team-efficiency/off_next3_change/0d6fc9fb783b4198aafb17dc3f730bf1/history.parquet"
ELO_RUN = "elo/margin/21082e26cec94ea1920081554197d201/history.parquet"


def part(table: str, name: str, seasons=SEASONS) -> pl.DataFrame:
    frames = []
    for s in seasons:
        f = TableSource(seasons=[s]).part(table, name)
        frames.append(f.with_columns(season=pl.lit(s, pl.Int32)))
    return pl.concat(frames, how="diagonal_relaxed")


def schedule() -> pl.DataFrame:
    s = part("team_game", "schedule").filter(c("game_type") == "REG")
    return s.select("game_id", "team", "opponent", "season", c("week").cast(pl.Int32), "home")


def margins() -> pl.DataFrame:
    """Each regular-season game's home margin and teams."""
    raw = get_config().zone("raw") / "nflverse" / "schedules" / "*.parquet"
    g = pl.scan_parquet(raw).filter((c("season") <= LAST) & (c("season") >= 2016) & (c("game_type") == "REG")).select("game_id", "season", "week", "home_team", "away_team", "result").collect()
    return D.standard_teams(D.standard_teams(g, "home_team"), "away_team")


def elo() -> pl.DataFrame:
    p = get_config().zone("outputs") / ELO_RUN
    return pl.scan_parquet(p).filter(c("game_id").str.slice(0, 4) <= str(LAST)).select("game_id", elo="mean").collect()


def ratings() -> pl.DataFrame:
    p = get_config().zone("outputs") / TE_RUN
    return pl.scan_parquet(p).filter(c("game_id").str.slice(0, 4) <= str(LAST)).select("game_id", "team", "off_rating", "def_rating").collect()


def snaps() -> pl.DataFrame:
    """Regular-season player-games with a team, position group and snaps by side."""
    sn = part("player_game", "snaps").select("gsis_id", "game_id", "offense_snaps", "defense_snaps")
    ro = part("player_game", "roster").select("gsis_id", "game_id", "team", "position")
    x = ro.join(sn, on=["gsis_id", "game_id"]).join(schedule().select("game_id", "team", "season", "week"), on=["game_id", "team"])
    return x.with_columns(c("offense_snaps", "defense_snaps").fill_null(0), group=c("position").replace_strict(D.GROUP_OF, default=None)).drop_nulls("group")


def voe_plays() -> tuple[pl.DataFrame, pl.DataFrame]:
    """VOE's cached plays with outcomes, and the on-field map (2016-2024)."""
    d = D.cache_dir()
    p = pl.scan_parquet(d / "outcomes.parquet").filter(c("season") <= LAST).collect()
    on = pl.scan_parquet(d / "on_field.parquet").filter(c("game_id").str.slice(0, 4) <= str(LAST)).collect()
    return p, on


def coords() -> pl.DataFrame:
    """team, season, dc: the opening defensive coordinator."""
    k = pl.scan_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet").filter(c("season") <= LAST).collect()
    k = k.select("team", c("season").cast(pl.Int32), dc=c("dc_open").map_elements(person, return_dtype=pl.String))
    return D.standard_teams(k, "team")


# ---------------------------------------------------------------- walk-forward least squares
def walk(df: pl.DataFrame, cols: list[str], y: str, w: str | None = None, test=TEST) -> np.ndarray:
    """Each test season's forecast from (weighted) least squares on the earlier seasons."""
    X = np.column_stack([np.ones(df.height), df.select(cols).to_numpy()]) if cols else np.ones((df.height, 1))
    yy, ss = df[y].to_numpy().astype(float), df["season"].to_numpy()
    ww = df[w].to_numpy().astype(float) if w else np.ones(df.height)
    out = np.full(df.height, np.nan)
    for t in test:
        a, b = ss < t, ss == t
        sw = np.sqrt(ww[a])
        beta = np.linalg.lstsq(X[a] * sw[:, None], yy[a] * sw, rcond=None)[0]
        out[b] = X[b] @ beta
    return out


def gain(df: pl.DataFrame, base: list[str], new: list[str], y: str, w: str | None = None, draws: int = 4000, seed: int = 0) -> dict:
    """Share of squared error removed by `new` over `base`, 90% from resampling weeks, per season."""
    p0, p1 = walk(df, base, y, w), walk(df, new, y, w)
    m = np.isfinite(p0) & np.isfinite(p1)
    yy = df[y].to_numpy().astype(float)[m]
    ww = (df[w].to_numpy().astype(float) if w else np.ones(df.height))[m]
    e0, e1 = ww * (yy - p0[m]) ** 2, ww * (yy - p1[m]) ** 2
    ss = df["season"].to_numpy()[m]
    blk = ss * 100 + df["week"].to_numpy()[m]
    u, inv = np.unique(blk, return_inverse=True)
    s0, s1 = np.bincount(inv, e0), np.bincount(inv, e1)
    pick = np.random.default_rng(seed).integers(0, len(u), (draws, len(u)))
    bs = 1 - s1[pick].sum(1) / s0[pick].sum(1)
    lo, hi = np.percentile(bs, [5, 95])
    by = {int(t): float(100 * (1 - e1[ss == t].sum() / e0[ss == t].sum())) for t in np.unique(ss)}
    return {"gain": float(1 - e1.sum() / e0.sum()), "lo": float(lo), "hi": float(hi), "by": by, "rows": int(m.sum())}


def txt(g: dict) -> str:
    return f"{100 * g['gain']:+.2f}% (90% {100 * g['lo']:+.2f} to {100 * g['hi']:+.2f}; {g['rows']:,} rows)"


def boot_r(x: np.ndarray, y: np.ndarray, groups: np.ndarray, draws: int = 4000, seed: int = 0, other: np.ndarray | None = None):
    """r(x, y), or r(x, y) - r(other, y), with a 90% interval resampling `groups`."""
    u, inv = np.unique(groups, return_inverse=True)
    idx = [np.flatnonzero(inv == i) for i in range(len(u))]
    rng = np.random.default_rng(seed)

    def stat(i):
        r = np.corrcoef(x[i], y[i])[0, 1]
        return r if other is None else r - np.corrcoef(other[i], y[i])[0, 1]

    bs = [stat(np.concatenate([idx[k] for k in rng.integers(0, len(u), len(u))])) for _ in range(draws)]
    lo, hi = np.nanpercentile(bs, [5, 95])
    return float(stat(np.arange(len(x)))), float(lo), float(hi)
