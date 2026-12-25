# ruff: noqa: E501
"""H360: why exact matching (+6%) and a regression (+10%) differ. Same rows, situation held in several ways."""

import numpy as np
import polars as pl
from h359_h360 import load

c = pl.col
L = load().filter(c("box").is_in([7.0, 8.0])).with_columns(on=(c("box") == 8).cast(pl.Float64), k=pl.concat_str(["gsis_id", "season", "defteam"], separator="|"), t=pl.concat_str(["season", "defteam"]))
L = L.filter((c("on").sum().over("k") >= 40) & ((1 - c("on")).sum().over("k") >= 40))
P = pl.read_parquet("C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/interim/voe/plays.parquet", columns=["game_id", "play_id", "down", "ydstogo", "yardline_100"])
L = L.join(P, on=["game_id", "play_id"]).with_columns(j=pl.concat_str(["sit", "pers"], separator="|"), fine=pl.concat_str([c("down"), c("ydstogo").clip(1, 12), c("yardline_100") // 10, c("pers")], separator="|"), mid=pl.concat_str([c("down"), c("ydstogo").cut([1, 3, 6, 9]).cast(pl.String), c("yardline_100") <= 10], separator="|"))
base = L.filter(c("on") == 0)["stop"].mean()


def fe(d, groups, y="stop"):
    """Effect with every group taken out league-wide, players' seasons included; clustered by team-season."""
    ix = [np.unique(d[g].to_numpy(), return_inverse=True)[1] for g in ["k", *groups]]
    ct = [np.bincount(i) for i in ix]
    v = np.column_stack([d[y].to_numpy(), d["on"].to_numpy()]).astype(float)
    for _ in range(60):
        for i, n in zip(ix, ct, strict=True):
            v -= np.column_stack([np.bincount(i, v[:, q]) / n for q in (0, 1)])[i]
    x = v[:, 1]
    b = (x * v[:, 0]).sum() / (x * x).sum()
    s = np.bincount(np.unique(d["t"].to_numpy(), return_inverse=True)[1], x * (v[:, 0] - b * x))
    se = np.sqrt((s**2).sum()) / (x * x).sum()
    return [100 * (b + z * se) / base for z in (0, -1.645, 1.645)]


f = lambda r: "%+.1f%% (%+.1f to %+.1f)" % tuple(r)  # noqa: E731
print("rows", L.height, "base", round(100 * base, 2))
print("nothing held", f(fe(L, [])))
print("situation cells", f(fe(L, ["sit"])))
print("situation x personnel, joint", f(fe(L, ["j"])))
print("finer: every yard to go, 10-yard bands, personnel", f(fe(L, ["fine"])))
m = L.with_columns(n1=c("on").sum().over("k", "j"), n0=(1 - c("on")).sum().over("k", "j"))
z = m.filter((c("n1") > 0) & (c("n0") > 0))
print("only the snaps exact matching could use: share", round(z.height / L.height, 2), f(fe(z, ["j"])))
print("the snaps it dropped", f(fe(m.filter((c("n1") == 0) | (c("n0") == 0)), ["j"])))
for nm, w in (("first and ten", (c("down") == 1) & (c("ydstogo") == 10)), ("short, 1 to 3 to go", c("ydstogo") <= 3), ("the rest", ~((c("down") == 1) & (c("ydstogo") == 10)) & (c("ydstogo") > 3))):
    print(nm, f(fe(L.filter(w), ["fine"])))
rng = np.random.default_rng(2)
p = L.with_columns(p=c("stop").mean().over("fine"))["p"].to_numpy()
for lift in (0, 0.05, 0.1):
    r = np.array([fe(L.with_columns(s_=pl.Series((rng.random(len(p)) < p * (1 + lift * L["on"].to_numpy())).astype(float))), ["j"], "s_") for _ in range(20)])
    print(f"planted {lift:+.0%}: joint cells find {r[:, 0].mean():+.1f}%, above zero {int((r[:, 1] > 0).sum())} of 20, under 5% {int((r[:, 2] < 5).sum())} of 20")
