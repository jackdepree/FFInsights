# ruff: noqa: E501
"""I1640 (rules: I1640_RULES.md): the opponent step's weight held back on few seasons, w = S / (S + K),
on the saved runs' own forecasts. Reads the two saved runs, writes nothing but what it prints.

    python projects/war/i1640.py <out folder>

The plant is printed before any score.
"""

import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.war import opponent as OPP

c = pl.col
RUN = {7: "2793e2786d7645f1a76142f18ca3629c", 8: "87e1a3b2d8f4459b8435c795aff3d400"}
GRID = (0, 0.25, 0.5, 1, 2, 4, 8)
FIRST_K = 1  # 2019 has no earlier step season


def load(v: int) -> pl.DataFrame:
    u = pl.read_parquet(get_config().zone("outputs") / "war" / RUN[v] / "units.parquet")
    u = u.sort("game_id", "team", "side")
    own = u.select(
        "game_id", "team", "side", "season", "week", "qb", uvg="actual", mean="own",
        q10="own_q10", q50="own_q50", q90="own_q90",
    )  # fmt: skip
    again = OPP.add(own)
    print(f"  version {v}: today's step on its saved own forecasts against its saved forecast, largest gap {float((again['mean'] - u['mean']).abs().max()):.1e}")
    return OPP.attach(own).with_columns(saved=u["mean"])


def held(x: pl.DataFrame) -> tuple[np.ndarray, dict[int, float]]:
    """(the forecast with the weight held back, K by season). Season s reads actuals before s only."""
    season, side = x["season"].to_numpy(), x["side"].to_numpy()
    y, own = x["uvg"].to_numpy().astype(float), x["own"].to_numpy().astype(float)
    opp = x["opp"].to_numpy().astype(float)
    qb = x["opp_qb"].fill_null(0).to_numpy().astype(float)
    out, chosen, loss = own.copy(), {}, {k: 0.0 for k in GRID}
    known = (side == "d") & ~np.isnan(opp)
    for s in range(OPP.FIRST_OPPONENT, int(season.max()) + 1):
        tr, te = known & (season < s), known & (season == s)
        full = np.column_stack([np.ones(len(y)), own, opp] + ([qb] if s >= OPP.FIRST_QB else []))
        plain = full[:, :2]
        a = full[te] @ np.linalg.lstsq(full[tr], y[tr], rcond=None)[0]
        b = plain[te] @ np.linalg.lstsq(plain[tr], y[tr], rcond=None)[0]
        n = s - 2018
        chosen[s] = FIRST_K if s == OPP.FIRST_OPPONENT else min(GRID, key=lambda k: (loss[k], k))
        w = n / (n + chosen[s])
        out[te] = w * a + (1 - w) * b
        for k in GRID:
            w = n / (n + k)
            loss[k] += float(((y[te] - w * a - (1 - w) * b) ** 2).sum())
    return out, chosen


def gain(y, a, b, unit, draws=4000, seed=11):
    """(share of a's squared error b removes, 5%, 95%), `unit` resampled."""
    ids, i = np.unique(unit, return_inverse=True)
    sa, sb = np.bincount(i, (y - a) ** 2), np.bincount(i, (y - b) ** 2)
    pick = np.random.default_rng(seed).integers(0, len(ids), (draws, len(ids)))
    lo, hi = np.quantile(1 - sb[pick].sum(1) / sa[pick].sum(1), [0.05, 0.95])
    return float(1 - sb.sum() / sa.sum()), float(lo), float(hi)


def plant(y, base, new, team, season, target, worlds=500) -> tuple[float, float]:
    """(share of worlds where a true gain of `target` is found, a) with the real differences kept."""
    d, e = new - base, y - base
    a = 0.5
    for _ in range(100):
        a = 0.5 + target * ((e**2).sum() + a**2 * (d**2).sum()) / (2 * (d**2).sum())
    _, block = np.unique(np.char.add(team.astype(str), season.astype(str)), return_inverse=True)
    rng = np.random.default_rng(7)
    found = 0
    for _ in range(worlds):
        sign = rng.choice([-1.0, 1.0], block.max() + 1)[block]
        found += gain(base + a * d + sign * e, base, new, team, draws=1000)[1] > 0
    return found / worlds, a


def main(folder: Path) -> None:
    print("== inputs ==")
    x = {v: load(v) for v in (7, 8)}
    assert x[7].select("game_id", "team", "side").equals(x[8].select("game_id", "team", "side"))
    new, chosen = {}, {}
    for v in (7, 8):
        new[v], chosen[v] = held(x[v])
        print(f"  version {v}: K by season {chosen[v]}")
    base = {v: x[v]["saved"].to_numpy() for v in (7, 8)}
    y = x[8]["uvg"].to_numpy().astype(float)
    side, season, team = (x[8][k].to_numpy() for k in ("side", "season", "team"))
    dfn = side == "d"

    print("\n== can we see it? the planted +0.3% on version 8's defense (the differences are the real ones) ==")
    pools = {"2019-24": (2019, 2024), "2018-19": (2018, 2019), "2020-24": (2020, 2024)}
    for name, (lo, hi) in pools.items():
        m = dfn & (season >= lo) & (season <= hi)
        for target in (0.003, 0.0):
            share, a = plant(y[m], base[8][m], new[8][m], team[m], season[m], target)
            print(f"  {name}: true gain {target:+.1%} found in {share:.0%} of 500 worlds (a {a:.2f})")

    rows = []
    for label, a, b in (
        ("v8 held vs v7", base[7], new[8]),
        ("v8 held vs v8", base[8], new[8]),
        ("v7 held vs v7", base[7], new[7]),
    ):
        print(f"\n== {label}: share of squared error removed (teams resampled, 90%) ==")
        for sd, side_name in (("d", "defense"), ("o", "offense")):
            for period, (lo, hi) in {**{str(s): (s, s) for s in range(2018, 2025)}, **pools}.items():
                m = (side == sd) & (season >= lo) & (season <= hi)
                g = gain(y[m], a[m], b[m], team[m])
                print(f"  {side_name} {period}: {100 * g[0]:+.3f}% ({100 * g[1]:+.3f} to {100 * g[2]:+.3f})")
                rows.append((label, side_name, period, *g))
    pl.DataFrame(rows, schema=["compare", "side", "seasons", "gain", "lo", "hi"], orient="row").write_csv(folder / "i1640.csv")
    x[8].select("game_id", "team", "side").with_columns(v7=pl.Series(new[7]), v8=pl.Series(new[8])).write_parquet(folder / "i1640.parquet")


if __name__ == "__main__":
    seal()
    main(Path(sys.argv[1]))
