# ruff: noqa: E501
"""war's board sizing (I831, SPOT_CHECK.md): one scale for every position, and the missed-games
test of it. A group's multiplier is how much a unit's next-game EPA a play moves per unit of that
group's lineup-weighted rating, fit on earlier seasons only and shrunk toward 1 where it's wide.
It sizes the board only: the shipped weekly forecast never reads it."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.experts.war import board as B
from pcf.experts.war import project as P
from pcf.experts.war import ratings as R
from pcf.experts.war.data import GROUPS

c = pl.col
HITS = "hits"
TERMS = {
    "o": [g for g in GROUPS if g in R.TOUCH or g == "OL"],
    "d": [*[g for g in GROUPS if g in ("DL", "LB", "DB")], HITS],
}
STARTER = 0.6  # a regular: this share of the unit's plays over the 3 games before


def unit_columns(
    units: pl.DataFrame, weights: pl.DataFrame, rates: pl.DataFrame, pos
) -> pl.DataFrame:
    """The unit-games with each group's lineup-weighted rating (`m_<group>`) beside P820."""
    r = rates.join(pos, on=["pid", "season"], how="left")
    for g in GROUPS:
        units = P.add(units, P.project(weights, r.filter(c("grp") == g), "g", f"m_{g}"))
    return units.with_columns(c("P820").alias(f"m_{HITS}"))


# ---------------------------------------------------------------- the multipliers
def multipliers(units: pl.DataFrame, through: int, draws: int = 500, seed: int = 1) -> pl.DataFrame:
    """(term, raw, se, m): fit on unit-games of seasons up to `through`, each side on its own, the
    standard error from resampled games, then shrunk toward 1 (BUILD_BETS.md)."""
    rows = []
    for side, terms in TERMS.items():
        d = units.filter((c("side") == side) & (c("season") <= through)).sort("game_id")
        X = np.column_stack([np.ones(d.height)] + [d[f"m_{t}"].to_numpy() for t in terms])
        y = d["uvg"].to_numpy()
        _, g = np.unique(d["game_id"].to_numpy(), return_inverse=True)
        XX = np.zeros((g.max() + 1, X.shape[1], X.shape[1]))
        Xy = np.zeros((g.max() + 1, X.shape[1]))
        np.add.at(XX, g, X[:, :, None] * X[:, None, :])
        np.add.at(Xy, g, X * y[:, None])
        rng = np.random.default_rng(seed)
        boot = []
        for _ in range(draws):
            i = rng.integers(0, len(XX), len(XX))
            boot.append(np.linalg.lstsq(XX[i].sum(0), Xy[i].sum(0), rcond=None)[0])
        raw = np.linalg.lstsq(XX.sum(0), Xy.sum(0), rcond=None)[0]
        se = np.std(boot, axis=0)
        rows += [
            {"term": t, "raw": float(raw[i + 1]), "se": float(se[i + 1])}
            for i, t in enumerate(terms)
        ]
    x = pl.DataFrame(rows)
    tau2 = max(0.0, float(((x["raw"] - 1) ** 2 - x["se"] ** 2).mean()))
    w = tau2 / (tau2 + c("se") ** 2)
    return x.with_columns(m=(1 + w * (c("raw") - 1)).clip(0, None), tau=pl.lit(tau2**0.5))


# ---------------------------------------------------------------- the board's values
def hit_values(ratings: pl.DataFrame, hits: pl.DataFrame) -> pl.DataFrame:
    """(pid, season, side, over): each rusher's hits-or-sacks a pass snap over his group's
    replacement (the plus-minus groups' rule)."""
    x = ratings.select("pid", "season", "side", "grp", "n").join(
        hits.select("pid", "season", "side", rate="x"), on=["pid", "season", "side"]
    )
    x = B.replacement(x.filter(c("grp").is_in(list(R.RUSHERS))))
    return x.select("pid", "season", "side", over=c("rate") - c("repl"))


def sized(ratings: pl.DataFrame, hits: pl.DataFrame, mults: pl.DataFrame) -> pl.DataFrame:
    """Each rating row with its per-play values and points: `v_before` (the board as it was),
    `v_forward` (sized by the multiplier, plus the hits), `season_points` (credit as it happened,
    plus the hits for DL and LB) and `forward_points`."""
    m = dict(mults.select("term", "m").rows())
    x = ratings.join(hit_values(ratings, hits), on=["pid", "season", "side"], how="left")
    x = x.with_columns(
        v_before=c("rate") - c("repl"),
        hit=c("over").fill_null(0) * m[HITS],
        mult=c("grp").replace_strict(m, default=None, return_dtype=pl.Float64),
    )
    x = x.with_columns(v_forward=c("mult") * c("v_before") + c("hit"))
    return x.with_columns(
        season_points=(c("v_before") + c("hit")) * c("n"), forward_points=c("v_forward") * c("n")
    ).drop("over")


