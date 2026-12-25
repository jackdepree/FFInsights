"""The checks before the real numbers (PICKS_RULES.md): planted, shuffled, and F1's known number.
No real mover correlation on a list is printed, except target share and depth under F1's rules.

Run from pcf/ like build.py: `python projects/player-or-team/picks/checks.py`. Writes
checks_planted.csv, checks_shuffled.csv and checks_known.csv beside itself.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import polars as pl

import analyze as A
import build as B

from pcf.data.gateway import TableSource

c = pl.col
HERE = Path(__file__).resolve().parent
SIMS = 1000
SHUFFLES = 500


def stat_correlation(x: np.ndarray) -> np.ndarray:
    """How the stats go together within a season (first-season values, pairwise complete), made
    positive definite; the planted errors are correlated the same way."""
    m = np.ma.masked_invalid(x)
    cor = np.ma.corrcoef(m, rowvar=False, allow_masked=True).filled(0.0)
    np.fill_diagonal(cor, 1.0)
    vals, vecs = np.linalg.eigh(cor)
    cor = (vecs * np.clip(vals, 1e-4, None)) @ vecs.T
    d = np.sqrt(np.diag(cor))
    return cor / np.outer(d, d)


def planted(x: np.ndarray, y: np.ndarray, player: np.ndarray, mine: np.ndarray, way: str,
            true_r: np.ndarray, rng: np.random.Generator, sims: int = SIMS) -> dict:
    """Made-up seasons on the real movers and missing-value pattern, each stat following at
    `true_r`: how often the test says held, failed, unclear."""
    players = np.unique(player)
    w = A.draws(len(players)).astype(np.float32)
    chol = np.linalg.cholesky(stat_correlation(x))
    n, k = x.shape
    holes_x, holes_y = ~np.isfinite(x), ~np.isfinite(y)
    calls = {"held": 0, "failed": 0, "unclear": 0}
    gaps = []
    for _ in range(sims):
        a = rng.standard_normal((n, k)) @ chol.T
        b = true_r * a + np.sqrt(1 - true_r**2) * (rng.standard_normal((n, k)) @ chol.T)
        a[holes_x], b[holes_y] = np.nan, np.nan
        s = A.sums(a, b, player, players)
        point = float(A.gap(A.corr(s.sum(0)), mine, way))
        boots = (w @ s.reshape(len(players), -1).astype(np.float32)).astype(float)
        d = A.gap(A.corr(boots.reshape(len(w), k, 6)), mine, way)
        calls[A.call(point, *A.interval(d))] += 1
        gaps.append(point)
    return {**{key: v / sims for key, v in calls.items()}, "mean_gap": float(np.mean(gaps))}


def scenarios(mine: np.ndarray, way: str, base: float) -> dict[str, np.ndarray]:
    sign = 1 if way == "most" else -1
    flat = np.full(len(mine), base)
    out = {"nothing": flat}
    # nothing on average, but stats differ a lot among themselves
    uneven = flat.copy()
    for mask in (mine, ~mine):
        uneven[mask] = base + np.linspace(-0.15, 0.15, int(mask.sum()))
    out["nothing, uneven stats"] = uneven
    for size in (0.10, 0.20):
        out[f"picks by {size:.2f}"] = flat + sign * size * mine
    return out


def run_planted(seasons: dict) -> pl.DataFrame:
    rows = []
    for hunch, (kind, picks, way) in B.PICKS.items():
        stats = B.RECEIVER_STATS if kind == "receiver" else B.RUSHER_STATS
        mv, _, _ = A.samples(B.pairs(seasons[kind], kind, stats), stats)
        x, y, player = A.arrays(mv, stats)
        mine = np.array([s in picks for s in stats])
        for base in (0.40, 0.20):
            for name, true_r in scenarios(mine, way, base).items():
                rng = np.random.default_rng([A.SEED, int(hunch[1:]), int(base * 100), len(name)])
                got = planted(x, y, player, mine, way, true_r, rng)
                rows.append({"test": hunch, "base_r": base, "planted": name, **got})
    return pl.DataFrame(rows)


def derange(groups: list[np.ndarray], n: int, rng: np.random.Generator) -> np.ndarray:
    """For each row, another row of its group (never itself); -1 where the group has one row."""
    take = np.full(n, -1)
    for g in groups:
        if len(g) > 1:
            ring = rng.permutation(g)
            take[ring] = np.roll(ring, 1)
    return take


def run_shuffled(seasons: dict) -> pl.DataFrame:
    """Each mover's next season swapped with another mover's (same group and season)."""
    rows = []
    rng = np.random.default_rng(A.SEED)
    for kind, stats in (("receiver", B.RECEIVER_STATS), ("rusher", B.RUSHER_STATS)):
        mv, _, _ = A.samples(B.pairs(seasons[kind], kind, stats), stats)
        x, y, _ = A.arrays(mv, stats)
        cell = mv.select(pl.struct("group", "season").rank("dense")).to_series().to_numpy()
        order = np.argsort(cell, kind="stable")
        groups = np.split(order, np.flatnonzero(np.diff(cell[order])) + 1)
        got = []
        for _ in range(SHUFFLES):
            take = derange(groups, len(cell), rng)
            matched = take >= 0
            got.append([_corr(x[matched, j], y[take[matched], j]) for j in range(len(stats))])
        got = np.array(got)
        for j, s in enumerate(stats):
            rows.append({"list": kind, "stat": s, "mean_r": got[:, j].mean(),
                         "r_5th": np.percentile(got[:, j], 5), "r_95th": np.percentile(got[:, j], 95)})  # fmt: skip
    return pl.DataFrame(rows)


def _corr(a: np.ndarray, b: np.ndarray) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def run_known(seasons: dict, data: dict) -> pl.DataFrame:
    """Target share and depth under F1's rules: F1's own code, and these definitions."""
    spec = importlib.util.spec_from_file_location("retro2", HERE.parents[1] / "retro/explore/retro2_repeat.py")
    retro = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(retro)
    src = TableSource(seasons=list(B.SEASONS))
    theirs = retro.usage(src).filter(c("rate").str.starts_with("target"))
    rows = [{"how": "F1's own code", "stat": "target_share" if "share" in t["rate"] else "adot",
             "movers": t["movers"], "movers_r": t["movers_r"], "stayers_r": t["stayers_r"]}
            for t in theirs.iter_rows(named=True)]  # fmt: skip
    s = seasons["receiver"].filter(c("position").is_in(["WR", "TE", "RB"]) & (c("floor") >= 40))
    games = B.own_games(data, B.main_teams(data, "offense"), "offense").group_by(B.KEY).len()
    s = s.join(games.filter(c("len") >= 6), on=B.KEY)
    nxt = s.select("gsis_id", (c("season") - 1).alias("season"), new_team="team",
                   n_target_share="target_share", n_adot="adot")  # fmt: skip
    p = s.join(nxt, on=B.KEY)
    for stat in ("target_share", "adot"):
        # F1's depth of target is receivers only; its target share takes running backs too
        q = p if stat == "target_share" else p.filter(c("position").is_in(["WR", "TE"]))
        mv, st = q.filter(c("team") != c("new_team")), q.filter(c("team") == c("new_team"))
        rows.append({"how": "these definitions, F1's rules", "stat": stat, "movers": mv.height,
                     "movers_r": _corr(mv[stat].to_numpy(), mv[f"n_{stat}"].to_numpy()),
                     "stayers_r": _corr(st[stat].to_numpy(), st[f"n_{stat}"].to_numpy())})  # fmt: skip
    return pl.DataFrame(rows)


def main() -> None:
    pl.Config.set_tbl_rows(60)
    pl.Config.set_tbl_cols(12)
    pl.Config.set_float_precision(3)
    data = B.load()
    seasons = B.build_all(data)
    for name, frame in (("known", run_known(seasons, data)), ("shuffled", run_shuffled(seasons)),
                        ("planted", run_planted(seasons))):  # fmt: skip
        frame.write_csv(HERE / f"checks_{name}.csv", float_precision=4)
        print(f"\n== {name}")
        print(frame)


if __name__ == "__main__":
    main()
