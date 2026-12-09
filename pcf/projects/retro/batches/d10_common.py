# ruff: noqa: E501, I001
"""Night batch D10: shared frames and scoring (D10_bets.md). Import after seal() (n18_style calls it).

Reuses N18's mover frames (`n18_style`), `pcf.validation.owners` and N17's `Out`.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from n17_common import Out  # noqa: E402,F401
from n18_style import demeaned, per_season, positions, raw, read, season_files, teams_of, text  # noqa: E402,F401
from pcf.config import get_config  # noqa: E402,F401
from pcf.validation import owners  # noqa: E402,F401

c = pl.col
LAST = 2024
DRAWS = 2000
SEED = 20261209
COPIES = 19


def plays(first: int = 2009) -> pl.DataFrame:
    cols = ["game_id", "play_id", "season", "week", "season_type", "posteam", "passer_player_id", "receiver_player_id", "rusher_player_id", "qb_dropback", "qb_scramble", "sack", "pass_attempt", "rush_attempt", "two_point_attempt", "air_yards", "yards_after_catch", "yards_gained", "complete_pass", "pass_touchdown", "rush_touchdown", "epa", "yardline_100", "qb_kneel", "qb_spike"]
    frames = [pl.scan_parquet(f).select(cols) for f in season_files("pbp", first)]
    p = pl.concat(frames, how="vertical_relaxed").filter((c("season_type") == "REG") & (c("two_point_attempt").fill_null(0) == 0)).collect()
    return p.with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32))


def receivers(p: pl.DataFrame) -> pl.DataFrame:
    t = p.filter((c("pass_attempt") == 1) & c("receiver_player_id").is_not_null())
    caught = c("complete_pass") == 1
    return t.select(
        "game_id", "play_id", "season", "week", team="posteam", pid="receiver_player_id", targets=pl.lit(1.0),
        air=c("air_yards").fill_null(0).cast(pl.Float64), air_n=c("air_yards").is_not_null().cast(pl.Float64),
        yac=pl.when(caught & c("yards_after_catch").is_not_null()).then(c("yards_after_catch")).otherwise(0).cast(pl.Float64),
        rec_yds=pl.when(caught & c("yards_after_catch").is_not_null()).then(c("yards_gained")).otherwise(0).cast(pl.Float64),
        yds=pl.when(caught).then(c("yards_gained")).otherwise(0).cast(pl.Float64),
        epa=c("epa").fill_null(0).cast(pl.Float64), td=c("pass_touchdown").fill_null(0).cast(pl.Float64),
        rz=(c("yardline_100") <= 20).fill_null(False).cast(pl.Float64),
        rz_td=((c("yardline_100") <= 20).fill_null(False) & (c("pass_touchdown").fill_null(0) == 1)).cast(pl.Float64),
    )  # fmt: skip


def passers(p: pl.DataFrame) -> pl.DataFrame:
    """One row per QB dropback (attempt, sack or scramble) with the QB's id."""
    d = p.filter((c("qb_dropback") == 1) & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0))
    return d.select(
        "game_id", "play_id", "season", "week", team="posteam", pid=pl.coalesce("passer_player_id", "rusher_player_id"),
        db=pl.lit(1.0), att=(c("pass_attempt") == 1).cast(pl.Float64), sack=c("sack").fill_null(0).cast(pl.Float64),
        scr=c("qb_scramble").fill_null(0).cast(pl.Float64),
        air=pl.when(c("pass_attempt") == 1).then(c("air_yards").fill_null(0)).otherwise(0).cast(pl.Float64),
        air_n=((c("pass_attempt") == 1) & c("air_yards").is_not_null()).cast(pl.Float64),
        epa=c("epa").fill_null(0).cast(pl.Float64),
    ).drop_nulls("pid")  # fmt: skip


def time_to_throw() -> pl.DataFrame:
    """game_id, play_id, ttt: participation's time to throw, 2016-2024 (the point-in-time table, read to 2024)."""
    d = get_config().zone("tables") / "play" / "participation"
    fs = [str(f) for s in range(2016, LAST + 1) for f in sorted((d / f"season={s}").glob("*.parquet"))]
    return pl.concat([pl.scan_parquet(f).select("game_id", "play_id", "time_to_throw") for f in fs], how="vertical_relaxed").collect().select("game_id", c("play_id").cast(pl.Int64), ttt="time_to_throw")


