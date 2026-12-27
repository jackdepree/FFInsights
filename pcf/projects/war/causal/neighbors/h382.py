# ruff: noqa: E501
"""H382 by TESTS_RULES.md. PCF_DATA_DIR=... python projects/war/causal/neighbors/h382.py > .../h382.txt
The planted check runs first; a part is opened only where it finds the planted size 60%+ of the time."""

import glob
import os

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"
c = pl.col
SEASONS = range(2017, 2025)
PLANT = {"box": -0.08, "yds": 0.10}
SIGN = {"box": -1, "yds": 1}


def read(kind, years, cols):
    fs = [glob.glob(f"{D}/{kind}/season={y}/*.parquet")[0] for y in years]
    return pl.concat([pl.read_parquet(f, columns=cols).with_columns(season=pl.lit(y)) for y, f in zip(years, fs, strict=True)], how="vertical_relaxed")


i64 = c("play_id").cast(pl.Int64)
PB = ["game_id", "play_id", "posteam", "play_type", "qb_scramble", "qb_kneel", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "yards_gained", "complete_pass", "air_yards", "receiver_player_id", "xpass"]
pbp = read("pbp", range(2016, 2025), PB).with_columns(i64)
par = read("participation", range(2016, 2025), ["nflverse_game_id", "play_id", "offense_formation", "offense_personnel", "offense_players", "defenders_in_box"]).rename({"nflverse_game_id": "game_id"}).with_columns(i64).drop("season")
ros = read("rosters", range(2016, 2025), ["gsis_id", "position"]).drop_nulls().unique(["season", "gsis_id"], keep="any")
wr = ros.filter(c("position") == "WR").select("season", p=c("gsis_id"))

plays = pbp.join(par, on=["game_id", "play_id"]).filter(c("offense_players").str.len_chars() > 0)
long = plays.select("season", "game_id", "play_id", p=c("offense_players").str.split(";")).explode("p")
deep = pbp.filter((c("air_yards") >= 20) & (c("complete_pass") == 1)).group_by("season", p=c("receiver_player_id")).agg(yd=c("yards_gained").sum())
prev = wr.join(long.group_by("season", "p").len("snaps"), on=["season", "p"], how="left").join(deep, on=["season", "p"], how="left").with_columns(c("yd", "snaps").fill_null(0))
prev = prev.with_columns(r=c("yd").rank("ordinal", descending=True).over("season")).sort("season", "p")
labels = prev.with_columns(deep=c("r") <= 32, ordinary=(c("r") > 48) & (c("snaps") >= 300)).filter(c("deep") | c("ordinary")).select((c("season") + 1).alias("season"), "p", "deep")
men = labels.join(wr, on=["season", "p"]).filter(c("season").is_in(list(SEASONS)))  # WR this season too

on = long.join(men, on=["season", "p"])
span = on.group_by("season", "game_id", "p", "deep").agg(a=c("play_id").min(), b=c("play_id").max())
team = on.join(plays.select("game_id", "play_id", "posteam"), on=["game_id", "play_id"]).select("game_id", "p", "posteam").unique(["game_id", "p"])
span = span.join(team, on=["game_id", "p"])

pers = c("offense_personnel").fill_null("")
count = lambda w: pers.str.extract(rf"(\d+) {w}\b").fill_null("0")  # noqa: E731
F = plays.filter(c("play_type").is_in(["run", "pass"]) & (c("qb_kneel") == 0) & c("down").is_not_null() & c("defenders_in_box").is_not_null()).select(
    "game_id", "play_id", "posteam", run=((c("play_type") == "run") & (c("qb_scramble") == 0)),
    group=pl.concat_str([count("RB"), count("FB"), count("TE"), count("WR")]), form=c("offense_formation").fill_null("?"),
    box=c("defenders_in_box").cast(pl.Float64), yds=c("yards_gained").cast(pl.Float64).clip(-5, 20),
    c_d2=(c("down") == 2).cast(pl.Float64), c_d3=(c("down") == 3).cast(pl.Float64), c_d4=(c("down") == 4).cast(pl.Float64),
    c_togo=c("ydstogo").cast(pl.Float64).clip(0, 20), c_yl=c("yardline_100").cast(pl.Float64) / 50,
    c_score=c("score_differential").fill_null(0).cast(pl.Float64) / 10, c_time=c("game_seconds_remaining").fill_null(0).cast(pl.Float64) / 900,
    togo=c("ydstogo").cast(pl.Float64), xpass=c("xpass").cast(pl.Float64))
d = span.join(F, on=["game_id", "posteam"]).filter(c("play_id").is_between(c("a"), c("b")))
d = d.join(on.select("game_id", "play_id", "p", t=pl.lit(1.0)), on=["game_id", "play_id", "p"], how="left").with_columns(c("t").fill_null(0.0)).sort("season", "p", "game_id", "play_id")
X = [n for n in d.columns if n.startswith("c_")]


