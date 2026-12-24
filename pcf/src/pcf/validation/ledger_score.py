"""The ledger's scorecard (prediction-ledger brief, goal 5; VALIDATION.md §9, live vs backtest gap).

Each model's counted forecasts are scored once their outcomes are known: the main score (range
score for shares, log loss for chances), the readable one (average miss of the median, or Brier),
and range coverage. Then they're set against the model's own backtest:

- **The interval.** A live average over n weeks is noisier than a 9-season average, so it's set
  against what n weeks of the backtest give. We draw n whole weeks at random (with replacement)
  from the backtest's same week numbers, 2016-2024, 2,000 times, and take the middle 90% of those
  n-week averages. Whole weeks, because rows in one week share their surprises (compare.py does the
  same).
- **The flag.** After at least 4 live weeks, a model whose live score is worse than that interval's
  worse end is flagged for review (§9). A replay is scored the same way but never flags: it's not
  a record.

The backtests are pinned in `BACKTESTS`, so a new experiment run never changes the yardstick.

**Against the close** (live-experts brief, goal 3): `close_card` sets Elo's margin, total and
win chance, and environment's total, beside the closing line on the same games, in the measure of
Elo's own results (elo#F2): the average miss in points for margins and totals, log loss for win
chances. The close is nflverse's (the `game` table), known only at kickoff, so it's scored here,
not forecast.

**Runs missed** (live-experts round 2): `runs_card` sets the heartbeats against the schedule, so a
run that never happened, died or lost models is counted, not just absent.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import polars as pl

from pcf.baselines.market import LINES, MarketMargin, no_vig_home
from pcf.config import get_config
from pcf.core import heartbeat, ledger
from pcf.core.contract import find
from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.data.timeline.calendar import ET
from pcf.data.timeline.moments import RUNS
from pcf.validation import scores
from pcf.validation.adapters.truth import PIPELINES
from pcf.validation.backtest import targets, test_seasons
from pcf.validation.live import last_fetch

c = pl.col
MIN_WEEKS = 4  # VALIDATION.md §9
DRAWS = 2000
LEVEL = 0.90
# Each ledger model's backtest: the --refit season runs after the Thursday move (decision 0016).
BACKTESTS = {
    "participation/trees_week": "2abc96bcab5047f5b7d505416f538b0f",
    "participation/active": "1a5406548afa4be181c2e88b9fa3b987",
    "participation/lasso_h3": "f0da29878af8420a9266b12159974a17",
    "participation/lasso_rest": "2de0578db3d7464db2607b0ded902481",
    "participation/last_game": "f4bd4f92864b40ebb83d5e979c174ae4",
    # live-experts (2026-11-10): Elo's final runs (elo RESULTS, 2026-11-07; margin and win after
    # the seed-locked flag) and schemes-v2's 2016-2024 runs of its finals (RESULTS R11) and of the
    # season-to-date yardsticks.
    "elo/margin": "21082e26cec94ea1920081554197d201",
    "elo/total": "417b504c3ce84c748d0b541e4de3fcc4",
    "elo/win": "b811be4301f54f1491bfce1ef29e06d5",
    "elo/wins_next3": "90d57816ef164d3395dd5221ed385e87",
    "elo/wins_rest": "4cad4574dece445aab2aa8a24ca2ca16",
    "schemes-v2/pass_oe_rung2": "113ae2db33d9420e94bff28115903c70",
    "schemes-v2/shotgun_rung2": "dfa8be869d8141c2804a0fd1bd8bdc30",
    "schemes-v2/depth_rung2": "b3fb56d819f942b5a78148aa42864347",
    "schemes-v2/tempo_shrunk": "88ffef17f0334deeb8612daf9c3fa093",
    "schemes-v2/pass_oe_season": "dd60066c72b84035b373b5e0390f7524",
    "schemes-v2/shotgun_season": "5d02ab2e4bf24c5e9c24281d9d80fea9",
    "schemes-v2/depth_season": "c5668b5ba84548f6bc3409cd60b0f43a",
    "schemes-v2/tempo_season": "1a254c4d28664558a50e50f4e4566b4e",
    # pace (2026-11-11): the 12 finals' 2016-2024 runs (RESULTS R1, R2; plays_full rerun without
    # the never-visible line, the others' predictions equal to a run without it: R5) and the
    # season-to-date yardsticks (20 shuffled refits each). Decision 0028, call 9.
    "pace/plays_full": "dbdb566f93b34a97befed76c35debe2d",
    "pace/dropbacks_full": "d39f53b16f874b9ba3fb67d4c38d9853",
    "pace/runs_full": "252161d4d41c4a1595be839ef139d961",
    "pace/plays_neutral": "dc7b718140354f35a618c9ef161f70df",
    "pace/dropbacks_neutral": "151465b7f981459588031a88ff9ed848",
    "pace/runs_neutral": "cdb7590fc52643d286d1b1ec532639ac",
    "pace/pace_oe_shrunk": "fdbdc0e59fc44adabd927a917a787ade",
    "pace/proe_shrunk": "331e6a9ada5d4d26be2bccad4456c32b",
    "pace/proe_1st_shrunk": "6562ef306005483983c59428befe3682",
    "pace/proe_2nd_shrunk": "9d0879f994b64778aa58fc7a6739ab19",
    "pace/proe_3rd_shrunk": "abd4c79c707344cca89a93077c46295c",
    "pace/no_huddle_shrunk": "0ec004d4c76e4a78a1e29272704dd445",
    "pace/plays_season": "d320f02207f54a6b9b010410b33f57b7",
    "pace/dropbacks_season": "f554bcfdb8924971955a863aab398c12",
    "pace/runs_season": "84811799b2d34cde948b8eac10d25c71",
    "pace/pace_oe_season": "f38c764a1c094a8ca8b174a49cf71273",
    "pace/proe_season": "6392746209ef4ec486424d5837f8d4f2",
    "pace/proe_1st_season": "5dfbbc588b824f14a641bb988db438c1",
    "pace/proe_2nd_season": "f0434bfc70934b56ac78aaadd26f4714",
    "pace/proe_3rd_season": "451e205504eb49daa66ed12c65fee430",
    "pace/no_huddle_season": "ba5d1ceb861241009c80e8092d8742ef",
    # live-experts round 2: td-expert's shipped forecasts (decision 0043) and opportunity-quality's
    # (decision 0075; the two yards forecasts' history was saved with their features' run).
    "td-expert/skill_next_volume_trees": "7b6321a205184bd99fa03e87c78b0a4d",
    "td-expert/skill_rest_volume+qb_rz": "0fdfa650e2d741a794da5fb779ce0cd3",
    "td-expert/thrown_next_chances": "63479e9abfa3484795ce80d7a31051d6",
    "td-expert/thrown_rest_volume": "1379a6979f284a129a798441f9bf5bba",
    "td-expert/team_next_volume": "1005eb299a734dc2bd8765130f968b04",
    "td-expert/team_next_volume+line": "e26a1d97b290431aa580b0b0f8f9804a",
    "td-expert/team_rest_volume": "fa0a9e01d5fe4484add2e9b760512b6e",
    "opportunity-quality/eff_trees": "3b5fd214e10d43559ad1fd21428202e8",
    "opportunity-quality/eff_h3": "fecafffe234a43688393edba702c9853",
    "opportunity-quality/eff_rest": "15c8d6fd7cb74faaa668fe37614937e6",
    "opportunity-quality/eff_rec_yards": "saved-features",
    "opportunity-quality/eff_rush_yards": "saved-features",
    # the two yardsticks, run 2026-12-07 (season refits, 20 shuffles)
    "td-expert/skill_next_rate": "c5cf700443344c65b6b50d6418ac2b13",
    "opportunity-quality/last4": "1f346856387e4211bb1e1326a709d585",
    # step 3: availability's shipped runs (decision 0047).
    "availability/next_logit": "83fd8f3892ab42de844773a7cf3b924c",
    "availability/next3_chain": "efc698b233b34beda884315ef070494c",
    "availability/rest_chain": "ad99d09b6be7455d9ff545cdb8b85d67",
    "availability/next_table": "6fc3122532ec453d8df11267690382df",
}
# The game forecasts (Elo's, and environment's total) and the closing line each is set against
# (None: the no-vig moneylines).
CLOSE: dict[str, str | None] = {
    "elo/margin": "spread_line",
    "elo/total": "total_line",
    "elo/win": None,
    "environment/total": "total_line",
}


def _expert(label: str):
    project, _, variant = label.partition("/")
    return find(project, variant or None)()


def _outcomes(
    label: str, gateway: Gateway, rows: pl.DataFrame
) -> tuple[list[str], str, pl.DataFrame]:
    """The model's keys, kind and outcomes (keys + y) for the seasons in `rows`."""
    if label in PIPELINES:
        p = PIPELINES[label]
        seasons = rows["game_id"].str.slice(0, 4).cast(pl.Int32).unique().sort().to_list()
        return p.keys, p.kind, p.truth(gateway, seasons)
    e = _expert(label)
    return e.keys(), e.kind, over(targets(e, gateway), data_as_of()).select(*e.keys(), "y")


