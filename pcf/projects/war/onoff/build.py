# ruff: noqa: E501
"""I1547's tables, by RULES.md. `python projects/war/onoff/build.py` writes, to
PCF_DATA_DIR/interim/onoff_judge/, one row per (man-game, play) for the three designs plus the
man-game gap weights, and prints counts only (no outcome is summarised here)."""

from __future__ import annotations

import os
from pathlib import Path

import polars as pl

c = pl.col
D = Path(os.environ["PCF_DATA_DIR"])
OUT = D / "interim" / "onoff_judge"
YEARS = range(2016, 2025)  # 2016 is ratings and conversions only
TEST = range(2018, 2025)
VOE_RUN, WAR_RUN = "dbad2fdd4a5d4363808b90ba7ce8955f", "2793e2786d7645f1a76142f18ca3629c"

FRONT = ["DE", "DT", "NT", "OLB", "EDGE"]
LB = ["ILB", "MLB", "LB"]
OLINE = ["T", "OT", "LT", "RT", "G", "OG", "LG", "RG", "C", "OL"]
# job: (side, subject positions, replacement pool, VOE job or None, outcome table)
JOBS = {
    "rush": ("defense", FRONT, FRONT + LB, "rush", "drop"),
    "tackle": ("offense", ["T", "OT", "LT", "RT"], OLINE, None, "drop"),
    "corner": ("defense", ["CB"], ["CB", "DB", "FS", "SS", "S", "SAF"], "cover", "throw"),
    "receiver": ("offense", ["WR", "TE"], ["WR", "TE"], "receiver", "att"),
    "back": ("offense", ["RB", "HB"], ["RB", "HB", "FB"], "back", "run"),
    "rund": ("defense", FRONT + LB, FRONT + LB, "run_d", "run"),
}
WAR_SIDE = {"offense": "o", "defense": "d"}
PBP = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "play_type", "down", "ydstogo",
       "yardline_100", "score_differential", "game_seconds_remaining", "qb_dropback", "qb_scramble", "qb_kneel", "qb_spike",
       "pass_attempt", "sack", "two_point_attempt", "epa", "yards_gained", "air_yards", "pass_location", "run_location",
       "shotgun", "rusher_player_id", "receiver_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id",
       "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id",
       "pass_defense_1_player_id", "pass_defense_2_player_id", "solo_tackle_1_player_id"]  # fmt: skip
RUSH_IDS = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id"]
RUSH_W = [1.0, 0.5, 0.5, 1.0, 1.0]


def plays_of(season: int) -> pl.DataFrame:
    """Regular-season pass and run plays with the participation columns the design holds."""
    pbp = pl.read_parquet(D / f"raw/nflverse/pbp/season={season}", columns=PBP).with_columns(c("play_id").cast(pl.Int64))
    pbp = pbp.filter(
        (c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0)
        & (c("qb_kneel") == 0) & (c("qb_spike") == 0) & c("down").is_not_null()
    )  # fmt: skip
    par = pl.read_parquet(D / f"raw/nflverse/participation/season={season}", columns=["nflverse_game_id", "play_id", "offense_personnel", "defense_personnel", "was_pressure"])
    par = par.rename({"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pl.Int64))
    x = pbp.join(par, on=["game_id", "play_id"], how="left")
    n = lambda col, pos: c(col).str.extract(rf"(\d+) {pos}\b").cast(pl.Float64).fill_null(0)  # noqa: E731
    return x.with_columns(
        o_rb=n("offense_personnel", "RB"), o_te=n("offense_personnel", "TE"), o_wr=n("offense_personnel", "WR"),
        d_dl=n("defense_personnel", "DL"), d_lb=n("defense_personnel", "LB"), d_db=n("defense_personnel", "DB"),
        # F34: before 2023 the flag is blank on sacks, so every sack is a pressure, all years
        press=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64)),
    ).drop("offense_personnel", "defense_personnel", "was_pressure")  # fmt: skip


