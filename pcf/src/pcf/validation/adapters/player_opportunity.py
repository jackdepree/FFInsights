"""player-opportunity live (decision 0085): the build's own rows, rungs, picks and ranges, with the
test season moved to the live one.

- **Next game** (`targets`, `carries`, `opps`): rung 2's Saturday form, unconditional, mean and
  q10-q90 (decision 0066).
- **Rest of season** (`ros_*`): rung 2's Saturday form per team game left (decision 0077).

participation's forecasts for the games due come from this run (`needs`); for the training seasons
they come from its saved histories, which stop at 2024. So the player rungs are fit on 2016-2024:
there is no walk-forward participation for 2025 (making it would open the vault). His state and
the team's volume read 2025 as past games.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime

import polars as pl

from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.composites.player_opportunity import ros as R
from pcf.data.gateway import END_OF_TIME, Gateway
from pcf.validation import live
from pcf.validation.adapters import common as A

c = pl.col
ID = "player-opportunity"
VERSION, ROS_VERSION = "rung2_saturday", "rung2_saturday"
TARGETS = ("targets", "carries", "opps")
POSITIONS = ("RB", "WR", "TE")
NEXT_JOB, ROS_JOB = "participation/trees_week", "participation/lasso_rest"

_past: dict[int, tuple[pl.DataFrame, pl.DataFrame]] = {}  # finished seasons, read once


def games(season: int, moment: datetime, due: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The build's rostered rows and team-games from 2013 through the games due, as known at
    `moment`: finished seasons whole, this season's known games and the games due. A game due has
    no stats yet; its team totals are set to 0, which only its own row holds (every state is
    taken from games strictly before)."""
    for s in range(F.FIRST, season):
        if s not in _past:
            _past[s] = F._one_season(s)
    pg, tg = F._one_season(season, moment)
    ids = due["game_id"].implode()
    is_due = c("game_id").is_in(ids)
    known = tg.filter(c("team_targets").is_not_null())["game_id"].unique().implode()
    keep = c("game_id").is_in(known) | is_due
    tg = tg.filter(keep).with_columns(
        pl.when(is_due).then(0).otherwise(c(x)).alias(x) for x in ("team_targets", "team_carries")
    )
    pg = pg.filter(keep).with_columns(
        pl.when(is_due).then(0).otherwise(c(x)).alias(x)
        for x in ("targets", "carries", "des", "und", "offense_snaps")
    )
    pg = pg.with_columns(
        played=pl.when(is_due).then(False).otherwise(c("played")),
        snap_share=pl.when(is_due).then(0.0).otherwise(c("snap_share")),
    )
    parts_pg = [_past[s][0] for s in range(F.FIRST, season)] + [pg]
    parts_tg = [_past[s][1] for s in range(F.FIRST, season)] + [tg]
    pg = pl.concat(parts_pg, how="diagonal_relaxed")
    tg = pl.concat(parts_tg, how="diagonal_relaxed")
    weeks = F.week_index(tg)
    return (
        pg.join(weeks, on=["season", "week"]).sort("gsis_id", "gw"),
        tg.join(weeks, on=["season", "week"]).sort("team", "gw"),
    )


def participation_rows(live_rows: pl.DataFrame) -> pl.DataFrame:
    """participation's saved histories, plus this run's forecasts for the games due."""
    now = live_rows.select(
        *B.KEYS,
        part_as_of="as_of",
        part_train_end="train_end",
        snap_hat="if_nonzero_mean",
        p_snap="p_nonzero",
        share_hat="mean",
    )
    saved = B.participation().join(now, on=B.KEYS, how="anti")
    return pl.concat([saved, now], how="diagonal_relaxed")


