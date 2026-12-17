"""Step 2's read: schemes-v2 and td-expert, old inputs (nflverse's `xpass`) against new (`pcf_xpass`).

    python projects/expectation-audit/build/compare_td_schemes.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

from pcf.data.clean import standard  # noqa: E402
from pcf.data.sources.nflverse import scan  # noqa: E402

c = pl.col
PRED = Path("data/interim/expectation_audit/pred")


def boot(a: np.ndarray, b: np.ndarray, ids: np.ndarray, draws: int = 2000) -> str:
    """1 - sum(b)/sum(a) (above 0: b's loss is lower), resampling whole weeks or teams (VALIDATION 4)."""
    _, ix = np.unique(ids, return_inverse=True)
    a, b = np.bincount(ix, a), np.bincount(ix, b)
    pick = np.random.default_rng(0).integers(0, len(a), (draws, len(a)))
    lo, hi = np.quantile(1 - b[pick].sum(1) / a[pick].sum(1), [0.05, 0.95])
    return f"{1 - b.sum() / a.sum():+.3%} (90% {lo:+.3%} to {hi:+.3%})"


def schemes() -> None:
    p = scan("pbp", list(range(2016, 2025))).filter(
        ((c("pass") == 1) | (c("rush") == 1)) & c("posteam").is_not_null()
    ).select("game_id", "posteam", "pass").collect()  # fmt: skip
    raw = standard.standard_teams(p, "posteam").group_by("game_id", team="posteam").agg(
        raw=c("pass").mean()
    )
    for v in ("pass_oe_shrunk", "pass_oe_rung2"):
        got = {}
        for label in ("old", "new"):
            h = pl.read_parquet(PRED / f"schemes_{label}_{v}.parquet").with_columns(
                season=c("game_id").str.slice(0, 4).cast(pl.Int64)
            )
            h = h.sort("team", "season", "as_of").with_columns(
                own=(c("y").cum_sum().shift(1) / c("y").cum_count().shift(1))
                .over("team", "season").fill_null(0.0)
            )  # fmt: skip
            h = h.join(raw, on=["game_id", "team"], how="left")
            got[label] = h
            d = h.filter(c("y").is_not_null())
            err, base = ((d["y"] - d["mean"]) ** 2).to_numpy(), ((d["y"] - d["own"]) ** 2).to_numpy()
            zero = (d["y"] ** 2).to_numpy()
            ids = d["team"].to_numpy()
            inside = d.select(((c("y") >= c("q10")) & (c("y") <= c("q90"))).mean()).item()
            print(f"schemes {v} {label}: n {d.height}; over own season so far {boot(base, err, ids)}; "
                  f"over the league's usual {boot(zero, err, ids)}; q10-q90 holds {inside:.1%}")  # fmt: skip
        j = got["old"].join(got["new"], on=["game_id", "team"], suffix="_new", validate="1:1")
        j = j.filter(c("raw").is_not_null())
        y = j["raw"].to_numpy()
        fits = []
        for col in ("mean", "mean_new"):
            x = j[col].to_numpy()
            fits.append((y - np.polyval(np.polyfit(x, y, 1), x)) ** 2)
        r = [np.corrcoef(j[col].to_numpy(), y)[0, 1] for col in ("mean", "mean_new")]
        print(f"   next game's raw pass rate: r old {r[0]:.4f}, new {r[1]:.4f}; "
              f"new against old squared error {boot(fits[0], fits[1], j['team'].to_numpy())}; n {j.height}")  # fmt: skip


def td() -> None:
    for old in sorted(PRED.glob("td_old_*.parquet")):
        a = pl.read_parquet(old)
        b = pl.read_parquet(PRED / old.name.replace("td_old_", "td_new_"))
        keys = [k for k in ("gsis_id", "team", "game_id", "as_of", "quantity") if k in a.columns]
        j = a.join(b, on=keys, suffix="_new", validate="1:1")
        assert j.height == a.height == b.height
        d = j.filter(c("loss").is_not_null(), c("loss_new").is_not_null())
        assert np.allclose(d["y"].to_numpy(), d["y_new"].to_numpy())
        move = d.select((c("mean") - c("mean_new")).abs().mean()).item()
        print(f"{old.stem[7:]}: n {d.height}; new over old {boot(d['loss'].to_numpy(), d['loss_new'].to_numpy(), d['game_id'].str.slice(0, 7).to_numpy())}; "
              f"mean forecast move {move:.4f} of {d['mean'].mean():.3f}")  # fmt: skip


if __name__ == "__main__":
    schemes()
    td()
