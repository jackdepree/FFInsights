# ruff: noqa: E501
"""I1593: WAR's weekly forecast with and without VOE's column (RULES.md, part 1).

Run before version 8 was made, against version 7's code; it builds the unit-games as
`war.run.main` does, so both arms share every other column."""

from __future__ import annotations

import sys
import time

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.experts.war import data as D
from pcf.experts.war import gate as T
from pcf.experts.war import opponent as OPP
from pcf.experts.war import priors as PR
from pcf.experts.war import project as P
from pcf.experts.war import ratings as R
from pcf.experts.war import run as X
from pcf.experts.war import seat as SEAT

c = pl.col
V7 = "2793e2786d7645f1a76142f18ca3629c"
COLS = ["uv0", "std", "Pv", "Pg", "P820", "Pgu", "qb"]
TEST = list(range(2020, 2025))


def units_table() -> pl.DataFrame:
    f = D.frames()
    on = R.on_field(f)
    m = R.meta(on)
    raw = R.gate_raw(f.plays, on, m, D.SEASONS)
    G = R.centre(raw, "rate").select(*R.KEYS, g="rate")
    V = R.voe(f.voe, m)
    H = R.hits(f.plays, on, D.SEASONS)
    games = P.unit_games(f.plays)
    W = P.weigh(P.lineup(f, games), P.played_from_snaps(f), games)
    units = P.add(games, P.project(W, V, "v", "Pv"))
    units = P.add(units, P.project(W, G, "g", "Pg"))
    units = P.add(units, P.project(W, H, "x", "P820"))
    units = units.filter(c("season").is_in(list(X.ALL)) & c("uv0").is_not_null())
    h = R.halves(R.with_field(f.plays, on), on, m, D.SEASONS[:-1])
    gu, _ = PR.in_season(f, on, m, W, G, H, R.k_table(h, D.SEASONS))
    units = P.add(units, P.project(W, gu, "g", "Pgu", by_row=True))
    return SEAT.add(units, SEAT.seats(X.ALL[0], X.ALL[-1]))


def forecast(units: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    return OPP.add(X.ranges(units, cols)).sort("game_id", "team", "side")


def losses(a: pl.DataFrame, b: np.ndarray, side: str) -> tuple[float, float, float]:
    """Share of version 7's squared error that `b` removes, teams resampled."""
    k = (a["season"].is_in(TEST) & (a["side"] == side)).to_numpy()
    d = a.filter(pl.Series(k)).select("team", "uvg", pred="mean")
    return T.error_gain(d, pl.DataFrame({"pred": b[k]}))


def planted(a: pl.DataFrame, new: np.ndarray, loss: float, draws: int = 200) -> float:
    """Share of draws the rule calls harmless when the arm costs `loss` of version 7's error on the
    side being read: the arm is version 7 plus noise of that size."""
    rng = np.random.default_rng(7)
    out = []
    for side in ("o", "d"):
        k = (a["season"].is_in(TEST) & (a["side"] == side)).to_numpy()
        y, p = a["uvg"].to_numpy()[k], a["mean"].to_numpy()[k]
        sd = np.sqrt(loss * np.mean((y - p) ** 2))
        ok = 0
        for _ in range(draws):
            q = a["mean"].to_numpy().copy()
            q[k] = p + rng.normal(0, sd, k.sum())
            ok += losses(a, q, side)[1] > -0.0025
        out.append(ok / draws)
    return out


def main() -> None:
    seal()
    t = time.time()
    units = units_table()
    old = forecast(units, COLS)
    saved = pl.read_parquet(get_config().zone("outputs") / "war" / V7 / "units.parquet").sort("game_id", "team", "side")
    assert saved.height == old.height and (saved["game_id"] == old["game_id"]).all()
    print(f"reproduces version 7: largest gap in the forecast {float((saved['mean'] - old['mean']).abs().max()):.2e}")
    new = forecast(units, [x for x in COLS if x != "Pv"])
    for side, label in (("o", "offense"), ("d", "defense")):
        g, lo, hi = losses(old, new["mean"].to_numpy(), side)
        print(f"{label} 2020-24: removes {100 * g:+.3f}% (90% {100 * lo:+.3f} to {100 * hi:+.3f}) -> {'harmless' if lo > -0.0025 else 'NOT harmless'}")
        k = (old["season"].is_in(TEST) & (old["side"] == side)).to_numpy()
        for s in TEST:
            q = k & (old["season"] == s).to_numpy()
            y = old["uvg"].to_numpy()[q]
            print(f"    {s}: {100 * (1 - np.sum((y - new['mean'].to_numpy()[q]) ** 2) / np.sum((y - old['mean'].to_numpy()[q]) ** 2)):+.3f}%")
    for loss in (0.0025, 0.005):
        o, d = planted(old, new["mean"].to_numpy(), loss)
        print(f"planted loss {100 * loss:.2f}%: called harmless in {o:.1%} of draws (offense), {d:.1%} (defense)")
    print(f"{time.time() - t:.0f} s")
    if "--save" in sys.argv:
        units.write_parquet(sys.argv[sys.argv.index("--save") + 1])


def where(path: str) -> None:
    """AFTER THE ANSWER (not part of the rule): the defense's loss split between its own forecast and
    the opposing offense's forecast, which the opponent step reads."""
    units = pl.read_parquet(path)
    a, b = forecast(units, COLS), forecast(units, [x for x in COLS if x != "Pv"])
    ra, rb = X.ranges(units, COLS), X.ranges(units, [x for x in COLS if x != "Pv"])
    ra, rb = ra.sort("game_id", "team", "side"), rb.sort("game_id", "team", "side")
    off = pl.col("side") == "o"
    for label, offense, defense in (("only the opposing offense's forecast loses VOE", rb, ra), ("only the defense's own forecast loses VOE", ra, rb)):
        mixed = OPP.add(pl.concat([offense.filter(off), defense.filter(~off)])).sort("game_id", "team", "side")
        g, lo, hi = losses(a, mixed["mean"].to_numpy(), "d")
        print(f"  {label}: defense removes {100 * g:+.3f}% (90% {100 * lo:+.3f} to {100 * hi:+.3f})")
    d = a.select("game_id", "team", "side", "season", x="mean").join(b.select("game_id", "team", "side", y="mean"), on=["game_id", "team", "side"])
    for s, label in (("o", "offense"), ("d", "defense")):
        q = d.filter((pl.col("side") == s) & pl.col("season").is_in(TEST))
        print(f"  {label}: forecasts with and without match r {np.corrcoef(q['x'], q['y'])[0, 1]:.3f}")


if __name__ == "__main__":
    main()
