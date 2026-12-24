"""The live run (projects/prediction-ledger/BRIEF.md): forecast the games due now with the ledger's
models, check their inputs, and write them to the ledger before kickoff.

It's the backtest's own code pointed at now. `feature_history` builds every step so far, each from
its own moment, `targets` gives the outcomes known so far, and `fit_at` fits at the run's moment on
outcomes known by then. So the model is refit each run, not once a season (brief, assumption 3).

A game is due when its prediction moment (decision 0010) has passed and it hasn't kicked off. So
the Thursday noon run forecasts Thursday's and Friday's games, and Saturday noon the rest of the
week. A run with nothing due writes nothing.

Every model runs as its own process with a time limit (`pcf.core.jobs`, `pcf.validation.job`), a
few at a time: one that crashes or hangs is recorded and the rest still reach the ledger. Only this
process writes to the ledger. Every run leaves a heartbeat (`pcf.core.heartbeat`), even one that
fails or has nothing due (live-experts round 2, decision 0084).
"""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl

from pcf.config import get_config
from pcf.core import heartbeat, jobs, ledger
from pcf.core.contract import Expert
from pcf.core.log import get_logger
from pcf.data.gateway import Gateway
from pcf.data.timeline.calendar import ET
from pcf.data.timeline.moments import RUNS, game_moments
from pcf.validation.backtest import HALF_LIFE, feature_history, fit_at, standard, targets
from pcf.validation.inputs import input_check
from pcf.validation.share import SHARED
from pcf.validation.splits import Step, steps

log = get_logger(__name__)
c = pl.col
EASTERN = ZoneInfo(ET)  # `ET` is the zone's name, for polars; datetimes need the zone itself

