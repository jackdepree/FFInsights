# ruff: noqa: E501
"""N29: I1099 (a poor run defense raises the opponent's carries). Rules: N29_bets.md. The shipped team carries
forecast is player-opportunity's (`build.team_walk` on its cached team-games, read, not rebuilt). Writes
n29_carries.txt and _seasons.csv."""

from __future__ import annotations

import numpy as np
from n29_common import (  # fmt: skip
    COPIES,
    LAST,
    SEED,
    Out,
    c,
    data_dir,
    gain,
    keep,
    pbp,
    pl,
    seas,
    txt,
)

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F

out = Out("n29_carries")
rng = np.random.default_rng(SEED)
TEST, EARLIER = list(range(2018, LAST + 1)), list(range(2014, 2018))

tg = pl.read_parquet(
    data_dir() / "interim" / "player-opportunity-build" / "team_games_raw.parquet"
).filter(c("season") <= LAST)
t = F.team_games(tg)
r = (
    pbp(2012)
    .filter((c("rush_attempt") == 1) & c("defteam").is_not_null())
    .group_by("game_id", opponent="defteam")
    .agg(y=c("yards_gained").fill_null(0).sum(), k=pl.len())
)
# each defence's yards a carry allowed over its last eight games, before this one
keys = (
    t.select("game_id", "opponent", "gw")
    .join(r, on=["game_id", "opponent"], how="left")
    .sort("opponent", "gw")
)
keys = keys.with_columns(
    [
        c(x).shift(1).rolling_sum(8, min_samples=1).over("opponent").alias(f"{x}8")
        for x in ("y", "k")
    ]
)
t = t.join(
    keys.select("game_id", "opponent", weak=c("y8") / c("k8")),
    on=["game_id", "opponent"],
    how="left",
)
BASE = B.TEAM_BASE["team_carries"]
t = (
    t.drop_nulls([*BASE, "weak", "team_carries"])
    .with_columns(y=c("team_carries").cast(pl.Float64))
    .sort("season", "gw", "team")
)
out(
    f"team-games {t.height} ({t['season'].min()}-{t['season'].max()}); carries a team-game {t['y'].mean():.1f}; "
    f"opponent's yards a carry allowed, sd {t['weak'].std():.2f}"
)


def score(f: pl.DataFrame, test: list, extra: str = "weak"):
    a = B.team_walk(f, "y", [*BASE, extra], test).rename({"y_hat": "new"})
    b = B.team_walk(f, "y", BASE, test).rename({"y_hat": "base"})
    x = (
        f.filter(c("season").is_in(test))
        .join(a, on=["game_id", "team"])
        .join(b, on=["game_id", "team"])
        .sort("season", "gw", "team")
    )
    y = x["y"].to_numpy()
    cl = (x["team"] + "|" + x["season"].cast(pl.String)).to_numpy()
    g = gain(
        (x["new"].to_numpy() - y) ** 2, (x["base"].to_numpy() - y) ** 2, cl, x["season"].to_numpy()
    )
    return (
        g,
        float(np.abs(x["new"].to_numpy() - y).mean()),
        float(np.abs(x["base"].to_numpy() - y).mean()),
        x.height,
    )


def shuffled(f: pl.DataFrame, g: np.random.Generator) -> pl.DataFrame:
    return pl.concat(
        [
            x.with_columns(weak=pl.Series(g.permutation(x["weak"].to_numpy())))
            for (_,), x in f.group_by("season", maintain_order=True)
        ]
    )


z = (t["weak"] - t["weak"].mean()) / t["weak"].std()
out("\n== planted checks (+1 carry per sd of the opponent's weakness, on a shuffled weakness)")
g = np.random.default_rng(SEED + 9)
for size in (0.0, 1.0):
    found, est = 0, []
    for _ in range(100):
        f = shuffled(t, g)
        f = f.with_columns(y=c("y") + size * (c("weak") - t["weak"].mean()) / t["weak"].std())
        res = score(f, TEST)[0]
        found += res[1] > 0
        est.append(res[0])
    out(
        f"  planted {size:.0f}: mean gain {100 * np.mean(est):+.2f}%; interval above zero {found} of 100"
    )
pl_real = score(t.with_columns(y=c("y") + z), TEST)[0]
out(f"  planted 1 on the real rows: {txt(pl_real)}")

for label, test in (("2018-2024", TEST), ("earlier 2014-2017", EARLIER)):
    g1, mae_new, mae_base, n = score(t, test)
    out(
        f"\n== {label}: team carries, opponent's yards a carry added to the shipped forecast (n={n}): squared error {txt(g1)}; MAE {mae_base:.3f} -> {mae_new:.3f}"
    )
    out(f"  by season {seas(g1[3])}")
    keep(out, f"I1099 team carries {label}", g1)
    if test is TEST:
        cp = [score(shuffled(t, rng), test)[0][0] for _ in range(COPIES)]
        out(
            f"  copies max {100 * max(cp):+.3f}%; real beats {sum(g1[0] > v for v in cp)} of {COPIES}"
        )

# the coefficient, on everything
X = np.column_stack([np.ones(t.height), t.select([*BASE, "weak"]).to_numpy().astype(float)])
b = np.linalg.lstsq(X, t["y"].to_numpy(), rcond=None)[0]
out(f"\ncarries per sd of weakness, all rows: {b[-1] * t['weak'].std():+.3f}")
out.save()
