"""RULES.md's tests A, B, G and C for one step of the ladder.
`python .../steps.py <new> <simpler> [<base of the adjusted versions>] > .../step_<idea>.txt`."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402

c = pl.col
SHUFFLES = 200


def shuffled(x: pl.DataFrame, name: str, ys: list[str], weight: str | None) -> str:
    """The rating dealt again within season and group: must read zero."""
    w = x[weight].to_numpy().astype(float) if weight else np.ones(x.height)
    v = x[name].to_numpy()
    key = x.select(pl.concat_str(c("season").cast(pl.Utf8), "grp").alias("k"))["k"].to_numpy()
    groups = [np.flatnonzero(key == k) for k in np.unique(key)]
    rng, out = np.random.default_rng(9), []
    for _ in range(SHUFFLES):
        s = v.copy()
        for ix in groups:
            s[ix] = v[rng.permutation(ix)]
        out.append(np.mean([core.corr(w[None], s, x[y].to_numpy())[0] for y in ys]))
    return f"{np.mean(out):+.3f} (95th of {SHUFFLES}: {np.quantile(out, 0.95):+.3f})"


def test(label: str, x: pl.DataFrame, names: list[str], ys: list[str], weight: str | None, by_season: bool = True) -> dict:
    """Each version's score, and the new one less the others. Returns new less simpler."""
    new, simple = names[0], names[1]
    z = [f"z_{n}" for n in names]
    t = core.score(x, z, ys, weight)
    print(f"\n### {label}: {x.height} rows, {x['gsis_id'].n_unique()} players")
    for n, k in zip(names, z, strict=True):
        each = "; ".join(f"{y} {core.corr((x[weight].to_numpy().astype(float) if weight else np.ones(x.height))[None], x[k].to_numpy(), x[y].to_numpy())[0]:+.3f}" for y in ys)
        print(f"  {n:13s} r {core.iv(t[k])}   [{each}]")
    for other in dict.fromkeys(names[1:]):
        print(f"  {new} less {other}: {core.iv(t[f'z_{new}'] - t[f'z_{other}'])}")
    print(f"  shuffled {new}: {shuffled(x, f'z_{new}', ys, weight)}")
    if by_season:
        got = []
        for s in sorted(x["season"].unique().to_list()):
            d = x.filter(c("season") == s)
            w = d[weight].to_numpy().astype(float)[None] if weight else np.ones((1, d.height))
            r = {n: np.mean([core.corr(w, d[f"z_{n}"].to_numpy(), d[y].to_numpy())[0] for y in ys]) for n in (new, simple)}
            got.append(f"{s + 1} {r[new] - r[simple]:+.3f}")
        print(f"  {new} less {simple} by outcome season: " + ", ".join(got))
    return {"diff": t[f"z_{new}"] - t[f"z_{simple}"]}


def defense(rat: dict, names: list[str]) -> dict:
    """C: VOE's own next-season defense test."""
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    on = V.on_with_plays(p, D.load()["on_field"])
    info = V.player_info(on)
    run = V.value(V.rate_xn(on, info, V.run_d_credit(p), "run", True), V.K["run_d"]).select("gsis_id", "season", "v")
    tr = rct.team_rates(p)
    cols = ["rush", "run_d"]
    gains = {n: rct.gain(tr, rct.sums_of(on, {"rush": rat[n].select("gsis_id", "season", "v"), "run_d": run}), "defense", cols) for n in names}
    new, simple = names[0], names[1]
    print("\n### C: next season's team defense, points of last season's error, 2019-2024")
    for n, g in gains.items():
        print(f"  {n:13s} {100 * g.gain:+.2f} ({100 * g.lo:+.2f} to {100 * g.hi:+.2f})")
    out = {}
    for other in dict.fromkeys(names[1:]):
        d, lo, hi = rct.versus(gains[new], gains[other])
        print(f"  {new} less {other}: {100 * d:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f})")
        if other == simple:
            out = dict(d=d, lo=lo, hi=hi)
    by = [f"{s} {100 * (gains[new].by_season[s] - gains[simple].by_season[s]):+.2f}" for s in gains[new].by_season]
    up = sum(gains[new].by_season[s] > gains[simple].by_season[s] for s in gains[new].by_season)
    print(f"  {new} less {simple} by season ({up} of {len(by)} better): " + ", ".join(by))
    none = rct.gain(tr, rct.sums_of(on, {"run_d": run}), "defense", ["run_d"])
    s = rct.shuffled({"rush": rat[new].select("gsis_id", "season", "v")}, info, 1)["rush"]
    sh = rct.gain(tr, rct.sums_of(on, {"rush": s, "run_d": run}), "defense", cols)
    d, lo, hi = rct.versus(sh, none)
    print(f"  shuffled {new} over no pass-rush column: {100 * d:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f})")
    return out


def main(new: str, simple: str, base: str = "press") -> None:
    g = core.games()
    slopes: dict = {}
    rat = core.ratings(g, base, slopes)
    names = [new, simple] + ([] if simple == "v4" else ["v4"])
    x = core.pairs(g, rat)
    mv = x.filter(c("mover"))
    print(f"{new} against {simple}" + (f" (adjusted versions sit on `{base}`)" if new in core.ADJUST else "") + f"; S 2018-2023, {x.height} pairs, {mv.height} movers")
    if new in core.ADJUST:
        for s in (2018, 2020, 2023):
            print(f"  slope of a man's own rate on the game's mix, seasons to {s}: " + str({k: round(v, 2) for k, v in slopes[(new, s)].items()}))
    a = test("A: movers, own rates", mv, names, ["y_hs", "y_pfr"], None)
    b = test("B: movers, his new team, on less off (pressure, points saved)", core.team_rows(mv), names, ["d_press", "d_points"], "w")
    test("G: game to game, movers", core.game_rows(mv, g), names, ["g_hs", "g_pfr"], "snaps")
    test("G: game to game, all", core.game_rows(x, g), names, ["g_hs", "g_pfr"], "snaps", by_season=False)
    test("A for all men (reported)", x, names, ["y_hs", "y_pfr"], None, by_season=False)
    test("A for stayers (reported)", x.filter(~c("mover")), names, ["y_hs", "y_pfr"], None, by_season=False)
    d = defense(rat, names)
    lo = lambda z: float(np.quantile(z["diff"][1:], 0.05))  # noqa: E731
    hi = lambda z: float(np.quantile(z["diff"][1:], 0.95))  # noqa: E731
    above = lo(a) > 0 or lo(b) > 0
    below = hi(a) < 0 or hi(b) < 0 or d["hi"] < 0
    print(f"\nRULES: {new} {'IS KEPT over' if above and not below else 'is NOT kept over'} {simple} (A or B range above zero: {above}; any wholly below: {below})")


if __name__ == "__main__":
    main(*sys.argv[1:])
