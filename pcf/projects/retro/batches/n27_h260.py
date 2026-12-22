# ruff: noqa: E501
"""N27, H260 on the CEO's meaning: do the stats in the predictability band repeat more? Rules: N27_B_bets.md.
Run from pcf/: PYTHONPATH=src python projects/retro/batches/n27_h260.py plant|run
`plant` runs first and prints no observed gap. The saved expectations are expectation-audit's (build/h260.py)."""

from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

from pcf.config import get_config  # noqa: E402
from pcf.data.tables.store import read_part  # noqa: E402
from pcf.validation.consistency import consistency  # noqa: E402

c = pl.col
HERE = Path(__file__).resolve().parent
AUDIT = HERE.parents[1] / "expectation-audit" / "build"
WORK = get_config().data_dir / "interim" / "expectation_audit"
SEED = get_config().seed
MIN_PLAYS, MIN_PLAYS_2 = 50, 100
LO, HI = 0.20, 0.80
DRAWS, CURVE_DRAWS = 20, 10_000
PLANTS = (0.05, 0.10, 0.15, 0.20)
ID = {"rushing": "rusher_player_id", "passing": "id", "receiving": "receiver_player_id", "team": "posteam"}
R2 = pl.read_csv(AUDIT / "r2.csv").filter(~c("outcome").str.contains("_given_"))
STATS = R2["outcome"].to_list()
assert len(STATS) == 18


def load(stat: str, board: str, weeks: pl.DataFrame) -> pl.DataFrame:
    """One stat's plays: owner, team, season, week, over-expected (season's mean taken out, and raw)."""
    e = pl.read_parquet(WORK / f"exp_{stat}.parquet").filter(c(ID[board]).is_not_null())
    assert e["season"].max() <= 2024
    return (
        e.select("game_id", season="season", unit=c(ID[board]), team="posteam", raw=c("y") - c("exp"))
        .join(weeks, on="game_id", how="left")
        .with_columns(res=c("raw") - c("raw").mean().over("season"))
    )


def qualified(d: pl.DataFrame, n: int) -> pl.DataFrame:
    return d.filter(pl.len().over("unit", "season") >= n)


def season_means(d: pl.DataFrame, col: str = "res") -> pl.DataFrame:
    return (
        d.group_by("unit", "season")
        .agg(v=c(col).mean(), team=c("team").mode().sort().first())
        .sort("unit", "season")
    )


def pairs(s: pl.DataFrame) -> pl.DataFrame:
    nxt = s.with_columns(c("season") - 1).rename({"v": "v_next", "team": "team_next"})
    return s.join(nxt, on=["unit", "season"]).sort("unit", "season")


def corr(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.corrcoef(x, y)[0, 1]) if len(x) > 3 else float("nan")


def rs(d: pl.DataFrame, col: str = "res") -> dict:
    p = pairs(season_means(d, col))
    m = p.filter(c("team") != c("team_next"))
    return {"r": corr(p["v"].to_numpy(), p["v_next"].to_numpy()), "pairs": p.height,
            "r_movers": corr(m["v"].to_numpy(), m["v_next"].to_numpy()), "movers": m.height}


def planted_r(d: pl.DataFrame, delta: float, seed: int, redraw: bool = False) -> tuple[float, float]:
    """(r, movers' r) after adding a trait to every play: the same for an owner in every season and
    team (or redrawn each season, the null), sized so a stat's r should rise by `delta`."""
    s = season_means(d)
    p = pairs(s)
    v = float(s["v"].var())
    r = corr(p["v"].to_numpy(), p["v_next"].to_numpy())
    a = np.sqrt(delta * v / max(1 - r - delta, 0.05))
    keys = ["unit", "season"] if redraw else ["unit"]
    u = s.select(keys).unique(maintain_order=True)
    z = u.with_columns(z=pl.Series(np.random.default_rng(seed).standard_normal(u.height) * a))
    got = rs(d.join(z, on=keys, how="left").with_columns(res=c("res") + c("z")))
    return got["r"], got["r_movers"]