# What the ledger forecasts, in run order. Participation first (prediction-ledger brief, decision
# 1): the four champions, one per horizon, and `last_game` as a yardstick; the first is run first,
# so on a tight Thanksgiving it's the one most likely to make kickoff. Then the live-experts brief
# (decision 1A, 2026-11-10): Elo's five finals (scored against the closing line, which needs no
# rows of its own) and schemes-v2's four trait finals, each with its season-to-date average as a
# yardstick. Then pace's 12 finals (2026-11-11), the same way. Then team-efficiency's four
# (2026-11-14), plus offense `ridge` as P3's yardstick. A new model joins with one line.
MODELS: list[tuple[str, str]] = [
    ("participation", "trees_week"),
    ("participation", "active"),
    ("participation", "lasso_h3"),
    ("participation", "lasso_rest"),
    ("participation", "last_game"),
    ("elo", "margin"),
    ("elo", "total"),
    ("elo", "win"),
    ("elo", "wins_next3"),
    ("elo", "wins_rest"),
    ("schemes-v2", "pass_oe_rung2"),
    ("schemes-v2", "shotgun_rung2"),
    ("schemes-v2", "depth_rung2"),
    ("schemes-v2", "tempo_shrunk"),
    ("schemes-v2", "pass_oe_season"),
    ("schemes-v2", "shotgun_season"),
    ("schemes-v2", "depth_season"),
    ("schemes-v2", "tempo_season"),
    # pace (the CEO, 2026-11-11: "add the 12 forecasts now"): volume first, then the habits,
    # then each one's season-to-date average as its yardstick
    ("pace", "plays_full"),
    ("pace", "dropbacks_full"),
    ("pace", "runs_full"),
    ("pace", "plays_neutral"),
    ("pace", "dropbacks_neutral"),
    ("pace", "runs_neutral"),
    ("pace", "pace_oe_shrunk"),
    ("pace", "proe_shrunk"),
    ("pace", "proe_1st_shrunk"),
    ("pace", "proe_2nd_shrunk"),
    ("pace", "proe_3rd_shrunk"),
    ("pace", "no_huddle_shrunk"),
    ("pace", "plays_season"),
    ("pace", "dropbacks_season"),
    ("pace", "runs_season"),
    ("pace", "pace_oe_season"),
    ("pace", "proe_season"),
    ("pace", "proe_1st_season"),
    ("pace", "proe_2nd_season"),
    ("pace", "proe_3rd_season"),
    ("pace", "no_huddle_season"),
    # team-efficiency (the CEO, 2026-11-14: "2 yes"): the champion's four, then offense `ridge`
    # as P3's yardstick (P3 lost on the 2025 vault, so 2026 live settles it; RESULTS R16)
    ("team-efficiency", "off_next3_change"),
    ("team-efficiency", "off_rest_change"),
    ("team-efficiency", "def_next3_ridge"),
    ("team-efficiency", "def_rest_ridge"),
    ("team-efficiency", "off_next3_ridge"),
    ("team-efficiency", "off_rest_ridge"),
    # live-experts round 2, step 2 (the CEO, 2026-12-07): td-expert's shipped forecasts
    # (decision 0043) with the next game's season-to-date rate as its yardstick, then
    # opportunity-quality's champions (decision 0075) with last-4 efficiency as its yardstick
    ("td-expert", "skill_next_volume_trees"),
    ("td-expert", "skill_rest_volume+qb_rz"),
    ("td-expert", "thrown_next_chances"),
    ("td-expert", "thrown_rest_volume"),
    ("td-expert", "team_next_volume"),
    ("td-expert", "team_next_volume+line"),
    ("td-expert", "team_rest_volume"),
    ("td-expert", "skill_next_rate"),
    ("opportunity-quality", "eff_trees"),
    ("opportunity-quality", "eff_h3"),
    ("opportunity-quality", "eff_rest"),
    ("opportunity-quality", "eff_rec_yards"),
    ("opportunity-quality", "eff_rush_yards"),
    ("opportunity-quality", "last4"),
    # step 3: availability's shipped forecasts (the chance of a health absence next game, games
    # missed over the next 3 and the rest of the season) with its lookup table as the yardstick
    ("availability", "next_logit"),
    ("availability", "next3_chain"),
    ("availability", "rest_chain"),
    ("availability", "next_table"),
]
# Bookkeeping columns `feature_history` adds: not inputs.
STEP_COLUMNS = ("step", "step_season", "step_week", "as_of")
# The input check compares a run with the same weeks of these many seasons before the live one.
CHECK_SEASONS = 3
# How long a failed refresh waits before its one retry.
RETRY_SECONDS = 60
# Models run as separate processes, this many at a time (decision 0084: this PC has 16 logical
# cores and 16 GB).
WORKERS = 4
JOB = (sys.executable, "-m", "pcf.validation.job")  # one model's process
# The whole set of models stops here, so the run still closes and pushes what it has before Task
# Scheduler's 3-hour limit.
DEADLINE_MINUTES = 150
# One time limit per job: 3 times what it took in a trial, and at least 5 minutes (brief, round 2,
# call 2). By job name, or by project for all its variants.
LIMIT_FACTOR = 3
MIN_LIMIT = 300.0
# By job, measured 2026-12-07 with four at once (a full Saturday run took 22 minutes). A shared
# project's time is all its variants in one process.
TRIAL_SECONDS: dict[str, float] = {
    "participation": 600,
    "team-efficiency": 330,
    "elo": 80,
    "pace": 50,
    "schemes-v2": 33,
    "td-expert": 830,
    "opportunity-quality": 790,
    "availability": 580,
    "player-opportunity": 15,
    "qb-talent": 20,
    "vacated-live": 40,
    "line-play": 15,
    "dline-play": 20,
    "game-replay": 5,
}
# A replay forecasts about thirty moments in one job, so it gets its own, generous limit.
REPLAY_LIMIT = 3 * 3600.0
# Experts whose forecasts come from their own walk-forward pipeline, not the Expert contract: job
# name → the module with `forecast(gateway, now, run_id, needs)` and `replay(gateway, weeks,
# started, run_id, needs)`, each returning a list of `Output`s (decision 0085).
ADAPTERS: dict[str, str] = {
    "player-opportunity/next": "pcf.validation.adapters.po_next",
    "player-opportunity/ros": "pcf.validation.adapters.po_ros",
    "qb-talent/live": "pcf.validation.adapters.qb_talent",
    # step 4 (decisions 0089-0091). context-live is left out: it describes plays after they are
    # run, from the calls made on them, so it has nothing to write before kickoff (0092).
    "vacated-live/live": "pcf.validation.adapters.vacated_live",
    "line-play/live": "pcf.validation.adapters.line_play",
    "dline-play/live": "pcf.validation.adapters.dline_play",
    "game-replay/live": "pcf.validation.adapters.game_replay",
    # environment's total (decision 0087) is built and tested but not run: it is the line plus a
    # constant, so its record says nothing of its own (the CEO, 2026-12-07: "Yes we can drop
    # environment's total for now"). To run it, add
    # "environment/total": "pcf.validation.adapters.environment_total".
}
# The models an adapter reads: it starts after the job that makes them and gets their rows.
NEEDS: dict[str, tuple[str, ...]] = {
    "player-opportunity/next": ("participation/trees_week", "participation/active"),
    "player-opportunity/ros": ("participation/lasso_rest",),
    "vacated-live/live": ("availability/next_logit",),
    "dline-play/live": ("line-play/pressure_next_game",),
    "game-replay/live": ("elo/margin",),
}
# A model another job needs that an adapter makes (an adapter's models aren't in the plan).
MAKES: dict[str, tuple[str, ...]] = {"line-play/live": ("line-play/pressure_next_game",)}
# What each job needs at its peak, GB, by job name or project (measured by the jobs themselves:
# the "peak memory" line in each job's log). Another job starts only if this much is free.
MEMORY_GB: dict[str, float] = {
    "participation": 3.4,
    "team-efficiency": 1.3,
    "elo": 0.9,
    "pace": 0.7,
    "schemes-v2": 0.5,
    "td-expert": 3.4,
    "opportunity-quality": 3.0,
    "availability": 2.0,
    "player-opportunity": 1.3,
    "qb-talent": 1.2,
    "vacated-live": 1.0,
    "line-play": 1.6,
    "dline-play": 1.9,
    "game-replay": 0.4,
}
DEFAULT_MEMORY_GB = 1.0
PEAK = "peak memory GB"


