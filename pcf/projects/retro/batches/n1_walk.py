# ruff: noqa: E501
"""Night batch N1, participation v2: the ideas that are new inputs to participation's champion
`trees_week` (next game's snap share), offered on the same rows through the same walk.

Discovery only (NIGHT_BATCHES.md, "How a batch runs"). The walk forecasts 2014-2024 (snap counts
start in 2013, so 2014 is the first season with a training season behind it): 2016-2024 are the
test seasons, 2014-2015 the earlier-seasons check (W14). Gains per season (W13) are saved to
`n1_walk_seasons.csv`. The 2025 vault is never read (backtest.run refuses it).
Every input is worked out from the gateway's view at the Saturday moment, except the closing
spread, which is known only at kickoff (validation-harness#F3): it is here only as the ceiling for
what a pregame read of the script could add, and can't ship.

Odds are the rows' own (IDEAS.md, written before this file); they aren't changed here. Pass rules,
written before the run (2026-11-28):

- I11, bye weeks over-forecast snaps (row: "A bye term improves held-out pinball, or the miss is
  gone on new seasons"; Claude 2026-11-15, low: the miss fades to under 0.3 points of share on new
  seasons). Inputs: `off_bye` (the team's rest is 13+ days) and `rest` (days). Graduates if the bye
  inputs beat `trees_week` on pinball on 2016-2024 (paired by week, 90% interval below 0).
  The miss is read under `trees_week` (actual less forecast on off-bye rows, points of share, 90%
  interval from resampled weeks): "gone" if it is within +-0.3 points on 2016-2024, and on
  2014-2015, which the lens (2016-2024) never saw. Claude's odds are scored on the miss: they hold
  if it is under 0.3 points.
- I15, share adjusted for the game's final margin (row: "A script-adjusted recent share beats
  `trees_week` on held-out pinball by more than the paired interval"; Claude 2026-11-15, high:
  ties, under 0.1%). Each past game's share less the average gap at that position, starter or not,
  in that margin band (under 14, 14-20, 21+), against games under 14, measured on the known games
  of last season and this one. Three offers: the adjusted last game, last 3 and last 8 in place of
  the raw ones; the adjusted ones beside the raw; the past margins themselves (last game, mean of
  the last 3), so the trees can adjust. Graduates if any offer beats `trees_week` on pinball,
  2016-2024, 90% interval below 0. Claude's odds hold if none does, or the gain is under 0.1%.
- I16, players' script tendencies, step 2 (row: "the interaction beats `trees_week` on the players
  with strong tendencies"; Claude 2026-11-15, medium: the tendencies repeat, the forecast gain
  doesn't arrive). A player's tendency: the slope of his share on his team's final margin over his
  active games last season and this one, shrunk with 8 games' worth of margin spread. The expected
  script: team form (this season's point difference a game, his team's less the opponent's), and
  as the ceiling the closing spread (can't ship). Offers: tendency, script and tendency x script.
  Strong tendencies: RBs and TEs (where they repeat, retro 2) in the top quarter of |tendency|.
  Graduates if the form offer beats `trees_week` on those rows (90% interval below 0) and doesn't
  lose on all rows (interval not above 0). Claude's odds hold if it doesn't graduate.
- I191, usage momentum (row's test is the yardstick's rest-of-season boards: `n1_momentum.py`).
  Here only a side look, not scored against its odds: the slope of his share over his last 6
  games this season, as a next-game input.

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n1_walk.py > projects/retro/batches/n1_walk.txt
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway
from pcf.data.tables.store import load
from pcf.experts.participation.common import known_shares
from pcf.experts.participation.features import FEATURES, WEEK
from pcf.experts.participation.twopart import TreesWeek
from pcf.validation import backtest, scores
from pcf.validation.compare import compare

c = pl.col
KEYS = ["gsis_id", "game_id"]
SEASONS = list(range(2014, 2025))
TEST = list(range(2016, 2025))
EARLY = [2014, 2015]
HERE = Path(__file__).parent
CACHE = get_config().zone("interim") / "n1_participation_v2"
LAMBDA = 8 * 14.0**2  # shrinkage: 8 games' worth of margin spread (SD about 14 points)
BAND = pl.when(c("abs_margin") >= 21).then(2).when(c("abs_margin") >= 14).then(1).otherwise(0)


def _margins(view, seasons: list[int]) -> pl.DataFrame:
    """Each known game's final margin from each team's side."""
    g = view.table("game", seasons=seasons)
    if "home_score" not in g.columns:
        return pl.DataFrame(schema={"game_id": pl.String, "team": pl.String, "margin": pl.Float64})
    g = g.filter(c("home_score").is_not_null())
    m = (c("home_score") - c("away_score")).cast(pl.Float64)
    return pl.concat([
        g.select("game_id", team="home_team", margin=m),
        g.select("game_id", team="away_team", margin=-m),
    ])  # fmt: skip


class Offered(TreesWeek):
    """`trees_week`, with every N1 candidate worked out from what's known at the moment."""

    def features(self, view, games):
        rows = super().features(view, games)
        season = int(games["season"].max())
        seasons = [season - 1, season]
        pg = view.table("player_game", seasons=seasons)
        known = known_shares(pg, ["team", "position", "depth"]).join(
            _margins(view, seasons), on=["game_id", "team"], how="left"
        )
        known = known.with_columns(
            abs_margin=c("margin").abs(), starter=(c("depth") == 1).fill_null(False)
        ).with_columns(band=BAND)
        # I15: the average gap in share by margin band, against close games, among active games
        act = known.filter(c("active") & c("margin").is_not_null())
        cell = act.group_by("position", "starter", "band").agg(m=c("share").mean(), n=pl.len())
        close = cell.filter(c("band") == 0).select("position", "starter", m0="m")
        gap = cell.join(close, on=["position", "starter"], how="left").with_columns(
            gap=pl.when(c("n") >= 30).then(c("m") - c("m0")).otherwise(0.0).fill_null(0.0)
        )
        known = known.join(gap.select("position", "starter", "band", "gap"), on=["position", "starter", "band"], how="left")
        known = known.with_columns(
            adj=pl.when(c("active") & c("margin").is_not_null()).then(c("share") - c("gap").fill_null(0.0)).otherwise(c("share"))
        ).sort("gsis_id", "season", "week")
        this = c("season") == season
        played = c("active") & c("margin").is_not_null()
        mdev = c("margin") - c("margin").filter(played).mean()
        sdev = c("share") - c("share").filter(played).mean()
        hist = known.group_by("gsis_id").agg(
            last_game_adj=c("adj").last(),
            last3_adj=c("adj").tail(3).mean(),
            last8_adj=c("adj").tail(8).mean(),
            last_margin=c("abs_margin").last(),
            margin3=c("abs_margin").tail(3).mean(),
            tendency=(mdev * sdev).filter(played).sum() / ((mdev**2).filter(played).sum() + LAMBDA),
            mom_y=c("share").filter(this).tail(6),
        )
        # I191's side look: the least-squares slope of the share over the last 6 games this season
        mom = []
        for ys in hist["mom_y"].to_list():
            ys = [] if ys is None else ys
            if len(ys) >= 3:
                x = np.arange(len(ys), dtype=float)
                mom.append(float(np.polyfit(x, np.asarray(ys, dtype=float), 1)[0]))
            else:
                mom.append(0.0)
        hist = hist.drop("mom_y").with_columns(momentum6=pl.Series(mom, dtype=pl.Float64))
        # I11: rest days from the schedule; I16: team form from this season's known results
        sched = view.table("game", seasons=[season]).filter(c("game_id").is_in(games["game_id"].implode()))
        sides = pl.concat([
            sched.select("game_id", team="home_team", opponent="away_team", rest=c("home_rest").cast(pl.Float64)),
            sched.select("game_id", team="away_team", opponent="home_team", rest=c("away_rest").cast(pl.Float64)),
        ])  # fmt: skip
        diff = _margins(view, [season]).group_by("team").agg(diff=c("margin").mean())
        sides = (
            sides.join(diff, on="team", how="left")
            .join(diff.select(opponent="team", them="diff"), on="opponent", how="left")
            .with_columns(form=c("diff").fill_null(0.0) - c("them").fill_null(0.0))
            .select("game_id", "team", "rest", "form")
        )
        rows = rows.join(hist, on="gsis_id", how="left").join(sides, on=["game_id", "team"], how="left")
        rows = rows.with_columns(
            last_game_adj=pl.coalesce("last_game_adj", "last_game"),
            last3_adj=pl.coalesce("last3_adj", "last3"),
            last8_adj=pl.coalesce("last8_adj", "last8"),
            off_bye=(c("rest") >= 13).fill_null(False).cast(pl.Float64),
        )
        fill = ["last_margin", "margin3", "tendency", "momentum6", "rest", "form"]
        rows = rows.with_columns(c(x).cast(pl.Float64).fill_nan(None).fill_null(0.0) for x in fill)
        return rows.with_columns(tend_form=c("tendency") * c("form"))