def gap(r: np.ndarray, inside: np.ndarray) -> float:
    return float(np.mean(r[inside]) - np.mean(r[~inside]))


def relabel(r: np.ndarray, inside: np.ndarray) -> tuple[float, float]:
    """The gap, and the share of all relabelings with as many in band whose gap is smaller."""
    g, k, n = gap(r, inside), int(inside.sum()), len(r)
    total = r.sum()
    others = np.array([r[list(t)].sum() for t in combinations(range(n), k)])
    all_gaps = others / k - (total - others) / (n - k)
    return g, float(np.mean(all_gaps < g - 1e-12))


def rule(r: np.ndarray, m: np.ndarray, inside: np.ndarray) -> dict:
    g, beaten = relabel(r, inside)
    players = ~np.isnan(m)
    mg = gap(m[players], inside[players]) if inside[players].any() else float("nan")
    return {"gap": g, "beaten": beaten, "movers_gap": mg, "holds": bool(g > 0 and beaten >= 0.90 and mg > 0),
            "all_found": bool(g > 0 and beaten >= 0.90)}


def inputs() -> dict[str, pl.DataFrame]:
    weeks = (read_part("play", "pbp", list(range(2009, 2025))).select("game_id", "week")
             .collect().unique("game_id"))
    return {s: load(s, b, weeks) for s, b in zip(STATS, R2["board"], strict=True)}


def bands() -> dict[str, np.ndarray]:
    return {lvl: R2[f"r2_{lvl}"].is_between(LO, HI).to_numpy() for lvl in ("play", "game")}


class Tee:
    def __init__(self, name: str):
        self.lines: list[str] = []
        self.path = HERE / f"{name}.txt"

    def __call__(self, text: str = "") -> None:
        print(text, flush=True)
        self.lines.append(text)
        self.path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def plant() -> None:
    out = Tee("n27_h260_plant")
    data, band = inputs(), bands()
    n = len(STATS)
    team = (R2["board"] == "team").to_numpy()
    base = [rs(qualified(data[s], MIN_PLAYS)) for s in STATS]
    r0 = np.array([b["r"] for b in base])
    m0 = np.where(team, np.nan, np.array([b["r_movers"] for b in base]))
    planted, mplanted = {}, {}
    for delta in (0.0, *PLANTS):
        for redraw in (False, True):
            if delta == 0.0 or (redraw and delta != 0.15):
                continue
            got = [np.mean([planted_r(qualified(data[s], MIN_PLAYS), delta, SEED + i, redraw)
                            for i in range(DRAWS)], axis=0) for s in STATS]  # fmt: skip
            key = (delta, redraw)
            planted[key] = np.array([g[0] for g in got])
            mplanted[key] = np.where(team, np.nan, np.array([g[1] for g in got]))
            rise = planted[key] - r0
            out(f"planted +{delta:.2f}{' redrawn each season (null)' if redraw else ''}: a stat's r rose "
                f"{rise.mean():+.3f} on average ({rise.min():+.3f} to {rise.max():+.3f})")
    out("\n== power: the share of every pretend band of 3 that passes, the trait planted in its stats")
    for level in ("play",):
        k = int(band[level].sum())
        triples = list(combinations(range(n), k))
        for delta in (0.0, *PLANTS):
            found, full = 0, 0
            for t in triples:
                inside = np.zeros(n, bool)
                inside[list(t)] = True
                r, m = r0.copy(), m0.copy()
                if delta:
                    r[inside] = planted[(delta, False)][inside]
                    m[inside] = mplanted[(delta, False)][inside]
                res = rule(r, m, inside)
                found += res["all_found"]
                full += res["holds"]
            out(f"{level}, k={k}, planted +{delta:.2f}: passes the all-players test {found / len(triples):.1%}, "
                f"the whole rule (movers too) {full / len(triples):.1%} of {len(triples)}")
    out("\n== the real in-band stats, planted (change in the gap from the unplanted one)")
    inside = band["play"]
    for delta in PLANTS:
        r = r0.copy()
        r[inside] = planted[(delta, False)][inside]
        out(f"  +{delta:.2f}: the gap rises by {gap(r, inside) - gap(r0, inside):+.3f}")


