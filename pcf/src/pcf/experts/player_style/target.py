"""The no-noise target and the ladder's rungs 1, 3 and 4 (decision 0093, calls 1 and 6-8).

**Target** (approved by the CEO, 2026-12-08): a player's next-season yards in the crude yardstick's
units, each season's and group's average out: receiving yards a dropback (WR, TE), scrimmage yards a
snap (RB), EPA a dropback (QB). Both seasons over the group's volume bar. **Baseline:** his own
last-season value, roles-archetypes' role table (t0-t5) and its coordinates (z0-z5), in one ridge.

**Walk:** for the test season T, a ridge per group on the pairs whose next season is before T, scored
on the pairs whose next season is T (movers and stayers apart). Targets are scaled by the group's
standard deviation so the groups pool.

**Designs** (every one is the baseline's columns plus something):
- `base`: the baseline;
- `raw`: plus last season's raw centred rates of the portable cells (rung 1);
- `shr`: plus the shrunk centred rates (rung 3);
- `ctrl`, `struct`: the role coordinates refit without and with the table as extra coordinates
  (rung 4; `struct` replaces z0-z5 by the refit's, `ctrl` is the same refit without the table).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import polars as pl
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from pcf.experts.player_style.measures import FIRST_PART, TARGET

c = pl.col
GROUPS = ["WR", "TE", "RB", "QB"]
TCOLS = ["t0_snap_share", "t1_tgt_per_pass", "t2_car_per_run", "t3_adot", "t4_adj_run", "t5_adj_p11"]
ZCOLS = [f"z{i}" for i in range(6)]
ALPHAS = np.logspace(-2, 4, 25)


def roles_rows(history: pl.DataFrame) -> pl.DataFrame:
    """roles-archetypes' offensive history, one row per player-season (most snaps)."""
    h = history.filter(c("side") == "offense").sort(["gsis_id", "season", "snaps"], descending=[False, False, True])
    h = h.unique(["gsis_id", "season"], keep="first", maintain_order=True)
    return h.select("gsis_id", c("season").cast(pl.Int32), *TCOLS, *ZCOLS)


def target_pairs(s: pl.DataFrame, roles: pl.DataFrame) -> pl.DataFrame:
    """One row per player-season pair for WR, TE, RB, QB: own value `eff_c`, next season's `y`
    (centred by season and group), `moved`, and the role table and coordinates."""
    parts = []
    for grp, (num, den, bcol, floor) in TARGET.items():
        a = s.filter((c("group") == grp) & (c("season") >= FIRST_PART) & (c(bcol) >= floor) & (c(den) > 0))
        a = a.select("gsis_id", "season", "team", "group", eff=c(num) / c(den), w=c(den))
        a = a.with_columns(eff_c=c("eff") - c("eff").mean().over("season"))
        nx = a.select("gsis_id", season=c("season") - 1, y=c("eff_c"), team_n=c("team"), w_n="w")
        parts.append(a.join(nx, on=["gsis_id", "season"]))
    p = pl.concat(parts).with_columns(moved=(c("team") != c("team_n")).fill_null(False))
    # roles-archetypes has no quarterbacks: a QB's baseline is his own last season alone (its columns are 0)
    p = p.join(roles, on=["gsis_id", "season"], how="left").filter((c("group") == "QB") | c("t0_snap_share").is_not_null())
    return p.with_columns(*[c(k).fill_null(0.0) for k in (*TCOLS, *ZCOLS)]).with_columns(y_t=c("season") + 1)


