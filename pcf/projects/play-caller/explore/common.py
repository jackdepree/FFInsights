"""play-caller exploration: the team-season table, the men's histories elsewhere, and the designs."""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.coaching_choices import data as CD
from pcf.experts.coaching_choices import situation as S

c = pl.col
DATA = get_config().zone("interim")
PLAYS = DATA / "play_caller" / "plays.parquet"
HERE = Path(__file__).resolve().parent.parent
# measure -> (source measure, the unit column it is grouped by, is it the surprise)
MEASURES = {
    "off": {
        "proe": ("proe", "team", False),
        "read": ("proe", "team", True),
        "shotgun": ("shotgun", "team", False),
        "nohuddle": ("nohuddle", "team", False),
        "goe": ("goe", "team", False),
    },
    "def": {
        "blitz": ("blitz", "dteam", False),
        "box": ("box", "dteam", False),
        "faced_proe": ("proe", "dteam", False),
    },
}
COORD = {"off": "oc", "def": "dc"}
MIN_PLAYS = {"goe": 15, "blitz": 60, "box": 60}


def plays(path: Path = PLAYS) -> pl.DataFrame:
    return pl.read_parquet(path)


def values(d: pl.DataFrame, unit_col: str, key: pl.Expr, surprise: bool, box: bool) -> pl.DataFrame:
    """Per key: `v` (mean of y - p, or the readability surprise) and `n`."""
    d = d.with_columns(key=key)
    if surprise:
        prof = S.profile(d.rename({"y": "y"}).with_columns(season=c("season")), "key")
        return prof.select(key=c("unit"), season=c("season"), v=c("surprise"), n=c("n"))
    return d.group_by("key", "season").agg(v=(c("y") - c("p")).mean(), n=pl.len())


def unit_values(pl_: pl.DataFrame, unit: str, split: pl.DataFrame | None = None) -> pl.DataFrame:
    """Long: (team, season, stretch, measure, v, n). `split` gives (team, season, game_id,
    stretch) for the team-seasons cut in pieces; others are stretch 0."""
    out = []
    for name, (src, col, surp) in MEASURES[unit].items():
        d = pl_.filter(c("measure") == src)
        d = d.with_columns(t=c(col))
        if split is not None:
            d = d.join(split, left_on=["t", "season", "game_id"],
                       right_on=["team", "season", "game_id"], how="left")  # fmt: skip
            d = d.with_columns(c("stretch").fill_null(0))
        else:
            d = d.with_columns(stretch=pl.lit(0))
        v = values(
            d, col, c("t") + "|" + c("stretch").cast(pl.String), surp, name == "box"
        ).filter(c("n") >= MIN_PLAYS.get(src, 100) * (1 if split is None else 0.3))
        out.append(
            v.with_columns(
                team=c("key").str.split("|").list.get(0),
                stretch=c("key").str.split("|").list.get(1).cast(pl.Int32),
                measure=pl.lit(name),
            ).select("team", c("season").cast(pl.Int64), "stretch", "measure", "v", c("n").cast(pl.Int64))
        )
    return pl.concat(out)


def league_scale(full: pl.DataFrame) -> pl.DataFrame:
    """(season, measure): the league's mean and spread of full team-season values."""
    return full.group_by("season", "measure").agg(mu=c("v").mean(), sd=c("v").std())


def standardise(v: pl.DataFrame, scale: pl.DataFrame) -> pl.DataFrame:
    return v.join(scale, on=["season", "measure"]).with_columns(z=(c("v") - c("mu")) / c("sd"))


def wide(long: pl.DataFrame, unit: str, index: list[str]) -> pl.DataFrame:
    w = long.pivot(on="measure", index=index, values="z")
    for m in MEASURES[unit]:
        if m not in w.columns:
            w = w.with_columns(pl.lit(None, dtype=pl.Float64).alias(m))
    return w.select(*index, *MEASURES[unit])


def game_dates(p: pl.DataFrame) -> pl.DataFrame:
    """(team, season, game_id, week, date, hc): every team's games with its head coach."""
    a = p.select(team="team", season="season", game_id="game_id", week="week", date="game_date",
                 hc="hc_off")  # fmt: skip
    b = p.select(team="dteam", season="season", game_id="game_id", week="week", date="game_date",
                 hc="hc_def")  # fmt: skip
    return pl.concat([a, b]).unique(["team", "season", "game_id"]).sort("team", "season", "week")


def staff(p: pl.DataFrame) -> pl.DataFrame:
    """Team-season: opening head coach (and whether he changed), OC, DC and their change flags."""
    t = pl.read_parquet(DATA / "coordinators" / "coordinators.parquet")
    key = lambda x: c(x).map_elements(CD.person, return_dtype=pl.String)  # noqa: E731
    g = game_dates(p).group_by("team", "season").agg(
        hc=c("hc").first(), n_hc=c("hc").n_unique()
    )
    return t.select(
        "team", c("season").cast(pl.Int64), oc=key("oc_open"), dc=key("dc_open"),
        oc_changed="oc_changed", dc_changed="dc_changed",
    ).join(g.with_columns(c("season").cast(pl.Int64)), on=["team", "season"])  # fmt: skip


class Histories:
    """A man's calls for a unit elsewhere: his team-seasons as head coach or as that unit's
    coordinator, at other franchises, without the seasons the other man shared, pulled toward the
    league by k = (1 - r) / r of each measure (r: its season-to-season repeat)."""

    def __init__(self, table: pl.DataFrame, unit: str, rel: dict[str, float]):
        """`table`: clean team-seasons with team, season, hc, coord and the z columns."""
        self.unit, self.ms = unit, list(MEASURES[unit])
        self.rows = table.to_dicts()
        self.k = {m: (1 - rel[m]) / rel[m] for m in self.ms}
        self.tau = rel

    def get(self, man: str, team: str, other: str | None = None, before: int | None = None):
        """(h, n) per measure."""
        take = [
            r
            for r in self.rows
            if (r["hc"] == man or r["coord"] == man)
            and r["team"] != team
            and not (other and (r["hc"] == other or r["coord"] == other))
            and (before is None or r["season"] < before)
        ]
        h, n = np.full(len(self.ms), np.nan), np.zeros(len(self.ms))
        for i, m in enumerate(self.ms):
            x = [r[m] for r in take if r[m] is not None]
            if x:
                n[i] = len(x)
                h[i] = sum(x) / (len(x) + self.k[m])
        return h, n

    def var(self, n: np.ndarray) -> np.ndarray:
        """The spread of a team-season around a man's shrunk history, per measure (z units)."""
        tau = np.array([self.tau[m] for m in self.ms])
        k = np.array([self.k[m] for m in self.ms])
        return (1 - tau) + tau * k / (n + k)


def labels() -> dict[str, str]:
    with (HERE / "hc_labels.csv").open(encoding="utf-8") as f:
        return {
            CD.person(r["head_coach"]): r["label_off_or_def"]
            for r in csv.DictReader(f)
            if r["label_off_or_def"] in ("off", "def")
        }


def boot(x: np.ndarray, groups: np.ndarray, fn=np.mean, draws: int = 2000, seed: int = 891):
    """A 90% interval of `fn` over rows, whole groups resampled."""
    rng = np.random.default_rng(seed)
    ids = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    out = []
    for _ in range(draws):
        pick = rng.integers(0, len(ids), len(ids))
        out.append(fn(x[np.concatenate([ids[i] for i in pick])]))
    return tuple(np.percentile(out, [5, 95]))
