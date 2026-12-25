"""The checks before the real numbers (RULES_H347_H350.md): planted, shuffled and known-number.
No weight or correlation of the four tests is computed on real outcomes.

Run from pcf/ like links_build.py. Writes checks_planted.csv, checks_shuffled.csv and
checks_known.csv beside itself.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

import links_build as L
import links_stats as S

import analyze as A  # picks/analyze.py
import build as P  # picks/build.py

HERE = Path(__file__).resolve().parent
SIMS = 1000
SHUFFLES = 500
SIZES = (0.0, 0.10, 0.20)
PLAYER_PART = 0.2  # of the made-up error's variance, shared by one player's rows

# The made-up weights of everything that isn't tested (fixed here; near what the earlier test
# showed for how stats repeat), and the tested terms as a function of the planted size d.
MODELS = {
    "H347": {"y_cush": lambda d: {"a_cush": 0.2, "b_cush": 0.2 + d},
             "y_sep": lambda d: {"a_sep": 0.2, "b_sep": 0.2}},
    "H348": {"y_big": lambda d: {"x_big": 0.25, "x_press": 0.15, "x_near": d, "x_far": 0.0}},
    "H349": {"y_rprr": lambda d: {"x_rprr": 0.6, "x_share": d}},
    "H350": {"y_sack": lambda d: {"x_sack": 0.2, "x_hit": d}},
}  # fmt: skip
# H348's two parts are also planted each on their own, so each part's power is its own
ALONE = {
    "other tackles add": lambda d: {"x_big": 0.25, "x_press": 0.15, "x_other": d},
    "near over far": lambda d: {"x_big": 0.25, "x_press": 0.15, "x_near": 0.05 + d, "x_far": 0.05},
}


def standardised(f: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    z = S.zscore(f.select(cols).to_numpy().astype(float))
    return f.with_columns([pl.Series(k, z[:, i]) for i, k in enumerate(cols)])


def noise(fit: S.Fitter, rng: np.random.Generator, n_outcomes: int, rho: float) -> np.ndarray:
    """rows × outcomes × SIMS unit-variance errors, correlated `rho` across outcomes and partly
    shared by one player's rows."""
    players, rows = fit.m.shape
    chol = np.linalg.cholesky(np.array([[1, rho], [rho, 1]])[:n_outcomes, :n_outcomes])
    shared = rng.standard_normal((players, n_outcomes, SIMS))
    own = rng.standard_normal((rows, n_outcomes, SIMS))
    mixed = np.sqrt(PLAYER_PART) * np.einsum("pn,pos->nos", fit.m, shared, optimize=True)
    return np.einsum("oq,nqs->nos", chol, mixed + np.sqrt(1 - PLAYER_PART) * own, optimize=True)


def made_up(f: pl.DataFrame, weights: dict[str, float], error: np.ndarray) -> np.ndarray:
    """rows × SIMS outcomes with variance 1: the weights on the real standardised predictors,
    plus error for the rest."""
    x = S.zscore(f.select(list(weights)).to_numpy().astype(float))
    signal = x @ np.array(list(weights.values()))
    left = 1 - signal.var(ddof=1)
    assert left > 0, "the planted weights explain more than everything"
    return signal[:, None] + np.sqrt(left) * error