def table_block(p: pl.DataFrame, tbl: pl.DataFrame, cells: Sequence[tuple[str, str]], grp: str, value: str) -> np.ndarray:
    """The pairs' table columns for `grp` (`value`: shrunk_c or rate_c), NaN where the player has no row
    (`walk` zeroes them, and drops a column that fewer than half the training rows have)."""
    ms = [m for m, g in cells if g == grp]
    if not ms:
        return np.zeros((p.height, 0))
    t = tbl.filter((c("group") == grp) & c("measure").is_in(ms)).pivot(on="measure", index=["gsis_id", "season"], values=value)
    for m in ms:
        if m not in t.columns:
            t = t.with_columns(pl.lit(None, pl.Float64).alias(m))
    j = p.select("gsis_id", "season").join(t, on=["gsis_id", "season"], how="left")
    return j.select([c(m).cast(pl.Float64) for m in ms]).to_numpy()


def fit_predict(xtr: np.ndarray, ytr: np.ndarray, xte: np.ndarray) -> np.ndarray:
    model = make_pipeline(StandardScaler(), RidgeCV(alphas=ALPHAS)).fit(xtr, ytr)
    return model.predict(xte)


def permutation(seasons: np.ndarray, seed: int) -> np.ndarray:
    """Row order that shuffles within each season (the table's rows permuted among the group's players)."""
    rng = np.random.default_rng(seed)
    order = np.arange(len(seasons))
    for s in np.unique(seasons):
        idx = np.flatnonzero(seasons == s)
        order[idx] = idx[rng.permutation(len(idx))]
    return order


def walk(p: pl.DataFrame, designs: dict[str, Callable[[str], np.ndarray]], tests: Sequence[int]) -> pl.DataFrame:
    """Predictions of every design for the pairs whose next season is in `tests`: gsis_id, group, y_t,
    moved, y (scaled), one column per design. `designs[name](grp)` gives that group's full design
    matrix aligned to the rows of `p` filtered to the group (in order)."""
    out = []
    for grp in GROUPS:
        pg = p.filter(c("group") == grp)
        mats = {k: f(grp) for k, f in designs.items()}
        yt = pg["y_t"].to_numpy()
        y = pg["y"].to_numpy()
        sd = float(np.std(y[yt <= max(tests)]))
        for T in tests:
            tr, te = np.flatnonzero(yt < T), np.flatnonzero(yt == T)
            if len(tr) < 40 or len(te) == 0:
                continue
            row = {"gsis_id": pg["gsis_id"].to_numpy()[te], "group": grp, "y_t": T, "moved": pg["moved"].to_numpy()[te], "y": y[te] / sd}
            for k, X in mats.items():
                keep = np.isnan(X[tr]).mean(0) <= 0.5  # a cell the training rows mostly lack is left out of the test season's fit
                Xk = np.nan_to_num(X[:, keep])
                row[k] = fit_predict(Xk[tr], y[tr] / sd, Xk[te])
            out.append(pl.DataFrame(row))
    return pl.concat(out)


def gains(pred: pl.DataFrame, model: str, base: str = "base", draws: int = 1000, seed: int = 0) -> dict:
    """The share of squared error removed by `model` and by `base`, their difference in points and the
    90% interval of the difference (resampling players)."""
    y, a, b = pred["y"].to_numpy(), pred[base].to_numpy(), pred[model].to_numpy()
    pid = pred["gsis_id"].to_numpy()

    def g(idx):
        s0 = np.sum(y[idx] ** 2)
        return 100 * (np.sum((y[idx] - a[idx]) ** 2) - np.sum((y[idx] - b[idx]) ** 2)) / s0, 100 * (1 - np.sum((y[idx] - a[idx]) ** 2) / s0), 100 * (1 - np.sum((y[idx] - b[idx]) ** 2) / s0)

    allidx = np.arange(len(y))
    d, sa, sb = g(allidx)
    u, inv = np.unique(pid, return_inverse=True)
    rng = np.random.default_rng(seed)
    ds = []
    for _ in range(draws):
        w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
        ds.append(g(np.repeat(allidx, w))[0])
    lo, hi = np.quantile(ds, [0.05, 0.95])
    return {"n": len(y), "gain": d, "lo": float(lo), "hi": float(hi), "share_base": sa, "share_model": sb}