def data_as_of() -> datetime:
    """The last download: no outcome after it can be in the data."""
    return last_fetch() or datetime.now(UTC)


def over(outcomes: pl.DataFrame, at: datetime) -> pl.DataFrame:
    """Only outcomes that are over by `at`. A forecast over several games (the next 3, the rest of
    the season) has a number as soon as its first game is played, counting the games to come as if
    nothing happened in them; it is an outcome once its last game is known."""
    return outcomes.filter(c("known_at") <= at)


def _scored(rows: pl.DataFrame, label: str, gateway: Gateway) -> pl.DataFrame:
    """Rows with a known outcome, with `loss`, `readable`, `covered` and `week`."""
    keys, kind, y = _outcomes(label, gateway, rows)
    out = scores.row_losses(rows.join(y, on=keys, how="inner"), kind)
    ranged = kind in ("amount", "count")
    covered = (c("y") >= c("q10")) & (c("y") <= c("q90")) if ranged else pl.lit(None)
    return out.with_columns(
        covered=covered,
        season=c("game_id").str.slice(0, 4).cast(pl.Int32),
        week=c("game_id").str.slice(5, 2).cast(pl.Int32),
    )


def backtest_weeks(label: str, gateway: Gateway) -> pl.DataFrame:
    """The model's pinned backtest, 2016-2024, as one row per season and week: rows and summed
    loss."""
    outputs = get_config().zone("outputs")
    seasons = test_seasons()
    in_test = c("game_id").str.slice(0, 4).cast(pl.Int32).is_in(seasons)
    if label in PIPELINES:
        p = PIPELINES[label]
        history = pl.read_parquet(outputs / p.history).filter(c("quantity") == p.quantity)
    else:
        e = _expert(label)
        history = pl.read_parquet(outputs / e.id / e.variant / BACKTESTS[label] / "history.parquet")
    h = _scored(history.filter(in_test), label, gateway)
    weeks = h.group_by("season", "week").agg(rows=pl.len(), loss=c("loss").sum())
    return weeks.sort("season", "week")  # the interval draws by position: keep it reproducible (F985)