def run() -> None:
    out = Tee("n27_h260")
    data, band = inputs(), bands()
    team = (R2["board"] == "team").to_numpy()
    rows = []
    for s, b, r2p, r2g in zip(STATS, R2["board"], R2["r2_play"], R2["r2_game"], strict=True):
        d = qualified(data[s], MIN_PLAYS)
        main, two, raw = rs(d), rs(qualified(data[s], MIN_PLAYS_2)), rs(d, "raw")
        k = consistency(d.select(team="unit", season="season", week="week", v="res"), ["v"]).row(0, named=True)
        assert abs(k["season_r"] - main["r"]) < 1e-9
        rows.append({"stat": s, "board": b, "r2_play": r2p, "r2_game": r2g, **main,
                     "r_100": two["r"], "r_raw": raw["r"], "week_r": k["week_r"], "week_lo": k["week_lo"],
                     "season_lo": k["season_lo"], "season_hi": k["season_hi"], "verdict": k["verdict"]})
    t = pl.DataFrame(rows)
    t.write_csv(HERE / "n27_h260.csv")
    out(f"== the 18 stats ({MIN_PLAYS}+ plays a season, season mean taken out)")
    for x in rows:
        out(f"  {x['stat']:<20} {x['board']:<9} R² play {x['r2_play']:.3f} game {x['r2_game']:.3f} | season r {x['r']:+.3f} "
            f"({x['season_lo']:+.2f} to {x['season_hi']:+.2f}, {x['pairs']} pairs) | movers {x['r_movers']:+.3f} ({x['movers']}) | "
            f"week r {x['week_r']:+.3f} | {x['verdict']}")
    r = t["r"].to_numpy()
    m = np.where(team, np.nan, t["r_movers"].to_numpy())
    for level, label in (("play", "single plays (the verdict)"), ("game", "game sums (reported apart)")):
        inside = band[level]
        out(f"\n== {label}: {int(inside.sum())} in band: {[s for s, i in zip(STATS, inside, strict=True) if i]}")
        for name, col, mc in (("50 plays", r, m), ("100 plays", t["r_100"].to_numpy(), None),
                              ("raw, season mean left in", t["r_raw"].to_numpy(), None)):
            res = rule(col, m if mc is None else mc, inside)
            out(f"  {name}: in {np.mean(col[inside]):+.3f}, out {np.mean(col[~inside]):+.3f}, gap {res['gap']:+.3f}, "
                f"beats {res['beaten']:.1%} of relabelings" + (f"; movers' gap {res['movers_gap']:+.3f}; "
                f"{'HOLDS' if res['holds'] else 'does not hold'}" if mc is not None else ""))
        players = ~team
        g, beaten = relabel(m[players], inside[players])
        out(f"  movers alone (16 player stats): in {np.mean(m[players][inside[players]]):+.3f}, "
            f"out {np.mean(m[players][~inside[players]]):+.3f}, gap {g:+.3f}, beats {beaten:.1%}")
    out("\n== the curve, no band: season r = a + b R² + q R²²; 'peaks in the middle' = q < 0 with its top inside the range")
    rng = np.random.default_rng(SEED)
    for level in ("play", "game"):
        x = R2[f"r2_{level}"].to_numpy()
        for name, v, keep in (("all 18", r, np.ones(len(r), bool)), ("movers, players", m, ~team)):
            q, b, a = np.polyfit(x[keep], v[keep], 2)
            top = -b / (2 * q)
            null = np.array([np.polyfit(x[keep], rng.permutation(v[keep]), 2)[0] for _ in range(CURVE_DRAWS)])
            out(f"  {level}, {name}: q {q:+.2f}, top at R² {top:.2f} (range {x[keep].min():.2f}-{x[keep].max():.2f}); "
                f"{np.mean(null > q):.1%} of shufflings have a less negative q; "
                f"{'peaks inside' if q < 0 and x[keep].min() < top < x[keep].max() else 'no middle peak'}")


if __name__ == "__main__":
    {"plant": plant, "run": run}[sys.argv[1]]()
