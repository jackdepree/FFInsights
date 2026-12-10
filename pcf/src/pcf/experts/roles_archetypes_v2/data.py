"""The build's inputs: per player-game sums (participation, play-by-play, PFR coverage), the chance of
a pass refit on the three seasons before (W27), and the 27 per-snap rates per player-season and per
odd/even half, each with its exposure.

Retrospective view through the gateway (participation is post-season). Regular season only; the 2025
vault is never read (the gateway's own last season). Halves are odd and even weeks.
"""

# ruff: noqa: E501, E702, E731, I001, UP037
from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
SEASONS = tuple(range(2016, 2025))
FIT = tuple(range(2016, 2021))
TEST = tuple(range(2021, 2025))
MIN_SNAPS = 200
INPUTS = {"play": ("pbp", "participation"), "player_game": ("roster", "pfr", "depth")}
KEYS = ["gsis_id", "game_id", "season", "week"]
TACKLES = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id",
           "assist_tackle_3_player_id", "assist_tackle_4_player_id", "tackle_with_assist_1_player_id", "tackle_with_assist_2_player_id"]  # fmt: skip
COARSE = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE", "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL",
          "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL", "OLB": "LB", "ILB": "LB", "MLB": "LB", "LB": "LB", "CB": "CB", "DB": "CB", "FS": "S", "SS": "S", "S": "S"}  # fmt: skip
POS_YDS = {"q_air", "r_air", "rec_yds", "rush_yds", "pass_tk_yds"}
# name: (numerator, denominator, base): the rate is per snap of the play type the event can happen
# on; `base` is the count of events it is made of (its exposure), and K_EXPO its half-weight
RATES = {
    "pass-snap share": ("db_snaps", "snaps", "snaps"), "third-down share": ("third_snaps", "snaps", "snaps"),
    "heavy-set share": ("heavy_snaps", "snaps", "snaps"), "nickel-or-more share": ("sub_snaps", "snaps", "snaps"),
    "dropbacks": ("dropbacks", "db_snaps", "dropbacks"), "scrambles": ("scrambles", "db_snaps", "dropbacks"),
    "sacks taken": ("sacks", "db_snaps", "dropbacks"), "air yards thrown": ("q_air", "db_snaps", "dropbacks"),
    "deep throws": ("q_deep", "db_snaps", "dropbacks"), "interceptions thrown": ("ints", "db_snaps", "dropbacks"),
    "targets": ("targets", "db_snaps", "targets"), "air yards caught at": ("r_air", "db_snaps", "targets"),
    "receiving yards": ("rec_yds", "db_snaps", "targets"),
    "carries": ("carries", "run_snaps", "carries"), "short-yardage carries": ("short", "run_snaps", "carries"),
    "goal-line carries": ("goal", "run_snaps", "carries"), "rushing yards": ("rush_yds", "run_snaps", "carries"),
    "run tackles": ("run_tk", "run_snaps", "tackles"), "run stops": ("run_stop", "run_snaps", "tackles"),
    "pass tackles": ("pass_tk", "db_snaps", "tackles"), "yards at a pass tackle": ("pass_tk_yds", "db_snaps", "tackles"),
    "pressures": ("pressure", "db_snaps", "tackles"), "passes defended": ("pds", "db_snaps", "tackles"),
    "coverage targets": ("pfr_tgt", "db_snaps", "tackles"), "interceptions": ("picks", "db_snaps", "tackles"),
    # I716: his usage against what the chance of a pass on his snaps predicts, each sign its own column
    "pass share above chance": ("xp_pos", "snaps2", "snaps"), "run share above chance": ("xp_neg", "snaps2", "snaps"),
    "sub-package above chance": ("sub_pos", "snaps2", "snaps"), "sub-package below chance": ("sub_neg", "snaps2", "snaps"),
}  # fmt: skip
RN = list(RATES)
K_EXPO = {"snaps": 20.0}  # every other base: 10


def kexpo(base: str) -> float:
    return K_EXPO.get(base, 10.0)


def cache_dir() -> Path:
    p = get_config().zone("interim") / "roles_v2"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _n(pattern: str, col: pl.Expr) -> pl.Expr:
    return col.str.extract_all(pattern).list.eval(pl.element().str.extract(r"(\d+)").cast(pl.Int32)).list.sum().fill_null(0)


