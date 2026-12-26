"""Who is expected to start at quarterback, as known at a moment (night batch N28, decision 0121).

A team-game's listed starter is in `team_game.pregame`, known only at kickoff, so a Saturday
forecast can't read it. This reads what Saturday does know: the starters of the team's earlier
games, and whether the last of them is out for this game (ruled Out or Doubtful on the injury
report, or gone from the weekly roster).

Used by team-efficiency (IDEAS I54: the offense after an in-season change) and pace (I384: a
backup's pass rate).
"""

from __future__ import annotations

from collections import Counter

import polars as pl

c = pl.col
INPUTS = {
    "team_game": ("schedule", "pregame"),
    "player_game": ("roster", "injury", "stats"),
}
# the player_game columns `flags` reads (the live run asks for them once per week of history)
COLUMNS = (
    "gsis_id",
    "game_id",
    "known_at",
    "on_roster",
    "report_status",
    "injury_known_at",
    "attempts",
    "sacks_suffered",
    "stats_known_at",
)
FLAGS = ("qb_changed", "backup_few", "backup_seen")
CHANGE_GAMES = 4  # the games after a change that count, the first one included
SEEN = 100  # career dropbacks under which a backup counts as little seen (F382)
OUT = ("Out", "Doubtful")


def _career(pg: pl.DataFrame) -> dict[str, list[tuple]]:
    """Per passer: (known_at, dropbacks) of each game with one."""
    st = pg.select(
        "gsis_id",
        "stats_known_at",
        db=c("attempts").fill_null(0) + c("sacks_suffered").fill_null(0),
    ).filter(c("db") > 0)
    out: dict[str, list[tuple]] = {}
    for pid, known, n in st.iter_rows():
        out.setdefault(pid, []).append((known, n))
    return out


def flags(tg: pl.DataFrame, pg: pl.DataFrame, targets: pl.DataFrame) -> pl.DataFrame:
    """`targets` (game_id, team, season, week, moment) → game_id, team, moment and:
    `qb_changed` (1 in the first `CHANGE_GAMES` games of an in-season change of starter),
    `backup_few` and `backup_seen` (1 when the expected starter isn't the season's most-started
    QB, split at `SEEN` career dropbacks; an unknown one counts as little seen).

    `tg`: a team_game view with schedule and pregame; `pg`: player_game with roster, injury and
    stats."""
    starts: dict[tuple, list[tuple]] = {}
    games = tg.filter((c("game_type") == "REG") & c("qb_id").is_not_null()).sort("season", "week")
    for team, season, week, qb, known in games.select(
        "team", "season", "week", "qb_id", "pregame_known_at"
    ).iter_rows():
        starts.setdefault((team, season), []).append((week, qb, known))
    # Only the target games' rows and the starters' own: a live run asks once per week of history,
    # and going through every roster row each time took minutes.
    here = pg.join(targets.select("game_id").unique(), on="game_id", how="semi")
    passers = games.select(gsis_id="qb_id").unique()
    hurt = {
        (pid, gid): known
        for pid, gid, known in here.filter(c("report_status").is_in(OUT))
        .select("gsis_id", "game_id", "injury_known_at")
        .iter_rows()
    }
    listed = here.filter(c("on_roster").fill_null(False))
    rostered = {
        (pid, gid): known
        for pid, gid, known in listed.join(passers, on="gsis_id", how="semi")
        .select("gsis_id", "game_id", "known_at")
        .iter_rows()
    }
    posted = dict(
        listed.group_by("game_id")
        .agg(c("known_at").min())
        .select("game_id", "known_at")
        .iter_rows()
    )
    career = _career(pg.join(passers, on="gsis_id", how="semi"))

    rows = []
    for gid, team, season, week, moment in targets.select(
        "game_id", "team", "season", "week", "moment"
    ).iter_rows():
        past = [qb for w, qb, k in starts.get((team, season), []) if w < week and k <= moment]
        before = [qb for _, qb, k in starts.get((team, season - 1), []) if k <= moment]
        last = past[-1] if past else (before[-1] if before else None)
        out = False
        if last is not None:
            ruled = (last, gid) in hurt and hurt[(last, gid)] <= moment
            gone = (
                gid in posted
                and posted[gid] <= moment
                and not ((last, gid) in rostered and rostered[(last, gid)] <= moment)
            )
            out = ruled or gone
        changed = bool(past) and out
        swaps = [i for i in range(1, len(past)) if past[i] != past[i - 1]]
        if swaps and len(past) - swaps[-1] + 1 <= CHANGE_GAMES:
            changed = True
        expected = None if out else last
        main = Counter(past).most_common(1)[0][0] if past else None
        backup = last is not None and (expected is None or (main is not None and expected != main))
        few = False
        if backup:
            seen = sum(n for k, n in career.get(expected, []) if k <= moment) if expected else 0
            few = seen < SEEN
        rows.append((gid, team, moment, float(changed), float(few), float(backup and not few)))
    return pl.DataFrame(
        rows,
        schema={
            "game_id": pl.String,
            "team": pl.String,
            "moment": targets.schema["moment"],
            **dict.fromkeys(FLAGS, pl.Float64),
        },
        orient="row",
    )


