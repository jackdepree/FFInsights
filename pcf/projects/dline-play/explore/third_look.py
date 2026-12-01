# ruff: noqa: E501
"""dline-play, the third look (2026-11-30): H153's pay test. Does the opposing offense's own recent sack rate (and
pressure rate) allowed add to a defense's next-game rate beside the defense's own last 8? Discovery only, 2016-2024
(2025 untouched). Rows as in the first look; last 8 = the previous 8 games across seasons, pulled to the league by 400
dropbacks. Gains: percent of the base's squared error, leave-one-season-out, weighted by dropbacks; 90% intervals
from 2000 resamples of defense team-seasons.

Run from pcf/:  python projects/dline-play/explore/third_look.py > projects/dline-play/explore/third_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
B = 2000
SEED = get_config().seed
src = Gateway().source

pb = src.part("play", "pbp").filter(
    (c("season_type") == "REG") & c("season").is_between(2016, 2024) & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) == 0)
).select("game_id", "play_id", "season", "week", "posteam", "defteam", "sack")
pa = src.part("play", "participation").select("game_id", "play_id", "was_pressure")
d = pb.join(pa, on=["game_id", "play_id"]).with_columns(
    pres=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64)), sack=c("sack").cast(pl.Float64)
).filter(c("pres").is_not_null())
g = d.group_by("game_id", "season", "week", "posteam", "defteam").agg(n=pl.len(), ps=c("pres").sum(), ss=c("sack").sum())


def last8(t, side):
    t = t.sort(side, "season", "week")
    t = t.with_columns(lp=c("ps").sum().over("season") / c("n").sum().over("season"), ls=c("ss").sum().over("season") / c("n").sum().over("season"),
                       a=c("ps").shift(1).rolling_sum(8, min_samples=1).over(side), b=c("ss").shift(1).rolling_sum(8, min_samples=1).over(side),
                       m=c("n").shift(1).rolling_sum(8, min_samples=1).over(side))
    return t.select("game_id", side, **{f"{side}_p8": (c("a").fill_null(0) + 400 * c("lp")) / (c("m").fill_null(0) + 400),
                                        f"{side}_s8": (c("b").fill_null(0) + 400 * c("ls")) / (c("m").fill_null(0) + 400)})


g = g.join(last8(g, "defteam"), on=["game_id", "defteam"]).join(last8(g, "posteam"), on=["game_id", "posteam"])
g = g.with_columns(pr=c("ps") / c("n"), sr=c("ss") / c("n")).filter(c("season") >= 2017).sort("defteam", "season", "week")
print(f"team-games 2017-2024 (2016 is the last 8's burn-in): {g.height:,}")


def loso(y, feats):
    s = g["season"].to_numpy()
    X = np.column_stack([np.ones(g.height)] + [g[f].to_numpy() for f in feats])
    Y, W = g[y].to_numpy(), g["n"].to_numpy().astype(float)
    p = np.full(g.height, np.nan)
    for t in np.unique(s):
        sw = np.sqrt(W[s != t])
        b, *_ = np.linalg.lstsq(X[s != t] * sw[:, None], Y[s != t] * sw, rcond=None)
        p[s == t] = X[s == t] @ b
    return W * (Y - p) ** 2


def gain(y, new, base):
    en, eb = loso(y, new), loso(y, base)
    idx = g.select("defteam", "season").with_columns(i=pl.int_range(pl.len())).group_by("defteam", "season", maintain_order=True).agg("i")["i"].to_list()
    a = np.array([en[i].sum() for i in idx])
    b = np.array([eb[i].sum() for i in idx])
    rg = np.random.default_rng(SEED)
    bs = [1 - a[j].sum() / b[j].sum() for j in (rg.integers(0, len(idx), len(idx)) for _ in range(B))]
    lo, hi = np.percentile(bs, [5, 95])
    return f"{100 * (1 - en.sum() / eb.sum()):+.2f}% (90% {100 * lo:+.2f}% to {100 * hi:+.2f}%)"


print("\n== H153 pays: the opposing offense's own last 8 beside the defense's last 8 ==")
print(f"   sack rate: the offense's last-8 sack rate allowed beside the defense's last-8 sack rate: {gain('sr', ['defteam_s8', 'posteam_s8'], ['defteam_s8'])}")
print(f"   pressure rate: the offense's last-8 pressure rate allowed beside the defense's: {gain('pr', ['defteam_p8', 'posteam_p8'], ['defteam_p8'])}")
print(f"   for scale, the defense's own last 8 beside the offense's (the reverse): sack {gain('sr', ['defteam_s8', 'posteam_s8'], ['posteam_s8'])}, pressure {gain('pr', ['defteam_p8', 'posteam_p8'], ['posteam_p8'])}")