def play_action() -> pl.DataFrame:
    fs = season_files("ftn_charting", 2022)
    f = pl.concat([pl.scan_parquet(x).select("nflverse_game_id", "nflverse_play_id", "is_play_action") for x in fs], how="vertical_relaxed").collect()
    return f.select(game_id="nflverse_game_id", play_id=c("nflverse_play_id").cast(pl.Int64), pa=c("is_play_action")).unique(["game_id", "play_id"])


def main_team(rows: pl.DataFrame, by: str) -> pl.DataFrame:
    """pid, season, team: the team with the most `by` summed; ties alphabetical."""
    n = rows.group_by("pid", "season", "team").agg(n=c(by).sum())
    return n.sort(["pid", "season", "n", "team"], descending=[False, False, True, False]).unique(["pid", "season"], keep="first", maintain_order=True).select("pid", "season", "team")


# ---------------------------------------------------------------- walk-forward least squares
def _fit(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    A = np.column_stack([np.ones(len(X)), X])
    return np.linalg.lstsq(A, y, rcond=None)[0]


def _pred(b: np.ndarray, X: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(len(X)), X]) @ b


def walk(df: pl.DataFrame, y: str, cols: list[str], tests: range, min_rows: int = 30) -> np.ndarray:
    """Out-of-sample predictions: rows of season t fit on rows of seasons before t. NaN where too few."""
    season = df["season"].to_numpy()
    X, yy = df.select(cols).to_numpy().astype(float).reshape(len(df), -1), df[y].to_numpy().astype(float)
    out = np.full(len(df), np.nan)
    for t in tests:
        tr, te = season < t, season == t
        if tr.sum() < min_rows or te.sum() == 0:
            continue
        out[te] = _pred(_fit(X[tr], yy[tr]), X[te])
    return out


