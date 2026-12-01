# ruff: noqa: E501
"""Night batch N4's shared pieces: the change flags per team-game, the saved histories with their
outcomes (runs that stop at 2024: the vault stays closed), walk-forward shifts and gains with
weeks resampled."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import find
from pcf.data.gateway import Gateway, TableSource
from pcf.validation.backtest import targets

c = pl.col
SEED = get_config().seed
SEASONS = list(range(2015, 2025))
DRAWS = 1000
# the runs read (each stops at 2024): crude-forecaster's pins where one exists (decision 0037), else
# the latest run without 2025 rows
RUNS = {
    ("elo", "margin"): "21082e26cec94ea1920081554197d201",
    ("pace", "runs_full"): "252161d4",
    ("pace", "dropbacks_full"): "d39f53b1",
    ("team-efficiency", "off_next3_ridge"): "ad4e5099",
    ("team-efficiency", "def_next3_ridge"): "7c022658",
}


def gateway() -> Gateway:
    return Gateway(TableSource(seasons=SEASONS))


def history(project: str, variant: str, gw: Gateway | None = None) -> pl.DataFrame:
    """A pinned run's history (2016-2024) joined to its outcomes: keys, mean, q10-q90, y, miss."""
    rid = RUNS[(project, variant)]
    folder = get_config().zone("outputs") / project / variant
    (run,) = [p for p in folder.iterdir() if p.name.startswith(rid)]
    h = pl.read_parquet(run / "history.parquet").filter(c("game_id") < "2025")
    expert = find(project, variant)()
    y = targets(expert, gw or gateway()).select(*expert.keys(), "y")
    return h.join(y, on=expert.keys()).with_columns(miss=c("y") - c("mean"), season=c("game_id").str.slice(0, 4).cast(pl.Int32),
                                                    week=c("game_id").str.slice(5, 2).cast(pl.Int32))


def events(source) -> pl.DataFrame:
    """One row per team-game: game number, the starter and coach, the change flags (I47's rules),
    the starter before an in-season change (`old_qb`), the bye flag."""
    s = source.part("team_game", "schedule").select("game_id", "team", "season", "week", "game_type", "home", "opponent")
    p = source.part("team_game", "pregame").select("game_id", "team", "qb_id", "coach")
    t = source.part("team_game", "tags").select("game_id", "team", "tag_off_bye")
    x = s.join(p, on=["game_id", "team"], how="left").join(t, on=["game_id", "team"], how="left").sort("team", "season", "week")
    x = x.with_columns(game_no=c("week").rank("ordinal").over("team", "season"), prev_qb=c("qb_id").shift(1).over("team", "season"),
                       prev_coach=c("coach").shift(1).over("team", "season"))
    reg = x.filter(c("game_type") == "REG")
    last_coach = reg.drop_nulls("coach").sort("week").group_by("season", "team").last().select(c("season") + 1, "team", last_coach="coach")
    first = x.filter(c("game_no") == 1).select("season", "team", open_coach="coach").join(last_coach, on=["season", "team"], how="left")
    first = first.select("season", "team", new_coach=(c("open_coach") != c("last_coach")).fill_null(False))
    x = x.join(first, on=["season", "team"], how="left")
    ch = (c("qb_id") != c("prev_qb")).fill_null(False)
    x = x.with_columns(_ch=ch).with_columns(_grp=c("_ch").cast(pl.Int32).cum_sum().over("team", "season"))
    x = x.with_columns(since_qb=pl.when(c("_grp") > 0).then(c("game_no").rank("ordinal").over("team", "season", "_grp")),
                       old_qb=pl.when(c("_ch")).then(c("prev_qb")))
    x = x.with_columns(old_qb=pl.when(c("_grp") > 0).then(c("old_qb").forward_fill().over("team", "season", "_grp")))
    return x.with_columns(
        coach_new_1_4=c("new_coach") & (c("game_no") <= 4),
        qb_change_1_4=c("since_qb").is_between(1, 4).fill_null(False),
        off_bye=c("tag_off_bye").fill_null(False),
    ).drop("_ch", "_grp")


def wkey(d: pl.DataFrame) -> np.ndarray:
    return (d["season"] * 100 + d["week"]).to_numpy()


def gain(ea: np.ndarray, eb: np.ndarray, key: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    """Share of eb's sum that ea removes, 90% interval resampling weeks."""
    u, inv = np.unique(key, return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    boot = 1 - (w @ sa) / (w @ sb)
    return float(1 - sa.sum() / sb.sum()), float(np.quantile(boot, 0.05)), float(np.quantile(boot, 0.95))


def mean_ci(x: np.ndarray, key: np.ndarray, seed: int = SEED) -> tuple[float, float, float]:
    u, inv = np.unique(key, return_inverse=True)
    s, n = np.bincount(inv, x), np.bincount(inv)
    w = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=DRAWS)
    boot = (w @ s) / np.maximum(w @ n, 1)
    return float(x.mean()), float(np.quantile(boot, 0.05)), float(np.quantile(boot, 0.95))


def walk_shift(d: pl.DataFrame, flag: str, first: int = 2017) -> pl.DataFrame:
    """`adj` = mean + the earlier seasons' mean miss on flagged rows (from 2016), on flagged rows of
    each season from `first`; other rows unchanged. Rows before `first` dropped."""
    out = []
    for T in sorted(d["season"].unique().to_list()):
        if first > T:
            continue
        e = d.filter(c(flag) & (c("season") < T))
        s = float(e["miss"].mean()) if e.height >= 10 else 0.0
        out.append(d.filter(c("season") == T).with_columns(shift=pl.when(c(flag)).then(pl.lit(s)).otherwise(0.0)))
    return pl.concat(out).with_columns(adj=c("mean") + c("shift"))


def per_season(d: pl.DataFrame, a: str, b: str) -> dict[int, float]:
    g = d.group_by("season").agg(x=((c(a) - c("y")) ** 2).sum(), z=((c(b) - c("y")) ** 2).sum()).sort("season")
    return {int(s): float(1 - x / z) for s, x, z in g.iter_rows()}


def pct(x: float) -> str:
    return f"{100 * x:+.2f}%"


def seasons_txt(p: dict) -> str:
    return " ".join(f"{s % 100:02d}:{100 * v:+.1f}" for s, v in p.items())


OUT = Path(__file__).parent