def interval(weeks: pl.DataFrame, live_weeks: list[int], seed: int) -> tuple[float, float]:
    """The middle 90% of the backtest's averages over as many weeks as were live, drawn as whole
    weeks from the same week numbers."""
    pool = weeks.filter(c("week").is_in(live_weeks))
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, pool.height, size=(DRAWS, len(live_weeks)))
    rows = pool["rows"].to_numpy()[pick].sum(axis=1)
    loss = pool["loss"].to_numpy()[pick].sum(axis=1)
    means = loss / rows
    tail = (1 - LEVEL) / 2
    return float(np.quantile(means, tail)), float(np.quantile(means, 1 - tail))


def season_interval(weeks: pl.DataFrame, live_weeks: list[int], seed: int) -> tuple[float, float]:
    """`interval` with the season drawn too (I631): each draw picks one backtest season, then as
    many of its weeks (of the live week numbers) as were live. A whole season can be easier or
    harder than usual, which weeks pooled across seasons hide (F611)."""
    pool = weeks.filter(c("week").is_in(live_weeks)).sort("season", "week")
    seasons = [(s["rows"].to_numpy(), s["loss"].to_numpy()) for s in pool.partition_by("season")]
    rng = np.random.default_rng(seed)
    means = np.empty(DRAWS)
    for i, k in enumerate(rng.integers(0, len(seasons), size=DRAWS)):
        rows, loss = seasons[k]
        pick = rng.integers(0, len(rows), size=len(live_weeks))
        means[i] = loss[pick].sum() / rows[pick].sum()
    tail = (1 - LEVEL) / 2
    return float(np.quantile(means, tail)), float(np.quantile(means, 1 - tail))


