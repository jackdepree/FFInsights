# ruff: noqa: E501
"""H378 with the replacement taken out: each teammate against himself, same game, star on and star off.
Written after H378's own result (2026-12-26), to answer its case against. PCF_DATA_DIR=... python ..."""

import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/shifts")
from first_look import P, d, on, pbp

c = pl.col
SK = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id"]
SK += ["qb_hit_1_player_id", "qb_hit_2_player_id"]
hit = (
    pl.concat([pbp.select("game_id", "play_id", c(k).alias("j")) for k in SK]).drop_nulls().unique()
)
hit = hit.with_columns(h=pl.lit(1.0))
ALL = (
    "--all" in sys.argv
)  # man-game effects only: the replacement counts too, as in the first design
X = ["c1", "c3", "c4", "c6"]
a = d.filter(P & (c("season") >= 2017)).select(
    "season", "game_id", "play_id", "p", "g", "star", "t", *X
)
mates = on.select("game_id", "play_id", "defteam", c("p").alias("j"))
team = on.select("game_id", "p", "defteam").unique(["game_id", "p"])
a = a.join(team, on=["game_id", "p"])
x = a.join(mates, on=["game_id", "play_id", "defteam"]).filter(c("j") != c("p"))
x = x.join(hit, on=["game_id", "play_id", "j"], how="left").with_columns(c("h").fill_null(0.0))
x = x.with_columns(
    c("t", "h", *X).cast(pl.Float32),
    k=pl.struct("game_id", "p", *([] if ALL else ["j"])).rank("dense"),
)
x = x.filter((c("t").min().over("k") == 0) & (c("t").max().over("k") == 1))
print(
    "rows", len(x), "teammate pairs in a game", x["k"].n_unique(), "rate", round(x["h"].mean(), 4)
)
# centred labels: ordinary men share a gap by position, stars add to it
s = c("star").cast(pl.Float32)
e = (c("g") == "edge").cast(pl.Float32)
x = x.with_columns(ts=c("t") * s, te=c("t") * e, ti=c("t") * (1 - e))
v = ["ts", "te", "ti", *X, "h"]
M = x.select([(c(q) - c(q).mean().over("k")).cast(pl.Float64) for q in v]).to_numpy()
G, y = M[:, :-1], M[:, -1]
gid = np.unique(x["game_id"].to_numpy(), return_inverse=True)[1]


def fit(G):
    A = np.linalg.pinv(G.T @ G)
    b = A @ (G.T @ y)
    inf = np.bincount(gid, (y - G @ b) * (G @ A[:, 0]))
    se = np.sqrt((inf**2).sum())
    return b[0], b[0] - 1.645 * se, b[0] + 1.645 * se


r = fit(G)
print(
    f"star's extra effect on the same teammates: {100 * r[0]:+.3f} points ({100 * r[1]:+.3f} to {100 * r[2]:+.3f})"
)
print("size the test sees 60% of the time, about", round(100 * (r[2] - r[0]) / 1.645 * 1.9, 3))
own = x.select("season", "p", "g", "star").unique(["season", "p"])
rng, beat, t = np.random.default_rng(4), 0, x["t"].to_numpy()
for _ in range(19):
    z = own.with_columns(q=pl.Series(rng.random(len(own))))
    z = z.with_columns(f=(c("q").rank().over("season", "g") <= c("star").sum().over("season", "g")))
    f = x.select("season", "p").join(z.select("season", "p", "f"), on=["season", "p"], how="left")
    q = pl.DataFrame({"k": x["k"], "w": t * f["f"].cast(pl.Float32).to_numpy()})
    G2 = G.copy()
    G2[:, 0] = q.select((c("w") - c("w").mean().over("k")).cast(pl.Float64)).to_series().to_numpy()
    beat += r[0] < fit(G2)[0]
print("beats", beat, "of 19 shuffled labels")
