"""The next game's shipped ranges and rookies' level (decision 0066, and N27's I340 and I342).

A negative binomial around each forecast, given he plays, mixed with a point at zero for the
chance he doesn't. Its dispersion is fit on earlier seasons' games played, per position; for
backs' carries and opportunities, per third of the forecast (I340: one dispersion a position held
about 72% of busy and idle backs' games in an 80% range).

Rookies (I342), OFF unless `lift=True` (the CEO, 2026-12-23, "rookies off": a tie on 2017-2018,
where rookies' carry ranges got worse; decision 0104): a rookie's unconditional forecast is moved by a least-squares correction of
its miss on his draft capital and position, fit on earlier seasons' rookies. The correction is
linear, so targets' and carries' corrections add up to the one for opportunities. His ranges are
those of the lifted mean; the forecast given he plays (`*_if`) is not moved.

The live run (`pcf.validation.adapters.player_opportunity`) and the saved history
(`run.save_history`) both make their rows here.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.data.gateway import END_OF_TIME

c = pl.col
POSITIONS = ("RB", "WR", "TE")
TARGETS = ("targets", "carries", "opps")
TIERED = ("carries", "opps")  # backs' only
TRAIN_FROM = 2016  # the first season the tiers and the rookie correction learn from
UNDRAFTED = 300  # an undrafted player's pick
MIN_PLAY = 0.05  # below this chance of a snap the range is 0 anyway: keeps the lifted mean finite
NAMES = ("mean", "q10", "q50", "q90")


def forecast_walk(
    d: pl.DataFrame, picks: dict[str, float], team: str, seasons: Sequence[int]
) -> pl.DataFrame:
    """The rung-1 forecasts (given he plays) of `seasons` from `TRAIN_FROM` on, each target at its
    recency weight in `picks`: what the dispersions and the correction are fit on."""
    parts = []
    for target in ("targets", "carries"):
        walks = [B.rung_preds(d, 1, picks[target], [TRAIN_FROM], 2014, team=team)]
        later = [s for s in seasons if s > TRAIN_FROM]
        if later:
            walks.append(B.rung_preds(d, 1, picks[target], later, TRAIN_FROM, team=team))
        parts.append(pl.concat(walks).select(*B.KEYS, f"{target}_pred"))
    both = parts[0].join(parts[1], on=B.KEYS)
    return both.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


def draft_numbers(seasons: Sequence[int], at=END_OF_TIME) -> pl.DataFrame:
    """gsis_id, draft_number (null: undrafted), from the rosters of `seasons` known `at`."""
    parts = []
    for s in seasons:
        view = F._season(s, at)
        parts.append(view.table("player_game", seasons=[s]).select("gsis_id", "draft_number"))
        parts[-1] = parts[-1].with_columns(c("draft_number").cast(pl.Float64, strict=False))
    every = pl.concat(parts)
    return every.group_by("gsis_id").agg(c("draft_number").drop_nulls().first())


def capital(pick: pl.Expr) -> pl.Expr:
    """1 for the first pick, 0 for the last or undrafted, on the log of the pick."""
    filled = pick.fill_null(UNDRAFTED).clip(1, UNDRAFTED).cast(pl.Float64)
    return 1 - filled.log() / np.log(UNDRAFTED)


def _design(rows: pl.DataFrame) -> np.ndarray:
    return (
        rows.select(
            capital(c("draft_number")),
            rb=(c("pos") == "RB").cast(pl.Float64),
            te=(c("pos") == "TE").cast(pl.Float64),
        )
        .to_numpy()
        .astype(float)
    )


def rookie_lift(train: pl.DataFrame, rows: pl.DataFrame, target: str) -> np.ndarray:
    """Each of `rows`' correction to the unconditional forecast of `target`: its miss on earlier
    rookies (`years_exp` 0) on their draft capital and position. 0 where no earlier rookie."""
    past = train.filter(c("years_exp") == 0)
    if past.is_empty() or rows.is_empty():
        return np.zeros(rows.height)
    miss = (past[target] - past[f"{target}_pred"] * past["p_use"]).to_numpy().astype(float)
    b = M.ols(_design(past), miss)
    return M.predict(b, _design(rows))


def dispersions(train: pl.DataFrame, rows: pl.DataFrame, target: str, tiered: bool) -> np.ndarray:
    """Each of `rows`' dispersion, from `train`'s games played (one position): one value, or one
    per third of the forecast given he plays."""
    if train.is_empty():
        return np.zeros(rows.height)
    y = train[target].to_numpy().astype(float)
    m = train[f"{target}_pred"].to_numpy()
    if not tiered:
        return np.full(rows.height, M.dispersion(y, m))
    cuts = np.quantile(m, [1 / 3, 2 / 3])
    tier, own = np.digitize(m, cuts), np.digitize(rows[f"{target}_pred"].to_numpy(), cuts)
    phi = np.array([M.dispersion(y[tier == k], m[tier == k]) for k in range(3)])
    return phi[own]


def quantiles(m: np.ndarray, phi: np.ndarray, p: np.ndarray | None) -> np.ndarray:
    """q10, q50 and q90 of each row's mixture."""
    out = np.zeros((len(m), len(M.QS)))
    for v in np.unique(phi):
        at = phi == v
        out[at] = M.quantiles(M.cdf(m[at], float(v), None if p is None else p[at]))
    return out