def scorecard(record: str = "live", clone=None, gateway: Gateway | None = None) -> pl.DataFrame:
    """One row per model: live weeks and rows scored, the live and backtest scores, the backtest's
    interval for that many weeks, coverage, and the flag. The flag reads the week interval; the
    season interval (`season_interval`) is reported beside it."""
    gateway = gateway or Gateway()
    rows = ledger.read(record, clone)
    if rows.is_empty():
        return pl.DataFrame()
    seed = get_config().seed
    out = []
    for (label,), part in rows.group_by("model", maintain_order=True):
        if label not in BACKTESTS and label not in PIPELINES:
            continue
        live = _scored(part, label, gateway)
        if live.is_empty():
            continue
        weeks = sorted(live["week"].unique().to_list())
        bt = backtest_weeks(label, gateway)
        same = bt.filter(c("week").is_in(weeks))
        lo, hi = interval(bt, weeks, seed)
        s_lo, s_hi = season_interval(bt, weeks, seed)
        score = live["loss"].mean()
        out.append(
            {
                "model": label,
                "weeks": len(weeks),
                "rows": live.height,
                "score_x100": score * 100,
                "backtest_x100": same["loss"].sum() / same["rows"].sum() * 100,
                "interval_lo_x100": lo * 100,
                "interval_hi_x100": hi * 100,
                "season_interval_lo_x100": s_lo * 100,
                "season_interval_hi_x100": s_hi * 100,
                "readable_x100": live["readable"].mean() * 100,
                "coverage": live["covered"].mean() if live["covered"].dtype == pl.Boolean else None,
                "worse_than_interval": score > hi,
                "flag": record == "live" and len(weeks) >= MIN_WEEKS and score > hi,
            }
        )
    return pl.DataFrame(out)


def closing_lines(gateway: Gateway) -> pl.DataFrame:
    """Every game's closing spread, total and moneylines, as the market benchmarks read them."""
    m = MarketMargin()
    g = gateway.view(END_OF_TIME, m.cadence, m.inputs).table("game")
    return g.filter(c("pregame_known_at").is_not_null()).select("game_id", *LINES)