def on_field(season: int, plays: pl.DataFrame) -> pl.DataFrame:
    on = pl.read_parquet(D / f"tables/player_play/on_field/season={season}/data.parquet", columns=["game_id", "play_id", "team", "side", "gsis_id", "position"])
    return on.with_columns(c("play_id").cast(pl.Int64)).drop_nulls("gsis_id").join(plays.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")


def ratings() -> pl.DataFrame:
    """(job, pid, season = the season it is used in, voe, war, war_raw, voe_pts, subj). Season
    s - 1's saved rows. `subj`: rated well enough to be the man who sits."""
    voe = pl.read_parquet(D / f"outputs/voe/{VOE_RUN}/history.parquet", columns=["gsis_id", "season", "job", "value", "points", "chances"])
    war = pl.read_parquet(D / f"outputs/war/{WAR_RUN}/history.parquet", columns=["gsis_id", "season", "side", "plays", "forward_points", "season_points"])
    war = war.with_columns(war=c("forward_points") / c("plays"), war_raw=c("season_points") / c("plays"))
    out = []
    for job, (side, _, _, vj, _) in JOBS.items():
        w = war.filter(c("side") == WAR_SIDE[side]).select(pid="gsis_id", season=c("season").cast(pl.Int64) + 1, war="war", war_raw="war_raw", wplays="plays")
        if vj is None:
            x = w.with_columns(voe=pl.lit(None, pl.Float64), voe_pts=pl.lit(None, pl.Float64), chances=pl.lit(None, pl.Float64))
        else:
            v = voe.filter(c("job") == vj).select(pid="gsis_id", season=c("season").cast(pl.Int64) + 1, voe="value", voe_pts="points", chances=c("chances").cast(pl.Float64))
            x = w.join(v, on=["pid", "season"], how="full", coalesce=True)
        floor = 30 if job == "receiver" else 50
        ok = (c("wplays") >= 200) & (pl.lit(vj is None) | (c("chances") >= floor))
        x = x.with_columns(job=pl.lit(job), subj=ok.fill_null(False))
        q = x.filter(c("chances") >= floor).group_by("season").agg(voe_repl=c("voe").quantile(0.25), pts_repl=c("voe_pts").quantile(0.25))
        out.append(x.join(q, on="season", how="left").select("job", "pid", "season", "voe", "voe_pts", "war", "war_raw", "subj", "voe_repl", "pts_repl"))
    return pl.concat(out)


def corner_sides(prior: pl.DataFrame) -> pl.DataFrame:
    """(pid, side_loc): the offense's side (left or right) a corner's credited pass plays came from in
    the season before. Needs 8 of them and 65% one way."""
    x = prior.filter((c("pass_attempt") == 1) & c("pass_location").is_in(["left", "right"]))
    ids = ["pass_defense_1_player_id", "pass_defense_2_player_id", "solo_tackle_1_player_id"]
    x = pl.concat([x.select("game_id", "play_id", "pass_location", pid=k) for k in ids]).drop_nulls("pid").unique()
    g = x.group_by("pid").agg(n=pl.len(), left=(c("pass_location") == "left").mean())
    g = g.filter((c("n") >= 8) & ((c("left") >= 0.65) | (c("left") <= 0.35)))
    return g.select("pid", side_loc=pl.when(c("left") >= 0.65).then(pl.lit("left")).otherwise(pl.lit("right")))


def constants(prior: pl.DataFrame, prior_on: pl.DataFrame) -> dict:
    """The unit conversions, from the seasons before the test season only."""
    db = prior.filter((c("qb_dropback") == 1) & c("press").is_not_null())
    ev = sum(w * db[k].is_not_null().sum() for k, w in zip(RUSH_IDS, RUSH_W, strict=True))
    run = prior.filter((c("play_type") == "run") & (c("qb_scramble") == 0) & c("epa").is_not_null())
    y, e = run["yards_gained"].clip(-5, 20).cast(pl.Float64), run["epa"]
    tfl = run.select((c("tackle_for_loss_1_player_id").is_not_null() | c("tackle_for_loss_2_player_id").is_not_null()).alias("t"))["t"]
    att = prior.filter((c("pass_attempt") == 1) & (c("sack") == 0))
    return {
        "press_per_credit": float(db["press"].sum() / ev),
        "epa_per_press": float(db.filter(c("press") == 1)["epa"].mean() - db.filter(c("press") == 0)["epa"].mean()),
        "epa_per_yard": float(((y - y.mean()) * (e - e.mean())).sum() / ((y - y.mean()) ** 2).sum()),
        "tfl_yards": float(y.filter(tfl).mean() - y.filter(~tfl).mean()),
        "plays_per_att": prior.height / att.height,
    }


def shares(prior: pl.DataFrame, prior_on: pl.DataFrame) -> pl.DataFrame:
    """(pid, tgt_share, car_share): the season before, his targets per pass attempt and carries per
    designed run while on the field."""
    off = prior_on.filter(c("side") == "offense").select("game_id", "play_id", pid="gsis_id")
    att = prior.filter((c("pass_attempt") == 1) & (c("sack") == 0)).select("game_id", "play_id", rec="receiver_player_id")
    run = prior.filter((c("play_type") == "run") & (c("qb_scramble") == 0)).select("game_id", "play_id", car="rusher_player_id")
    t = off.join(att, on=["game_id", "play_id"]).group_by("pid").agg(tgt_share=(c("rec") == c("pid")).fill_null(False).mean())
    r = off.join(run, on=["game_id", "play_id"]).group_by("pid").agg(car_share=(c("car") == c("pid")).fill_null(False).mean(), run_on=pl.len())
    a = off.group_by("pid").agg(all_on=pl.len())
    out = t.join(r, on="pid", how="full", coalesce=True).join(a, on="pid", how="left")
    return out.with_columns(plays_per_run=c("all_on") / c("run_on")).select("pid", "tgt_share", "car_share", "plays_per_run")


def outcome_rows(plays: pl.DataFrame, table: str) -> pl.DataFrame:
    if table == "drop":
        return plays.filter((c("qb_dropback") == 1) & c("press").is_not_null())
    if table == "throw":
        return plays.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("pass_location").is_not_null())
    if table == "att":
        return plays.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("epa").is_not_null())
    return plays.filter((c("play_type") == "run") & (c("qb_scramble") == 0))