def season_games(season: int) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Per player-game sums and each player's depth-chart positions for one season."""
    v = Gateway(TableSource(seasons=[season])).view(END_OF_TIME, "retrospective", INPUTS)
    allp = v.table("play", seasons=[season]).filter(c("season_type") == "REG")
    allp = allp.with_columns(c("week").cast(pl.Int32), c("season").cast(pl.Int32))
    j = allp.filter(c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0))
    per, dper = c("offense_personnel").fill_null(""), c("defense_personnel").fill_null("")
    j = j.with_columns(
        db=(c("qb_dropback") == 1).fill_null(False),
        third=(c("down") >= 3).fill_null(False),
        heavy=((per != "") & ((_n(r"\d+ (?:RB|FB)\b", per) + _n(r"\d+ TE\b", per)) >= 3)),
        sub=((dper != "") & (_n(r"\d+ (?:DB|CB|FS|SS|S)\b", dper) >= 5)),
    )
    f64 = pl.Float64
    keep = [*KEYS[1:], "db", "third", "heavy", "sub"]
    o = j.select(*keep, team="posteam", gsis_id=c("offense_players").str.split(";"))
    d = j.select(*keep, team="defteam", gsis_id=c("defense_players").str.split(";"))
    x = pl.concat([o, d]).explode("gsis_id").filter(c("gsis_id").is_not_null() & (c("gsis_id") != ""))
    onf = x.group_by(*KEYS, "team").agg(snaps=pl.len().cast(f64), db_snaps=c("db").sum().cast(f64), third_snaps=c("third").sum().cast(f64),
                                         heavy_snaps=c("heavy").sum().cast(f64), sub_snaps=c("sub").sum().cast(f64))  # fmt: skip
    onf = onf.with_columns(run_snaps=c("snaps") - c("db_snaps"))
    att = (c("pass_attempt") == 1) & (c("sack") == 0)
    qb = j.filter(c("db")).select(*KEYS[1:], gsis_id=pl.coalesce("passer_player_id", "rusher_player_id"),
        dropbacks=pl.lit(1.0), sacks=(c("sack") == 1).cast(f64), scrambles=(c("qb_scramble") == 1).cast(f64), ints=(c("interception") == 1).cast(f64),
        q_air=pl.when(att & c("air_yards").is_not_null()).then(c("air_yards")).otherwise(0.0),
        q_deep=(att & (c("air_yards") >= 20)).fill_null(False).cast(f64),
    ).filter(c("gsis_id").is_not_null())  # fmt: skip
    tg = j.filter(att & c("receiver_player_id").is_not_null()).select(*KEYS[1:], gsis_id="receiver_player_id", targets=pl.lit(1.0),
        r_air=c("air_yards").fill_null(0.0), rec_yds=pl.when(c("complete_pass") == 1).then(c("yards_gained")).otherwise(0.0))  # fmt: skip
    ru = j.filter((c("play_type") == "run") & (c("qb_scramble").fill_null(0) == 0) & c("rusher_player_id").is_not_null()).select(
        *KEYS[1:], gsis_id="rusher_player_id", carries=pl.lit(1.0), short=(c("ydstogo") <= 2).fill_null(False).cast(f64),
        goal=(c("yardline_100") <= 5).fill_null(False).cast(f64), rush_yds=c("yards_gained").fill_null(0.0))  # fmt: skip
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
    for f in (qb, tg, ru, tk, mk):
        g = f.group_by(KEYS).agg(pl.all().exclude(KEYS).sum())
        out = out.join(g, on=KEYS, how="full", coalesce=True)
    num = [k for k, t in out.schema.items() if t.is_numeric() and k not in ("season", "week")]
    out = out.with_columns(*[c(k).fill_null(0.0).cast(f64) for k in num])
    r = v.table("player_game", seasons=[season]).filter(c("season").cast(pl.Int32) == season)
    pg = r.select("gsis_id", "game_id", pos=pl.coalesce("depth_chart_position", "depth_position"), pfr_tgt="pfr_def_def_targets")
    out = out.join(pg.select("gsis_id", "game_id", "pfr_tgt"), on=["gsis_id", "game_id"], how="left")
    out = out.with_columns(c("pfr_tgt").fill_null(0.0).cast(f64))
    return out, pg.select("gsis_id", "pos").drop_nulls().with_columns(season=pl.lit(season, pl.Int32))