def with_close(feats: pl.DataFrame) -> pl.DataFrame:
    """The closing spread from the player's team's side (its expected margin). Not known Saturday."""
    g = load("game", parts=["pregame", "schedule"], seasons=SEASONS).select("game_id", "home_team", spread="spread_line")
    f = feats.join(g, on="game_id", how="left")
    close = pl.when(c("team") == c("home_team")).then(c("spread")).otherwise(-c("spread"))
    return f.with_columns(close=close.fill_null(0.0)).with_columns(tend_close=c("tendency") * c("close")).drop("home_team", "spread")


BASE = [*FEATURES, *WEEK]
RAW = ["last_game", "last3", "last8"]
ADJ = ["last_game_adj", "last3_adj", "last8_adj"]
OFFERS = {
    "as it is": BASE,
    "I11 + bye": [*BASE, "off_bye", "rest"],
    "I15 adjusted in place of raw": [x if x not in RAW else ADJ[RAW.index(x)] for x in BASE],
    "I15 + adjusted beside raw": [*BASE, *ADJ],
    "I15 + past margins": [*BASE, "last_margin", "margin3"],
    "I16 + tendency x form": [*BASE, "tendency", "form", "tend_form"],
    "I16 + tendency x close (can't ship)": [*BASE, "tendency", "close", "tend_close"],
    "I191 + momentum (side look)": [*BASE, "momentum6"],
}