@dataclass
class Output:
    """One model's rows from one job, with what the ledger needs to write them."""

    model: str  # the ledger's name for it, `project/variant`
    rows: pl.DataFrame  # standard output plus kickoff
    keys: list[str]
    kind: str = "amount"
    publishes: tuple[str, ...] = ()
    checks: pl.DataFrame | None = None  # the input check
    seconds: dict[str, float] | None = None


@dataclass
class Forecast:
    expert: Expert
    rows: pl.DataFrame  # standard output plus kickoff, for the due games
    checks: pl.DataFrame  # the input check
    seconds: dict[str, float]


def due_games(gateway: Gateway, run: str, now: datetime) -> pl.DataFrame:
    """The live season's games whose moment has passed and whose kickoff hasn't: game_id, season,
    week, kickoff, moment."""
    season = get_config().seasons.live
    return (
        game_moments(gateway.calendar, run)
        .filter((c("season") == season) & (c("moment") <= now) & (c("kickoff") > now))
        .select("game_id", "season", "week", "kickoff", "moment")
        .sort("moment", "game_id")
    )


def steps_so_far(expert: Expert, gateway: Gateway, now: datetime) -> list[Step]:
    """Every step from the expert's first training season through now, each holding only the games
    whose moment has passed."""
    cfg = get_config().seasons
    first = max(cfg.first_train, expert.first_train or 0)
    every = steps(gateway.calendar, expert.cadence, range(first, cfg.live + 1), expert.run)
    out = []
    for s in every:
        games = s.games.filter(c("moment") <= now)
        if games.height:
            out.append(replace(s, games=games))
    return out


