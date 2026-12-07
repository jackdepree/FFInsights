"""player-opportunity's second round, rest of season (decision 0077).

For every rostered running back, receiver and tight end at each Saturday run: his targets and
carries per team game over the rest of that regular season, unconditional (a game he misses counts
0). The ladder: R0 his last-8 counts × his share of games played; R1 participation's
`snap_share_rest` × his pulled share per snap × the team's last-8 volume; R2 R1 with the team's
Saturday volume forecast; R3 R2 reconciled to the team's forecast (I149).

Everything here reads the first round's rows (`build.rows`): states strictly before the game.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.config import get_config

c = pl.col
KEYS = B.KEYS
REST_RUN = "2de0578db3d7464db2607b0ded902481"  # participation lasso_rest (registry history_runs)
MIN_LEFT = 4  # a rest of season needs at least this many team games left
SKILL = ("targets", "carries")
TEAM_COL = {"targets": "team_targets", "carries": "team_carries"}


def rest_snap() -> pl.DataFrame:
    """Participation's saved rest-of-season snap share per game (rule e), latest as_of per row,
    2016-2024 (the vault's rows dropped)."""
    p = get_config().zone("outputs") / "participation" / "lasso_rest" / REST_RUN / "history.parquet"
    h = pl.read_parquet(p).filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= F.LAST)
    h = h.sort("as_of").unique(KEYS, keep="last")
    return h.select(*KEYS, rest_as_of="as_of", rest_train_end="train_end", rest_snap=c("mean"))


