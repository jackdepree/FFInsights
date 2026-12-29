# ruff: noqa: E501
"""Shared pieces for the planned-rest tests: the dropback frame, controls, within-group fits, and the rush values
(dealt out at random for the planted checks). The first try's sample, controls and rating are kept (RUSH_RULES.md)."""
import numpy as np
import polars as pl
from habits import FRONT, OUT, VOE, D, rosters

DRAWS = 200
Z = 1.645
U = 0.00535  # the first try's step
FIRST = f"{D}/interim/rush_secondary/dropbacks.parquet"


def cnt(col, names):
    return sum((pl.col(col).str.extract(rf"(\d+) {n}(?:,|$)").cast(pl.Int32).fill_null(0) for n in names), pl.lit(0))


def personnel(d):
    d = d.with_columns(
        rb=cnt("offense_personnel", ["RB", "FB"]), te=cnt("offense_personnel", ["TE"]), wr=cnt("offense_personnel", ["WR"]),
        dl=cnt("defense_personnel", ["DL", "DE", "DT", "NT"]), lb=cnt("defense_personnel", ["LB", "ILB", "OLB", "MLB"]), dbk=cnt("defense_personnel", ["DB", "CB", "FS", "SS", "S"]))
    return d.with_columns(off=pl.format("{}-{}-{}", "rb", "te", "wr"), pkg=pl.format("{}-{}-{}", "dl", "lb", "dbk"))


def frame():
    cols = ["season", "game_id", "play_id", "defteam", "posteam", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "shotgun", "pass_attempt", "sack", "qb_hit",
            "cpoe", "epa", "drive_n", "offense_personnel", "defense_personnel", "defense_players", "rating", "dbset"]
    d = personnel(pl.read_parquet(FIRST, columns=cols).with_columns(pl.col("season").cast(pl.Int64), pl.col("play_id").cast(pl.Int64)))
    s = pl.read_parquet(f"{OUT}/snaps.parquet", columns=["game_id", "play_id", "def_drive", "snap"]).with_columns(pl.col("play_id").cast(pl.Int64))
    d = d.join(s, on=["game_id", "play_id"], how="inner", maintain_order="left")
    return d.with_columns(
        cell=pl.concat_str("game_id", "defteam", "dbset", separator="|"), dseason=pl.format("{}-{}", "season", "defteam"),
        throw=((pl.col("pass_attempt") == 1) & (pl.col("sack") == 0)), hs=((pl.col("sack") == 1) | (pl.col("qb_hit") == 1)).cast(pl.Float64),
    ).with_row_index("row")


def controls(d, time=True):
    yl = d["yardline_100"].to_numpy() / 50
    dn, tg = d["down"].to_numpy(), np.clip(d["ydstogo"].to_numpy(), 0, 20)
    gs = d["game_seconds_remaining"].fill_null(0).to_numpy()
    cols = [dn == 2, dn == 3, dn == 4, tg, (dn == 3) & (tg >= 6), yl, yl**2, d["score_differential"].fill_null(0).to_numpy() / 10, gs / 900, np.clip(d["drive_n"].to_numpy(), 0, 15)]
    for name, k in (("off", 8), ("pkg", 15)):
        top = d[name].value_counts(sort=True).sort("count", name, descending=True).head(k)[name].to_list()
        cols += [(d[name] == v).to_numpy() for v in top[1:]]
        cols.append((~d[name].is_in(top)).to_numpy())
    if time:
        dd, sn = d["def_drive"].to_numpy(), d["snap"].to_numpy() / 60
        cols += [dd == k for k in range(2, 10)] + [dd >= 10, sn, sn**2] + [(gs <= hi) & (gs > hi - 900) for hi in (2700, 1800, 900)]
    return np.column_stack([np.asarray(c, float) for c in cols])


