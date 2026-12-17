"""Step 3: keep nflverse's expected points and win probability, or refit them walk-forward?

    python projects/expectation-audit/build/step3.py fit    # our EP and WP for every play
    python projects/expectation-audit/build/step3.py wp     # neutral flags and team-season rates
    python projects/expectation-audit/build/step3.py ep     # team-efficiency on corrected EPA

`fit` trains each season on up to ten earlier ones (1999 keeps nflverse's: nothing earlier).
`ep` rebuilds `team_game.efficiency` in this worktree's own data copy from corrected EPA, reruns
team-efficiency, then puts the original table back.
"""

from __future__ import annotations

import importlib
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()

from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.data.clean import standard  # noqa: E402
from pcf.data.sources.nflverse import scan  # noqa: E402

c = pl.col
SEASONS = list(range(1999, 2025))
TRAIN_SEASONS = 10
EP_X = [
    "down", "ydstogo", "yardline_100", "half_seconds_remaining", "goal_to_go",
    "posteam_timeouts_remaining", "defteam_timeouts_remaining", "home",
]  # fmt: skip
WP_X = [
    "down", "ydstogo", "yardline_100", "half_seconds_remaining", "game_seconds_remaining",
    "score_differential", "posteam_timeouts_remaining", "defteam_timeouts_remaining", "home",
]  # fmt: skip
COLS = [
    "game_id", "play_id", "season", "season_type", "posteam", "defteam", "home_team", "game_half",
    "qtr", "down", "ydstogo", "yardline_100", "goal_to_go", "half_seconds_remaining",
    "game_seconds_remaining", "score_differential", "posteam_timeouts_remaining",
    "defteam_timeouts_remaining", "result", "play_type", "td_team", "touchdown",
    "field_goal_result", "safety", "ep", "wp",
]  # fmt: skip
EFFICIENCY = ["off_next3_change", "def_next3_ridge", "off_rest_change", "def_rest_ridge"]


def work() -> Path:
    path = get_config().zone("interim") / "expectation_audit"
    path.mkdir(parents=True, exist_ok=True)
    return path


def season_plays(season: int) -> pl.DataFrame:
    """A season's plays with the two targets: the next score in the half, signed for the
    play's offense (nflfastR's expected-points target, in points), and whether the offense won."""
    p = scan("pbp", [season]).select(COLS).collect()
    p = p.with_columns(c("season").cast(pl.Int64), c("play_id").cast(pl.Float64))
    p = standard.standard_teams(p, "posteam", "defteam", "home_team", "td_team")
    home = (c("posteam") == c("home_team")).cast(pl.Float64)
    points = (
        pl.when(c("touchdown") == 1).then(7)
        .when(c("field_goal_result") == "made").then(3)
        .when(c("safety") == 1).then(2)
    )  # fmt: skip
    who = (
        pl.when(c("touchdown") == 1).then(c("td_team"))
        .when(c("field_goal_result") == "made").then(c("posteam"))
        .when(c("safety") == 1).then(c("defteam"))
    )
    p = p.sort("game_id", "play_id").with_columns(home=home, _points=points, _who=who)
    p = p.with_columns(
        c("_points", "_who").fill_null(strategy="backward").over("game_id", "game_half")
    )
    return p.with_columns(
        next_score=pl.when(c("_points").is_null()).then(0.0)
        .when(c("_who") == c("posteam")).then(c("_points").cast(pl.Float64))
        .otherwise(-c("_points").cast(pl.Float64)),
        win=pl.when(c("result") == 0).then(0.5)
        .when((c("result") > 0) == (c("home") == 1)).then(1.0)
        .otherwise(0.0),
    )  # fmt: skip


def scrimmage(p: pl.DataFrame) -> pl.DataFrame:
    return p.filter(
        c("down").is_not_null()
        & c("posteam").is_not_null()
        & c("play_type").is_in(["run", "pass", "punt", "field_goal"])
    )


def fit() -> None:
    plays = {s: season_plays(s) for s in SEASONS}
    out = []
    for s in SEASONS[1:]:
        train = pl.concat([scrimmage(plays[t]) for t in SEASONS if s - TRAIN_SEASONS <= t < s])
        train = train.filter(c("season_type") == "REG")
        every = plays[s]
        target = every.filter(c("posteam").is_not_null())
        ep = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.08, random_state=0)
        ep.fit(train.select(EP_X).to_numpy().astype(float), train["next_score"].to_numpy())
        decided = train.filter(c("win") != 0.5)
        wp = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, random_state=0)
        wp.fit(decided.select(WP_X).to_numpy().astype(float), decided["win"].to_numpy().astype(int))
        out.append(
            target.select("season", "game_id", "play_id").with_columns(
                ep_pit=pl.Series(ep.predict(target.select(EP_X).to_numpy().astype(float))),
                wp_pit=pl.Series(
                    wp.predict_proba(target.select(WP_X).to_numpy().astype(float))[:, 1]
                ),
            )
        )
        print(s, out[-1].height, flush=True)
    pl.concat(out).write_parquet(work() / "epwp.parquet")


def joined(season: int) -> pl.DataFrame:
    pit = pl.read_parquet(work() / "epwp.parquet").filter(c("season") == season)
    return season_plays(season).join(
        pit.drop("season"), on=["game_id", "play_id"], how="left", maintain_order="left"
    )


