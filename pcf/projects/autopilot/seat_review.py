# ruff: noqa: E501, E402, I001, C408, B023, SIM115
import sys

sys.path[:0] = ["projects/autopilot"]
import numpy as np
import polars as pl
import glob
import war_forecasts as W
from pcf.config import get_config

c = pl.col
root = get_config().zone("outputs").parent
T = pl.read_parquet(
    glob.glob(str(root / "outputs/autopilot/tables/war-forecasts/6bb05ddb0ace3c94/table.parquet"))[
        0
    ]
)


def gain(d, a, b, yrs=range(2020, 2025), nb=2000):
    d = d.filter((c("side") == "o") & c("season").is_in(list(yrs)))
    g = (
        d.group_by("season", "week")
        .agg(ea=((c("uvg") - c(a)) ** 2).sum(), eb=((c("uvg") - c(b)) ** 2).sum())
        .sort("season", "week")
    )
    ea, eb = g["ea"].to_numpy(), g["eb"].to_numpy()
    i = np.random.default_rng(9).integers(0, len(ea), (nb, len(ea)))
    q = 100 * (1 - eb[i].sum(1) / ea[i].sum(1))
    return f"{100 * (1 - eb.sum() / ea.sum()):+.2f}% ({np.quantile(q, 0.05):+.2f} to {np.quantile(q, 0.95):+.2f})"


print("own scoring of the saved table, I1271:", gain(T, "shipped", "plain"))
for s in range(2018, 2025):
    print("  ", s, gain(T, "shipped", "plain", [s]))
dd = T.with_columns(side=pl.when(c("side") == "d").then(pl.lit("o")).otherwise(pl.lit("x")))
print(
    "I1290 defense 2021-24:",
    gain(dd, "shipped", "onmiss", range(2021, 2025)),
    " 2019",
    gain(dd, "shipped", "onmiss", [2019]),
)
units = (
    pl.read_parquet(root / W.UNITS)
    .filter(c("season").is_between(2017, 2024) & c("uv0").is_not_null())
    .select(*W.KEYS, "season", "week", "uvg", "uv0", "std", "Pv", "Pg", "P820", "Pgu")
)
s0 = W.SEAT.seats(2017, 2024)
u = W.SEAT.add(units, s0).sort("season", "week", *W.KEYS)
games = u.filter(c("side") == "o").select("game_id", "team", "season", "week")
R = W.plain_records(s0.select("game_id", "team", "qb_id"), games)
u = u.join(R, on=["game_id", "team"], how="left", maintain_order="left")
o = u.filter(c("side") == "o")
print(
    "offense rows",
    o.height,
    "missing plain",
    o["plain"].null_count(),
    "seat value exactly 0:",
    (o["qb"] == 0).sum(),
)
print(
    o.group_by("season")
    .agg(
        c("plain").mean().round(4).alias("plain mean"),
        c("qb").mean().round(4).alias("qb mean"),
        pl.corr("plain", "qb").round(2).alias("r"),
    )
    .sort("season")
)
base = W.G.walk_forward(u, W.COLS, list(W.WALK), side=True).select(
    *W.KEYS, "season", "week", "uvg", shipped="pred"
)


def arm(e):
    v = u.with_columns(qb=pl.when(c("side") == "o").then(e.fill_null(0)).otherwise(0.0))
    return base.join(
        W.G.walk_forward(v, W.COLS, list(W.WALK), side=True).select(*W.KEYS, new="pred"), on=W.KEYS
    ).drop_nulls()


none = u.with_columns(qb=pl.lit(0.0))
for n, e in (
    ("as tested", c("plain")),
    (
        "centred on that week's starters",
        c("plain") - c("plain").mean().over("season", "week", "side"),
    ),
    ("no quarterback column", pl.lit(0.0)),
    ("expert, centred the same way", c("qb") - c("qb").mean().over("season", "week", "side")),
):
    print(f"{n:36s}", gain(arm(e), "shipped", "new"))