def forecast(
    expert: Expert,
    gateway: Gateway,
    now: datetime,
    run_id: str,
    feats: pl.DataFrame | None = None,
) -> Forecast | None:
    """The expert's forecasts for the games due at `now`, or None if none are due. Uses data only
    through the gateway, at each game's moment, as the backtest does. `feats` (the replay) is a
    feature history built once for a later moment: a row's features depend only on its own moment,
    so its rows up to `now` are the ones a run at `now` would build."""
    due = due_games(gateway, expert.run, now)
    if due.is_empty():
        return None
    seconds = {}
    start = time.perf_counter()
    if feats is None:
        feats = feature_history(expert, gateway, steps_so_far(expert, gateway, now))
    else:
        feats = feats.filter(c("as_of") <= now)
    seconds["features"] = time.perf_counter() - start
    start = time.perf_counter()
    keys = expert.keys()
    pool = feats.join(targets(expert, gateway), on=keys, how="inner")
    season = get_config().seasons.live
    out = []
    for (moment,), games in due.group_by("moment", maintain_order=True):
        model, train_end = fit_at(expert, pool, moment, season, HALF_LIFE)
        rows = feats.filter(c("game_id").is_in(games["game_id"].implode())).sort(*keys)
        if rows.is_empty():
            continue
        pred = expert.predict(model, rows)
        out.append(
            pred.join(rows.select(*keys, "as_of", "step"), on=keys, how="left").with_columns(
                train_end=pl.lit(train_end).cast(pl.Datetime("us", "UTC"))
            )
        )
    seconds["fit_predict"] = time.perf_counter() - start
    if not out:
        log.warning("%s: games are due but have no rows", expert.label())
        return None
    rows = (
        standard(expert, pl.concat(out, how="diagonal_relaxed"), run_id=run_id, version="live")
        .drop("step")
        .join(due.select("game_id", "kickoff"), on="game_id", how="left")
    )
    live = feats.filter(c("game_id").is_in(due["game_id"].implode()))
    if expert.publishes:  # what higher layers read with the forecast, as in the backtest history
        rows = rows.join(
            live.select(*keys, "as_of", *expert.publishes), on=[*keys, "as_of"], how="left"
        )
    return Forecast(expert, rows, check_inputs(expert, feats, live), seconds)


def check_inputs(expert: Expert, feats: pl.DataFrame, live: pl.DataFrame) -> pl.DataFrame:
    """The input check (VALIDATION.md §9): the due rows against the same weeks and the same run
    day in the seasons just before the live one."""
    season = get_config().seasons.live
    day = lambda: c("as_of").dt.convert_time_zone(ET).dt.weekday()  # noqa: E731
    days = live.select(day().unique())["as_of"].to_list()
    past = feats.filter(
        c("step_season").is_between(season - CHECK_SEASONS, season - 1)
        & c("step_week").is_in(live["step_week"].unique().implode())
        & day().is_in(days)
    )
    columns = getattr(expert, "columns", None) or [
        x for x in live.columns if x not in (*expert.keys(), *STEP_COLUMNS)
    ]
    return input_check(past, live, [x for x in columns if x in live.columns])


# --------------------------------------------------------------------------------- data pull


def pull(live_season: int) -> dict[str, Any]:
    """Refresh nflverse and rebuild the live season's tables. Returns when, and how fresh the
    files that matter most were."""
    from pcf.data.sources.nflverse import refresh
    from pcf.data.tables import build

    try:
        summary = refresh()
    except RuntimeError as err:
        # nflverse sometimes replaces a file while we download it, so its content no longer
        # matches the fingerprint we listed (live-experts, 2026-11-10). Listing again a minute
        # later fixes it; a second failure is real.
        log.warning("refresh failed (%s); trying again in %d seconds", err, RETRY_SECONDS)
        time.sleep(RETRY_SECONDS)
        summary = refresh()
    build(seasons=[live_season])
    pulled_at = datetime.now(UTC)
    return {"pulled_at": pulled_at, "downloaded": summary.downloaded, **freshness(live_season)}


def freshness(live_season: int) -> dict[str, Any]:
    """When nflverse last changed the live season's injury, roster and schedule files, and when we
    fetched them, from the refresh manifest."""
    from pcf.data.sources.store import Manifest

    m = Manifest(get_config().zone("raw") / "nflverse" / "_manifest").read()
    out = {}
    for dataset in ("injuries", "weekly_rosters", "schedules"):
        rows = m.filter(c("dataset") == dataset).filter(
            c("season").is_null() | (c("season") == live_season)
        )
        if rows.is_empty():
            out[dataset] = None
            continue
        last = rows.sort("run_at").row(-1, named=True)
        out[dataset] = {
            "file_updated": last["upstream_updated_at"],
            "fetched": last["run_at"],
        }
    return out