XP = ["d1", "d2", "d3", "d4", "ytg", "yl", "sd", "gsr", "hsr", "wp"]
XCOLS = ["game_id", "play_id", "season", "week", "posteam", "defteam", "play_type", "qb_dropback", "down", "ydstogo", "yardline_100",
         "score_differential", "game_seconds_remaining", "half_seconds_remaining", "wp", "offense_players", "defense_players",
         "defense_personnel", "two_point_attempt", "season_type"]  # fmt: skip


def _raw_plays(season: int) -> pl.DataFrame:
    f = cache_dir() / f"xp_plays_{season}.parquet"
    if f.exists():
        return pl.read_parquet(f)
    v = Gateway(TableSource(seasons=[season])).view(END_OF_TIME, "retrospective", {"play": ("pbp", "participation")})
    p = v.table("play", seasons=[season])
    for col in XCOLS:
        if col not in p.columns:
            p = p.with_columns(pl.lit(None, pl.Utf8).alias(col))
    p = p.select(XCOLS).filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("down").is_not_null())
    p = p.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32), db=(c("qb_dropback") == 1).fill_null(False),
                       d1=(c("down") == 1).cast(pl.Float64), d2=(c("down") == 2).cast(pl.Float64), d3=(c("down") == 3).cast(pl.Float64), d4=(c("down") == 4).cast(pl.Float64),
                       ytg=c("ydstogo").cast(pl.Float64).clip(1, 30), yl=c("yardline_100").cast(pl.Float64), sd=c("score_differential").cast(pl.Float64).clip(-28, 28).fill_null(0),
                       gsr=c("game_seconds_remaining").cast(pl.Float64).fill_null(1800), hsr=c("half_seconds_remaining").cast(pl.Float64).fill_null(900), wp=c("wp").cast(pl.Float64).fill_null(0.5))  # fmt: skip
    p = p.drop("two_point_attempt", "season_type", "qb_dropback")
    p.write_parquet(f)
    return p


def onfield_chance(season: int) -> pl.DataFrame:
    """Per player-season-half sums on his snaps of the chance of a pass above/below the team's own
    mean, and of the sub-package chance (refit on the three seasons before, W27)."""
    f = cache_dir() / f"xp_half_{season}.parquet"
    if f.exists():
        return pl.read_parquet(f)
    tr = pl.concat([_raw_plays(s) for s in (season - 3, season - 2, season - 1)], how="diagonal_relaxed")
    m = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, random_state=0).fit(tr.select(XP).to_numpy(), tr["db"].to_numpy())
    p = _raw_plays(season)
    xp = pl.Series(m.predict_proba(p.select(XP).to_numpy())[:, 1])
    dp = c("defense_personnel").fill_null("")
    p = p.with_columns(xpass=xp, sub=((dp != "") & (_n(r"\d+ (?:DB|CB|FS|SS|S)\b", dp) >= 5)).cast(pl.Float64))
    # the expected sub-package rate at each chance of a pass, from the three seasons before
    trx = tr.with_columns(xpass=pl.Series(m.predict_proba(tr.select(XP).to_numpy())[:, 1]))
    dpt = c("defense_personnel").fill_null("")
    trx = trx.with_columns(sub=((dpt != "") & (_n(r"\d+ (?:DB|CB|FS|SS|S)\b", dpt) >= 5)).cast(pl.Float64), xbin=(c("xpass") * 20).floor().clip(0, 19).cast(pl.Int32))
    tab = trx.group_by("xbin").agg(esub=c("sub").mean())
    p = p.with_columns(xbin=(c("xpass") * 20).floor().clip(0, 19).cast(pl.Int32)).join(tab, on="xbin", how="left").with_columns(c("esub").fill_null(c("sub").mean()))
    o = p.select("week", "xpass", "esub", "sub", gsis_id=c("offense_players").str.split(";"))
    d = p.select("week", "xpass", "esub", "sub", gsis_id=c("defense_players").str.split(";"))
    x = pl.concat([o, d]).explode("gsis_id").filter(c("gsis_id").is_not_null() & (c("gsis_id") != ""))
    # a player's chance of a pass is read against the chance on all plays of the season (his team's
    # own mean is not used: the chance already carries the situation)
    h = (x.with_columns(half=c("week") % 2).group_by("gsis_id", "half")
         .agg(snaps2=pl.len().cast(pl.Float64), xp_sum=c("xpass").sum(), sub_x=c("sub").sum(), esub_sum=c("esub").sum()).with_columns(season=pl.lit(season, pl.Int32)))
    h.write_parquet(f)
    return h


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


