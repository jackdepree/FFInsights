"""The crew effect: a stadium's lean on a column in a season, and its walk-forward estimates.

**Observed** (`observed`): for each home team, its offense's home-minus-road rate and its
defense's, each season's league rate taken out (home and road apart); their mean is the stadium's
lean, so the home team's own scheme cancels (the second look's design). Shared buildings average
their tenants.

**Estimated for season y** from seasons before y only:
- rung 3 (`last_three`): the mean of the stadium's last three seasons, times k / (k + 1);
- rung 4 (`shrinkage`): a state-space model. The stadium's lean drifts a little each season, is
  seen with sampling noise plus extra noise, resets when a season lands far outside what was
  expected (a crew change), and drifts more after a league-wide recorder break. Its variances
  and the reset limit are chosen on the stadiums' histories before y by their likelihood.
"""

from __future__ import annotations

import itertools

import numpy as np
import polars as pl

c = pl.col
K_SEASONS = 3
TAU = (0.25, 0.5, 0.8, 1.0)  # the lean's spread, as shares of the observed leans' variance
DRIFT = (0.0, 0.03, 0.1, 0.3)  # a season's drift, same unit
EXTRA = (0.0, 0.15, 0.4)  # noise beyond play sampling, same unit
RESET = (2.0, 2.5, 3.0, np.inf)  # a season this many sd from expected is a new crew
AFTER_BREAK = (0.0, 0.25, 1.0)  # extra drift in a league-wide break season
MIN_HISTORY = 20  # fewer observed stadium-seasons: the default parameters
DEFAULT = (0.8, 0.03, 0.15, np.inf, 0.0)
BREAK_SDS = 2.0  # a league rate change this many sd of the earlier changes is a break


def observed(cells: pl.DataFrame) -> pl.DataFrame:
    """One row per column, home team and season: `C` (the lean), `var` (its sampling variance),
    `d_off`, `d_def` and the team's main stadium."""
    d = cells.filter(~c("neutral"))
    parts = []
    for role, col in (("off", "posteam"), ("def", "defteam")):
        a = d.with_columns(team=c(col), at_home=c(col) == c("home_team"))
        a = a.group_by("column", "team", "season", "at_home").agg(
            s=c("s").sum(), n=c("n").sum(), ss=c("ss").sum()
        )
        a = a.with_columns(r=c("s") / c("n"))
        a = a.with_columns(
            v=((c("ss") / c("n") - c("r") ** 2).clip(0) / c("n")),
            r=c("r") - c("r").mean().over("column", "season", "at_home"),
        )
        home = a.filter(c("at_home")).select("column", "team", "season", rh="r", vh="v")
        road = a.filter(~c("at_home")).select("column", "team", "season", rr="r", vr="v")
        parts.append(
            home.join(road, on=["column", "team", "season"]).select(
                "column", "team", "season",
                (c("rh") - c("rr")).alias(f"d_{role}"), (c("vh") + c("vr")).alias(f"v_{role}"),
            )
        )  # fmt: skip
    t = parts[0].join(parts[1], on=["column", "team", "season"])
    stad = (
        d.filter(c("posteam") == c("home_team"))
        .group_by(team="home_team", season="season")
        .agg(stadium_id=c("stadium_id").mode().sort().first())
    )
    return (
        t.join(stad, on=["team", "season"])
        .with_columns(C=(c("d_off") + c("d_def")) / 2, var=(c("v_off") + c("v_def")) / 4)
        .select("column", "team", "season", "stadium_id", "d_off", "d_def", "C", "var")
        .sort("column", "season", "team")
    )


def by_stadium(obs: pl.DataFrame) -> pl.DataFrame:
    """One row per column, stadium and season (shared buildings average their tenants)."""
    return (
        obs.group_by("column", "stadium_id", "season")
        .agg(C=c("C").mean(), var=c("var").sum() / pl.len() ** 2)
        .sort("column", "stadium_id", "season")
    )


def league_breaks(cells: pl.DataFrame) -> dict[str, set[int]]:
    """Per column, seasons whose league rate jumped, judged on the changes up to that season."""
    rates = (
        cells.filter(~c("neutral"))
        .group_by("column", "season")
        .agg(r=c("s").sum() / c("n").sum())
        .sort("column", "season")
    )
    out: dict[str, set[int]] = {}
    for (name,), g in rates.group_by("column"):
        seasons, r = g["season"].to_list(), g["r"].to_numpy()
        ch = np.diff(r)
        out[name] = {
            seasons[i + 1] for i in range(3, len(ch)) if abs(ch[i]) > BREAK_SDS * np.std(ch[:i])
        }
    return out