def against_close(scored: pl.DataFrame, label: str, lines: pl.DataFrame) -> dict | None:
    """One Elo model's scored rows beside the close on the same games: games, the measure, Elo's
    value, the close's, and how far Elo is behind (positive: the close was better)."""
    line = CLOSE[label]
    close = no_vig_home(c("home_moneyline"), c("away_moneyline")) if line is None else c(line)
    both = scored.join(
        lines.select("game_id", close=close.cast(pl.Float64)), on="game_id"
    ).drop_nulls("close")
    if both.is_empty():
        return None
    if line is None:
        measure = "log loss"
        ours = both.select(scores.log_loss()).to_series().mean()
        theirs = both.select(scores.log_loss(p="close")).to_series().mean()
    else:
        measure = "average miss, points"
        ours = both.select(scores.absolute_error()).to_series().mean()
        theirs = both.select(scores.absolute_error(q="close")).to_series().mean()
    return {
        "model": label,
        "games": both.height,
        "measure": measure,
        "ours": ours,
        "close": theirs,
        "behind_close": ours - theirs,
    }


def close_card(record: str = "live", clone=None, gateway: Gateway | None = None) -> pl.DataFrame:
    """One row per Elo game model with scored forecasts: Elo against the closing line."""
    gateway = gateway or Gateway()
    rows = ledger.read(record, clone)
    if rows.is_empty():
        return pl.DataFrame()
    lines = closing_lines(gateway)
    out = []
    for label in CLOSE:
        part = rows.filter(c("model") == label)
        if part.is_empty():
            continue
        scored = _scored(part, label, gateway)
        row = against_close(scored, label, lines) if scored.height else None
        if row:
            out.append(row)
    return pl.DataFrame(out)


# A run not started within this long of its moment is still being waited for, not yet missed.
GRACE = timedelta(hours=3)


def scheduled(first: datetime, last: datetime) -> list[datetime]:
    """The weekly run moments (Eastern) from `first`'s day to `last`."""
    zone = ZoneInfo(ET)
    day = first.astimezone(zone).date()
    out = []
    while day <= last.astimezone(zone).date():
        for weekday, hour in RUNS.values():
            if day.isoweekday() == weekday:
                at = datetime(day.year, day.month, day.day, hour, tzinfo=zone).astimezone(UTC)
                if at <= last:
                    out.append(at)
        day += timedelta(days=1)
    return out


def _status(beat: dict) -> str:
    if not beat["finished"]:
        return "died (started, never finished)"
    if beat.get("error"):
        return "failed"
    if beat.get("failed") or beat.get("pushed") is False:
        return "models failed"
    return "nothing due" if beat.get("nothing_due") else "ran"


def runs_card(clone=None, now: datetime | None = None, record: str = "live") -> pl.DataFrame:
    """One row per scheduled moment since the first heartbeat: what happened, how many models were
    written, failed or finished with no rows, and how late it started. A moment with no run
    before the next is "missed"."""
    beats = heartbeat.read(get_config().seasons.live, record, clone)
    if not beats:
        return pl.DataFrame()
    now = now or datetime.now(UTC)
    for b in beats:
        b["at"] = datetime.fromisoformat(b["started"])
    # a run can start a little early (the task's clock), so a window opens 10 minutes before
    early = timedelta(minutes=10)
    moments = scheduled(min(b["at"] for b in beats) - GRACE, now)
    out = []
    for i, moment in enumerate(moments):
        end = moments[i + 1] if i + 1 < len(moments) else now + early
        inside = [b for b in beats if moment - early <= b["at"] < end - early]
        if not inside and now - moment < GRACE:
            continue
        # the best of the window's runs: one that finished cleanly beats one that didn't
        order = ["ran", "nothing due", "models failed", "failed", "died (started, never finished)"]
        best = min(inside, key=lambda b: order.index(_status(b)), default=None)
        out.append(
            {
                "scheduled": moment,
                "status": "missed" if best is None else _status(best),
                "written": 0 if best is None else len(best.get("written") or []),
                "failed": 0 if best is None else len(best.get("failed") or {}),
                "no_rows": 0 if best is None else len(best.get("no_rows") or []),
                "late_minutes": None
                if best is None
                else round((best["at"] - moment).total_seconds() / 60),
            }
        )
    return pl.DataFrame(out)