class Sample:
    """Plays of one reading: demean in the comparison group, strip the controls, then one-variable fits."""

    def __init__(self, d, C, mask, cell="cell"):
        self.idx = np.flatnonzero(mask)
        s = d[self.idx]
        codes = lambda c: np.unique(s[c].to_numpy(), return_inverse=True)[1]  # noqa: E731
        self.cell, self.game, self.ds = codes(cell), codes("game_id"), codes("dseason")
        self.nc = np.bincount(self.cell)
        M = self.within(C[self.idx])
        w, V = np.linalg.eigh(M.T @ M)
        keep = w > 1e-10 * w[-1]
        self.M, self.P = M, (V[:, keep] / w[keep]) @ V[:, keep].T

    def within(self, a):
        if a.ndim == 1:
            return a - (np.bincount(self.cell, a) / self.nc)[self.cell]
        return np.column_stack([self.within(a[:, j]) for j in range(a.shape[1])])

    def resid(self, a):
        w = self.within(a)
        return w - self.M @ (self.P @ (self.M.T @ w))

    def fit(self, x, y):
        """x, y already residualised. Slope and its two clustered standard errors."""
        xx = x @ x
        b = x @ y / xx
        e = x * (y - b * x)
        se = [np.sqrt((np.bincount(g, e) ** 2).sum()) / xx for g in (self.game, self.ds)]
        return b, se[0], se[1]


class Values:
    """Rush values by front man-season, and the play ratings that any assignment of them gives."""

    def __init__(self, d, habit_cols=("s1", "s2", "s3")):
        ros = rosters()
        front = ros.filter(pl.col("depth_chart_position").is_in(FRONT)).select("season", "p")
        long = d.select("row", "season", pl.col("defense_players").str.split(";").alias("p")).explode("p").join(front, on=["season", "p"], how="semi")
        h = pl.read_parquet(f"{OUT}/habit.parquet").with_columns(pl.col("play_id").cast(pl.Int64))
        h = h.join(d.select("row", "season", "game_id", "play_id"), on=["game_id", "play_id"])
        v = pl.read_parquet(VOE, columns=["gsis_id", "season", "job", "value"]).filter(pl.col("job") == "rush").select(pl.col("gsis_id").alias("p"), (pl.col("season").cast(pl.Int64) + 1).alias("season"), "value")
        repl = v.join(front.select("p").unique(), on="p").group_by("season").agg(r=pl.col("value").quantile(0.25))
        men = pl.concat([long.select("season", "p"), h.select("season", "p")]).unique().join(v, on=["season", "p"], how="left").join(repl, on="season", how="left")
        men = men.sort("season", "p").with_columns(val=pl.col("value").fill_null(pl.col("r"))).with_row_index("m")
        long = long.join(men.select("season", "p", "m"), on=["season", "p"], maintain_order="left")
        h = h.join(men.select("season", "p", "m"), on=["season", "p"], maintain_order="left")
        self.men, self.n_rows = men, d.height
        self.val = men["val"].to_numpy()
        season = men["season"].to_numpy()
        self.groups = [np.flatnonzero(season == s) for s in np.unique(season)]
        self.row, self.man = long["row"].to_numpy(), long["m"].to_numpy()
        self.n = np.bincount(self.row, minlength=d.height)
        self.hrow, self.hman = h["row"].to_numpy(), h["m"].to_numpy()
        self.w = {c: h[c].to_numpy().astype(float) for c in habit_cols}
        self.wn = {c: np.bincount(self.hrow, self.w[c], minlength=d.height) for c in habit_cols}

    def actual(self, val):
        return np.bincount(self.row, val[self.man], minlength=self.n_rows) / self.n

    def planned(self, val, col):
        return np.bincount(self.hrow, self.w[col] * val[self.hman], minlength=self.n_rows) / self.wn[col]

    def deal(self, rng):
        v = self.val.copy()
        for g in self.groups:
            v[g] = v[rng.permutation(g)]
        return v
