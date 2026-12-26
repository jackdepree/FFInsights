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
    hurt = {
        (pid, gid): known
        for pid, gid, known in pg.filter(c("report_status").is_in(OUT))
        .select("gsis_id", "game_id", "injury_known_at")
        .iter_rows()
    }
    listed = pg.filter(c("on_roster").fill_null(False))
    rostered = {
        (pid, gid): known
        for pid, gid, known in listed.select("gsis_id", "game_id", "known_at").iter_rows()
    }
    posted: dict[str, object] = {}
    for (_, gid), known in rostered.items():
        if gid not in posted or known < posted[gid]:
            posted[gid] = known
    career = _career(pg)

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