def wait_for_injuries(
    now: datetime, first_kickoff: datetime, live_season: int, every_minutes: int = 10
) -> dict[str, Any]:
    """On a Thursday or Saturday run, wait for the day's injury file if it hasn't landed yet:
    nflverse updates it once each morning (prediction-ledger#F8). Gives up an hour after the run
    starts or 45 minutes before the first kickoff, whichever comes first, and says so in the
    record."""
    if now.astimezone(EASTERN).weekday() not in (3, 5):  # Thursday, Saturday
        return {"waited_minutes": 0, "injury_file_today": None}
    today = now.astimezone(EASTERN).replace(hour=0, minute=0, second=0, microsecond=0)
    deadline = min(now + timedelta(hours=1), first_kickoff - timedelta(minutes=45))
    from pcf.data.sources.nflverse import refresh

    start = datetime.now(UTC)
    while True:
        info = freshness(live_season)["injuries"]
        updated = info["file_updated"] if info else None
        if updated is not None and updated >= today:
            break
        if datetime.now(UTC) + timedelta(minutes=every_minutes) > deadline:
            log.warning("injury file not updated today by %s; running without it", deadline)
            break
        log.info(
            "injury file last updated %s; checking again in %d minutes", updated, every_minutes
        )
        time.sleep(every_minutes * 60)
        refresh(["injuries"], [live_season])
    waited = (datetime.now(UTC) - start).total_seconds() / 60
    if waited > 0.5:
        from pcf.data.tables import build

        build(["player_game"], [live_season])
    return {
        "waited_minutes": round(waited, 1),
        "injury_file_today": updated is not None and updated >= today,
    }


# ------------------------------------------------------------------------------- one model's job


def job_plan(models: list[tuple[str, str]] | None = None) -> dict[str, list[str]]:
    """What a run does: job name → the models it makes (an adapter names its own). A project in
    `share.SHARED` is one job for all its variants, which then build their features once; every
    other model is a job of its own. The longest jobs go first, then adapters, which wait for
    what they need anyway. Given `models`, only those; a pair `(name, "")` names an adapter."""
    if models is None:
        models = [*MODELS, *((name, "") for name in ADAPTERS)]
    plan: dict[str, list[str]] = {}
    adapters: dict[str, list[str]] = {}
    for project, variant in models:
        if not variant:
            adapters[project] = []
        elif project in SHARED:
            plan.setdefault(project, []).append(f"{project}/{variant}")
        else:
            plan[f"{project}/{variant}"] = [f"{project}/{variant}"]
    longest = sorted(plan, key=lambda name: -trial_seconds(name))
    return {**{name: plan[name] for name in longest}, **adapters}


def job_of(model: str, plan: dict[str, list[str]]) -> str | None:
    jobs_ = (job for job, made in plan.items() if model in made or model in MAKES.get(job, ()))
    return next(jobs_, None)


def trial_seconds(name: str) -> float:
    return TRIAL_SECONDS.get(name, TRIAL_SECONDS.get(name.partition("/")[0], 0))


def limit_seconds(name: str) -> float:
    return max(MIN_LIMIT, LIMIT_FACTOR * trial_seconds(name))


def memory_gb(name: str) -> float:
    return MEMORY_GB.get(name, MEMORY_GB.get(name.partition("/")[0], DEFAULT_MEMORY_GB))


def peak_of(log_file: Path) -> float | None:
    """The peak memory a finished job reported."""
    for line in reversed(jobs.tail(log_file).splitlines()):
        if line.startswith(PEAK):
            return float(line.removeprefix(PEAK))
    return None


def expert_forecast(expert: Expert, gateway: Gateway, now: datetime, run_id: str) -> list[Output]:
    f = forecast(expert, gateway, now, run_id)
    if f is None:
        return []
    return [
        Output(
            expert.label(),
            f.rows,
            expert.keys(),
            expert.kind,
            expert.publishes,
            f.checks,
            f.seconds,
        )
    ]


def replay_moments(gateway: Gateway, run: str, weeks: list[int], before: datetime) -> list:
    """The moments of the live season's played games in `weeks`."""
    season = get_config().seasons.live
    return (
        game_moments(gateway.calendar, run)
        .filter((c("season") == season) & c("week").is_in(weeks) & (c("kickoff") <= before))
        .select("moment")
        .unique()
        .sort("moment")["moment"]
        .to_list()
    )