def frame_at(
    season: int, moment: datetime, due: pl.DataFrame, part: pl.DataFrame
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The build's rows with the team volume forecast (`team_*_sat`), and the team-games."""
    pg, tg = games(season, moment, due)
    t = F.team_games(tg)
    d = B.assemble(pg, t, part)
    # the player rungs are fit where participation has a walk-forward history
    d = d.filter((c("season") <= F.LAST) | (c("season") == season))
    seasons = [*range(2014, F.LAST + 1), *([season] if season > F.LAST else [])]
    return B.with_team_hat(d, t, seasons, line=False, suffix="_sat"), t


def next_game(d: pl.DataFrame, season: int, due: pl.DataFrame) -> pl.DataFrame:
    """The games due's rows: gsis_id, game_id, quantity, mean, q10-q90, as the build's history
    (`run.save_history`) makes them."""
    walk = [*B.WALK, *([season] if season not in B.WALK else [])]
    picked, _ = B.pick_alpha(d, 1, team="_sat", walk=walk, test=[season])
    # the ranges' walk uses the rung 1 pick the build used most (a_mode, fixed on 2019-2024)
    _, picks = B.pick_alpha(d.filter(c("season") <= F.LAST), 1)
    a1 = [v["targets"] for v in picks.values()]
    a_mode = max(set(a1), key=a1.count)
    ranges_walk = B.rung_preds(d, 1, a_mode, [s for s in B.WALK if s < season], 2016, team="_sat")
    y = d.select(*B.KEYS, "season", "pos", "played", *TARGETS)
    j = picked.join(due.select("game_id"), on="game_id", how="semi").join(
        d.select(*B.KEYS, "pos", p_use=c("p_snap").fill_null(c("p_si"))), on=B.KEYS
    )
    out = []
    for target in TARGETS:
        for pos in POSITIONS:
            train = ranges_walk.join(y, on=B.KEYS).filter(
                (c("season") < season) & (c("pos") == pos) & c("played")
            )
            phi = M.dispersion(
                train[target].to_numpy().astype(float), train[f"{target}_pred"].to_numpy()
            )
            rows = j.filter(c("pos") == pos)
            if rows.is_empty():
                continue
            m, p = rows[f"{target}_pred"].to_numpy(), rows["p_use"].to_numpy()
            q = M.quantiles(M.cdf(m, phi, p))
            out.append(
                rows.select(*B.KEYS).with_columns(
                    quantity=pl.lit(target),
                    mean=pl.Series(m * p),
                    q10=pl.Series(q[:, 0]),
                    q50=pl.Series(q[:, 1]),
                    q90=pl.Series(q[:, 2]),
                )
            )
    return pl.concat(out)


def rest_of_season(
    d: pl.DataFrame,
    t: pl.DataFrame,
    season: int,
    due: pl.DataFrame,
    rest: pl.DataFrame,
    schedule: pl.DataFrame,
) -> pl.DataFrame:
    """The games due's rows: `ros_*` per team game over the rest of the regular season, as
    `save2.ros_history` makes them. `schedule` is every team-game of every season (team, season,
    gw, game_id), for the games left."""
    d = R.with_rest(d, t, rest=rest, schedule=schedule)
    _, picks = B.pick_alpha(d.filter(c("season") <= F.LAST), 1)
    picks = picks[2019]  # the build's fixed rest-of-season weights
    last = min(season - 1, F.LAST)
    walks = [
        R.rung(d, 2, picks, [2016], 2014, team="_sat"),
        R.rung(d, 2, picks, list(range(2017, last + 1)), 2016, team="_sat"),
    ]
    if season > 2016:
        walks.append(R.rung(d, 2, picks, [season], 2016, team="_sat"))
    r2 = pl.concat(walks).unique(B.KEYS, keep="first", maintain_order=True)
    out = []
    for target in TARGETS:
        rg = R.range_walk(d, r2, f"{target}_pred", f"ros_{target}", [season])
        out.append(
            rg.join(due.select("game_id"), on="game_id", how="semi").select(
                *B.KEYS,
                quantity=pl.lit(f"ros_{target}"),
                mean=c("m"),
                q10="q10",
                q50="q50",
                q90="q90",
            )
        )
    return pl.concat(out)


def schedule_of(gateway: Gateway, season: int) -> pl.DataFrame:
    """Every regular-season team-game with the build's week order (`gw`)."""
    s = gateway.view(END_OF_TIME, "in_season", {"team_game": ("schedule",)}).table("team_game")
    s = s.filter((c("game_type") == "REG") & c("season").is_between(F.FIRST, season))
    s = s.select("game_id", "team", "season", "week")
    return s.join(F.week_index(s), on=["season", "week"])


def _outputs(
    rows: pl.DataFrame,
    moment: datetime,
    due: pl.DataFrame,
    run_id: str,
    season: int,
    version: str,
    seconds: float,
) -> list[live.Output]:
    rows = rows.join(due.select("game_id", "kickoff"), on="game_id", how="left").with_columns(
        as_of=pl.lit(moment),
        # each season's fit used earlier seasons' games, all over by 1 March (the build's rule)
        train_end=pl.lit(datetime(season, 3, 1, tzinfo=UTC)),
    )
    return [
        A.output(f"{ID}/{quantity}", part, B.KEYS, run_id, version, seconds=seconds / 3)
        for (quantity,), part in rows.group_by("quantity", maintain_order=True)
    ]


def build(
    kind: str,
    gateway: Gateway,
    moment: datetime,
    due: pl.DataFrame,
    needs: dict[str, list[live.Output]],
    run_id: str,
) -> list[live.Output]:
    start = time.perf_counter()
    season = int(due["season"][0])
    if kind == "next":
        live_part = A.needed(needs, NEXT_JOB).filter(c("as_of") == moment)
        d, _ = frame_at(season, moment, due, participation_rows(live_part))
        rows, version = next_game(d, season, due), VERSION
    else:
        d, t = frame_at(season, moment, due, B.participation())
        rest = A.needed(needs, ROS_JOB).filter(c("as_of") == moment)
        now = rest.select(
            *B.KEYS, rest_as_of="as_of", rest_train_end="train_end", rest_snap="mean"
        )
        saved = R.rest_snap().join(now, on=B.KEYS, how="anti")
        rest = pl.concat([saved, now], how="diagonal_relaxed")
        rows = rest_of_season(d, t, season, due, rest, schedule_of(gateway, season))
        version = ROS_VERSION
    return _outputs(rows, moment, due, run_id, season, version, time.perf_counter() - start)
