"""Step 0: which inputs the shipped design needs exist in 2013-2015, beside 2016-2018. No scoring,
no model. Run: python field_check.py > field_check.txt"""

from __future__ import annotations

import common as k
import polars as pl

from pcf.experts.participation_live import grid

c = pl.col
rows: dict[str, dict[int, float]] = {}


def put(name: str, season: int, value) -> None:
    rows.setdefault(name, {})[season] = float("nan") if value is None else float(value)


SEASONS = (*k.OLD, *k.PRACTICE, *k.TRAIN)
players: dict[int, set] = {}
for s in SEASONS:
    pbp, pg, coaches = k.raw(s)
    plays = grid.scrimmage(pbp)
    put("games (play-by-play)", s, plays["game_id"].n_unique())
    put("scrimmage plays", s, plays.height)
    for col in ["order_sequence", "fixed_drive", "qtr", "down", "ydstogo", "yardline_100",
                "score_differential", "half_seconds_remaining", "no_huddle", "shotgun", "pass"]:
        put(f"filled %: {col}", s, 100 * (1 - plays[col].null_count() / plays.height))
    put("no-huddle plays %", s, 100 * plays["no_huddle"].fill_null(0).mean())
    put("shotgun plays %", s, 100 * plays["shotgun"].fill_null(0).mean())
    # plays with no down are kickoff-like no-plays; the situation flags read them as false
    cand = grid.candidates(pg)
    games = plays["game_id"].unique()
    put("games with snap counts %", s,
        100 * games.is_in(cand["game_id"].unique().implode()).mean())
    per = cand.group_by("game_id", "side", "team").agg(
        n=pl.len(), total=c("snaps").sum(), most=c("snaps").max(), full=c("full").sum()
    )
    put("players with snaps per team-game-side", s, per["n"].mean())
    put("snap total / side's max (11 is complete)", s, (per["total"] / per["most"]).mean())
    put("team-game-sides below 10.8 %", s, 100 * (per["total"] / per["most"] < 10.8).mean())
    put("every-snap players per side", s, per["full"].mean())
    put("position unknown (group OTHER) %", s, 100 * (cand["group"] == "OTHER").mean())
    for g in ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]:
        put(f"snap share of group {g} %", s,
            100 * cand.filter(c("group") == g)["snaps"].sum() / cand["snaps"].sum())
    # named players: every role the play-by-play fills, and whether each has a snap-count row
    roles = [r for r in grid.ROLES if r in plays.columns]
    put("name roles present (of %d)" % len(grid.ROLES), s, len(roles))
    long = plays.select("game_id", "play_id", "posteam", "defteam", *roles).unpivot(
        index=["game_id", "play_id", "posteam", "defteam"], on=roles,
        variable_name="role", value_name="gsis_id",
    ).drop_nulls("gsis_id")
    groups = {
        "passer": ["passer_player_id"], "rusher": ["rusher_player_id"],
        "receiver": ["receiver_player_id"],
        "tackler": [r for r in grid.DEFENSE_ROLES if "tackle" in r and "loss" not in r],
        "pass defender": [r for r in grid.DEFENSE_ROLES if "pass_defense" in r],
        "sack / QB hit": [r for r in grid.DEFENSE_ROLES if "sack" in r or "qb_hit" in r],
        "penalised": ["penalty_player_id"],
    }  # fmt: skip
    for name, rs in groups.items():
        put(f"named {name} per 100 plays", s,
            100 * long.filter(c("role").is_in(rs)).height / plays.height)
    named = grid.named(plays, cand)
    put("named players matched to a snap row, per play", s, named.height / plays.height)
    any_row = long.select("game_id", "play_id", "gsis_id").unique()
    put("named players without a snap-count row %", s,
        100 * (1 - any_row.join(cand.select("game_id", "gsis_id").unique(),
                                on=["game_id", "gsis_id"]).height / any_row.height))
    g = grid.grid(pbp, pg)
    ps = g.group_by("game_id", "play_id", "side").agg(pinned=c("pinned").sum(), n=pl.len())
    put("pinned (named or every-snap) per play-side", s, ps["pinned"].mean())
    put("play-sides with over 11 pinned %", s, 100 * (ps["pinned"] > 11).mean())
    put("play-sides with under 11 candidates %", s, 100 * (ps["n"] < 11).mean())
    put("head coach filled %", s, 100 * (1 - coaches["coach"].null_count() / coaches.height))
    put("xpass filled % (on/off numbers)", s,
        100 * (1 - pbp.filter(c("play_type").is_in(["pass", "run"]))["xpass"].null_count()
               / pbp.filter(c("play_type").is_in(["pass", "run"])).height))
    part = g.filter(~c("full"))
    players[s] = part.group_by("gsis_id").len()
    put("part-time cells", s, part.height)

# history: the backward fill's habits come from the answer key of 2019-2024
known = pl.concat([players[s] for s in k.TRAIN])["gsis_id"].unique()
for s in (*k.OLD, *k.PRACTICE):
    d = players[s]
    put("part-time cells of players with 2019-2024 history %", s,
        100 * d.filter(c("gsis_id").is_in(known.implode()))["len"].sum() / d["len"].sum())

show = (*k.OLD, *k.PRACTICE)
print(f"{'':52s}" + "".join(f"{s:>10d}" for s in show) + "   2019-24")
for name, v in rows.items():
    later = [v[s] for s in k.TRAIN if s in v]
    tail = f"{sum(later) / len(later):10.1f}" if later else ""
    print(f"{name:52s}" + "".join(f"{v.get(s, float('nan')):10.1f}" for s in show) + tail)