def expert_replay(
    expert: Expert, gateway: Gateway, weeks: list[int], started: datetime, run_id: str
) -> list[Output]:
    moments = replay_moments(gateway, expert.run, weeks, started)
    if not moments:
        return []
    t = time.perf_counter()
    feats = feature_history(expert, gateway, steps_so_far(expert, gateway, moments[-1]))
    rows = []
    for moment in moments:
        f = forecast(expert, gateway, moment, run_id, feats)
        if f is not None:
            rows.append(f.rows.filter(c("as_of") == moment))
    if not rows:
        return []
    return [
        Output(
            expert.label(),
            pl.concat(rows),
            expert.keys(),
            expert.kind,
            expert.publishes,
            seconds={"total": time.perf_counter() - t},
        )
    ]


def save_output(folder: Path, out: Output) -> None:
    """A job's half of the handover: the rows, then the details that say they're complete."""
    stem = folder / ledger.file_name(out.model).removesuffix(".parquet")
    out.rows.write_parquet(stem.with_suffix(".parquet"))
    details = {
        "model": out.model,
        "keys": out.keys,
        "kind": out.kind,
        "publishes": list(out.publishes),
        "seconds": {k: round(v, 1) for k, v in (out.seconds or {}).items()},
        "checks": None if out.checks is None else out.checks.to_dicts(),
    }
    part = stem.with_suffix(".part")
    part.write_text(json.dumps(details, default=str), encoding="utf-8")
    part.rename(stem.with_suffix(".out"))


def load_outputs(folder: Path) -> list[Output]:
    out = []
    for path in sorted(folder.glob("*.out")):
        d = json.loads(path.read_text(encoding="utf-8"))
        checks = None if d["checks"] is None else pl.DataFrame(d["checks"])
        out.append(
            Output(
                d["model"],
                pl.read_parquet(path.with_suffix(".parquet")),
                d["keys"],
                d["kind"],
                tuple(d["publishes"]),
                checks,
                d["seconds"],
            )
        )
    return out


def run_jobs(
    plan: dict[str, list[str]],
    work: Path,
    spec: dict[str, Any],
    save,
    plant: dict[str, str] | None = None,
    limits: dict[str, float] | None = None,
    workers: int = WORKERS,
    deadline: float | None = DEADLINE_MINUTES * 60,
) -> tuple[dict[str, str], dict[str, float], list[str]]:
    """Run every job in its own process and hand each finished model to `save(output)`. Returns
    the failures (model, or adapter job → why), each job's seconds, and the models that finished
    with no rows (nothing due for them, or their inputs aren't there yet). `work` keeps each
    job's spec, log and rows. `plant` and `limits` are for the watchdog's test."""
    todo = []
    for name, made in plan.items():
        folder = work / name.replace("/", "__")
        folder.mkdir(parents=True, exist_ok=True)
        # a needed model → the folder of the job that makes it
        needs = {
            model: str(work / job.replace("/", "__"))
            for model in NEEDS.get(name, ())
            if (job := job_of(model, plan))
        }
        planted = {m: (plant or {})[m] for m in made if m in (plant or {})}
        body = {**spec, "name": name, "models": made, "out": str(folder), "plant": planted}
        body["needs"] = needs
        path = folder / "spec.json"
        path.write_text(json.dumps(body), encoding="utf-8")
        command = [*JOB, str(path)]
        limit = (limits or {}).get(name) or limit_seconds(name)
        job = jobs.Job(name, command, limit, folder / "job.log", memory_gb(name))
        job.after = tuple(j for model in NEEDS.get(name, ()) if (j := job_of(model, plan)))
        todo.append(job)
    failed: dict[str, str] = {}
    seconds: dict[str, float] = {}
    empty: list[str] = []

    def done(result: jobs.Result) -> None:
        name = result.job.name
        seconds[name] = round(result.seconds, 1)
        # a job that died partway may still have finished some of its models
        finished = load_outputs(result.job.log.parent)
        written = {output.model for output in finished}
        unmade = [m for m in plan[name] if m not in written] or ([] if written else [name])
        errors = read_errors(result.job.log.parent)
        for output in finished:
            try:
                save(output)
            except Exception as err:  # the ledger refused one model's rows
                log.exception("%s: could not write", output.model)
                failed[output.model] = repr(err)
        if result.status != jobs.OK:
            # each model the job didn't make, with its own error where it left one
            for model in unmade:
                failed[model] = errors.get(model, f"{result.status}: {result.error}")
            log.error("%s %s after %.0f s: %s", name, result.status, result.seconds, result.error)
        else:
            if unmade:
                empty.extend(unmade)
                log.warning("%s: no rows from %s", name, ", ".join(unmade))
            peak = peak_of(result.job.log)
            log.info("%s done in %.0f s, peak %s GB", name, result.seconds, peak)

    jobs.run(todo, workers, done, deadline=deadline)
    return failed, seconds, sorted(empty)


