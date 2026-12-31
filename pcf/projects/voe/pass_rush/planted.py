"""RULES.md's planted checks, run before the real tests. No real outcome is compared with a rating.
`python .../planted.py > .../planted.txt` (D's planted check is in causal.py)."""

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
REPS, BOOT = 200, 500
PAIRS = [("v4", "plain"), ("plain", "press"), ("press", "press_n"), ("press_n", "press_n_hold")]
ADD = [0.0, 0.02, 0.05, 0.10]
GAINS = [0.0, 0.01, 0.02, 0.04]


def std(v: np.ndarray, w: np.ndarray) -> np.ndarray:
    v = v - np.average(v, weights=w)
    return v / np.sqrt(np.average(v**2, weights=w))


def rate_power(x: pl.DataFrame, r0: float, weight: str | None, label: str) -> None:
    """A, B, G: an outcome with corr(base, y) = r0 and corr(other, y) = r0 + d."""
    w = x[weight].to_numpy().astype(float) if weight else np.ones(x.height)
    W = np.vstack([w, core.draws(x["team1"].to_numpy(), BOOT) * w])
    rng = np.random.default_rng(3)
    print(f"\n{label}: {x.height} rows; base correlation planted at {r0}")
    for base, other in PAIRS:
        a, b = std(x[f"z_{base}"].to_numpy(), w), std(x[f"z_{other}"].to_numpy(), w)
        rho = float(np.average(a * b, weights=w))
        rest = std(b - rho * a, w)
        out = [f"{other} over {base} (ratings agree {rho:.3f})"]
        for d in ADD:
            beta = (r0 + d - rho * r0) / np.sqrt(1 - rho**2)
            left = 1 - r0**2 - beta**2
            if left <= 0:
                out.append(f"+{d:.2f} not possible")
                continue
            hit = 0
            for _ in range(REPS):
                y = r0 * a + beta * rest + np.sqrt(left) * rng.standard_normal(len(a))
                diff = core.corr(W, b, y) - core.corr(W, a, y)
                hit += np.quantile(diff[1:], 0.05) > 0
            out.append(f"+{d:.2f} found {hit / REPS:.0%}")
        print("  " + " | ".join(out))


def check_v4(vals: pl.DataFrame) -> None:
    saved = pl.read_parquet(core.DATA / "outputs/voe/58c3a11cf3ff476eafdaf7abafe5bfc7/history.parquet").filter(c("job") == "rush")
    j = saved.join(vals, on=["gsis_id", "season"], how="full", coalesce=True)
    gap = (j["value"] - j["v"]).abs()
    print(f"v4 against the saved run's rush values: {j.height} rows, missing one side {gap.null_count()}, largest gap {gap.max():.2e}")


def team_power(rat: dict) -> None:
    """C: last season's fit plus reshuffled leftovers plus a part only `other` holds."""
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    on = V.on_with_plays(p, D.load()["on_field"])
    info = V.player_info(on)
    run = V.value(V.rate_xn(on, info, V.run_d_credit(p), "run", True), V.K["run_d"]).select("gsis_id", "season", "v")
    tr = rct.team_rates(p)
    tabs = {n: rct.table(tr, rct.sums_of(on, {"rush": v.select("gsis_id", "season", "v"), "run_d": run}), "defense") for n, v in rat.items()}
    print("\nC: next season's team defense, made-up team rates; size = the planted part's share of last season's error")
    for base, other in PAIRS:
        a, b = tabs[base], tabs[other]
        assert a["team"].equals(b["team"]) and a["season"].equals(b["season"])
        last = np.column_stack([np.ones(a.height), a["last"].to_numpy()])
        rate = a["rate"].to_numpy()
        fit = last @ np.linalg.lstsq(last, rate, rcond=None)[0]
        res = rate - fit
        X = np.column_stack([last, a["rush"].to_numpy(), a["run_d"].to_numpy()])
        s = b["rush"].to_numpy()
        s = s - X @ np.linalg.lstsq(X, s, rcond=None)[0]
        s /= s.std()
        rng = np.random.default_rng(5)
        out = [f"{other} over {base}"]
        for g in GAINS:
            k = res.std() * np.sqrt(g / (1 - g))
            hit, got = 0, []
            for i in range(REPS // 2):
                y = pl.Series("rate", fit + rng.permutation(res) + k * s)
                G = []
                for tab in (a, b):
                    d = tab.with_columns(y)
                    se0, se1, keys, ss = [], [], [], []
                    for t in rct.TEST:
                        tr_, te = d.filter(c("season") < t), d.filter(c("season") == t)
                        truth = te["rate"].to_numpy()
                        se0.append((truth - rct._fit_predict("ols", tr_, te, ["last"])) ** 2)
                        se1.append((truth - rct._fit_predict("ols", tr_, te, ["last", "rush", "run_d"])) ** 2)
                        keys.append(te["team"].to_numpy())
                        ss.append(te["season"].to_numpy())
                    G.append(rct.Gain(0, 0, 0, {}, *(np.concatenate(z) for z in (se0, se1, keys, ss))))
                point, lo, _ = rct.versus(G[1], G[0], seed=i)
                hit += lo > 0
                got.append(point)
            out.append(f"+{100 * g:.0f} pt: found {hit / (REPS // 2):.0%} (middle reading {100 * np.median(got):+.1f})")
        print("  " + " | ".join(out))


def main() -> None:
    g = core.games()
    rat = core.ratings(g)
    check_v4(rat["v4"])
    x = core.pairs(g, rat)
    mv = x.filter(c("mover"))
    print(f"\nversions' rating correlations (movers):\n{mv.select([f'z_{v}' for v in core.VERSIONS]).corr()}")
    rate_power(mv, 0.40, None, "A: movers, own rates")
    rate_power(core.team_rows(mv), 0.20, "w", "B: movers, his team on against off")
    rate_power(core.game_rows(mv, g), 0.15, "snaps", "G: movers, game to game")
    team_power(rat)


if __name__ == "__main__":
    main()