# ---------------------------------------------------------------- the missed-games test
def absences(on: pl.DataFrame, plays: pl.DataFrame) -> pl.DataFrame:
    """One row per regular's missed game (pid, side, season, team, game_id, prior), with the game
    before (`prev_game`, `prev_sh`) for the fake-date placebo. Retrospective: participation."""
    weeks = plays.select("game_id", "week").unique()
    snaps = on.group_by("pid", "side", "season", "team", "game_id").agg(n=pl.len())
    games = pl.concat(
        [
            plays.group_by(c(team).alias("team"), "season", "game_id", "week")
            .agg(tp=pl.len())
            .with_columns(side=pl.lit(s))
            for s, team in (("o", "posteam"), ("d", "defteam"))
        ]
    )
    snaps = snaps.join(weeks, on="game_id")
    share = snaps.join(games, on=["team", "season", "game_id", "week", "side"]).select(
        "pid", "side", "season", "team", "week", sh=c("n") / c("tp")
    )
    who = share.select("pid", "side", "season", "team").unique()
    grid = games.join(who, on=["season", "team", "side"]).join(
        share, on=["pid", "side", "season", "team", "week"], how="left"
    )
    over = ["pid", "side", "season", "team"]
    grid = grid.with_columns(c("sh").fill_null(0)).sort(*over, "week")
    grid = grid.with_columns(
        prior=c("sh").shift(1).rolling_mean(3).over(over),
        prev_game=c("game_id").shift(1).over(over),
        prev_sh=c("sh").shift(1).over(over),
    )
    return grid.filter((c("prior") >= STARTER) & (c("sh") == 0) & (c("week") > 3)).select(
        "pid", "side", "season", "team", "game_id", "prior", "prev_game", "prev_sh"
    )


def _demeaned(units: pl.DataFrame, ab: pl.DataFrame, values: pl.DataFrame, fake: bool):
    """(predicted loss, unit's value) a unit-game, both less their team-season's mean. `values`:
    (pid, side, season, v), season = the season the value is used in."""
    a = ab
    if fake:
        a = a.filter(c("prev_sh") > 0).with_columns(game_id=c("prev_game"))
    a = a.join(values, on=["pid", "side", "season"])
    cost = a.group_by("season", "team", "game_id", "side").agg(cost=(c("v") * c("prior")).sum())
    g = units.filter(c("season").is_in(values["season"].unique().to_list()))
    g = g.select("season", "team", "game_id", "side", "uvg").join(
        cost, on=["season", "team", "game_id", "side"], how="left"
    )
    over = ["season", "team", "side"]
    g = g.with_columns(c("cost").fill_null(0)).sort("season", "team", "side", "game_id")
    g = g.with_columns(
        x=c("cost").mean().over(over) - c("cost"), y=c("uvg") - c("uvg").mean().over(over)
    )
    return g.select("game_id", "season", "team", "side", "x", "y")


def absence_slopes(
    units: pl.DataFrame,
    ab: pl.DataFrame,
    value_sets: dict[str, pl.DataFrame],
    draws: int = 1000,
    seed: int = 2,
) -> dict[str, dict]:
    """For each set of values: the slope of the unit's loss (against its season) on the predicted
    loss, real and with fake dates, with the same resampled games for every set."""
    frames = {}
    for name, v in value_sets.items():
        frames[name] = _demeaned(units, ab, v, False)
        frames[f"{name}|fake"] = _demeaned(units, ab, v, True)
    games = sorted(set(frames[next(iter(frames))]["game_id"].to_list()))
    ix = {g: i for i, g in enumerate(games)}
    sums = {}
    for name, d in frames.items():
        i = np.array([ix[g] for g in d["game_id"].to_list()])
        x, y = d["x"].to_numpy(), d["y"].to_numpy()
        s = np.zeros((len(games), 5))
        np.add.at(s, i, np.column_stack([np.ones(len(x)), x, y, x * x, x * y]))
        sums[name] = s

    def slope(t):
        n, sx, sy, sxx, sxy = t
        return (n * sxy - sx * sy) / (n * sxx - sx * sx)

    rng = np.random.default_rng(seed)
    picks = [rng.integers(0, len(games), len(games)) for _ in range(draws)]
    out = {}
    for name, s in sums.items():
        out[name] = {
            "slope": float(slope(s.sum(0))),
            "boot": np.array([slope(s[p].sum(0)) for p in picks]),
        }
    return out


def between_team(
    board: pl.DataFrame, group: str, col: str, shuffles: int = 500, seed: int = 3
) -> tuple[float, float]:
    """The share of a group's spread that lies between teams, and the 95th percentile of the same
    with teams shuffled."""
    d = board.filter(c("grp") == group).select("team", v=col)
    v, t = d["v"].to_numpy(), d["team"].to_numpy()
    _, i = np.unique(t, return_inverse=True)

    def share(x):
        means = np.bincount(i, x) / np.bincount(i)
        return float(np.sum((means[i] - x.mean()) ** 2) / np.sum((x - x.mean()) ** 2))

    rng = np.random.default_rng(seed)
    return share(v), float(np.quantile([share(rng.permutation(v)) for _ in range(shuffles)], 0.95))


def seasons_values(table: pl.DataFrame, col: str, seasons: Sequence[int]) -> pl.DataFrame:
    """(pid, side, season, v) from a sized table: season s - 1's value, used in s."""
    return (
        table.select("pid", "side", season=c("season") + 1, v=col)
        .filter(c("season").is_in(list(seasons)))
        .drop_nulls("v")
    )