def gain_ci(se_base: np.ndarray, se_new: np.ndarray, clusters: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    """Percent of squared error removed, with a 90% interval from resampled clusters."""
    u, inv = np.unique(clusters, return_inverse=True)
    a, b = np.bincount(inv, se_base), np.bincount(inv, se_new)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    g = 100 * (1 - (w @ b) / (w @ a))
    return float(100 * (1 - b.sum() / a.sum())), float(np.quantile(g, 0.05)), float(np.quantile(g, 0.95))


def f_gain(t: tuple[float, float, float]) -> str:
    return f"{t[0]:+.2f}% (90% {t[1]:+.2f} to {t[2]:+.2f})"


def by_season(se_base: np.ndarray, se_new: np.ndarray, season: np.ndarray) -> dict[int, float]:
    return {int(s): float(100 * (1 - se_new[season == s].sum() / se_base[season == s].sum())) for s in np.unique(season)}


def shuffled(df: pl.DataFrame, cols: list[str], seed: int) -> pl.DataFrame:
    """These columns moved together to other rows of the same season."""
    rng = np.random.default_rng(seed)
    season = df["season"].to_numpy()
    idx = np.arange(len(df))
    new = idx.copy()
    for s in np.unique(season):
        m = idx[season == s]
        new[m] = rng.permutation(m)
    return df.with_columns([pl.Series(k, df[k].to_numpy()[new]) for k in cols])


def score(out: Out, label: str, df: pl.DataFrame, y: str, base: list[str], new: list[str], tests: range, copies: bool = True) -> dict:
    """What `new` adds to `base` out of sample; the 19-copy null; per-season gains saved."""
    df = df.sort("pid", "season")  # a fixed row order, so the shuffled copies repeat run to run
    pb, pn = walk(df, y, base, tests), walk(df, y, base + new, tests)
    ok = np.isfinite(pb) & np.isfinite(pn)
    yy = df[y].to_numpy()[ok]
    sb, sn = (yy - pb[ok]) ** 2, (yy - pn[ok]) ** 2
    g = gain_ci(sb, sn, df["pid"].to_numpy()[ok])
    ps = by_season(sb, sn, df["season"].to_numpy()[ok])
    out(f"  {label}: {ok.sum()} rows, gain {f_gain(g)}")
    out("      by season: " + " ".join(f"{s % 100:02d}:{v:+.1f}" for s, v in ps.items()))
    out.season(label, ps)
    best = None
    if copies:
        gs = []
        for k in range(COPIES):
            sh = shuffled(df, new, SEED + k)
            q = walk(sh, y, base + new, tests)
            gs.append(100 * (1 - np.sum((yy - q[ok]) ** 2) / sb.sum()))
        best = float(max(gs))
        out(f"      19 shuffled copies: best {best:+.2f}%; observed beats all: {g[0] > best}")
    clear = g[1] > 0 and (best is None or g[0] > best)
    out(f"      clear (interval above 0, beats the copies): {'YES' if clear else 'no'}")
    return {"gain": g, "clear": clear, "best_copy": best, "by_season": ps, "rows": int(ok.sum())}


# ---------------------------------------------------------------- mover frames for receivers and their quarterbacks
def week1_starters(d: pl.DataFrame) -> pl.DataFrame:
    """team, season, qb: the QB of the team's first dropback of its first regular-season game (known by kickoff)."""
    first = d.sort("season", "team", "week", "play_id").group_by("team", "season", maintain_order=True).first()
    return first.select("team", "season", qb="pid")


def qb_rating() -> pl.DataFrame:
    """qb, season, rating: qb-talent v2's preseason rating (EPA a dropback pulled from last season) for the season, to 2024."""
    f = get_config().zone("outputs") / "qb-talent" / "next_season" / "cfa68589a8f64f238f565524d81c34f5" / "history.parquet"
    r = pl.scan_parquet(f).filter(c("season") <= LAST).collect()
    return r.select(qb="gsis_id", season=c("season").cast(pl.Int32), rating="mean").unique(["qb", "season"])


def qb_depth(d: pl.DataFrame) -> pl.DataFrame:
    """qb, season, qb_adot: his air yards over attempts with air yards that season (100+ attempts)."""
    q = d.group_by(qb="pid", season="season").agg(a=c("air").sum(), n=c("air_n").sum(), att=c("att").sum())
    return q.filter(c("att") >= 100).select("qb", "season", qb_adot=c("a") / c("n"))


def receiver_pairs(first_season: int, positions_in: tuple = ("WR", "TE"), floor: int = 30) -> pl.DataFrame:
    """WR/TE season pairs (floor targets both seasons) with ypt, epat, adot next season, moved, and `fs` (= forecast season)."""
    r = receivers(plays(first_season))
    pos = positions()
    teams = teams_of(r)
    s = r.group_by("pid", "season").agg(*[c(k).sum() for k in ["targets", "air", "air_n", "yds", "epa"]]).filter(c("targets") >= floor)
    s = s.join(pos, on=["pid", "season"], how="left").filter(c("position").is_in(list(positions_in)))
    p = owners.season_pairs(s, ["targets", "air", "air_n", "yds", "epa"], "targets", floor, {"ypt": ("yds", "targets"), "epat": ("epa", "targets"), "adot": ("air", "air_n")}, teams)
    return p.filter(c("ypt_n").is_finite() & c("adot_n").is_finite()).with_columns(fs=c("season") + 1)


def attach_qb(p: pl.DataFrame, d: pl.DataFrame) -> pl.DataFrame:
    """The Week 1 starter of the team he plays for in the forecast season, with his rating and last-season depth."""
    w = week1_starters(d)
    j = p.with_columns(team_f=pl.when(c("moved")).then(c("new_team")).otherwise(c("team")))
    j = j.join(w.rename({"team": "team_f", "season": "fs"}), on=["team_f", "fs"], how="left")
    j = j.join(qb_rating().rename({"qb": "qb", "season": "fs"}), on=["qb", "fs"], how="left")
    j = j.join(qb_depth(d).rename({"season": "season"}), on=["qb", "season"], how="left")
    return j
