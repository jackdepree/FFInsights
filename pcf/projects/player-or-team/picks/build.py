"""Build the 20 stats (METHOD.md) as one row per player-season, then pair back-to-back seasons.

Run from pcf/ (PYTHONPATH=src, PCF_DATA_DIR at the data folder): `python projects/player-or-team/picks/build.py`
prints counts of players only, never a correlation. Seasons 2016-2024; 2025 is never read.
"""

from __future__ import annotations

import polars as pl

from pcf.data.gateway import TableSource
from pcf.validation.owners import main_team

c = pl.col
SEASONS = tuple(range(2016, 2025))
KEY = ["gsis_id", "season"]

RECEIVER_STATS = ["yprr", "separation", "adot", "target_share", "screen_share", "drop_share",
                  "ypt", "ypc", "deep_rate", "cushion", "yard_share", "catch_rate"]  # fmt: skip
RUSHER_STATS = ["pressure_rate", "qb_hit_rate", "snap_share", "sacks", "time_to_throw", "tfl",
                "tackles", "rush_share"]  # fmt: skip
PICKS = {
    "H343": ("receiver", ["yprr", "separation", "adot"], "most"),
    "H344": ("receiver", ["target_share", "screen_share", "drop_share"], "least"),
    "H345": ("rusher", ["pressure_rate", "qb_hit_rate", "snap_share"], "most"),
    "H346": ("rusher", ["sacks", "time_to_throw", "tfl"], "least"),
}
NAMES = {
    "yprr": "yards per route run", "separation": "separation", "adot": "depth of target",
    "target_share": "target share", "screen_share": "screen share", "drop_share": "drop share",
    "ypt": "yards per target", "ypc": "yards per catch", "deep_rate": "20+ yard catch rate",
    "cushion": "cushion", "yard_share": "share of receiving yards", "catch_rate": "catch rate",
    "pressure_rate": "pressure rate", "qb_hit_rate": "QB hit rate",
    "snap_share": "share of team's pass-play snaps", "sacks": "sacks", "time_to_throw": "time to throw",
    "tfl": "tackles for loss", "tackles": "tackles", "rush_share": "how often he rushes",
    "drops_catchable": "drops per catchable ball (side)", "sacks_count": "sacks, season total (side)",
    "tfl_count": "tackles for loss, season total (side)",
}  # fmt: skip
# extra columns, side readings only
SIDE = {"receiver": ["drops_catchable"], "rusher": ["sacks_count", "tfl_count"]}
FLOOR = {"receiver": 30, "rusher": 150}  # targets; pass-play snaps
GROUP = {"receiver": {"WR": "WR", "TE": "TE"},
         "rusher": {"DT": "interior", "NT": "interior", "DL": "interior", "DE": "edge", "OLB": "edge"}}  # fmt: skip

TACKLE_IDS = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id",
              "assist_tackle_2_player_id", "assist_tackle_3_player_id", "assist_tackle_4_player_id",
              "tackle_with_assist_1_player_id", "tackle_with_assist_2_player_id"]  # fmt: skip
