# ruff: noqa: E501
"""H367: the team's share of a starter's value (a look), and a separate rebuild in polars."""

import glob

import h367 as H
import numpy as np
import polars as pl


def look(t, splits=20, seed=0):
    """Across team-seasons: slopes on half A's value (its luck out by half B), with an intercept."""
    rg, R = np.random.default_rng(seed), []
    for _, d in t.groupby(["season", "posteam"]):
        m = (d.q == d.q.value_counts().index[0]).to_numpy()
        if m.sum() < 6 or m.all():
            continue
        v, a = d[["wp", "wr"]].to_numpy().sum(1), d.adj.to_numpy()
        s, b = np.flatnonzero(m), np.flatnonzero(~m)
        for _ in range(splits):
            k = rg.permutation(s)
            A, B = k[: len(k) // 2], k[len(k) // 2 :]
            w = len(B) * len(b) / (len(B) + len(b)) / splits
            R.append((len(R) // splits, w, v[A].mean(), v[B].mean(), v[b].mean(), a[B].mean() - a[b].mean()))
    R = np.array(R)
    i = R[:, 0].astype(int)

    def sl(w):
        w = w[i] * R[:, 1]
        z = R[:, 2] - (w * R[:, 2]).sum() / w.sum()
        den = (w * z * R[:, 3]).sum()
        return (w * z * R[:, 4]).sum() / den, (w * z * R[:, 5]).sum() / den

    n = i.max() + 1
    B = np.array([sl(np.random.default_rng(k).multinomial(n, np.ones(n) / n).astype(float)) for k in range(1000)])
    e = sl(np.ones(n))
    return [f"{e[k]:.2f} ({np.quantile(B[:, k], 0.05):.2f} to {np.quantile(B[:, k], 0.95):.2f})" for k in (0, 1)]


for lab, pw, rw in (("the board, half and half", 0.5, 0.5), ("whole credit", 1.0, 1.0)):
    x = look(H.table(pw, rw))
    print(lab, "| of each extra point a starter is worth: his backup has it too", x[0], "| the offense loses without him", x[1], flush=True)

# separate rebuild of the plain version (whole season against the fall)
c = pl.col
p = pl.concat([pl.read_parquet(glob.glob(f"{H.D}{s}/*.parquet")[0], columns=H.COL).with_columns(c("epa").cast(pl.Float64), c("season").cast(pl.Int32), c("two_point_attempt", "aborted_play").cast(pl.Float64).fill_null(0)) for s in range(2009, 2025)])
p = p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & (c("two_point_attempt") == 0))
n = p.group_by("season", q="passer_player_id").len().drop_nulls().filter(c("len") >= 25).select("season", "q")
a = p.filter(c("passer_player_id").is_not_null()).select("season", "game_id", "posteam", q="passer_player_id", v=c("epa") * pl.when(c("receiver_player_id").is_null()).then(1.0).otherwise(0.5), d=pl.lit(1))
b = p.filter(c("passer_player_id").is_null() & (c("aborted_play") == 0)).select("season", "game_id", "posteam", q="rusher_player_id", v=c("epa") / 2, d=pl.lit(0)).join(n, on=["season", "q"], how="semi")
u = pl.concat([a, b])
rep = u.group_by("season", "q").agg(c("v").mean(), k=pl.len()).filter(c("k") >= 50).group_by("season").agg(rep=c("v").quantile(0.25, "linear"))
g = u.join(rep, on="season").group_by("season", "game_id", "posteam").agg(v=(c("v") - c("rep")).sum())
s = a.group_by("season", "game_id", "posteam", "q").len().sort("len", "q", descending=True).unique(["game_id", "posteam"], keep="first")
o = p.group_by("season", "game_id", "posteam", "defteam").agg(o=c("epa").sum())
k = ["season", "defteam"]
o = o.with_columns(o=c("o") - (c("o").sum().over(k) - c("o")) / (pl.len().over(k) - 1) + c("o").mean().over("season"))
t = g.join(s, on=["season", "game_id", "posteam"]).join(o, on=["season", "game_id", "posteam"])
top = t.group_by("season", "posteam", "q").len().sort("len", "q", descending=True).unique(["season", "posteam"], keep="first").filter(c("len") >= 6).select("season", "posteam", mq="q")
t = t.join(top, on=["season", "posteam"]).with_columns(m=c("q") == c("mq"))
r = t.group_by("season", "posteam").agg(ns=c("m").sum(), nb=(~c("m")).sum(), dv=c("v").filter(c("m")).mean() - c("v").filter(~c("m")).mean(), do=c("o").filter(c("m")).mean() - c("o").filter(~c("m")).mean()).filter(c("nb") > 0).with_columns(w=c("ns") * c("nb") / (c("ns") + c("nb")))
print("separate rebuild, luck left in: %.2f" % r.select((c("w") * c("do")).sum() / (c("w") * c("dv")).sum()).item(), r.height, "team-seasons")