def option(cols: list[str]):
    class Option(TreesWeek):
        columns = cols

    return Option


def interval(v: np.ndarray, steps: np.ndarray, seed: int = 0) -> tuple[float, float, float]:
    """Mean and 90% interval, resampling whole weeks."""
    u, g = np.unique(steps, return_inverse=True)
    s, n = np.bincount(g, v), np.bincount(g)
    draws = np.random.default_rng(seed).multinomial(len(u), np.full(len(u), 1 / len(u)), size=2000)
    boot = (draws @ s) / (draws @ n)
    return float(s.sum() / n.sum()), *np.quantile(boot, [0.05, 0.95])


def main() -> None:
    t0 = time.perf_counter()
    if (CACHE / "features.parquet").exists():
        feats, targets = backtest.load_features(CACHE)
        bt = None
        print("features: from the cache", flush=True)
    else:
        bt = backtest.run(Offered(), Gateway(), SEASONS, refit="season")
        backtest.save_features(bt, CACHE)
        feats, targets = bt.features, bt.targets
        print(f"features built in {time.perf_counter() - t0:.0f} s", flush=True)
    gw = Gateway()
    e0 = Offered()
    first = max(get_config().seasons.first_train, e0.first_train or 0)
    every = backtest.steps(gw.calendar, e0.cadence, range(min(first, SEASONS[0]), SEASONS[-1] + 1), e0.run, e0.event)
    test = [s.index for s in every if s.season in SEASONS]
    feats = with_close(feats)
    print(f"rows {feats.height:,}", flush=True)

    ctx = feats.select(*KEYS, "position", "depth1", "off_bye", "rest", "tendency", "form", "close", "momentum6").with_columns(
        season=c("game_id").str.slice(0, 4).cast(pl.Int32)
    )
    runs = {}
    for name, cols in OFFERS.items():
        t = time.perf_counter()
        e = option(cols)()
        pred = backtest.walk(e, feats, targets, every, test, "season", backtest.HALF_LIFE)
        h = backtest.standard(e, pred).join(targets.select(*KEYS, "y"), on=KEYS, how="left")
        h = scores.row_losses(h, e.kind).filter(c("y").is_not_null())
        runs[name] = h.join(ctx, on=KEYS).with_columns(step=c("game_id").str.slice(0, 7))
        print(f"done: {name} ({time.perf_counter() - t:.0f} s)", flush=True)

    base = runs["as it is"]
    strong_cut = base.filter(c("position").is_in(["RB", "TE"]))["tendency"].abs().quantile(0.75)
    groups = {
        "all": c("y").is_not_null(),
        **{p: c("position") == p for p in ("QB", "RB", "WR", "TE")},
        "off a bye": c("off_bye") == 1,
        "RB/TE strong tendency": c("position").is_in(["RB", "TE"]) & (c("tendency").abs() >= strong_cut),
    }
    print(f"\nStrong tendency cut (RB/TE top quarter of |tendency|): {strong_cut:.5f} share per point of margin")
    print("\nPaired by week against `as it is` (trees_week), pinball x100, 90% interval; negative is better")
    per_season = []
    for window, ss in (("2016-2024", TEST), ("2014-2015 (earlier seasons)", EARLY)):
        print(f"\n== {window}")
        for k, v in runs.items():
            if k == "as it is":
                continue
            print(k)
            for g, ex in groups.items():
                a, b = v.filter(ex & c("season").is_in(ss)), base.filter(ex & c("season").is_in(ss))
                if a.is_empty():
                    continue
                r = compare(a, b, KEYS, "step", (k, "as it is"))
                print(f"  {g:<24} {r.diff * 100:+.4f} ({r.lo * 100:+.4f} to {r.hi * 100:+.4f}) = {100 * r.diff / b['loss'].mean():+.2f}% of the loss; {r.rows:,} rows")
    for k, v in runs.items():
        if k == "as it is":
            continue
        for s in SEASONS:
            for g in ("all", "off a bye", "RB/TE strong tendency"):
                ex = groups[g] & (c("season") == s)
                a, b = v.filter(ex), base.filter(ex)
                if a.is_empty():
                    continue
                r = compare(a, b, KEYS, "step", (k, "as it is"))
                per_season.append({"offer": k, "rows_in": g, "season": s, "gain_x100": r.diff * 100, "lo": r.lo * 100, "hi": r.hi * 100,
                                   "pct_of_loss": 100 * r.diff / b["loss"].mean(), "rows": r.rows})  # fmt: skip
    pl.DataFrame(per_season).write_csv(HERE / "n1_walk_seasons.csv")

    # I11's miss under trees_week: actual less forecast on off-bye rows, points of share
    print("\nI11: the miss under trees_week, actual less forecast (points of share), 90% interval by weeks")
    b = base.with_columns(r=(c("y") - c("mean")) * 100)
    for label, ex in (("off a bye, 2016-2024", (c("off_bye") == 1) & c("season").is_in(TEST)),
                      ("not off a bye, 2016-2024", (c("off_bye") == 0) & c("season").is_in(TEST)),
                      ("off a bye, 2014-2015", (c("off_bye") == 1) & c("season").is_in(EARLY)),
                      ("not off a bye, 2014-2015", (c("off_bye") == 0) & c("season").is_in(EARLY))):  # fmt: skip
        sub = b.filter(ex)
        m, lo, hi = interval(sub["r"].to_numpy(), sub["step"].to_numpy())
        print(f"  {label:<26} {m:+.2f} ({lo:+.2f} to {hi:+.2f}); {sub.height:,} rows")
    gap = []
    for s in SEASONS:
        on = b.filter((c("off_bye") == 1) & (c("season") == s))["r"].mean()
        off = b.filter((c("off_bye") == 0) & (c("season") == s))["r"].mean()
        gap.append(f"{s}: {on:+.2f} (others {off:+.2f})")
    print("  by season, off a bye: " + "; ".join(gap))
    for p in ("QB", "RB", "WR", "TE"):
        sub = b.filter((c("off_bye") == 1) & c("season").is_in(TEST) & (c("position") == p))
        m, lo, hi = interval(sub["r"].to_numpy(), sub["step"].to_numpy())
        print(f"  off a bye, {p}, 2016-2024: {m:+.2f} ({lo:+.2f} to {hi:+.2f}); {sub.height:,} rows")
    print(f"\ntotal {time.perf_counter() - t0:.0f} s")


if __name__ == "__main__":
    main()