TFL_IDS = ["tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
HIT_IDS = ["qb_hit_1_player_id", "qb_hit_2_player_id"]
SACK_IDS = {"sack_player_id": 1.0, "half_sack_1_player_id": 0.5, "half_sack_2_player_id": 0.5}


def part(src, name: str, p: str) -> pl.DataFrame:
    out = src.part(name, p)
    if "season" in out.columns:
        assert out["season"].max() <= max(SEASONS), f"{name}.{p}: a season past 2024 was read"
        out = out.filter(c("season").is_in(SEASONS))
    return out


def load(src=None) -> dict[str, pl.DataFrame]:
    """Every input, regular season only."""
    src = src or TableSource(seasons=list(SEASONS))
    pbp = part(src, "play", "pbp").filter(
        (c("season_type") == "REG") & c("play_type").is_in(["run", "pass"])
        & (c("two_point_attempt") == 0) & c("posteam").is_not_null()
    ).with_columns(c("play_id").cast(pl.Int64))  # fmt: skip
    games = pbp.select("game_id").unique()
    out = {"pbp": pbp}
    out["participation"] = part(src, "play", "participation").select(
        "game_id", c("play_id").cast(pl.Int64), "time_to_throw")
    out["ftn"] = part(src, "play", "ftn").with_columns(c("play_id").cast(pl.Int64))
    out["on_field"] = part(src, "player_play", "on_field").select(
        "game_id", c("play_id").cast(pl.Int64), "season", "side", "team", "gsis_id", "position"
    ).join(games, on="game_id", how="semi").unique(["game_id", "play_id", "gsis_id"])
    out["roster"] = part(src, "player_game", "roster").select(
        "gsis_id", "game_id", "season", "team", "position"
    ).join(games, on="game_id", how="semi").unique(["gsis_id", "game_id"], maintain_order=True)
    out["snaps"] = part(src, "player_game", "snaps").select(
        "gsis_id", "game_id", "offense_snaps", "defense_snaps"
    ).join(games, on="game_id", how="semi").group_by("gsis_id", "game_id").agg(
        c("offense_snaps").sum(), c("defense_snaps").sum())  # fmt: skip
    out["pfr"] = part(src, "player_game", "pfr").filter(c("gsis_id").is_not_null()).group_by(
        "gsis_id", "game_id").agg(
        drops=c("pfr_rec_receiving_drop").sum(), press=c("pfr_def_def_pressures").sum(),
        cov_tgt=c("pfr_def_def_targets").sum(), season=c("season").first())  # fmt: skip
    out["ngs"] = part(src, "player_game", "ngs").filter(c("ngs_rec_targets") > 0).select(
        "gsis_id", "game_id", tg="ngs_rec_targets", sep="ngs_rec_avg_separation",
        cush="ngs_rec_avg_cushion")  # fmt: skip
    return out


def main_teams(data: dict, side: str) -> pl.DataFrame:
    """gsis_id, season, team (most `side` snaps, ties alphabetical), position (the on-field
    position he played most, else the roster's)."""
    snaps = f"{side}_snaps"
    r = data["roster"].join(data["snaps"].select("gsis_id", "game_id", snaps), on=["gsis_id", "game_id"])
    r = r.filter(c(snaps) > 0)
    team = (r.group_by("gsis_id", "season", "team").agg(n=c(snaps).sum())
            .sort(["gsis_id", "season", "n", "team"], descending=[False, False, True, False])
            .group_by("gsis_id", "season", maintain_order=True).first().drop("n"))  # fmt: skip
    field = data["on_field"].filter((c("side") == side) & c("position").is_not_null())
    pos = main_team(r, field.select("gsis_id", "season", "position")).select(
        gsis_id="pid", season="season", position="position")
    return team.join(pos, on=KEY, how="left")


def own_games(data: dict, mt: pl.DataFrame, side: str) -> pl.DataFrame:
    """Each player's games for his main team in which he played on `side`."""
    snaps = f"{side}_snaps"
    g = data["roster"].select("gsis_id", "game_id", "season", "team").join(mt, on=[*KEY, "team"])
    g = g.join(data["snaps"].select("gsis_id", "game_id", snaps), on=["gsis_id", "game_id"])
    return g.filter(c(snaps) > 0)


def _sum(frame: pl.DataFrame, *cols: str) -> pl.DataFrame:
    return frame.group_by(KEY).agg(*[c(x).sum() for x in cols])


def _join_all(base: pl.DataFrame, *parts: pl.DataFrame) -> pl.DataFrame:
    for p in parts:
        base = base.join(p, on=KEY, how="left")
    return base


def _ratio(num: str, den: str) -> pl.Expr:
    """num / den, null where nothing was measured."""
    return pl.when(c(den) > 0).then(c(num).fill_null(0) / c(den))


def receivers(data: dict) -> pl.DataFrame:
    """One row per WR or TE season: every receiver stat on his main team, plus `floor` (targets)."""
    mt = main_teams(data, "offense")
    mine = own_games(data, mt, "offense").select("gsis_id", "game_id", "season", "team")
    pbp = data["pbp"]
    tg = pbp.filter((c("play_type") == "pass") & (c("sack") == 0) & c("receiver_player_id").is_not_null())
    tg = tg.select(
        "game_id", "play_id", gsis_id="receiver_player_id", team="posteam",
        air="air_yards", rec=c("complete_pass").cast(pl.Float64),
        yds=c("receiving_yards").fill_null(0).cast(pl.Float64))  # fmt: skip
    ftn = data["ftn"].select("game_id", "play_id", "is_screen_pass", "is_drop", "is_catchable_ball")
    t = tg.join(mine, on=["gsis_id", "game_id", "team"]).join(ftn, on=["game_id", "play_id"], how="left")
    t = t.group_by(KEY).agg(
        floor=pl.len(), rec=c("rec").sum(), yds=c("yds").sum(),
        air=c("air").sum(), n_air=c("air").count(),
        deep=((c("rec") == 1) & (c("yds") >= 20)).sum(),
        screen=c("is_screen_pass").sum(), n_ftn=c("is_screen_pass").count(),
        ftn_drop=c("is_drop").sum(), catchable=c("is_catchable_ball").sum())  # fmt: skip

    # team totals over the games he played
    team_t = tg.group_by("game_id", "team").agg(tm_tgt=pl.len(), tm_yds=c("yds").sum())
    tm = _sum(mine.join(team_t, on=["game_id", "team"]), "tm_tgt", "tm_yds")
    # PFR drops (2018 on): his part of his team's, over the games he played
    drops = data["pfr"].select("gsis_id", "game_id", "drops")
    team_d = drops.join(data["roster"].select("gsis_id", "game_id", "team"), on=["gsis_id", "game_id"])
    team_d = team_d.group_by("game_id", "team").agg(tm_drop=c("drops").sum())
    d = mine.join(team_d, on=["game_id", "team"]).join(drops, on=["gsis_id", "game_id"], how="left")
    d = _sum(d, "drops", "tm_drop")

    # routes: dropbacks with him on the field, and the receiving yards on them
    db = pbp.filter(c("qb_dropback") == 1).select(
        "game_id", "play_id", "receiver_player_id", "receiving_yards", "sack", "play_type")
    on = data["on_field"].filter(c("side") == "offense").select("game_id", "play_id", "gsis_id", "team")
    rt = on.join(mine, on=["gsis_id", "game_id", "team"]).join(db, on=["game_id", "play_id"])
    rt = rt.group_by(KEY).agg(
        routes=pl.len(),
        route_yds=c("receiving_yards").filter(
            (c("receiver_player_id") == c("gsis_id")) & (c("play_type") == "pass") & (c("sack") == 0)
        ).fill_null(0).sum())  # fmt: skip

    ngs = data["ngs"].join(mine, on=["gsis_id", "game_id"])
    ngs = ngs.group_by(KEY).agg(
        sep_n=(c("sep") * c("tg")).sum(), sep_d=c("tg").filter(c("sep").is_not_null()).sum(),
        cush_n=(c("cush") * c("tg")).sum(), cush_d=c("tg").filter(c("cush").is_not_null()).sum())  # fmt: skip

    s = _join_all(mt, t, tm, d, rt, ngs).filter(c("floor") > 0)
    return s.with_columns(
        yprr=_ratio("route_yds", "routes"),
        separation=_ratio("sep_n", "sep_d"),
        adot=_ratio("air", "n_air"),
        target_share=_ratio("floor", "tm_tgt"),
        screen_share=_ratio("screen", "n_ftn"),
        drop_share=_ratio("drops", "tm_drop"),
        ypt=_ratio("yds", "floor"),
        ypc=_ratio("yds", "rec"),
        deep_rate=_ratio("deep", "floor"),
        cushion=_ratio("cush_n", "cush_d"),
        yard_share=_ratio("yds", "tm_yds"),
        catch_rate=_ratio("rec", "floor"),
        drops_catchable=_ratio("ftn_drop", "catchable"),
    ).select(*KEY, "team", "position", "floor", *RECEIVER_STATS, *SIDE["receiver"])


def rushers(data: dict) -> pl.DataFrame:
    """One row per defender season: every rusher stat on his main team, plus `floor` (pass-play
    snaps: dropbacks he was on the field for)."""
    mt = main_teams(data, "defense")
    mine = own_games(data, mt, "defense").select("gsis_id", "game_id", "season", "team", "defense_snaps")
    pbp = data["pbp"]
    on = data["on_field"].filter(c("side") == "defense").select("game_id", "play_id", "gsis_id", "team")
    db = pbp.filter(c("qb_dropback") == 1).select("game_id", "play_id", team="defteam")
    db = db.join(data["participation"], on=["game_id", "play_id"], how="left")
    onf = on.join(mine, on=["gsis_id", "game_id", "team"]).join(db, on=["game_id", "play_id", "team"])
    o = onf.group_by(KEY).agg(floor=pl.len(), ttt=c("time_to_throw").sum(),
                              n_ttt=c("time_to_throw").count())  # fmt: skip

    # team dropbacks (those with anyone charted on the field) over the games he played
    team_db = db.join(on.select("game_id", "play_id").unique(), on=["game_id", "play_id"], how="semi")
    team_db = team_db.group_by("game_id", "team").agg(tm_db=pl.len())
    tm = _sum(mine.join(team_db, on=["game_id", "team"]), "tm_db")

    def credit(ids: dict[str, float], plays: pl.DataFrame, name: str, distinct: bool) -> pl.DataFrame:
        long = pl.concat([
            plays.select("game_id", "play_id", team="defteam", gsis_id=col, v=pl.lit(w))
            for col, w in ids.items()
        ]).filter(c("gsis_id").is_not_null())  # fmt: skip
        if distinct:
            long = long.unique(["game_id", "play_id", "gsis_id"])
        long = long.join(mine.select("gsis_id", "game_id", "season", "team"),
                         on=["gsis_id", "game_id", "team"])  # fmt: skip
        return long.group_by(KEY).agg(c("v").sum().alias(name))

    drop_plays = pbp.filter(c("qb_dropback") == 1)
    # hits and sacks over the dropbacks he was charted on, so numerator and snaps agree
    charted = drop_plays.join(on.select("game_id", "play_id").unique(), on=["game_id", "play_id"], how="semi")
    hits = credit({x: 1.0 for x in HIT_IDS}, charted, "hits", True)
    sacks = credit(SACK_IDS, charted, "sk", False)
    tfl = credit({x: 1.0 for x in TFL_IDS}, pbp, "tfl_n", True)
    tkl = credit({x: 1.0 for x in TACKLE_IDS}, pbp, "tkl_n", True)
    snaps = _sum(mine, "defense_snaps")

    # PFR (2018 on): pressures and coverage targets over the games he played
    pfr = data["pfr"].select("gsis_id", "game_id", "press", "cov_tgt")
    pg = mine.filter(c("season") >= 2018).join(pfr, on=["gsis_id", "game_id"], how="left")
    pg = _sum(pg.with_columns(c("press").fill_null(0), c("cov_tgt").fill_null(0)), "press", "cov_tgt")
    pdb = onf.filter(c("season") >= 2018).group_by(KEY).agg(pfr_db=pl.len())

    s = _join_all(mt, o, tm, hits, sacks, tfl, tkl, snaps, pg, pdb).filter(c("floor") > 0)
    s = s.with_columns(c("hits", "sk", "tfl_n", "tkl_n").fill_null(0))
    s = s.with_columns(rush_den=c("press") + c("cov_tgt"))
    return s.with_columns(
        pressure_rate=_ratio("press", "pfr_db"),
        qb_hit_rate=_ratio("hits", "floor"),
        snap_share=_ratio("floor", "tm_db"),
        sacks=_ratio("sk", "floor"),
        time_to_throw=_ratio("ttt", "n_ttt"),
        tfl=_ratio("tfl_n", "defense_snaps"),
        tackles=_ratio("tkl_n", "defense_snaps"),
        rush_share=_ratio("press", "rush_den"),
        sacks_count=c("sk"),
        tfl_count=c("tfl_n").cast(pl.Float64),
    ).select(*KEY, "team", "position", "floor", *RUSHER_STATS, *SIDE["rusher"])


def qualified(seasons: pl.DataFrame, kind: str) -> pl.DataFrame:
    """Player-seasons over the floor in a list's position groups (rushers: an OLB only when he
    rushed on more than half), with `group` (None outside them)."""
    s = seasons.with_columns(group=c("position").replace_strict(GROUP[kind], default=None, return_dtype=pl.Utf8))
    s = s.filter(c("floor") >= FLOOR[kind])
    ok = c("group").is_not_null()
    if kind == "rusher":
        ok = ok & ((c("position") != "OLB") | (c("rush_share") > 0.5).fill_null(False))
        # the OLB test needs PFR, so the whole rusher list starts in 2018
        s = s.filter(c("season") >= 2018)
    return s.with_columns(ok=ok)


def pairs(seasons: pl.DataFrame, kind: str, stats: list[str], floor: int | None = None) -> pl.DataFrame:
    """Season s (`x_<stat>`) against s+1 (`y_<stat>`), each centered on its position group and
    season over that season's qualified players. The first season decides who is in; the second
    needs only the floor. `moved`: a different main team."""
    s = seasons.with_columns(group=c("position").replace_strict(GROUP[kind], default=None, return_dtype=pl.Utf8))
    q = qualified(seasons, kind)
    over = seasons.filter(c("floor") >= (floor or FLOOR[kind]))
    if kind == "rusher":
        over = over.filter(c("season") >= 2018)
    first = q.filter(c("ok")).filter(c("floor") >= (floor or FLOOR[kind])).select(*KEY, "team", "group", *stats)
    nxt = over.select("gsis_id", (c("season") - 1).alias("season"), *[c(x).alias(f"y_{x}") for x in stats],
                      new_team="team").join(
        s.select("gsis_id", (c("season") - 1).alias("season"), new_group="group"), on=KEY, how="left")  # fmt: skip
    p = first.join(nxt, on=KEY).with_columns(new_group=c("new_group").fill_null(c("group")),
                                              moved=c("team") != c("new_team"))  # fmt: skip
    means = q.filter(c("ok")).group_by("group", "season").agg(*[c(x).mean().alias(f"m_{x}") for x in stats])
    p = p.join(means, on=["group", "season"], how="left")
    after = means.select(new_group="group", season=c("season") - 1,
                         *[c(f"m_{x}").alias(f"n_{x}") for x in stats])  # fmt: skip
    p = p.join(after, on=["new_group", "season"], how="left")
    return p.select(
        "gsis_id", "season", "group", "team", "new_team", "moved",
        *[(c(x) - c(f"m_{x}")).alias(f"x_{x}") for x in stats],
        *[(c(f"y_{x}") - c(f"n_{x}")).alias(f"y_{x}") for x in stats],
    ).sort("gsis_id", "season")


def complete(p: pl.DataFrame, stats: list[str]) -> pl.DataFrame:
    """The pairs with every one of the list's stats in both seasons."""
    return p.drop_nulls([f"{k}_{x}" for k in "xy" for x in stats])


def both(p: pl.DataFrame, stat: str) -> pl.DataFrame:
    return p.drop_nulls([f"x_{stat}", f"y_{stat}"])


def counts(p: pl.DataFrame, stats: list[str]) -> pl.DataFrame:
    rows = []
    for name, f in [(s, both(p, s)) for s in stats] + [("ALL the list's stats", complete(p, stats))]:
        mv, st = f.filter(c("moved")), f.filter(~c("moved"))
        rows.append({"stat": name, "movers": mv.height, "mover_players": mv["gsis_id"].n_unique(),
                     "stayers": st.height, "stayer_players": st["gsis_id"].n_unique(),
                     "first_season": f["season"].min()})  # fmt: skip
    return pl.DataFrame(rows)


def build_all(data: dict | None = None) -> dict[str, pl.DataFrame]:
    data = data or load()
    return {"receiver": receivers(data), "rusher": rushers(data)}


def main() -> None:
    pl.Config.set_tbl_rows(50)
    seasons = build_all()
    for kind, stats in (("receiver", RECEIVER_STATS), ("rusher", RUSHER_STATS)):
        p = pairs(seasons[kind], kind, [*stats, *SIDE[kind]])
        print(f"\n== {kind}s: season pairs (pairs, players) per stat and for the shared sample")
        print(counts(p, stats))
        print(counts(p, SIDE[kind]).head(len(SIDE[kind])))
        print("by group:", p.group_by("group", "moved").len().sort("group", "moved").rows())


if __name__ == "__main__":
    main()
