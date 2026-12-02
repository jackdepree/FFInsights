"""The yardstick (crude-forecaster brief): what an expert, a hunch's input or an idea's input adds
to the crude forecast of yards, in one unit across all of them.

- **Added alone** (method A): the share of the crude forecast's held-out squared error removed
  when it's the only thing added.
- **Fair share** (method C): its average held-out gain over every order the members could have
  been added in (a Shapley share). The shares add up to the gain from all of them together.
- Intervals are 90%, resampling whole weeks (VALIDATION.md §4), on the same rows for both sides.

    board = load_board("receiving")              # the crude forecast's walk-forward, cached
    table = yardstick(board)                     # every finished expert, both methods
    row = score_input(board, frame, "my_idea")   # one new input: minutes, not hours

Every forecast here is a walk-forward refit by `pcf.validation.backtest.walk`, so an added input
is judged only on seasons its model never saw.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

from pcf.baselines.crude import features as F
from pcf.baselines.crude.model import Crude, variant, with_experts
from pcf.baselines.lasso import fit_lasso
from pcf.config import get_config
from pcf.core.log import get_logger
from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.validation import backtest
from pcf.validation.scores import mean_pinball

log = get_logger(__name__)
c = pl.col
DRAWS = 2000
LEVEL = 0.90
REFIT = "season"  # one fit per season, before week 1, as in the exploration (decision 0037)
# The member that must get nothing: a copy of one expert's columns shuffled within each week.
SHUFFLED = "shuffled"
FIRST_HALF = (2019, 2020, 2021)  # the halves of the scored seasons (the brief's failure test)
TRAIN_ONLY = (2016, 2017, 2018)  # seasons in every fold's training: each left out once (noise)


@dataclass
class Board:
    """One target and horizon: the crude forecaster's features (with every expert's columns) and
    outcomes for every step, and the forecasts made so far, by what was added."""

    base: type[Crude]
    features: pl.DataFrame
    outcomes: pl.DataFrame
    steps: list
    test: list[int]
    preds: dict[tuple, pl.DataFrame] = field(default_factory=dict)

    @property
    def keys(self) -> list[str]:
        return self.base.keys()

    def members(self) -> dict[str, tuple[tuple[str, ...], tuple[str, ...]]]:
        """Each finished expert as (groups added, extra columns), plus the shuffled copy."""
        out = {g: ((g,), ()) for g in self.base.expert_groups()}
        return out | {SHUFFLED: ((), tuple(shuffled_columns(self.base)))}

    def forecast(
        self,
        added: Sequence[str] = (),
        extra: Sequence[str] = (),
        seed: int | None = None,
        drop_season: int | None = None,
        feats: pl.DataFrame | None = None,
        keep: Sequence[str] | None = None,
    ) -> pl.DataFrame:
        """The walk-forward forecasts with these groups and columns added (cached): keys, step,
        mean, q10, q50, q90 and y. `drop_season` leaves one training season out (fitting noise);
        `keep` uses only these crude inputs."""
        key = (self.base.variant, tuple(sorted(added)), tuple(extra), seed, drop_season,
               feats is not None, tuple(keep) if keep is not None else None)  # fmt: skip
        if feats is None and key in self.preds:
            return self.preds[key]
        keep = tuple(keep) if keep is not None else None
        expert = with_experts(self.base, tuple(sorted(added)), seed, tuple(extra), keep=keep)()
        transform = None
        if drop_season is not None:
            transform = _dropper(drop_season)
        out = backtest.walk(
            expert, self.features if feats is None else feats, self.outcomes, self.steps,
            self.test, REFIT, train_transform=transform,
        ).join(self.outcomes.select(*self.keys, "y"), on=self.keys, how="inner")  # fmt: skip
        out = out.with_columns(season=c("step").replace_strict(self._seasons()))
        if feats is None:
            self.preds[key] = out
        return out

    def _seasons(self) -> dict[int, int]:
        return {s.index: s.season for s in self.steps}


def _dropper(season: int) -> Callable[[pl.DataFrame], pl.DataFrame]:
    return lambda pool: pool.filter(c("step_season") != season)


def shuffled_columns(base: type[Crude]) -> list[str]:
    """The shuffled copy's columns: participation's for players, Elo's for teams."""
    groups = base.expert_groups()
    source = "participation" if "participation" in groups else "elo"
    return [f"shuffled_{col}" for col in groups[source]]