def placebo_rows(plays: pl.DataFrame, job: str) -> pl.DataFrame:
    """The plays of the job's unrelated group (RULES.md). Side-dependent ones are cut in judge.py."""
    table = {"rush": "run", "tackle": "run", "corner": "throw", "receiver": "run", "back": "att", "rund": "att"}[job]
    return outcome_rows(plays, table)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    R = ratings()
    inj = pl.concat([pl.read_parquet(D / f"raw/nflverse/injuries/season={y}", columns=["season", "week", "team", "gsis_id"]).with_columns(c("season", "week").cast(pl.Int64)) for y in TEST]).drop_nulls().unique()
    parts: dict[str, list] = {k: [] for k in ("main", "hurt", "whole", "gap")}
    consts = []
    history: list[pl.DataFrame] = []
    history_on: list[pl.DataFrame] = []
    last: tuple | None = None
    for season in YEARS:
        plays = plays_of(season)
        on = on_field(season, plays)
        if season in TEST:
            prior = pl.concat(history, how="vertical_relaxed")
            prior_on = pl.concat(history_on, how="vertical_relaxed")
            k = constants(prior, prior_on)
            consts.append({"season": season, **k})
            sh = shares(*last)
            sides = corner_sides(last[0])
            for job, (side, subj_pos, pool, _, table) in JOBS.items():
                team = c("posteam") if side == "offense" else c("defteam")
                unit = plays.with_columns(team=team).select("game_id", "play_id", "team", "week").sort("game_id", "play_id")
                o = on.filter(c("side") == side)
                rj = R.filter((c("job") == job) & (c("season") == season))
                men = o.filter(c("position").is_in(subj_pos)).join(rj.filter(c("subj")).select("pid"), left_on="gsis_id", right_on="pid", how="semi")
                men = men.select("game_id", "team", "play_id", pid="gsis_id")
                if job == "corner":
                    men = men.join(sides, on="pid")
                games = men.group_by("pid", "game_id", "team").agg(a=c("play_id").min(), b=c("play_id").max())
                grid = games.join(unit, on=["game_id", "team"])
                grid = grid.join(men.select("pid", "game_id", "play_id", on=pl.lit(1)), on=["pid", "game_id", "play_id"], how="left").with_columns(off=1 - c("on").fill_null(0)).drop("on")
                out_ids = outcome_rows(plays, table).select("game_id", "play_id")
                z_ids = placebo_rows(plays, job).select("game_id", "play_id")

                # main: between his first and last snap, a starter (on half or more) who sat 2+ plays
                span = grid.filter(c("play_id").is_between(c("a"), c("b")))
                span = span.filter((c("off").mean().over("pid", "game_id") <= 0.5) & (c("off").sum().over("pid", "game_id") >= 2))
                # injury: left for good with 10+ unit plays left, then on next week's report or out of
                # the next game
                after = grid.filter(c("play_id") > c("b")).group_by("pid", "game_id", "team", "week").agg(left=pl.len()).filter(c("left") >= 10)
                played = on.select(pid="gsis_id", game_id="game_id").unique()
                tg = unit.select("team", "game_id", "week").unique().sort("team", "week")
                tg = tg.with_columns(nxt=c("game_id").shift(-1).over("team"), nxt_week=c("week").shift(-1).over("team")).drop("week")
                after = after.join(tg, on=["team", "game_id"]).filter(c("nxt").is_not_null())
                after = after.join(played.with_columns(p=pl.lit(1)), left_on=["pid", "nxt"], right_on=["pid", "game_id"], how="left")
                listed = inj.filter(c("season") == season).select(pid="gsis_id", nxt_week="week", inj=pl.lit(1))
                after = after.join(listed.unique(["pid", "nxt_week"]), on=["pid", "nxt_week"], how="left")
                hurt_keys = after.filter(c("p").is_null() | (c("inj") == 1)).select("pid", "game_id")
                hurt = grid.join(hurt_keys, on=["pid", "game_id"], how="semi")
                hurt = hurt.filter(((c("play_id") <= c("b")) & (c("off") == 0)) | (c("play_id") > c("b")))
                hurt = hurt.filter((c("off") == 0).sum().over("pid", "game_id") >= 0.5 * (c("play_id") <= c("b")).sum().over("pid", "game_id"))

                # whole games missed: team games after his first, against the plays he was on in the others
                share = grid.group_by("pid", "team", "game_id").agg(sh=1 - c("off").mean())
                reg = share.group_by("pid", "team").agg(sh=c("sh").mean(), teams=pl.len()).filter(c("sh") >= 0.5)
                first = games.join(tg.select("team", "game_id"), on=["team", "game_id"]).join(unit.select("team", "game_id", "week").unique(), on=["team", "game_id"])
                one_team = first.group_by("pid").agg(nt=c("team").n_unique()).filter(c("nt") == 1)
                first = first.join(one_team, on="pid", how="semi").group_by("pid", "team").agg(w0=c("week").min())
                sched = first.join(reg.select("pid", "team"), on=["pid", "team"]).join(unit.select("team", "game_id", "play_id", "week"), on="team").filter(c("week") >= c("w0"))
                sched = sched.join(played.with_columns(p=pl.lit(1)), on=["pid", "game_id"], how="left")
                sched = sched.join(grid.select("pid", "game_id", "play_id", "off"), on=["pid", "game_id", "play_id"], how="left")
                whole = sched.filter(c("p").is_null() | (c("off") == 0)).with_columns(off=c("p").is_null().cast(pl.Int32))
                whole = whole.filter((c("off").max().over("pid", "team") == 1) & (c("off").min().over("pid", "team") == 0))
                # the fake-date placebo: the game he played just before each missed one
                gl = whole.group_by("pid", "team", "week").agg(miss=c("off").max()).sort("pid", "team", "week")
                gl = gl.with_columns(fake=((c("miss") == 0) & (c("miss").shift(-1) == 1)).over("pid", "team").fill_null(False).cast(pl.Int32))
                whole = whole.join(gl.select("pid", "team", "week", "fake"), on=["pid", "team", "week"])

                for name, d in (("main", span), ("hurt", hurt), ("whole", whole)):
                    d = d.with_columns(key=pl.concat_str("pid", "team" if name == "whole" else "game_id", pl.lit(str(season)), separator="|"))
                    # who replaced him: pool men's share of his off plays less their share of his on plays
                    lineup = d.select("key", "pid", "game_id", "play_id", "off")
                    mates = lineup.join(o.filter(c("position").is_in(pool)).select("game_id", "play_id", mate="gsis_id"), on=["game_id", "play_id"]).filter(c("mate") != c("pid"))
                    cnt = lineup.group_by("key").agg(non=(c("off") == 0).sum(), noff=(c("off") == 1).sum())
                    w = mates.group_by("key", "mate").agg(on_=(c("off") == 0).sum(), off_=(c("off") == 1).sum()).join(cnt, on="key")
                    w = w.with_columns(w=(c("off_") / c("noff") - c("on_") / c("non")).clip(0, None)).filter(c("w") > 0)
                    w = w.with_columns(w=c("w") / c("w").sum().over("key")).select("key", "mate", "w")
                    who = d.select("key", "pid").unique().join(sh, on="pid", how="left")
                    parts["gap"].append(w.join(who, on="key").with_columns(job=pl.lit(job), design=pl.lit(name), season=pl.lit(season)))
                    d = d.join(w.select("key").unique(), on="key", how="semi")
                    d = d.join(out_ids.with_columns(is_y=pl.lit(True)), on=["game_id", "play_id"], how="left")
                    d = d.join(z_ids.with_columns(is_z=pl.lit(True)), on=["game_id", "play_id"], how="left")
                    d = d.with_columns(c("is_y", "is_z").fill_null(False)).filter(c("is_y") | c("is_z"))
                    d = d.join(plays.drop("season", "week", "posteam", "defteam"), on=["game_id", "play_id"], how="left")
                    keep = ["key", "pid", "game_id", "play_id", "team", "off", "down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining",
                            "o_rb", "o_te", "o_wr", "d_dl", "d_lb", "d_db", "press", "epa", "yards_gained", "air_yards", "pass_location", "run_location", "shotgun", "is_y", "is_z"]  # fmt: skip
                    d = d.with_columns(fake=c("fake") if name == "whole" else pl.lit(None, pl.Int32))
                    if job == "corner":
                        d = d.join(sides, on="pid")
                    elif job == "tackle":
                        lr = o.filter(c("position").is_in(["LT", "RT"])).group_by("gsis_id").agg(p=c("position").mode().sort().first())
                        d = d.join(lr.select(pid="gsis_id", side_loc=pl.when(c("p") == "LT").then(pl.lit("left")).otherwise(pl.lit("right"))), on="pid", how="left")
                    else:
                        d = d.with_columns(side_loc=pl.lit(None, pl.Utf8))
                    parts[name].append(d.select(*keep, "fake", "side_loc", job=pl.lit(job), season=pl.lit(season)))
        history.append(plays)
        history_on.append(on.select("game_id", "play_id", "side", "gsis_id"))
        last = (plays, history_on[-1])
        print("read", season, flush=True)
    for k, v in parts.items():
        pl.concat(v, how="diagonal_relaxed").write_parquet(OUT / f"{k}.parquet")
    R.write_parquet(OUT / "ratings.parquet")
    pl.DataFrame(consts).write_parquet(OUT / "constants.parquet")

    print("\ncounts (no outcome read):")
    for name in ("main", "hurt", "whole"):
        x = pl.read_parquet(OUT / f"{name}.parquet", columns=["job", "key", "pid", "off"])
        g = x.group_by("job").agg(men=c("pid").n_unique(), units=c("key").n_unique(), rows=pl.len(), off_rows=(c("off") == 1).sum())
        print(name, g.sort("job"))
    print(pl.DataFrame(consts))


if __name__ == "__main__":
    main()