def expected_starters(
    tg: pl.DataFrame, pg: pl.DataFrame, targets: pl.DataFrame, chart: bool = True
) -> pl.DataFrame:
    """`targets` (game_id, team, season, week, moment) → game_id, team, moment, `expected`: the
    quarterback expected to start, as known at each moment (projects/war/QB_SEAT_RULES.md). The
    starter of the team's last game, unless he is ruled out or off the roster; in the team's first
    game, and when he is out, the lowest depth-chart quarterback available (ties: the last starter,
    then most career dropbacks). `chart=False` ignores the depth chart: the last starter unless
    out, then most career dropbacks. Null when no quarterback is listed.

    `tg`: team_game with schedule and pregame; `pg`: player_game with roster, injury, stats and
    depth."""
    starts: dict[tuple, list[tuple]] = {}
    games = tg.filter((c("game_type") == "REG") & c("qb_id").is_not_null()).sort("season", "week")
    for team, season, week, qb, known in games.select(
        "team", "season", "week", "qb_id", "pregame_known_at"
    ).iter_rows():
        starts.setdefault((team, season), []).append((week, qb, known))
    qbs = pg.filter((c("position") == "QB") | (c("depth_position") == "QB"))
    here: dict[tuple, list[dict]] = {}
    for r in qbs.iter_rows(named=True):
        here.setdefault((r["game_id"], r["team"]), []).append(r)
    career = _career(qbs)

    rows = []
    for gid, team, season, week, moment in targets.select(
        "game_id", "team", "season", "week", "moment"
    ).iter_rows():
        open_ = {
            r["gsis_id"]: r
            for r in here.get((gid, team), [])
            if r["on_roster"]
            and r["known_at"] <= moment
            and not (r["report_status"] in OUT and r["injury_known_at"] <= moment)
        }
        past = [qb for w, qb, k in starts.get((team, season), []) if w < week and k <= moment]
        before = [qb for _, qb, k in starts.get((team, season - 1), []) if k <= moment]
        last = past[-1] if past else (before[-1] if before else None)

        def rank(p, last=last, moment=moment, open_=open_):
            depth = open_[p]["depth"] if chart and open_[p]["depth"] is not None else 99
            db = sum(n for k, n in career.get(p, []) if k <= moment)
            return depth, p != last, -db, p

        if last in open_ and (past or not chart):
            expected = last
        else:
            expected = min(open_, key=rank) if open_ else None
        rows.append((gid, team, moment, expected))
    return pl.DataFrame(
        rows,
        schema={
            "game_id": pl.String,
            "team": pl.String,
            "moment": targets.schema["moment"],
            "expected": pl.String,
        },
        orient="row",
    )