def _shuffled_values(feats: pl.DataFrame, cols: Sequence[str], seed: int) -> np.ndarray:
    """These columns' values with whole rows moved to other rows of the same week (the columns
    move together, so they keep their relation to each other and lose their link to the row)."""
    order = feats.select("step").with_columns(
        row=pl.int_range(pl.len()), r=pl.int_range(pl.len()).shuffle(seed=seed).over("step")
    )
    # the row at each position takes the values of another row of the same week
    perm = order.sort("step", "row")["row"].to_numpy()
    shuffled_rows = order.sort("step", "r")["row"].to_numpy()
    source = feats.select(cols).to_numpy()
    values = np.empty_like(source)
    values[perm] = source[shuffled_rows]
    return values


def shuffle_within_weeks(feats: pl.DataFrame, cols: Sequence[str], seed: int) -> pl.DataFrame:
    """The features with these columns shuffled together within each week, in place: a copy of
    an input that keeps its spread and loses its link to the rows (the permutation null, R7)."""
    values = _shuffled_values(feats, cols, seed)
    return feats.with_columns(pl.Series(col, values[:, i]) for i, col in enumerate(cols))


def with_shuffled(feats: pl.DataFrame, base: type[Crude], seed: int) -> pl.DataFrame:
    """The features plus the shuffled copy: one expert's columns, shuffled together within each
    week, so they keep their spread and lose their link to the rows."""
    cols = [col.removeprefix("shuffled_") for col in shuffled_columns(base)]
    values = _shuffled_values(feats, cols, seed)
    return feats.with_columns(
        pl.Series(f"shuffled_{col}", values[:, i]) for i, col in enumerate(cols)
    )


# ---------------------------------------------------------------- building and caching a board
def board_path(target: str, horizon: str, rows: str = "participation") -> Path:
    """A board's folder; a board under another row rule (`ROW_RULES`) gets its own."""
    name = f"{target}_{horizon}" + ("" if rows == "participation" else f"_{rows}rows")
    return get_config().zone("outputs") / "crude-forecaster" / "boards" / name


def build_board(
    target: str,
    horizon: str = "next",
    method: str = "lasso",
    gateway: Gateway | None = None,
    seasons: Sequence[int] = range(2019, 2025),
    save: bool = True,
    rows: str = "participation",
) -> Board:
    """The crude forecast's feature history through the gateway (every expert's columns
    included), its outcomes and the shuffled copy; saved so later scorers start in seconds.
    `rows` picks the row rule (`ROW_RULES`: participation's chance of a snap by default)."""
    base = variant(target, horizon, method, rows=rows)
    gateway = gateway or Gateway()
    first = base.first_train or get_config().seasons.first_train
    every = backtest.steps(gateway.calendar, base.cadence, range(first, max(seasons) + 1), base.run)
    test = [s.index for s in every if s.season in set(seasons)]
    feats = backtest.feature_history(base(), gateway, every)
    outcomes = backtest.targets(base(), gateway)
    feats = with_shuffled(feats, base, get_config().seed)
    if save:
        path = board_path(target, horizon, rows)
        path.mkdir(parents=True, exist_ok=True)
        feats.write_parquet(path / "features.parquet")
        outcomes.write_parquet(path / "outcomes.parquet")
    return Board(base, feats, outcomes, every, test)


def load_board(
    target: str,
    horizon: str = "next",
    method: str = "lasso",
    gateway: Gateway | None = None,
    rows: str = "participation",
) -> Board:
    """A saved board (built by `build_board`), with its steps rebuilt from the calendar."""
    base = variant(target, horizon, method, rows=rows)
    path = board_path(target, horizon, rows)
    feats = pl.read_parquet(path / "features.parquet")
    outcomes = pl.read_parquet(path / "outcomes.parquet")
    gateway = gateway or Gateway()
    seasons = sorted(feats["step_season"].unique().to_list())
    every = backtest.steps(gateway.calendar, base.cadence, range(seasons[0], seasons[-1] + 1),
                           base.run)  # fmt: skip
    test = [s.index for s in every if s.season >= 2019 and s.season <= 2024]
    return Board(base, feats, outcomes, every, test)