def _rates(df: pl.DataFrame) -> pl.DataFrame:
    """Rates, then each multiplied by its exposure e = n / (n + k) (shrunk toward zero); the exposure is kept."""
    ex = []
    cols = []
    for k, (num, den, base) in RATES.items():
        cols.append(pl.when(c(den) > 0).then(c(num) / c(den)).otherwise(0.0).alias(f"raw_{k}"))
        ex.append((c(base) / (c(base) + kexpo(base))).alias(f"e_{k}"))
    df = df.with_columns(*cols, *ex)
    return df.with_columns(*[(c(f"raw_{k}") * c(f"e_{k}")).alias(k) for k in RN]).drop([f"raw_{k}" for k in RN])


def frames() -> tuple[pl.DataFrame, pl.DataFrame]:
    """(season frame, half frame): one row per player-season with MIN_SNAPS+ snaps (halves: for those
    players), with `pos` (depth chart, coarse; read only, never an input), `team` (most snaps), the
    27 rates (shrunk) and their exposures `e_<rate>`."""
    g, p = build()
    pos = (p.with_columns(pos=c("pos").replace_strict(COARSE, default=None)).drop_nulls("pos").group_by("gsis_id", "season", "pos").len()
           .sort(["gsis_id", "season", "len", "pos"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
           .select("gsis_id", "season", "pos"))  # fmt: skip
    g = g.with_columns(*[c(k).clip(0, None) for k in POS_YDS], half=c("week") % 2)
    sums = [k for k, t in g.schema.items() if t == pl.Float64]
    team = (g.filter(c("team").is_not_null()).group_by("gsis_id", "season", "team").agg(n=c("snaps").sum())
            .sort(["gsis_id", "season", "n", "team"], descending=[False, False, True, False]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
            .select("gsis_id", "season", "team"))  # fmt: skip
    xh = pl.concat([onfield_chance(s) for s in SEASONS])
    hh = g.group_by("gsis_id", "season", "half").agg(*[c(k).sum() for k in sums]).join(xh, on=["gsis_id", "season", "half"], how="left")
    hh = hh.with_columns(*[c(k).fill_null(0.0) for k in ("snaps2", "xp_sum", "sub_x", "esub_sum")])
    # his pass snaps minus the chance of a pass summed on his snaps (and the same for the sub-package)
    hh = hh.with_columns(xd=c("db_snaps") - c("xp_sum"), sd_=c("sub_snaps") - c("esub_sum")).with_columns(
        xp_pos=c("xd").clip(0, None), xp_neg=(-c("xd")).clip(0, None), sub_pos=c("sd_").clip(0, None), sub_neg=(-c("sd_")).clip(0, None))
    sums2 = [k for k in hh.columns if k not in ("gsis_id", "season", "half")]
    s = hh.group_by("gsis_id", "season").agg(*[c(k).sum() for k in sums2])
    # the season's signed gap is summed before it is split in two, so the split is of the season's gap
    s = s.with_columns(xd=c("db_snaps") - c("xp_sum"), sd_=c("sub_snaps") - c("esub_sum")).with_columns(
        xp_pos=c("xd").clip(0, None), xp_neg=(-c("xd")).clip(0, None), sub_pos=c("sd_").clip(0, None), sub_neg=(-c("sd_")).clip(0, None))
    s = s.filter(c("snaps") >= MIN_SNAPS)
    s = _rates(s.join(pos, on=["gsis_id", "season"]).join(team, on=["gsis_id", "season"])).sort(["gsis_id", "season"])
    h = _rates(hh.join(s.select("gsis_id", "season", "pos"), on=["gsis_id", "season"]))
    return s, h.sort(["gsis_id", "season", "half"])


def chance_mean_check() -> float:
    """The refit chance of a pass over all test seasons (its mean should sit near the actual pass rate)."""
    h = pl.concat([onfield_chance(s) for s in TEST])
    return float(h["xp_sum"].sum() / h["snaps2"].sum())


__all__ = ["FIT", "MIN_SNAPS", "RATES", "RN", "SEASONS", "TEST", "frames", "np"]