def last_three(hist: pl.DataFrame, season: int) -> pl.DataFrame:
    """Rung 3 for `season`: stadium_id, e, var (of the estimate)."""
    h = hist.filter(c("season") < season, c("season") >= season - K_SEASONS)
    g = h.group_by("stadium_id").agg(m=c("C").mean(), k=pl.len(), v=c("var").mean())
    return g.select(
        "stadium_id",
        e=c("m") * c("k") / (c("k") + 1),
        var=c("v") / c("k") * (c("k") / (c("k") + 1)) ** 2,
    ).sort("stadium_id")


def _filter(histories: list, params: np.ndarray, breaks: set[int], v0: float):
    """Run every stadium's history under every parameter row at once. Returns the summed log
    likelihood per row and each stadium's final (mean, variance, last season)."""
    tau2, q, s2 = (params[:, i] * v0 for i in range(3))
    limit, qb = params[:, 3], params[:, 4] * v0
    ll = np.zeros(len(params))
    last: dict[str, tuple] = {}
    for stadium, rows in histories:
        m = np.zeros(len(params))
        P = tau2.copy()
        prev = None
        for season, obs, var in rows:
            if prev is not None:
                P = P + q * (season - prev) + (qb if season in breaks else 0.0)
            r = var + s2
            S = P + r
            v = obs - m
            if prev is not None:
                new = np.abs(v) > limit * np.sqrt(S)
                m = np.where(new, 0.0, m)
                P = np.where(new, tau2, P)
                S = P + r
                v = obs - m
            ll += -0.5 * (np.log(2 * np.pi * S) + v**2 / S)
            gain = P / S
            m = m + gain * v
            P = P * (1 - gain)
            prev = season
        last[stadium] = (m, P, prev)
    return ll, last


def _histories(hist: pl.DataFrame) -> list:
    out = []
    for (stadium,), g in hist.sort("stadium_id", "season").group_by(
        ["stadium_id"], maintain_order=True
    ):
        out.append((stadium, list(g.select("season", "C", "var").iter_rows())))
    return out


def shrinkage(hist: pl.DataFrame, season: int, breaks: set[int]) -> tuple[pl.DataFrame, tuple]:
    """Rung 4 for `season` from the column's stadium-seasons before it: (stadium_id, e, var) and
    the parameters chosen. A stadium with no history isn't listed (its effect is 0)."""
    h = hist.filter(c("season") < season)
    empty = pl.DataFrame(schema={"stadium_id": pl.String, "e": pl.Float64, "var": pl.Float64})
    if not h.height:
        return empty, DEFAULT
    v0 = max(float((h["C"] ** 2).mean()), 1e-12)
    known = {b for b in breaks if b < season}
    histories = _histories(h)
    if h.height >= MIN_HISTORY:
        grid = np.array(list(itertools.product(TAU, DRIFT, EXTRA, RESET, AFTER_BREAK)))
        ll, _ = _filter(histories, grid, known, v0)
        best = grid[int(np.argmax(ll))]
    else:
        best = np.array(DEFAULT)
    _, last = _filter(histories, best[None, :], known, v0)
    rows = [
        {
            "stadium_id": s,
            "e": float(m[0]),
            "var": float(P[0] + best[1] * v0 * (season - prev)),
        }
        for s, (m, P, prev) in sorted(last.items())
    ]
    return pl.DataFrame(rows), tuple(float(x) for x in best)


def walk(
    cells: pl.DataFrame, names: list[str], seasons: list[int], rungs: tuple[int, ...] = (3, 4)
) -> pl.DataFrame:
    """Walk-forward crew effects: column, rung, season, stadium_id, e, var. Season y's rows use
    cells from seasons before y only."""
    obs = observed(cells.filter(c("column").is_in(names)))
    st = by_stadium(obs)
    out = []
    for name in names:
        h = st.filter(c("column") == name)
        for y in seasons:
            early = cells.filter(c("column") == name, c("season") < y)
            if not early.height:
                continue
            for rung in rungs:
                if rung == 3:
                    e = last_three(h, y)
                else:
                    e, _ = shrinkage(h, y, league_breaks(early).get(name, set()))
                if e.height:
                    out.append(
                        e.with_columns(
                            column=pl.lit(name), rung=pl.lit(rung), season=pl.lit(y, pl.Int32)
                        )
                    )
    return pl.concat(out).select("column", "rung", "season", "stadium_id", "e", "var")
