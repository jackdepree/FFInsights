"""Paper bets in the prediction ledger (decision 0057, calls 32-36): no money, a record made before
kickoff that can't change afterwards, so a betting idea is tested on a season nobody has seen.

The first is environment's wind bet (I211; the CEO, 2026-11-28: "Yes track the wind bet as a
paper bet for 2026"). `wind_bets` runs after each scheduled ledger run (`ops/ledger-run.ps1`):
- the games due at the run, as the ledger's own live run picks them (`live.due_games`, the
  Saturday moment: Thursday's noon run takes Thursday's and Friday's games, Saturday's the rest);
- today's Open-Meteo forecast for each outdoor or open-roof game, read now (`forecast_now`);
  domes and closed roofs are calm, dry and 70°F, as in the backtest;
- the conditions made exactly as the backtest made them (`environment.data.conditions`), and
  the frozen linear rung's lean beyond the close (`environment.paper`);
- one ledger model, `environment/wind_bet`, written once and pushed like every ledger run.

`grade` scores the bets after the games, against the closing total and the result, at −110 and
at the schedule's own under price. The shadow rules (`rule_wind15`, `rule_rain`) are graded
beside the bet, never in its place.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import polars as pl

from pcf.config import get_config
from pcf.core import ledger
from pcf.core.contract import OUTPUT_SCHEMA
from pcf.core.log import get_logger
from pcf.data.gateway import Gateway
from pcf.data.sources import open_meteo
from pcf.experts.environment import data as D
from pcf.experts.environment import paper as P
from pcf.validation.live import EASTERN, due_games, trial

log = get_logger(__name__)
c = pl.col
LABEL = f"{P.MODEL}/{P.VARIANT}"
RUN = "saturday"  # the ledger's moment for game forecasts
SCHEDULE = {"game": ("schedule",)}


def live_rows(sched: pl.DataFrame, wx: pl.DataFrame) -> pl.DataFrame:
    """Due games' schedule rows with today's forecast (outdoors) or the roof's weather (domes),
    and the conditions. Outdoor games without a forecast are dropped."""
    x = sched.join(wx, on="game_id", how="left")
    dome = c("roof").is_in(["dome", "closed"]).fill_null(False)
    x = x.with_columns(
        wx_source=pl.when(dome)
        .then(pl.lit("roof"))
        .when(c("wx_wind").is_not_null())
        .then(pl.lit("live_forecast")),
        wx_temp=pl.when(dome).then(70.0).otherwise(c("wx_temp")),
    ).filter(c("wx_source").is_not_null())
    return D.conditions(x)


def model():
    """The frozen linear rung and its training cutoff (the last 2024 kickoff)."""
    v = D.view()
    return P.frozen(v), D.games(v).filter(c("season") == D.LAST)["kickoff"].max()


def wind_bets(
    now: datetime | None = None, send: bool = True, gateway: Gateway | None = None
) -> ledger.Run | None:
    """One paper-bet run: the wind bet's lean for every game due now, written to the ledger."""
    started = datetime.now(UTC)
    now = now or started
    code = ledger.code_state()
    if send and code["dirty"]:
        raise ledger.LedgerRefused(f"uncommitted code changes: {', '.join(code['dirty'])}")
    gateway = gateway or Gateway()
    due = due_games(gateway, RUN, now)
    if due.is_empty():
        log.info("wind bet: nothing due at %s", now)
        return None
    view = gateway.view(now, D.CADENCE, SCHEDULE)
    sched = view.table("game").join(due.select("game_id"), on="game_id", how="semi")
    outdoor = sched.filter(open_meteo.outdoor(sched))
    wx = open_meteo.forecast_now(outdoor.select("game_id", "kickoff", "stadium_id"), now)
    rows = live_rows(sched, wx)
    fit, train_end = model()
    bets = P.leans(fit, rows)
    out_rows = bets.with_columns(
        as_of=pl.when(c("fetched_at").is_not_null()).then(c("fetched_at")).otherwise(pl.lit(now)),
        quantity=pl.lit("total_beyond_close"),
        model=pl.lit(LABEL),
        model_version=pl.lit(P.VERSION),
        train_end=pl.lit(train_end).cast(pl.Datetime("us", "UTC")),
        cadence=pl.lit(D.CADENCE),
    )
    if send:
        ledger.ensure_clone()
    season = get_config().seasons.live
    label = f"{now.astimezone(EASTERN).strftime('%a').lower()}_windbet"
    run = ledger.open_run(season, label, started, code["commit"], None, "live", trial(send))
    cols = ["game_id", "kickoff", *OUTPUT_SCHEMA, *P.PUBLISHES]
    out_rows = out_rows.with_columns(run_id=pl.lit(run.name)).select(cols)
    info = run.write(LABEL, out_rows, ["game_id"], "amount", publishes=P.PUBLISHES)
    run.close(
        {
            "now": now.isoformat(),
            "branch": code["branch"],
            "paper_bet": "I211: the under at the close when the lean is 1.5+ points (no money)",
            "due_games": due["game_id"].to_list(),
            "outdoor_without_forecast": sorted(
                set(outdoor["game_id"].to_list()) - set(wx["game_id"].to_list())
            ),
            "bets": int(bets["bet_under"].sum()),
            "written": info,
        }
    )
    if send:
        sha = ledger.push(run.folder, f"paper bet run {run.name}")
        log.info("pushed %s to pcf-data at %s", run.name, sha[:12])
    return run


def grade(record: str = "live", clone=None, gateway: Gateway | None = None) -> dict[str, Any]:
    """The wind bet's record so far (the ledger's first forecast per game), against the closing
    total, with the shadow rules beside it."""
    rows = ledger.read(record, clone)
    if rows.is_empty() or "model" not in rows.columns:
        return {}
    rows = rows.filter(c("model") == LABEL)
    gateway = gateway or Gateway()
    g = gateway.view(datetime.now(UTC), D.CADENCE, {"game": ("schedule", "pregame", "result")})
    games = g.table("game").select(
        "game_id",
        close=c("total_line"),
        total=(c("home_score") + c("away_score")).cast(pl.Float64),
    )
    x = rows.join(games, on="game_id", how="inner").drop_nulls(["total", "close"])
    out: dict[str, Any] = {}
    for name in ("bet_under", "rule_wind15", "rule_rain"):
        b = x.filter(c(name))
        wins = int((b["total"] < b["close"]).sum())
        losses = int((b["total"] > b["close"]).sum())
        out[name] = {
            "bets": wins + losses,
            "wins": wins,
            "pushes": b.height - wins - losses,
            "units_at_110": round((wins * 100 / 110 - losses) / max(b.height, 1), 3),
        }
    return out
