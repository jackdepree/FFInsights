"""roles-archetypes-v2's exploration, part 1: per player-game sums and per player-season profiles
for the six groups the CEO's hunches name (QB, RB, TE, S, interior DL, CB), 2016-2024.

Retrospective view through the gateway (participation is post-season). Regular season only; the
2025 vault is never read (seal). Positions are the depth chart's (CB, FS/SS, DT/NT); fullbacks are
left out of RB. Halves are odd and even weeks.

Run from pcf/:  python projects/roles-archetypes-v2/explore/frames.py   (builds the cache)
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource  # noqa: E402

c = pl.col
SEASONS = tuple(range(2016, 2025))
INPUTS = {"play": ("pbp", "participation"), "player_game": ("roster", "pfr", "depth")}
TACKLES = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id",
           "assist_tackle_3_player_id", "assist_tackle_4_player_id", "tackle_with_assist_1_player_id", "tackle_with_assist_2_player_id"]
COVER_PEN = ["Defensive Pass Interference", "Defensive Holding", "Illegal Contact"]
FINE = {"QB": "QB", "RB": "RB", "TE": "TE", "FS": "S", "SS": "S", "DT": "IDL", "NT": "IDL", "CB": "CB"}
KEYS = ["gsis_id", "game_id", "season", "week"]


def cache_dir():
    p = get_config().zone("interim") / "roles_v2"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _n(pattern: str, col: pl.Expr) -> pl.Expr:
    return col.str.extract_all(pattern).list.eval(pl.element().str.extract(r"(\d+)").cast(pl.Int32)).list.sum().fill_null(0)


def season_games(season: int) -> tuple[pl.DataFrame, pl.DataFrame]:
    v = Gateway(TableSource(seasons=[season])).view(END_OF_TIME, "retrospective", INPUTS)
    allp = v.table("play", seasons=[season]).filter(c("season_type") == "REG")
    allp = allp.with_columns(c("week").cast(pl.Int32), c("season").cast(pl.Int32))
    pen = (allp.filter(c("penalty_type").is_in(COVER_PEN) & c("penalty_player_id").is_not_null())
           .select(*KEYS[1:], gsis_id="penalty_player_id", cov_pen=pl.lit(1.0)))
    j = allp.filter(c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0))
    per, dper = c("offense_personnel").fill_null(""), c("defense_personnel").fill_null("")
    j = j.with_columns(
        db=(c("qb_dropback") == 1).fill_null(False),
        third=(c("down") >= 3).fill_null(False),
        heavy=((per != "") & ((_n(r"\d+ (?:RB|FB)\b", per) + _n(r"\d+ TE\b", per)) >= 3)),
        sub=((dper != "") & (_n(r"\d+ (?:DB|CB|FS|SS|S)\b", dper) >= 5)),
        ttt=c("time_to_throw").cast(pl.Float64),
    )
    f64 = pl.Float64
    # on the field (participation)
    keep = [*KEYS[1:], "db", "third", "heavy", "sub"]
    o = j.select(*keep, team="posteam", gsis_id=c("offense_players").str.split(";"))
    d = j.select(*keep, team="defteam", gsis_id=c("defense_players").str.split(";"))
    x = pl.concat([o, d]).explode("gsis_id").filter(c("gsis_id").is_not_null() & (c("gsis_id") != ""))
    onf = x.group_by(*KEYS, "team").agg(snaps=pl.len().cast(f64), db_snaps=c("db").sum().cast(f64), third_snaps=c("third").sum().cast(f64),
                                         heavy_snaps=c("heavy").sum().cast(f64), sub_snaps=c("sub").sum().cast(f64))
    onf = onf.with_columns(run_snaps=c("snaps") - c("db_snaps"))
    # QB on dropbacks
    att = (c("pass_attempt") == 1) & (c("sack") == 0)
    qb = j.filter(c("db")).select(*KEYS[1:], gsis_id=pl.coalesce("passer_player_id", "rusher_player_id"),
        dropbacks=pl.lit(1.0), attempts=att.cast(f64), sacks=(c("sack") == 1).cast(f64), scrambles=(c("qb_scramble") == 1).cast(f64),
        ints=(c("interception") == 1).cast(f64),
        q_air=pl.when(att & c("air_yards").is_not_null()).then(c("air_yards")).otherwise(0.0), q_air_n=(att & c("air_yards").is_not_null()).cast(f64),
        q_deep=(att & (c("air_yards") >= 20)).fill_null(False).cast(f64),
        q_ttt=pl.when(c("ttt").is_not_null()).then(c("ttt")).otherwise(0.0), q_ttt_n=c("ttt").is_not_null().cast(f64),
    ).filter(c("gsis_id").is_not_null())  # fmt: skip
    # targets and designed runs
    tg = j.filter(att & c("receiver_player_id").is_not_null()).select(*KEYS[1:], gsis_id="receiver_player_id", targets=pl.lit(1.0),
        r_air=c("air_yards").fill_null(0.0), r_air_n=c("air_yards").is_not_null().cast(f64),
        rec_yds=pl.when(c("complete_pass") == 1).then(c("yards_gained")).otherwise(0.0))  # fmt: skip
    ru = j.filter((c("play_type") == "run") & (c("qb_scramble").fill_null(0) == 0) & c("rusher_player_id").is_not_null()).select(
        *KEYS[1:], gsis_id="rusher_player_id", carries=pl.lit(1.0), short=(c("ydstogo") <= 2).fill_null(False).cast(f64),
        goal=(c("yardline_100") <= 5).fill_null(False).cast(f64), rush_yds=c("yards_gained").fill_null(0.0))  # fmt: skip
    # defense
    run, comp = c("play_type") == "run", c("complete_pass") == 1
    tk = pl.concat([j.filter(c(col).is_not_null()).select(*KEYS[1:], gsis_id=c(col), tackles=pl.lit(1.0),
            run_tk=run.cast(f64), run_stop=(run & (c("yards_gained") <= 2)).fill_null(False).cast(f64),
            pass_tk=(~run & comp).fill_null(False).cast(f64), pass_tk_yds=pl.when(~run & comp).then(c("yards_gained")).otherwise(0.0))
        for col in TACKLES])  # fmt: skip
    mk = pl.concat([j.filter(c(col).is_not_null()).select(*KEYS[1:], gsis_id=c(col), **{k: pl.lit(w if k == kind else 0.0) for k in ("pressure", "picks", "pds")})
        for col, w, kind in [("sack_player_id", 1.0, "pressure"), ("half_sack_1_player_id", 0.5, "pressure"), ("half_sack_2_player_id", 0.5, "pressure"),
                             ("qb_hit_1_player_id", 1.0, "pressure"), ("qb_hit_2_player_id", 1.0, "pressure"),
                             ("interception_player_id", 1.0, "picks"), ("pass_defense_1_player_id", 1.0, "pds"), ("pass_defense_2_player_id", 1.0, "pds")]])  # fmt: skip
    out = onf
    for f in (qb, tg, ru, tk, mk, pen):
        g = f.group_by(KEYS).agg(pl.all().exclude(KEYS).sum())
        out = out.join(g, on=KEYS, how="full", coalesce=True)
    num = [k for k, t in out.schema.items() if t.is_numeric() and k not in ("season", "week")]
    out = out.with_columns(*[c(k).fill_null(0.0).cast(f64) for k in num])
    # roster position (depth chart) and PFR coverage, per player-game
    r = v.table("player_game", seasons=[season]).filter(c("season").cast(pl.Int32) == season)
    pg = r.select("gsis_id", "game_id", pos=pl.coalesce("depth_chart_position", "depth_position"),
                  pfr_tgt="pfr_def_def_targets", pfr_cmp="pfr_def_def_completions_allowed", pfr_yds="pfr_def_def_yards_allowed",
                  pfr_int="pfr_def_def_ints", rteam="team")
    out = out.join(pg.select("gsis_id", "game_id", "pfr_tgt", "pfr_cmp", "pfr_yds", "pfr_int"), on=["gsis_id", "game_id"], how="left")
    out = out.with_columns(*[c(k).fill_null(0.0).cast(f64) for k in ("pfr_tgt", "pfr_cmp", "pfr_yds", "pfr_int")])
    pos = pg.select("gsis_id", "pos").drop_nulls()
    return out, pos.with_columns(season=pl.lit(season, pl.Int32))


def build(refresh: bool = False) -> tuple[pl.DataFrame, pl.DataFrame]:
    gs, ps = [], []
    for s in SEASONS:
        fg, fp = cache_dir() / f"games_{s}.parquet", cache_dir() / f"pos_{s}.parquet"
        if refresh or not fg.exists():
            g, p = season_games(s)
            g.write_parquet(fg)
            p.write_parquet(fp)
        gs.append(pl.read_parquet(fg))
        ps.append(pl.read_parquet(fp))
    return pl.concat(gs, how="diagonal_relaxed"), pl.concat(ps)


def season_frames() -> tuple[pl.DataFrame, pl.DataFrame]:
    """Player-season sums and player-season-half sums, with group (the most common depth-chart
    position, mapped by FINE) and main team (most snaps)."""
    g, p = build()
    grp = (p.group_by("gsis_id", "season", "pos").len().sort(["gsis_id", "season", "len", "pos"], descending=[False, False, True, False])
           .unique(["gsis_id", "season"], keep="first", maintain_order=True)
           .select("gsis_id", "season", group=c("pos").replace_strict(FINE, default=None)).drop_nulls())
    g = g.with_columns(half=c("week") % 2)
    sums = [k for k, t in g.schema.items() if t == pl.Float64]
    team = (g.filter(c("team").is_not_null()).group_by("gsis_id", "season", "team").agg(n=c("snaps").sum() + c("dropbacks").sum())
            .sort(["gsis_id", "season", "n", "team"], descending=[False, False, True, False])
            .unique(["gsis_id", "season"], keep="first", maintain_order=True).select("gsis_id", "season", "team"))
    s = g.group_by("gsis_id", "season").agg(*[c(k).sum() for k in sums]).join(grp, on=["gsis_id", "season"]).join(team, on=["gsis_id", "season"], how="left")
    h = g.group_by("gsis_id", "season", "half").agg(*[c(k).sum() for k in sums]).join(grp, on=["gsis_id", "season"])
    return s, h


if __name__ == "__main__":
    s, h = season_frames()
    print(s.group_by("group").agg(n=pl.len(), snaps=c("snaps").median(), db=c("dropbacks").median()).sort("group"))