def read_errors(folder: Path) -> dict[str, str]:
    """The models a shared job reported as crashed (`job.main`)."""
    path = folder / "errors.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def work_folder(run_name: str) -> Path:
    """Where a run's job specs, logs and rows are kept."""
    return get_config().zone("logs") / "ledger" / "jobs" / run_name


# ------------------------------------------------------------------------------------ one run


def trial(send: bool):
    """Where a run that isn't pushed goes: a local trial folder, never the pcf-data clone, so an
    unpushed run can't be mistaken for a record."""
    return None if send else get_config().zone("ledger") / "trial"


def last_fetch() -> datetime | None:
    """When the data on disk was last downloaded, from the refresh manifest."""
    from pcf.data.sources.store import Manifest

    m = Manifest(get_config().zone("raw") / "nflverse" / "_manifest").read()
    return None if m.is_empty() else m["run_at"].max()


def pull_for_run(season: int, record: str, now: datetime, first_kickoff: datetime) -> dict:
    """The run's one data pull, shared by every model. A pull that fails doesn't cost the run:
    the models use the data already on disk, and the record says so (decision 0084)."""
    try:
        pulled = pull(season)
    except Exception as err:
        log.exception("the data pull failed; running on the data already here")
        return {"pulled_at": last_fetch(), "pull_error": repr(err)}
    if record == "live":
        try:
            pulled.update(wait_for_injuries(now, first_kickoff, season))
        except Exception as err:
            log.exception("waiting for the injury file failed; running without it")
            pulled["injury_error"] = repr(err)
    return pulled


def run(
    record: str = "live",
    now: datetime | None = None,
    models: list[tuple[str, str]] | None = None,
    refresh: bool = True,
    send: bool = True,
    label: str | None = None,
    test_heartbeat: bool = False,
    plant: dict[str, str] | None = None,
    limits: dict[str, float] | None = None,
    workers: int = WORKERS,
) -> ledger.Run | None:
    """One live run: pull, forecast every model's due games, write them, push. Returns the run, or
    None when nothing is due. A live run refuses to start from code that isn't committed.

    A heartbeat goes to pcf-data when the run starts and when it ends, however it ends. A run
    that isn't sent keeps its heartbeat in the trial folder, unless `test_heartbeat`, which
    pushes it under the test heartbeats. `plant` (job → "crash" or "hang") and `limits` test the
    watchdog; a run that counts refuses them."""
    if plant and send:
        raise ledger.LedgerRefused("planted failures are only for a run that isn't sent")
    started = datetime.now(UTC)
    now = now or started
    season = get_config().seasons.live
    label = label or now.astimezone(EASTERN).strftime("%a").lower()
    real = record == "live" and send
    beat = heartbeat.start(
        season,
        label,
        started,
        record="test" if test_heartbeat else "live",
        clone=None if real or test_heartbeat else trial(False),
        push=real or test_heartbeat,
    )
    summary: dict[str, Any] = {"written": [], "failed": {}}
    try:
        with jobs.keep_awake() as awake:
            summary["kept_awake"] = awake
            out = _run(
                record,
                now,
                started,
                models,
                refresh,
                send,
                label,
                summary,
                plant=plant,
                limits=limits,
                workers=workers,
            )
    except BaseException as err:
        beat.end(**summary, error=repr(err))
        raise
    beat.end(**summary, nothing_due=out is None, run=None if out is None else out.name)
    if summary["failed"]:
        raise RuntimeError(f"models failed: {summary['failed']}")
    if summary.get("pushed") is False:
        raise RuntimeError(f"{out.name} was written but could not be pushed")
    return out