def with_rest(
    d: pl.DataFrame,
    t: pl.DataFrame,
    rest: pl.DataFrame | None = None,
    schedule: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """The rows with the rest-of-season outcomes (per team game, from the player's own later
    rows of the same season, any team) and participation's rest-of-season forecast. A live run
    passes its own forecasts in `rest` and the whole `schedule` (its frame stops at the games
    due, and the games left are counted from this)."""
    d = d.sort("gsis_id", "season", "gw")
    left = (
        (t if schedule is None else schedule)
        .sort("team", "season", "gw")
        .select("game_id", "team", n_rem=pl.int_range(pl.len(), 0, -1).over("team", "season"))
    )
    d = d.join(left, on=["game_id", "team"], how="left")
    sums = {
        f"ros_{k}": c(k).reverse().cum_sum().reverse().over("gsis_id", "season") for k in ("targets", "carries", "snap_share")
    }
    d = d.with_columns(**sums).with_columns(
        (c(f"ros_{k}") / c("n_rem")).alias(f"ros_{k}") for k in ("targets", "carries", "snap_share")
    )
    d = d.with_columns(ros_opps=c("ros_targets") + c("ros_carries"), ros_ok=c("n_rem") >= MIN_LEFT)
    d = d.join(rest_snap() if rest is None else rest, on=KEYS, how="left")
    return d.with_columns(
        rest_snap_f=c("rest_snap").fill_null(c("snap_r8") * c("p_si")),
        r0_frac=c("p_si"),
    )


def prep(alpha: float, team: str):
    """A walk's `prepare` for rung 1/2: the pulled share per snap, times the rest-of-season snap
    forecast and the team's volume; one raw product per target."""
    pull = B.prep_pull(alpha)
    tt, tc = (f"team_targets{team}", f"team_carries{team}")

    def prepare(part: pl.DataFrame, s: int) -> pl.DataFrame:
        p = pull(part, s)
        return p.with_columns(
            raw_targets=c("rest_snap_f") * c("tps") * c(tt),
            raw_carries=c("rest_snap_f") * c("cps") * c(tc),
        )

    return prepare


def rung(d: pl.DataFrame, level: int, picks: dict, test: Sequence[int], train_from: int = 2016,
         team: str = "_r", shuffle_seed: int | None = None) -> pl.DataFrame:  # fmt: skip
    """One rung's walk-forward ROS forecasts (per team game, unconditional): `targets_pred`,
    `carries_pred`, `opps_pred` for every row of the test seasons. Level 0 is the counts."""
    out = None
    for y in SKILL:
        a = picks[y]
        if level == 0:
            def prepare(part, s, y=y):
                return part.with_columns(raw=c(f"{y}_r8") * c("r0_frac"))
        else:
            base = prep(a, team)

            def prepare(part, s, y=y, base=base):
                p = base(part, s)
                if shuffle_seed is not None:
                    p = M.shuffle_within(p, [f"raw_{y}"], ["gw", "pos"], shuffle_seed)
                return p.with_columns(raw=c(f"raw_{y}"))

        w = M.walk(d, f"ros_{y}", ["raw", "nohist"], test, train_from, prepare=prepare,
                   train_where=c("ros_ok"))  # fmt: skip
        w = w.select(*KEYS, c("pred").alias(f"{y}_pred"))
        out = w if out is None else out.join(w, on=KEYS)
    return out.with_columns(opps_pred=c("targets_pred") + c("carries_pred"))


# ---------------------------------------------------------------- I149: players add up to the team
def var_params(y: np.ndarray, m: np.ndarray) -> tuple[float, float]:
    """(a, b) in Var(error) = a m + b m^2 by least squares on squared errors, both floored at 0."""
    X = np.column_stack([m, m**2])
    coef = np.linalg.lstsq(X, (y - m) ** 2, rcond=None)[0]
    return float(max(coef[0], 1e-6)), float(max(coef[1], 0.0))


def skill_share(d: pl.DataFrame, seasons: Sequence[int]) -> dict[str, float]:
    """The share of a team's targets (carries) that goes to rostered RB, WR and TE, from games of
    `seasons` (the training seasons)."""
    g = d.filter(c("season").is_in(list(seasons)))
    out = {}
    for y in SKILL:
        team = g.group_by("game_id", "team").agg(s=c(y).sum(), t=c(TEAM_COL[y]).first())
        out[y] = float(team["s"].sum() / max(team["t"].sum(), 1.0))
    return out


def reconcile(pred: pl.DataFrame, d: pl.DataFrame, team_total: dict[str, pl.Expr], kappa: dict[str, float],
              weights: dict[str, tuple[float, float]], mode: str = "mint") -> pl.DataFrame:  # fmt: skip
    """Players' forecasts made to sum to the team's: per (game, team), `targets_pred` (`carries_pred`)
    moved so the rostered RB, WR and TE add to kappa × the team's forecast.
    - `mint`: the gap is shared out in proportion to each forecast's error variance (the MinT
      rule with a diagonal covariance), floored at 0;
    - `prop`: every forecast scaled by the same factor.
    `team_total[y]` is an expression over the rows' team columns; `weights[y]` = (a, b)."""
    j = pred.join(d.select(*KEYS, "team", "pos"), on=KEYS)
    tt = d.select(*KEYS, **{y: team_total[y] for y in SKILL})
    j = j.join(tt.rename({y: f"_T_{y}" for y in SKILL}), on=KEYS)
    for y in SKILL:
        m = c(f"{y}_pred")
        if mode == "mint":
            a, b = weights[y]
            w = a * m + b * m * m + 1e-9
            gap = kappa[y] * c(f"_T_{y}") - m.sum().over("game_id", "team")
            new = m + w / w.sum().over("game_id", "team") * gap
        else:
            scale = kappa[y] * c(f"_T_{y}") / pl.when(m.sum().over("game_id", "team") > 0).then(
                m.sum().over("game_id", "team")).otherwise(1.0)
            new = m * scale
        j = j.with_columns(new.clip(lower_bound=0.0).alias(f"{y}_rec"))
    return j.with_columns(
        opps_rec=c("targets_rec") + c("carries_rec"),
    ).select(*KEYS, "targets_rec", "carries_rec", "opps_rec")


def reconcile_walk(d: pl.DataFrame, pred: pl.DataFrame, test: Sequence[int], team_col: str,
                   mode: str = "mint", train_from: int = 2016) -> pl.DataFrame:  # fmt: skip
    """Reconcile `pred` (a walk's forecasts) season by season, kappa and the variance weights fit
    on earlier seasons only."""
    out = []
    for s in test:
        part = pred.join(d.select(*KEYS, "season"), on=KEYS).filter(c("season") == s)
        tr = pred.join(d.select(*KEYS, "season", "ros_ok", *[f"ros_{y}" for y in SKILL]), on=KEYS)
        tr = tr.filter((c("season") < s) & c("ros_ok"))
        kappa = skill_share(d, range(train_from, s))
        weights = {}
        for y in SKILL:
            weights[y] = var_params(tr[f"ros_{y}"].to_numpy(), tr[f"{y}_pred"].to_numpy()) if tr.height else (1.0, 0.0)
        totals = {y: c(f"team_{y}{team_col}") for y in SKILL}
        out.append(reconcile(part.drop("season"), d, totals, kappa, weights, mode))
    return pl.concat(out)


def gain_table(pred_a: pl.DataFrame, pred_b: pl.DataFrame, d: pl.DataFrame, rows: pl.Expr, col: str,
               truth: str, seed: int) -> tuple[float, float, float, dict[int, float]]:  # fmt: skip
    """Share of b's squared error that a removes on `rows`, a 90% interval (team-seasons resampled)
    and the gain per season. `col` names the forecast column in both frames."""
    j = pred_a.select(*KEYS, a=c(col)).join(pred_b.select(*KEYS, b=c(col)), on=KEYS)
    j = j.join(d.select(*KEYS, "season", "team_season", "ros_ok", truth, "pos", "gw"), on=KEYS)
    j = j.filter(rows).drop_nulls(["a", "b", truth])
    ea = ((j["a"] - j[truth]) ** 2).to_numpy()
    eb = ((j["b"] - j[truth]) ** 2).to_numpy()
    g, lo, hi = M.gain(ea, eb, j["team_season"].to_numpy(), get_config().seed)
    return g, lo, hi, M.by_season(ea, eb, j["season"].to_numpy())


# ---------------------------------------------------------------- ranges
def range_walk(d: pl.DataFrame, pred: pl.DataFrame, col: str, truth: str, test: Sequence[int],
               train_from: int = 2016) -> pl.DataFrame:  # fmt: skip
    """80% ranges for a per-game average: the residual (truth - m) / sqrt(m + 0.25) has its
    10th, 50th and 90th percentiles taken per position and left-of-season bucket (13+, 8-12, 4-7
    games left) on earlier seasons' rows; q = m + sqrt(m + 0.25) * z, floored at 0."""
    j = pred.select(*KEYS, m=c(col)).join(
        d.select(*KEYS, "season", "pos", "n_rem", "ros_ok", truth), on=KEYS
    ).with_columns(
        bucket=pl.when(c("n_rem") >= 13).then(0).when(c("n_rem") >= 8).then(1).otherwise(2),
        z=(c(truth) - c("m")) / (c("m") + 0.25).sqrt(),
    )
    out = []
    for s in test:
        tr = j.filter((c("season") < s) & (c("season") >= train_from) & c("ros_ok"))
        qs = tr.group_by("pos", "bucket").agg(
            z10=c("z").quantile(0.1), z50=c("z").quantile(0.5), z90=c("z").quantile(0.9)
        )
        e = j.filter(c("season") == s).join(qs, on=["pos", "bucket"], how="left")
        sc = (c("m") + 0.25).sqrt()
        out.append(e.with_columns(
            q10=(c("m") + sc * c("z10")).clip(lower_bound=0.0),
            q50=(c("m") + sc * c("z50")).clip(lower_bound=0.0),
            q90=(c("m") + sc * c("z90")).clip(lower_bound=0.0),
        ).select(*KEYS, "pos", "season", "m", "q10", "q50", "q90", truth))
    return pl.concat(out)


def bye_flags(t: pl.DataFrame) -> pl.DataFrame:
    """Per team-game: whether the team's bye has passed (`bye_past`) or is still ahead
    (`bye_ahead`) in its season, from the schedule (known in advance)."""
    x = t.sort("team", "season", "gw").select("game_id", "team", "season", "week").with_columns(
        gap=c("week") - c("week").shift(1).over("team", "season")
    )
    bye = x.filter(c("gap") >= 2).select("team", "season", bye_after=c("week") - 1)
    x = x.join(bye, on=["team", "season"], how="left")
    return x.select(
        "game_id", "team",
        bye_past=(c("week") > c("bye_after")).fill_null(False).cast(pl.Float64),
        bye_ahead=(c("week") <= c("bye_after")).fill_null(False).cast(pl.Float64),
    )  # fmt: skip


__all__ = [
    "bye_flags", "range_walk",
    "MIN_LEFT", "gain_table", "prep", "reconcile", "reconcile_walk", "rest_snap", "rung",
    "skill_share", "var_params", "with_rest",
]  # fmt: skip
