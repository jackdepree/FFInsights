"""I1390: a mover's new contract beside the shipped preseason projections, without and with the
expert rankings.

A mover is a WR or TE with a veteran deal for season Y, dated by the wire before the first game,
with a team other than his last one. The projections are each player's forecast for Week 1:
player-opportunity's targets (no rankings) and fantasy-projections' PPR points (it blends the
experts' rankings in).

    PYTHONPATH=src uv run python projects/team-capital/i1390.py check|run
"""

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R

from pcf.experts.team_capital import data as D
from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import panel as P

c = pl.col
YEARS = range(2016, 2025)
FORECASTS = {
    "without rankings": ("player-opportunity", 3, "targets", 1),
    # its history starts at week 2 of 2021 (2024 at week 4): the first projection, as D14 read it
    "with rankings": ("fantasy-projections/ecr_blend", 1, "fantasy_points_ppr", 2),
}
INPUTS = {
    **D.TABLES,
    "player_game": ("roster", "stats", "snaps"),
    "game": ("schedule",),
    **{m: v for m, v, *_ in FORECASTS.values()},
}


def build() -> pl.DataFrame:
    """One row per mover and season: the new deal's cap share, the two forecasts, last season's
    target share, and the season's target share and PPR points a game (the outcomes)."""
    gw = R.gateway()
    end = gw.view(R.END, "offseason_events", INPUTS)
    games = end.table("player_game", list(range(2015, 2025)))
    games = games.join(gw.calendar.games.filter(c("game_type") == "REG").select("game_id"),
                       on="game_id", how="semi")  # fmt: skip
    games = games.filter((c("offense_snaps") > 0) & c("position").is_in(["WR", "TE"]))
    team = end.table("player_game", list(range(2015, 2025)), ["game_id", "team", "targets"])
    team = team.group_by("game_id", "team").agg(all=c("targets").sum())
    games = games.join(team, on=["game_id", "team"])
    season = games.sort("week").group_by("gsis_id", "season", maintain_order=True).agg(
        share=(c("targets").fill_null(0) / c("all")).mean(),
        ppr=c("fantasy_points_ppr").mean(),
        last_team=c("team").last(),
        position=c("position").last(),
    )
    out = []
    for year in YEARS:
        first = P.kickoff(year, gw)
        view = gw.view(first, "offseason_events", INPUTS)
        deals = D.deals(view).filter(
            (c("season") == year) & c("veteran") & (c("signed_on") < first.date())
        ).sort("apy", "contract_id").unique("gsis_id", keep="last", maintain_order=True)
        movers = deals.with_columns(team=c("team").str.split("/").list.first()).join(
            season.filter(c("season") == year - 1).select(
                "gsis_id", "last_team", "position", share_last="share"
            ),
            on="gsis_id",
        ).filter(c("team") != c("last_team"))
        row = movers.select(
            "gsis_id", "team", "position", "share_last",
            lpay=c("cap_pct").clip(lower_bound=0.1).log(), season=pl.lit(year, pl.Int32),
        )  # fmt: skip
        for name, (model, version, quantity, week) in FORECASTS.items():
            fc = gw.view(R.END, "offseason_events", {model: version}).output(model)
            fc = fc.filter(
                (c("quantity") == quantity)
                & (c("game_id").str.slice(0, 4).cast(pl.Int32) == year)
                & (c("game_id").str.slice(5, 2).cast(pl.Int32) <= week)
            )
            fc = fc.group_by("gsis_id").agg(c("mean").mean().alias(name))
            row = row.join(fc, on="gsis_id", how="left")
        out.append(row.join(season.select("gsis_id", "season", "share", "ppr"),
                            on=["gsis_id", "season"], how="left"))  # fmt: skip
    return pl.concat(out)


def test(m: pl.DataFrame, forecast: str, outcome: str, y: np.ndarray | None = None,
         lpay: np.ndarray | None = None, copies: int = F.COPIES, draws: int = F.DRAWS):  # fmt: skip
    """Walk forward: the outcome from the forecast and last season's share, with and without the
    new deal's pay. Returns (gain, shuffled gains); tests every season with an earlier one."""
    x = m.filter(c(forecast).is_not_null() & c(outcome).is_not_null() & c("share_last").is_not_null())
    x = x.sort("season", "gsis_id")
    season = x["season"].to_numpy()
    yy = x[outcome].to_numpy() if y is None else y
    pay = x["lpay"].to_numpy() if lpay is None else lpay
    te = (x["position"] == "TE").cast(pl.Float64).to_numpy()
    base = np.column_stack([x[forecast].to_numpy(), x["share_last"].to_numpy(), te])
    tests = [int(s) for s in np.unique(season) if s > season.min()]
    ids = x["gsis_id"].to_numpy()
    b = F.ols_walk(base, yy, season, tests)
    keys = (x["season"].cast(pl.String) + x["position"]).to_numpy()
    new = F.ols_walk(np.column_stack([base, pay]), yy, season, tests)
    real = F.gain(yy, b, new, ids, season, draws=draws)
    fake = [
        F.gain(yy, b, F.ols_walk(np.column_stack([base, F.shuffle_within(pay, keys, s)]), yy, season,
                                 tests), ids, season, draws=2)["gain"]
        for s in range(copies)
    ]  # fmt: skip
    return real, fake, x


def holds(real: dict, fake: list[float]) -> bool:
    return real["lo"] > 0 and real["gain"] > max(fake)


def check() -> None:
    m = R.cached("i1390", build)
    for forecast, outcome in (("without rankings", "share"), ("with rankings", "ppr")):
        real, _, x = test(m, forecast, outcome)
        season = x["season"].to_numpy()
        base = np.column_stack([np.ones(x.height), x[forecast].to_numpy(), x["share_last"].to_numpy()])
        fitted = base @ np.linalg.lstsq(base, x[outcome].to_numpy(), rcond=None)[0]
        resid = x[outcome].to_numpy() - fitted
        pay = x["lpay"].to_numpy()
        z = (pay - pay.mean()) / pay.std()
        for name, gain in (("nothing", 0.0), ("planted 2% (brief's middle)", 0.02),
                           ("planted 6%", 0.06)):  # fmt: skip
            n = 0
            for rep in range(40):
                rng = np.random.default_rng(rep)
                noise = F.shuffle_within(resid, season, rep)
                y = fitted + noise + np.sqrt(gain * np.var(resid)) * z
                real, fake, _ = test(m, forecast, outcome, y=y, draws=300)
                n += holds(real, fake)
            print(f"I1390 {forecast}, {name}: holds in {n}/40 ({x.height} movers, seasons "
                  f"{int(season.min())}-{int(season.max())})", flush=True)  # fmt: skip


def run() -> None:
    m = R.cached("i1390", build)
    for forecast, outcomes in (("without rankings", ("share", "ppr")), ("with rankings", ("ppr", "share"))):
        for outcome in outcomes:
            real, fake, x = test(m, forecast, outcome)
            z = x["lpay"].to_numpy()
            print(f"{forecast}, {outcome}: {F.show(real)}; shuffled max {max(fake):+.2f}; holds "
                  f"{holds(real, fake)}; movers {x.height}")  # fmt: skip


if __name__ == "__main__":
    {"check": check, "run": run}[sys.argv[1]]()