def forecast(
    target: str,
    train: pl.DataFrame,
    rows: pl.DataFrame,
    tiers: bool = True,
    lift: bool = False,
    by_position: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """`rows` (one test season) with `mean`, `q10`-`q90` (unconditional) and `mean_if`,
    `q10_if`-`q90_if` (given he plays), from `train` (earlier seasons' rows from `TRAIN_FROM`:
    pos, season, played, years_exp, draft_number, p_use, the outcome and `<target>_pred`). Rows
    want pos, years_exp, draft_number, p_use and `<target>_pred`. `tiers` and `lift` switch N27's
    two changes; the shipped forecast uses the first only. `by_position`: the rows the dispersions by position (all
    but backs' carries and opportunities) are fit on, when they differ from `train` (the build's
    fit them on a walk at one recency weight)."""
    out = []
    for pos in POSITIONS:
        part = rows.filter(c("pos") == pos)
        if part.is_empty():
            continue
        tiered = tiers and pos == "RB" and target in TIERED
        source = train if tiered or by_position is None else by_position
        past = source.filter((c("pos") == pos) & c("played"))
        if not tiered:  # as before N27: the build's walk starts at 2017
            later = past.filter(c("season") >= B.WALK[0])
            past = later if later.height else past
        phi = dispersions(past, part, target, tiered)
        m = part[f"{target}_pred"].to_numpy()
        p = part["p_use"].to_numpy().astype(float)
        mean, centre = m * p, m
        if lift:
            rookie = (part["years_exp"] == 0).fill_null(False).to_numpy()
            if rookie.any():
                corr = rookie_lift(train, part, target)
                lifted = np.maximum(mean + corr, 0.0)
                mean = np.where(rookie, lifted, mean)
                centre = np.where(rookie, lifted / np.maximum(p, MIN_PLAY), m)
        q, q_if = quantiles(centre, phi, p), quantiles(m, phi, None)
        out.append(
            part.with_columns(
                mean=pl.Series(mean),
                **{n: pl.Series(q[:, i]) for i, n in enumerate(NAMES[1:])},
                mean_if=pl.Series(m),
                **{f"{n}_if": pl.Series(q_if[:, i]) for i, n in enumerate(NAMES[1:])},
                phi=pl.Series(phi),
                centre=pl.Series(np.asarray(centre, float)),
            )
        )
    return pl.concat(out) if out else rows.clear()