def wp_check() -> None:
    lines, teams = [], []
    for s in range(2010, 2025):
        p = joined(s).filter(
            c("season_type") == "REG", c("play_type").is_in(["run", "pass"]),
            c("wp").is_not_null(), c("wp_pit").is_not_null(),
        )  # fmt: skip
        sit = c("down").is_between(1, 3) & (c("half_seconds_remaining") > 120) & (c("qtr") <= 4)
        p = p.with_columns(
            nv=(c("wp").is_between(0.2, 0.8) & sit).fill_null(False),
            pit=(c("wp_pit").is_between(0.2, 0.8) & sit).fill_null(False),
            is_pass=(c("play_type") == "pass").cast(pl.Float64),
        )
        lines.append(
            {
                "season": s,
                "flip_pct": 100 * p.select((c("nv") != c("pit")).mean()).item(),
                "nv_share": p["nv"].mean(),
                "pit_share": p["pit"].mean(),
                "wp_gap": p.select((c("wp") - c("wp_pit")).abs().mean()).item(),
            }
        )
        teams.append(
            p.group_by("season", "posteam").agg(
                nv=c("is_pass").filter("nv").mean(),
                pit=c("is_pass").filter("pit").mean(),
                odd=c("is_pass").filter(c("nv") & (c("play_id") % 2 == 1)).mean(),
                even=c("is_pass").filter(c("nv") & (c("play_id") % 2 == 0)).mean(),
            )
        )
    with pl.Config(tbl_rows=20, float_precision=3):
        print(pl.DataFrame(lines))
    t = pl.concat(teams)
    print(
        "team-season neutral pass rate: correlation nflverse vs ours",
        round(t.select(pl.corr("nv", "pit")).item(), 4),
        "| mean gap", round((t["nv"] - t["pit"]).abs().mean(), 4),
        "| sd across teams", round(t["nv"].std(), 4),
        "| split-half correlation (nflverse flags)", round(t.select(pl.corr("odd", "even")).item(), 3),
    )  # fmt: skip


def corrected(plays: pl.DataFrame) -> pl.DataFrame:
    """(game_id, play_id, shift): what to add to nflverse's EPA to get ours. EPA is the value
    after less the value before, so the shift is -(gap after - gap before), gap = theirs - ours.
    The value after a score or a half's last play carries no gap. Only plays with a down count: ours
    is fit on those (kickoffs and extra points carry no gap; the next play with a down is "after")."""
    p = plays.filter(
        c("ep").is_not_null(), c("ep_pit").is_not_null(), c("posteam").is_not_null(),
        c("down").is_not_null(),
    )  # fmt: skip
    p = p.sort("game_id", "play_id").with_columns(gap=c("ep") - c("ep_pit"))
    scored = (
        (c("touchdown") == 1) | (c("field_goal_result") == "made") | (c("safety") == 1)
    ).fill_null(False)
    after = pl.when(scored).then(0.0).otherwise(
        pl.when(c("posteam").shift(-1) == c("posteam"))
        .then(c("gap").shift(-1))
        .otherwise(-c("gap").shift(-1))
        .over("game_id", "game_half")
    )
    return p.select("game_id", "play_id", shift=-(after.fill_null(0.0) - c("gap")))


def ep_check() -> None:
    from pcf.core import contract
    from pcf.data.tables import efficiency
    from pcf.validation import backtest

    # the module: the package also exports a function called `build`
    build = importlib.import_module("pcf.data.tables.build")
    pit = pl.read_parquet(work() / "epwp.parquet")
    shifts = pl.concat([corrected(joined(s)) for s in pit["season"].unique().sort()])
    print("EPA shift: mean", shifts["shift"].mean(), "sd", shifts["shift"].std())

    table = get_config().zone("tables") / "team_game" / "efficiency"
    if not table.exists():
        raise FileNotFoundError(table)
    keep = work() / "efficiency_keep"
    shutil.rmtree(keep, ignore_errors=True)
    shutil.copytree(table, keep)
    original = build._efficiency_plays

    def plays_of(season: int) -> pl.DataFrame:
        p = original(season)
        return (
            p.with_columns(c("play_id").cast(pl.Float64))
            .join(shifts, on=["game_id", "play_id"], how="left", maintain_order="left")
            .with_columns(epa=c("epa") + c("shift").fill_null(0.0))
            .drop("shift")
        )

    def run(label: str) -> None:
        for v in EFFICIENCY:
            cls = contract.find("team-efficiency", v)
            bt = backtest.run(cls(), seasons=list(range(2016, 2025)), refit="season")
            bt.history.write_parquet(work() / "pred" / f"eff_{label}_{v}.parquet")
            print(label, v, bt.history.shape, flush=True)

    have = [s for s in build.local_seasons("pbp") if s <= 2024]

    def rebuild(source) -> None:
        with tempfile.TemporaryDirectory() as fresh:  # models refit, never the cached ones
            rows = []
            for s in have:
                models = efficiency.models_for(s, build.local_seasons("pbp"), source, Path(fresh))
                if models is not None:
                    rows.append(efficiency.efficiency_rows(efficiency.apply_models(source(s), models)))
        part = pl.concat(rows)
        build.efficiency_season = lambda s: part.filter(c("season") == s) if s in part["season"] else None
        build.build_efficiency(have)

    # Both sides from today's raw play-by-play: the stored table is older than nflverse's last
    # revision of its EPA, which would otherwise be read as part of the swap.
    try:
        rebuild(original)
        run("old")
        rebuild(plays_of)
        run("ep")
    finally:
        shutil.rmtree(table)
        shutil.copytree(keep, table)
        print("original efficiency table restored", flush=True)


if __name__ == "__main__":
    np.random.seed(0)
    {"fit": fit, "wp": wp_check, "ep": ep_check}[sys.argv[1]]()