class Solver:
    """A fit's bootstrap with the predictors held: only the outcome changes between sims."""

    def __init__(self, fit: S.Fitter, f: S.Fit):
        d = S.design(fit.f, f.x)
        xx = S.cross(fit.m, d, d)
        self.point = np.linalg.solve(xx.sum(0), d.T)[1:]  # k × rows
        inv = np.linalg.inv(np.tensordot(fit.w, xx, 1))[:, 1:, :]  # draws × k × (k+1)
        c = np.array([f.read.get(k, 0.0) for k in f.x])
        self.point = c @ self.point  # rows
        by_player = np.einsum("pn,nj->pjn", fit.m, d, optimize=True)  # players × (k+1) × rows
        wx = np.tensordot(fit.w, by_player, 1)  # draws × (k+1) × rows
        self.boot = np.einsum("k,bkj,bjn->bn", c, inv, wx, optimize=True)  # draws × rows

    def __call__(self, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """y: rows × sims (variance 1 by design; each sim is standardised as the real one is)."""
        z = S.zscore(y)
        return self.point @ z, self.boot @ z


def planted(rows: dict) -> pl.DataFrame:
    out = []
    for hunch, (key, parts) in S.TESTS.items():
        f = rows[key]
        fit = S.Fitter(f)
        outcomes = MODELS[hunch]
        rho = float(np.corrcoef(f["a_cush"], f["a_sep"])[0, 1]) if hunch == "H347" else 0.0
        solve = {fx.y + "|" + "+".join(fx.x): Solver(fit, fx) for p in parts.values() for _, fx in p}
        for size in SIZES:
            # the same errors at every size
            error = noise(fit, np.random.default_rng([A.SEED, int(hunch[1:])]), len(outcomes), rho)
            y = {name: made_up(f, w(size), error[:, i]) for i, (name, w) in enumerate(outcomes.items())}
            runs = [(part, fits, y, "planted") for part, fits in parts.items()]
            if hunch == "H348":
                alone = [(part, fits, {"y_big": made_up(f, ALONE[part](size), error[:, 0])}, "planted alone")
                         for part, fits in parts.items()]  # fmt: skip
                runs += alone
            held = {}
            for part, fits, ys, how in runs:
                point, boot = 0.0, 0.0
                for sign, fx in fits:
                    p, b = solve[fx.y + "|" + "+".join(fx.x)](ys[fx.y])
                    point, boot = point + sign * p, boot + sign * b
                lo, hi = np.percentile(boot, [5, 95], axis=0)
                if how == "planted":
                    held[part] = lo > 0
                found = float((lo > 0).mean())
                out.append({"test": hunch, "part": part, "how": how, "size": size, "held": found,
                            "below_zero": float((hi < 0).mean()), "top_under_005": float((hi < S.FAIL_TOP).mean()),
                            "mean_estimate": float(point.mean())})  # fmt: skip
            both = np.logical_and.reduce(list(held.values()))
            out.append({"test": hunch, "part": "whole hunch", "how": "planted", "size": size,
                        "held": float(both.mean()), "below_zero": None, "top_under_005": None,
                        "mean_estimate": None})  # fmt: skip
    return pl.DataFrame(out, infer_schema_length=None)


def derange(cells: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """For each row, another row of its cell (never itself); itself where the cell has one row."""
    take = np.arange(len(cells))
    for cell in np.unique(cells):
        g = np.flatnonzero(cells == cell)
        if len(g) > 1:
            ring = rng.permutation(g)
            take[ring] = np.roll(ring, 1)
    return take


SWAPS = {
    "H347": [(S.CUSH, "a_cush"), (S.CUSH, "b_cush"), (S.SEP, "a_sep"), (S.SEP, "b_sep")],
    "H348": [(S.OTHER, "x_other"), (S.NEAR_FAR, "x_near"), (S.NEAR_FAR, "x_far")],
    "H349": [(S.SHARE, "x_share")],
    "H350": [(S.HIT, "x_hit")],
}


def shuffled(rows: dict) -> pl.DataFrame:
    """The tested column swapped among players of the same position and season."""
    out = []
    for hunch, (key, _) in S.TESTS.items():
        f = rows[key]
        # a mover's teammates and new number belong to his new position and season
        cells = f.select(pl.struct("group", "season").rank("dense")).to_series().to_numpy()
        for fx, col in SWAPS[hunch]:
            d = S.design(f, fx.x)
            y = S.zscore(f[fx.y].to_numpy().astype(float))
            at = fx.x.index(col) + 1
            rng = np.random.default_rng([A.SEED, int(hunch[1:]), at])
            got = []
            for _ in range(SHUFFLES):
                s = d.copy()
                s[:, at] = d[derange(cells, rng), at]
                got.append(np.linalg.lstsq(s, y, rcond=None)[0][at])
            out.append({"test": hunch, "outcome": fx.y, "swapped": col, "pairs": f.height,
                        "mean_weight": float(np.mean(got)), "w_5th": float(np.percentile(got, 5)),
                        "w_95th": float(np.percentile(got, 95))})  # fmt: skip
    return pl.DataFrame(out)


def known(data: dict) -> pl.DataFrame:
    """The mover correlations of the earlier test, by its own code: cushion 0.11, tackles 0.41."""
    seasons = P.build_all(data)
    out = []
    for kind, stats, stat, logged in (("receiver", P.RECEIVER_STATS, "cushion", 0.11),
                                      ("rusher", P.RUSHER_STATS, "tackles", 0.41)):  # fmt: skip
        mv, _, _ = A.samples(P.pairs(seasons[kind], kind, stats), stats)
        x, y, player = A.arrays(mv, [stat])
        r = A.corr(A.sums(x, y, player, np.unique(player)).sum(0))[0]
        out.append({"stat": stat, "logged": logged, "now": float(r),
                    "movers": P.both(mv, stat).height})  # fmt: skip
    return pl.DataFrame(out)


def main() -> None:
    pl.Config.set_tbl_rows(80)
    pl.Config.set_tbl_cols(12)
    pl.Config.set_tbl_width_chars(200)
    pl.Config.set_fmt_str_lengths(40)
    pl.Config.set_float_precision(3)
    data = L.load()
    rows = L.build_all(data)
    for name, make in (("known", lambda: known(data)), ("shuffled", lambda: shuffled(rows)),
                       ("planted", lambda: planted(rows))):  # fmt: skip
        frame = make()
        frame.write_csv(HERE / f"checks_{name}.csv", float_precision=4)
        print(f"\n== {name}")
        print(frame)


if __name__ == "__main__":
    main()