def _run(
    record: str,
    now: datetime,
    started: datetime,
    models: list[tuple[str, str]] | None,
    refresh: bool,
    send: bool,
    label: str,
    summary: dict[str, Any],
    **watchdog: Any,
) -> ledger.Run | None:
    season = get_config().seasons.live
    code = ledger.code_state()
    if record == "live" and send and code["dirty"]:
        raise ledger.LedgerRefused(f"uncommitted code changes: {', '.join(code['dirty'])}")
    gateway = Gateway()
    due = pl.concat([due_games(gateway, r, now) for r in RUNS]).unique("game_id")
    if due.is_empty():
        log.info("nothing due at %s", now)
        return None
    pulled: dict[str, Any] = {"pulled_at": None}
    if refresh:
        pulled = pull_for_run(season, record, now, due["kickoff"].min())
    if send:
        ledger.ensure_clone()
    out = ledger.open_run(
        season, label, started, code["commit"], pulled["pulled_at"], record, trial(send)
    )
    checks: dict[str, Any] = {}
    seconds: dict[str, Any] = {}
    # a trial (never sent) writes as if it were its own moment, which may be past or to come
    clock = None if send else now

    def save(o: Output) -> None:
        out.write(o.model, o.rows, o.keys, o.kind, now=clock, publishes=o.publishes)
        summary["written"].append(o.model)
        seconds[o.model] = o.seconds
        if o.checks is None:
            return
        flagged = o.checks.filter(c("flag"))["input"].to_list()
        checks[o.model] = {"flagged": flagged, "table": o.checks.to_dicts()}
        if flagged:
            log.warning("%s: input check flags %s", o.model, flagged)

    spec = {"mode": "forecast", "now": now.isoformat(), "run_id": out.name}
    failed, job_seconds, empty = run_jobs(
        job_plan(models), work_folder(out.name), spec, save, **watchdog
    )
    summary["no_rows"] = empty
    summary["failed"].update({k: v.splitlines()[0] for k, v in failed.items()})
    out.close(
        {
            "now": now.isoformat(),
            "branch": code["branch"],
            "data": pulled,
            "due_games": due.sort("kickoff")["game_id"].to_list(),
            "input_check": checks,
            "seconds": seconds,
            "job_seconds": job_seconds,
            "failed": failed,
            "no_rows": empty,
        }
    )
    if send:
        summary["pushed"] = heartbeat.send([out.folder], f"{record} run {out.name}")
        if summary["pushed"]:
            log.info("pushed %s to pcf-data", out.name)
    return out


def replay(
    weeks: list[int],
    models: list[tuple[str, str]] | None = None,
    send: bool = True,
    workers: int = WORKERS,
) -> ledger.Run:
    """Forecasts remade now for the live season's played `weeks`, at each game's own moment, in a
    file marked as a replay (brief, decision 2). Never counted as a record. Uses the data as it is
    now, cut at each moment by the known-at rules, as the backtest does."""
    started = datetime.now(UTC)
    season = get_config().seasons.live
    code = ledger.code_state()
    if send:
        ledger.ensure_clone()
    label = f"weeks{min(weeks)}-{max(weeks)}"
    out = ledger.open_run(season, label, started, code["commit"], started, "replay", trial(send))
    seconds = {}

    def save(o: Output) -> None:
        out.write(o.model, o.rows, o.keys, o.kind, now=started, publishes=o.publishes)
        seconds[o.model] = o.seconds

    spec = {
        "mode": "replay",
        "weeks": weeks,
        "now": started.isoformat(),
        "run_id": out.name,
    }
    with jobs.keep_awake():
        plan = job_plan(models)
        failed, job_seconds, empty = run_jobs(
            plan,
            work_folder(out.name),
            spec,
            save,
            limits={name: REPLAY_LIMIT for name in plan},
            workers=workers,
            deadline=None,
        )
    out.close(
        {
            "weeks": weeks,
            "branch": code["branch"],
            "dirty": code["dirty"],
            "seconds": seconds,
            "job_seconds": job_seconds,
            "failed": failed,
            "no_rows": empty,
            "note": "A replay: remade after the games, never counted as a record.",
        }
    )
    if send:
        ledger.push(out.folder, f"replay {out.name}")
    if failed:
        raise RuntimeError(f"models failed: {failed}")
    return out