# ---------------------------------------------------------------- scoring
def _weekly(new: pl.DataFrame, base: pl.DataFrame, keys: list[str], rows: pl.DataFrame | None):
    """Per week: the squared errors and range scores of both forecasts on the rows both have."""
    a = new.select(*keys, "step", "season", "y", mean_a="mean", q10="q10", q50="q50", q90="q90")
    a = a.with_columns(range_a=mean_pinball())
    b = base.select(*keys, mean_b="mean", q10="q10", q50="q50", q90="q90", y="y")
    b = b.with_columns(range_b=mean_pinball()).drop("q10", "q50", "q90", "y")
    d = a.join(b, on=keys, how="inner")
    if rows is not None:
        d = d.join(rows, on=keys, how="semi")
    return (
        d.group_by("step", "season")
        .agg(
            se_a=((c("mean_a") - c("y")) ** 2).sum(),
            se_b=((c("mean_b") - c("y")) ** 2).sum(),
            rs_a=c("range_a").sum(),
            rs_b=c("range_b").sum(),
            n=pl.len(),
        )
        .sort("step")
    )


def _draws(n_blocks: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.multinomial(n_blocks, np.full(n_blocks, 1 / n_blocks), size=DRAWS)


def _interval(num: np.ndarray, den: np.ndarray, draws: np.ndarray) -> tuple[float, float, float]:
    """num.sum() / den.sum() with a 90% interval from resampled weeks."""
    boot = (draws @ num) / (draws @ den)
    lo, hi = np.quantile(boot, [(1 - LEVEL) / 2, (1 + LEVEL) / 2])
    return float(num.sum() / den.sum()), float(lo), float(hi)


@dataclass(frozen=True)
class Gain:
    """Share of the base forecast's squared error removed (positive is better), and the change
    in range score as a share of the base's (positive is better), each with its 90% interval."""

    share: float
    lo: float
    hi: float
    range_share: float
    range_lo: float
    range_hi: float
    rows: int
    weeks: int

    @property
    def verdict(self) -> str:
        """VALIDATION.md §5 on the range score: adds value, neutral, or adds noise."""
        if self.range_lo > 0:
            return "adds value"
        if self.range_hi < 0:
            return "adds noise"
        return "neutral"


def gain(
    new: pl.DataFrame,
    base: pl.DataFrame,
    keys: list[str],
    rows: pl.DataFrame | None = None,
    seed: int | None = None,
) -> Gain:
    """What `new` adds over `base`, paired on the same rows and resampled by whole weeks."""
    w = _weekly(new, base, keys, rows)
    draws = _draws(w.height, get_config().seed if seed is None else seed)
    se_a, se_b = w["se_a"].to_numpy(), w["se_b"].to_numpy()
    rs_a, rs_b = w["rs_a"].to_numpy(), w["rs_b"].to_numpy()
    share = _interval(se_b - se_a, se_b, draws)
    rng = _interval(rs_b - rs_a, rs_b, draws)
    return Gain(*share, *rng, int(w["n"].sum()), w.height)


def removed(pred: pl.DataFrame, rows: pl.DataFrame | None = None, keys=None) -> float:
    """Share of squared error around the scored rows' average that a forecast removes (the
    exploration's headline unit)."""
    d = pred if rows is None else pred.join(rows, on=keys, how="semi")
    y, m = d["y"].to_numpy(), d["mean"].to_numpy()
    return float(1 - ((m - y) ** 2).sum() / ((y - y.mean()) ** 2).sum())


def shapley(
    board: Board,
    members: Mapping[str, tuple[tuple[str, ...], tuple[str, ...]]] | None = None,
    rows: pl.DataFrame | None = None,
    steps: Sequence[int] | None = None,
    seed: int | None = None,
) -> pl.DataFrame:
    """Methods A and C for every member: added alone, and its fair share over every order, both
    as shares of the crude forecast's squared error, with 90% intervals. Also the all-members
    gain (the shares add up to it). `steps` limits the scoring to some weeks (the halves)."""
    members = dict(members or board.members())
    names = list(members)
    n = len(names)

    def pred(subset: frozenset) -> pl.DataFrame:
        added = tuple(g for m in sorted(subset) for g in members[m][0])
        extra = tuple(col for m in sorted(subset) for col in members[m][1])
        p = board.forecast(added, extra)
        return p if steps is None else p.filter(c("step").is_in(list(steps)))

    keys = board.keys
    crude = pred(frozenset())
    # squared error per week of every subset, on the same rows
    weekly = {}
    for r in range(n + 1):
        for combo in itertools.combinations(names, r):
            s = frozenset(combo)
            weekly[s] = _weekly(pred(s), crude, keys, rows)
        log.info("%s: subsets of size %d done", board.base.variant, r)
    base_se = weekly[frozenset()]["se_b"].to_numpy()
    draws = _draws(len(base_se), get_config().seed if seed is None else seed)
    out = []
    every = frozenset(names)
    total = _interval(base_se - weekly[every]["se_a"].to_numpy(), base_se, draws)
    for i in names:
        diff = np.zeros_like(base_se)
        for r in range(n):
            for combo in itertools.combinations([x for x in names if x != i], r):
                w = math.factorial(r) * math.factorial(n - r - 1) / math.factorial(n)
                s = frozenset(combo)
                diff += w * (weekly[s]["se_a"].to_numpy() - weekly[s | {i}]["se_a"].to_numpy())
        alone = gain(pred(frozenset({i})), crude, keys, rows, seed)
        share = _interval(diff, base_se, draws)
        out.append({
            "member": i, "alone": alone.share, "alone_lo": alone.lo, "alone_hi": alone.hi,
            "share": share[0], "share_lo": share[1], "share_hi": share[2],
            "range_alone": alone.range_share, "range_lo": alone.range_lo,
            "range_hi": alone.range_hi, "verdict": alone.verdict,
        })  # fmt: skip
    table = pl.DataFrame(out).with_columns(
        all_members=pl.lit(total[0]), all_lo=pl.lit(total[1]), all_hi=pl.lit(total[2]),
        rows=pl.lit(int(weekly[every]["n"].sum())),
    )  # fmt: skip
    return table


def noise(board: Board, members: Sequence[str] | None = None, seeds: Sequence[int] = (1, 2, 3),
          ) -> pl.DataFrame:  # fmt: skip
    """The yardstick's own fitting noise: each member's added-alone gain (and all of them) when
    the trees' seed changes and when one early training season is left out. Returns one row per
    member and refit."""
    mem = board.members()
    names = list(members or mem)
    refits: list[dict] = [{"seed": None, "drop": None}]
    if board.base.method in ("trees", "mix"):
        refits += [{"seed": s, "drop": None} for s in seeds]
    refits += [{"seed": None, "drop": s} for s in TRAIN_ONLY]
    out = []
    for rf in refits:
        crude = board.forecast(seed=rf["seed"], drop_season=rf["drop"])
        for name in [*names, "all"]:
            sel = names if name == "all" else [name]
            added = tuple(g for m in sel for g in mem[m][0])
            extra = tuple(col for m in sel for col in mem[m][1])
            p = board.forecast(added, extra, seed=rf["seed"], drop_season=rf["drop"])
            g = gain(p, crude, board.keys)
            out.append({"member": name, "seed": rf["seed"], "drop_season": rf["drop"],
                        "alone": g.share, "range_alone": g.range_share,
                        "crude_removes": removed(crude)})  # fmt: skip
    return pl.DataFrame(out)


# ---------------------------------------------------------------- one call for a new input
def history_columns(
    board: Board, key: str, version: int, columns: Mapping[str, str], gateway: Gateway | None = None
) -> pl.DataFrame:
    """A saved walk-forward history's columns lined up to the board's rows (rule e): each row
    takes the latest output made by its own moment (`as_of` ≤ the row's), and none made by a
    model trained after it (check 6). `columns`: history column → new name. `key` is a registry
    id or `<id>/<variant>`, pinned like any input (decision 0037)."""
    gateway = gateway or Gateway()
    view = gateway.view(END_OF_TIME, board.base.cadence, {key: version})
    hist = view.output(key)
    on = [k for k in board.keys if k in hist.columns]
    if "game_id" not in on:
        raise ValueError(f"{key}: a history needs game_id to line up with the board's rows")
    rows = board.features.select(*board.keys, "as_of", "team")
    if "team" in hist.columns and "team" not in on:
        on = [*on, "team"]
    h = hist.select(*on, "as_of", *columns).rename({"as_of": "h_as_of", **columns})
    joined = rows.join(h, on=on, how="left").filter(
        c("h_as_of").is_null() | (c("h_as_of") <= c("as_of"))
    )
    joined = joined.sort("h_as_of").unique(board.keys, keep="last")
    return joined.select(*board.keys, *columns.values())


LEAK_GAP = 0.05  # coverage on played and unplayed rows may differ by this much (I259)


def coverage_check(board: Board, frame: pl.DataFrame, played: pl.DataFrame) -> dict:
    """I259: an input whose missing rows are the games a player missed tells the board who
    played (player-opportunity's exploration: a frame made only for games played, median-filled
    elsewhere, looked like +2.6% on rushing and was a leak). Returns each column's share of
    non-missing values on board rows he played (`played`: keys) and on the rest, and `leak`:
    True when they differ by more than LEAK_GAP for any column."""
    cols = [col for col in frame.columns if col not in board.keys]
    rows = board.features.select(*board.keys).join(frame, on=board.keys, how="left")
    rows = rows.join(played.select(*board.keys).with_columns(_p=pl.lit(True)), on=board.keys,
                     how="left").with_columns(c("_p").fill_null(False))  # fmt: skip
    out: dict = {"leak": False, "columns": {}}
    for col in cols:
        have = c(col).is_not_null() & ~c(col).cast(pl.Float64, strict=False).is_nan().fill_null(False)
        a = rows.filter(c("_p")).select(have.mean()).item()
        b = rows.filter(~c("_p")).select(have.mean()).item()
        a, b = float(a or 0.0), float(b or 0.0)
        out["columns"][col] = (a, b)
        if abs(a - b) > LEAK_GAP:
            out["leak"] = True
    return out


def score_input(
    board: Board,
    frame: pl.DataFrame | None,
    name: str,
    fill: float | None = None,
    rows: pl.DataFrame | None = None,
    *,
    beside: Sequence[str] = (),
    existing: Sequence[str] = (),
    copies: int = 0,
    seed: int | None = None,
    played: pl.DataFrame | None = None,
    allow_leak: bool = False,
) -> dict:
    """The one-call scorer: what the new columns in `frame` (the board's keys plus the columns,
    made before each row's moment, e.g. by `history_columns`) add to the crude forecast.
    Missing values get the column's median, or `fill`. Returns the gain, its range score change,
    both 90% intervals and the no-noise verdict.

    - `beside`: expert groups in both forecasts (e.g. ``("participation",)``): the gain is then
      what the input adds beside them, not beside the crude inputs alone.
    - `existing`: columns already on the board to add as (part of) the input, e.g. one expert's
      column on its own; `frame` may then be None.
    - `copies`: that many copies of the input, shuffled together within each week and refit
      through the same walk (the permutation null, R7). The result then also gives the copies'
      largest gain (`copies_max`, to print beside every row: I69), `p`, and `counts`, the
      yardstick's rule: the 90% interval clears zero and the gain beats every copy.
    - `rows`: score only these rows (keys); every row is still fit.
    - `played`: the board rows the player played (keys, e.g. `played_rows()`). When given, the
      frame's coverage is compared on played and unplayed rows (I259, `coverage_check`), and an
      input that is missing mostly on the games he missed is refused unless `allow_leak`.
    """
    frame_cols = [] if frame is None else [col for col in frame.columns if col not in board.keys]
    check = None
    if played is not None and frame is not None:
        check = coverage_check(board, frame, played)
        if check["leak"] and not allow_leak:
            raise ValueError(
                f"score_input: {name}'s missing rows follow who played "
                f"(coverage played / not played: {check['columns']}); it would tell the board "
                "who played (I259)"
            )
    missing = set(existing) - set(board.features.columns)
    if missing:
        raise ValueError(f"score_input: columns {sorted(missing)} aren't on the board")
    if not frame_cols and not existing:
        raise ValueError("score_input: the frame has no columns besides the board's keys")
    clash = set(frame_cols) & set(board.features.columns)
    if clash:
        raise ValueError(f"score_input: columns {sorted(clash)} are already on the board")
    groups = board.base.expert_groups()
    unknown = set(beside) - set(groups)
    if unknown:
        raise ValueError(f"score_input: no expert group {sorted(unknown)}")
    doubled = {col for g in beside for col in groups[g]} & set(existing)
    if doubled:
        raise ValueError(f"score_input: {sorted(doubled)} are already in the groups beside it")
    feats = board.features
    if frame is not None:
        feats = feats.join(frame, on=board.keys, how="left").with_columns(
            c(col).fill_null(c(col).median() if fill is None else fill) for col in frame_cols
        )
    new_cols = [*existing, *frame_cols]
    added = tuple(sorted(beside))
    crude = board.forecast(added)
    new = board.forecast(added, extra=new_cols, feats=feats)
    g = gain(new, crude, board.keys, rows)
    out = {
        "input": name, "target": board.base.target_spec.name, "horizon": board.base.horizon,
        "method": board.base.method, "beside": "+".join(added) or "crude",
        "alone": g.share, "alone_lo": g.lo, "alone_hi": g.hi,
        "range_alone": g.range_share, "range_lo": g.range_lo, "range_hi": g.range_hi,
        "verdict": g.verdict, "rows": g.rows, "weeks": g.weeks,
        "made": datetime.now(UTC).date().isoformat(),
    }  # fmt: skip
    if check is not None:
        out["coverage"] = check["columns"]
        out["leak"] = check["leak"]
    if copies:
        first = (get_config().seed if seed is None else seed) + 1000
        null, null_range = [], []
        for k in range(1, copies + 1):
            shuffled = shuffle_within_weeks(feats, new_cols, seed=first + k)
            n = gain(board.forecast(added, extra=new_cols, feats=shuffled), crude, board.keys, rows)
            null.append(n.share)
            null_range.append(n.range_share)
        ns = np.sort(null)
        out |= {
            "copies": copies, "copies_max": float(ns[-1]),
            "copies_range_max": float(np.max(null_range)),
            "p": (1 + int((ns >= g.share).sum())) / (copies + 1),
            "counts": bool(g.lo > 0 and g.share > ns[-1]),
        }  # fmt: skip
    return out


# ---------------------------------------------------------------- the lasso's coefficients
def coefficients(
    board: Board,
    added: Sequence[str] = (),
    draws: int = 200,
    seed: int | None = None,
    extra: Sequence[str] = (),
) -> pl.DataFrame:
    """The lasso's coefficients, readable: the fit a forecast after the board's last season would
    use (every row, recency-weighted), each input's coefficient in the target's units per one
    unit of the input, with a 90% interval from refits on whole weeks resampled (the penalty
    held at the fit's), and the share of those refits that kept the input.

    Not t-tests or p-values: the lasso picks and shrinks its inputs on the same rows, so ordinary
    standard errors don't apply (an OLS refit on the kept inputs gives p-values that are too
    small). The resampled interval is the honest substitute, and still approximate: shrinkage
    pulls every coefficient toward zero (decision 0037)."""
    if board.base.method != "lasso":
        raise ValueError("coefficients: the board's rung must be the lasso")
    expert = with_experts(board.base, tuple(sorted(added)), extra=tuple(extra))()
    # every row, weighted as the walk weights them for the season after the board's last
    last = int(board.features["step_season"].max())
    train = (
        board.features.join(board.outcomes, on=board.keys, how="inner")
        .sort("as_of", *board.keys)
        .with_columns(weight=0.5 ** ((last + 1 - c("step_season")) / backtest.HALF_LIFE))
    )
    model = expert.fit(train)
    cols = expert.columns
    x = train.select(cols).to_numpy().astype(float)
    y = train["y"].to_numpy().astype(float)
    w = train["weight"].to_numpy().astype(float)
    alpha = model["alpha"]
    fit = model["lasso"]
    point = fit["coef"] / fit["sd"]
    steps = train["step"].to_numpy()
    blocks = [np.flatnonzero(steps == s) for s in np.unique(steps)]
    rng = np.random.default_rng(get_config().seed if seed is None else seed)
    boot = np.empty((draws, len(cols)))
    for i in range(draws):
        idx = np.concatenate([blocks[j] for j in rng.integers(0, len(blocks), len(blocks))])
        (m,) = fit_lasso(x[idx], y[idx], w[idx], [alpha])
        boot[i] = m["coef"] / m["sd"]
    lo, hi = np.quantile(boot, [(1 - LEVEL) / 2, (1 + LEVEL) / 2], axis=0)
    groups = {col: g for g, members in expert.expert_groups().items() for col in members}
    groups |= dict.fromkeys(extra, "extra")
    return pl.DataFrame({
        "input": cols,
        "group": [groups.get(col, "crude") for col in cols],
        "per_unit": point, "lo": lo, "hi": hi,
        "per_sd": fit["coef"],  # in the target's units per one standard deviation of the input
        "kept": (boot != 0).mean(axis=0),
        "alpha": alpha, "rows": len(y), "fit_through": last,
    }).sort(pl.col("per_sd").abs(), descending=True)  # fmt: skip


# ---------------------------------------------------------------- SHAP, the explanation
def shap_values(board: Board, added: Sequence[str], extra: Sequence[str] = ()) -> pl.DataFrame:
    """SHAP values on held-out rows (the explanation of where an input helps, never its test):
    each test season's model, fit only on earlier rows, explains that season's forecasts. One
    row per forecast row and input: keys, season, column, shap."""
    from pcf.baselines.crude import fitting

    expert = with_experts(board.base, tuple(sorted(added)), None, tuple(extra))()
    pool = board.features.join(board.outcomes, on=board.keys, how="inner")
    by_index = {s.index: s for s in board.steps}
    seasons = sorted({by_index[i].season for i in board.test})
    out = []
    for season in seasons:
        first = min(i for i in board.test if by_index[i].season == season)
        model, _ = backtest.fit_at(expert, pool, by_index[first].at, season)
        rows = board.features.filter(c("step_season") == season)
        x = rows.select(expert.columns).to_numpy().astype(float)
        contrib = fitting.contributions(model, x, expert.columns)
        frame = pl.DataFrame(contrib, schema=expert.columns).with_columns(rows.select(*board.keys))
        out.append(
            frame.unpivot(index=board.keys, variable_name="column", value_name="shap").with_columns(
                season=pl.lit(season)
            )
        )
    return pl.concat(out)


def group_of(board: Board) -> dict[str, str]:
    """Each input column's group: an expert's name, or `crude`."""
    out = {col: "crude" for col in board.base.crude_columns()}
    for g, cols in board.base.expert_groups().items():
        out |= dict.fromkeys(cols, g)
    return out | dict.fromkeys(shuffled_columns(board.base), SHUFFLED)


def played_rows(gateway: Gateway | None = None) -> pl.DataFrame:
    """The check row set (never the headline: a filter on the outcome): player-games where he took
    an offensive snap or recorded a stat. Keys gsis_id, game_id."""
    gateway = gateway or Gateway()
    pg = gateway.view(END_OF_TIME, "in_season", {"player_game": ("stats", "snaps")}).table(
        "player_game"
    )
    took = c("stats_known_at").is_not_null() | (c("offense_snaps").fill_null(0) > 0)
    return pg.filter(took).select("gsis_id", "game_id")


def allowed(history: pl.DataFrame, gateway: Gateway | None = None) -> pl.DataFrame:
    """Team yards allowed: the yards-gained forecast filed under the defense (the same number,
    seen from the other side; the exploration's F2). Keys game_id, team (the defense)."""
    gateway = gateway or Gateway()
    sched = gateway.view(END_OF_TIME, "in_season", {"team_game": ("schedule",)}).table("team_game")
    return (
        history.join(sched.select("game_id", "team", "opponent"), on=["game_id", "team"])
        .with_columns(team=c("opponent"), quantity=c("quantity").str.replace("gained", "allowed"))
        .drop("opponent")
    )


__all__ = [
    "F", "Board", "Gain", "allowed", "build_board", "coefficients", "coverage_check", "gain",
    "group_of",
    "history_columns",
    "load_board", "noise", "played_rows", "removed", "score_input", "shap_values", "shapley",
    "shuffle_within_weeks",
]  # fmt: skip
