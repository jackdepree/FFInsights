"""What round three's scripts share (rules in ../BUILD_BETS3.md): the rows with the pies, and the
score: share of squared error removed, with intervals from 2,000 resamples of whole weeks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import pies as P

c = pl.col
HERE = Path(__file__).resolve().parent
TEST = list(range(2019, 2025))
ALL = list(range(2018, 2025))  # 2018: the earlier season, reported apart
TARGETS = ("targets", "carries", "opps")
DRAWS, SEED = 2000, 2026
NAMES = {"new": P.SHIPPED, "plain": P.PLAIN, "rank": P.beside(P.SHIPPED, P.RANK)}


def load() -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame, dict]:
    """The rows with the team volume and the columns; team-games; shipped forecasts; picks."""
    d, t = B.rows()
    dh = B.with_team_hat(d, t, list(range(2014, 2025)), line=False, suffix="_sat")
    d, base, picks = P.with_columns(dh, dh, list(B.WALK))
    return d, t, base, picks


def outcomes(d: pl.DataFrame) -> pl.DataFrame:
    return d.select(*B.KEYS, "season", "pos", "played", "gw", "targets", "carries", "opps")


def paired(a: pl.DataFrame, b: pl.DataFrame, y: pl.DataFrame) -> pl.DataFrame:
    """Games he played, with each target's squared error of a (`ea_*`) and b (`eb_*`)."""
    j = a.join(b, on=B.KEYS, suffix="_b").join(y.filter(c("played")), on=B.KEYS)
    return j.with_columns(
        *[((c(f"{t}_pred") - c(t)) ** 2).alias(f"ea_{t}") for t in TARGETS],
        *[((c(f"{t}_pred_b") - c(t)) ** 2).alias(f"eb_{t}") for t in TARGETS],
    )


def gain(j: pl.DataFrame, target: str) -> dict[str, float]:
    """The share of b's squared error a removes, with 98% and 90% intervals (weeks resampled)."""
    g = j.group_by("gw").agg(a=c(f"ea_{target}").sum(), b=c(f"eb_{target}").sum()).sort("gw")
    sa, sb = g["a"].to_numpy(), g["b"].to_numpy()
    rng = np.random.default_rng(SEED)
    w = rng.multinomial(len(sa), np.full(len(sa), 1 / len(sa)), size=DRAWS)
    boot = 1 - (w @ sa) / (w @ sb)
    q = np.quantile(boot, [0.01, 0.99, 0.05, 0.95])
    return {
        "gain": float(1 - sa.sum() / sb.sum()),
        "lo98": float(q[0]),
        "hi98": float(q[1]),
        "lo90": float(q[2]),
        "hi90": float(q[3]),
        "n": j.height,
    }


def show(g: dict[str, float]) -> str:
    return (
        f"{100 * g['gain']:+.2f}% (98% {100 * g['lo98']:+.2f} to {100 * g['hi98']:+.2f}; "
        f"90% {100 * g['lo90']:+.2f} to {100 * g['hi90']:+.2f})  n={g['n']:,}"
    )


class Report:
    def __init__(self, name: str):
        self.path = HERE / f"{name}.txt"
        self.lines: list[str] = []
        self.gains: list[dict] = []

    def __call__(self, s: str = "") -> None:
        print(s, flush=True)
        self.lines.append(s)

    def compare(self, label: str, j: pl.DataFrame, seasons=TEST) -> dict[str, dict]:
        """Prints a against b: pooled per target, per position (opps) and per season."""
        self(f"\n== {label}")
        test = j.filter(c("season").is_in(seasons))
        out = {}
        for t in TARGETS:
            out[t] = gain(test, t)
            self(f"  {t:8s} {show(out[t])}")
            for s in seasons:
                g = gain(test.filter(c("season") == s), t)
                out[f"{t}_{s}"] = g
                self.gains.append(
                    {"comparison": label, "target": t, "season": s, "gain_pct": 100 * g["gain"],
                     "pooled_pct": 100 * out[t]["gain"], "lo98_pct": 100 * g["lo98"],
                     "hi98_pct": 100 * g["hi98"]}
                )  # fmt: skip
            per = " ".join(f"{s}:{100 * out[f'{t}_{s}']['gain']:+.2f}" for s in seasons)
            self(f"           by season {per}")
        for pos in ("RB", "WR", "TE"):
            for t in TARGETS:
                out[f"{t}_{pos}"] = gain(test.filter(c("pos") == pos), t)
            self(
                f"  {pos}: targets {100 * out[f'targets_{pos}']['gain']:+.2f}%, carries "
                f"{100 * out[f'carries_{pos}']['gain']:+.2f}%, opps {show(out[f'opps_{pos}'])}"
            )
        return out

    def save(self) -> None:
        self.path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")
        if self.gains:
            pl.DataFrame(self.gains).write_csv(self.path.with_name(f"{self.path.stem}_seasons.csv"))