class Design:
    """Cells (man, game[, personnel, formation]); labels are per man-season."""

    def __init__(self, x, held=True, cov=X):
        keys = ["p", "game_id"] + (["group", "form"] if held else [])
        x = x.filter((c("t").min().over(keys) == 0) & (c("t").max().over(keys) == 1)).with_columns(k=pl.struct(keys).rank("dense"), m=pl.struct("season", "p").rank("dense"))
        self.x, self.cov = x, cov
        self.k = x["k"].to_numpy().astype(np.int64) - 1
        self.n = np.bincount(self.k)
        self.t = x["t"].to_numpy()
        self.m = x["m"].to_numpy().astype(np.int64) - 1
        own = x.unique("m").sort("m")
        self.lab, self.season = own["deep"].to_numpy().astype(float), own["season"].to_numpy()
        self.cl = np.unique((x["season"].cast(pl.Utf8) + x["posteam"]).to_numpy(), return_inverse=True)[1]
        self.C = np.column_stack([self.dm(x[n].to_numpy()) for n in cov]) if cov else np.empty((len(x), 0))

    def dm(self, v):
        return v - (np.bincount(self.k, v) / self.n)[self.k]

    def fit(self, y, lab=None, plant=0.0):
        """Deep minus ordinary gap (on less off), and its team-season standard error."""
        lab = self.lab if lab is None else lab
        ts = self.t * lab[self.m]
        G = np.column_stack([self.dm(ts), self.dm(self.t - ts), self.C])
        yy = self.dm(self.x[y].to_numpy() + plant * ts)
        A = np.linalg.pinv(G.T @ G)
        b = A @ (G.T @ yy)
        inf = (yy - G @ b) * (G @ (A[:, 0] - A[:, 1]))
        g = np.bincount(self.cl, inf)
        return b[0] - b[1], float(np.sqrt((g**2).sum() * len(g) / (len(g) - 1))), b[0], b[1]

    def shuffled(self, rng):
        lab = self.lab.copy()
        for s in np.unique(self.season):
            i = np.flatnonzero(self.season == s)
            lab[i] = rng.permutation(lab[i])
        return lab


def show(e, se):
    return f"{e:+.3f} ({e - 1.645 * se:+.3f} to {e + 1.645 * se:+.3f})"


if __name__ == "__main__":
    rng = np.random.default_rng(382)
    runs = Design(d.filter("run"))
    k = runs.x.unique(["p", "game_id"])
    print(f"Run plays in cells with him both on and off: {len(runs.x):,} rows, {int((runs.lab == 1).sum())} deep and {int((runs.lab == 0).sum())} ordinary man-seasons; man-games {len(k):,} ({k.filter('deep').height:,} deep). Off share: deep {1 - runs.x.filter('deep')['t'].mean():.2f}, ordinary {1 - runs.x.filter(~c('deep'))['t'].mean():.2f}")
    for y in ("box", "yds"):
        sg = SIGN[y]
        fa, hit, sh = 0, 0, []
        for _ in range(200):
            lab = runs.shuffled(rng)
            e, se, *_ = runs.fit(y, lab)
            sh.append(e)
            fa += sg * e - 1.645 * se > 0
            e2, se2, *_ = runs.fit(y, lab, PLANT[y])
            hit += sg * e2 - 1.645 * se2 > 0
        print(f"\n## {y}: planted {PLANT[y]:+.2f} found {hit / 200:.0%}; false alarms {fa / 200:.0%}; shuffled labels average {np.mean(sh):+.4f}, spread {np.std(sh):.4f}")
        if hit / 200 < 0.6:
            print("CAN'T SEE IT: not opened.")
            continue
        e, se, own, other = runs.fit(y)
        print(f"Deciding: {show(e, se)}  (deep threats' on less off {own:+.3f}, ordinary men's {other:+.3f}); beats {sum(sg * e > sg * s for s in sh)} of 200 shuffled")
        by = []
        for s in SEASONS:
            q = Design(d.filter(c("run") & (c("season") == s)))
            a = q.fit(y)
            by.append(f"{s} {show(a[0], a[1])}")
        print("By season: " + "; ".join(by))
        print("Not held (same man and game only): " + show(*Design(d.filter("run"), held=False).fit(y)[:2]))
        if y == "box":
            print("All plays, held: " + show(*Design(d).fit(y)[:2]))
    print("\n## Fake outcomes (should be near zero)")
    for y in ("togo", "xpass"):
        q = Design(d.filter(c("run") & c(y).is_not_null()), cov=[])
        print(f"{y}: {show(*q.fit(y)[:2])}")
