"""player-style, first look (2026-12-08): every measure the CEO listed, for every position group.

For each measure in each position group (a "cell"):
- the noise ceiling: split-half repeat within a season (odd weeks against even weeks);
- does it follow the player: stayers' repeat, movers' repeat, share kept (pcf.validation.owners' bars);
- the horse race (movers): next season's rate on his own last rate and his new team's last rate
  for his position group, standardized; the player owns it when his coefficient is larger with the
  difference's 90% interval above zero;
- does it go with being effective: within position, season average out, r with the same season's
  effectiveness (and next season's, beside it);
- the sort (H195): talent, style, the system's, usage or the scorer.
Then H194 (assisted tackle share, defenders pooled) and H196 (NGS separation, WR).
Pass rules and odds: projects/player-style/BRIEF.md, written before this ran (commit 50dc184).

Run from pcf/:  python projects/player-style/explore/first_look.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.validation import owners  # noqa: E402

c = pl.col
FIRST, LAST = 2016, 2024
HERE = Path(__file__).parent
DRAWS = 1000
RNG = np.random.default_rng(0)
GROUP = {"QB": "QB", "RB": "RB", "FB": "RB", "HB": "RB", "WR": "WR", "TE": "TE",
         "T": "OL", "G": "OL", "C": "OL", "OT": "OL", "OG": "OL", "OL": "OL",
         "DE": "DL", "DT": "DL", "NT": "DL", "DL": "DL",
         "LB": "LB", "ILB": "LB", "OLB": "LB", "MLB": "LB",
         "CB": "DB", "S": "DB", "FS": "DB", "SS": "DB", "DB": "DB", "SAF": "DB"}  # fmt: skip
OFF, DEF = ["QB", "RB", "WR", "TE", "OL"], ["DL", "LB", "DB"]
DEEP = ["GO", "POST", "CORNER", "WHEEL"]


class Out:
    def __init__(self, name: str):
        self.path = HERE / f"{name}.txt"
        self.lines: list[str] = []

    def __call__(self, *parts):
        line = " ".join(str(p) for p in parts)
        print(line, flush=True)
        self.lines.append(line)

    def save(self):
        self.path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def raw(table: str) -> Path:
    return get_config().zone("raw") / "nflverse" / table


def files(table: str) -> list[str]:
    return [str(f) for s in range(FIRST, LAST + 1) for f in sorted((raw(table) / f"season={s}").glob("*.parquet"))]


# ---------------------------------------------------------------- loading
PBP = ["game_id", "play_id", "season", "week", "season_type", "posteam", "defteam", "play_type", "two_point_attempt",
       "qb_dropback", "qb_scramble", "pass_attempt", "sack", "complete_pass", "passer_player_id", "rusher_player_id",
       "receiver_player_id", "air_yards", "yards_after_catch", "xyac_mean_yardage", "cp", "yards_gained", "epa",
       "run_gap", "run_location", "rush_attempt",
       "solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id",
       "assist_tackle_3_player_id", "assist_tackle_4_player_id", "tackle_with_assist_1_player_id", "tackle_with_assist_2_player_id",
       "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id",
       "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id", "interception_player_id",
       "pass_defense_1_player_id", "pass_defense_2_player_id"]  # fmt: skip
PART = ["nflverse_game_id", "play_id", "offense_formation", "offense_personnel", "defense_personnel", "offense_players",
        "defense_players", "time_to_throw", "was_pressure", "defense_man_zone_type", "route"]  # fmt: skip


def plays() -> pl.DataFrame:
    p = pl.concat([pl.scan_parquet(f).select(PBP) for f in files("pbp")], how="vertical_relaxed")
    p = p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0))
    p = p.with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32), c("week").cast(pl.Int32)).collect()
    parts = []
    for f in files("participation"):
        s = pl.read_parquet_schema(f)
        cols = [x for x in PART if x in s]
        parts.append(pl.scan_parquet(f).select(cols).with_columns(
            **{x: pl.lit(None, pl.Utf8) for x in PART if x not in s}).select(PART))
    q = pl.concat(parts, how="vertical_relaxed").collect()
    q = q.with_columns(c("play_id").cast(pl.Int64), c("time_to_throw").cast(pl.Float64)).rename({"nflverse_game_id": "game_id"})
    q = q.unique(["game_id", "play_id"])
    j = p.join(q, on=["game_id", "play_id"], how="inner")
    form = c("offense_formation")
    per = c("offense_personnel").fill_null("")
    dper = c("defense_personnel").fill_null("")

    def n(pattern: str, col: pl.Expr) -> pl.Expr:
        return col.str.extract_all(pattern).list.eval(pl.element().str.extract(r"(\d+)").cast(pl.Int32)).list.sum().fill_null(0)

    rb = n(r"\d+ (?:RB|FB)\b", per)
    te = n(r"\d+ TE\b", per)
    wr = n(r"\d+ WR\b", per)
    dbs = n(r"\d+ (?:DB|CB|FS|SS|S)\b", dper)
    mz = c("defense_man_zone_type")
    route = pl.when(c("route").fill_null("") == "").then(None).otherwise(c("route"))
    j = j.with_columns(
        form_n=form.is_not_null().cast(pl.Float64),
        gun=form.is_in(["SHOTGUN", "EMPTY"]).fill_null(False).cast(pl.Float64),
        pers_n=(per != "").cast(pl.Float64),
        p11=((per != "") & (rb == 1) & (te == 1) & (wr == 3)).cast(pl.Float64),
        heavy=((per != "") & ((rb + te) >= 3)).cast(pl.Float64),
        dpers_n=(dper != "").cast(pl.Float64),
        nickel=((dper != "") & (dbs == 5)).cast(pl.Float64),
        dime=((dper != "") & (dbs >= 6)).cast(pl.Float64),
        db=(c("qb_dropback") == 1).cast(pl.Float64),
        man=(mz == "MAN_COVERAGE").cast(pl.Float64),
        mz_n=mz.is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]).fill_null(False).cast(pl.Float64),
        route=route,
    )
    j = j.with_columns(
        ttt_n=((c("db") == 1) & c("time_to_throw").is_not_null()).cast(pl.Float64),
        ttt=pl.when(c("db") == 1).then(c("time_to_throw")).otherwise(None).fill_null(0.0),
        press=((c("db") == 1) & (c("was_pressure").cast(pl.Utf8).str.to_lowercase().is_in(["true", "1"]))).cast(pl.Float64),
        press_n=((c("db") == 1) & c("was_pressure").is_not_null()).cast(pl.Float64),
        man_db=((c("db") == 1) * c("man")),
        mz_db=((c("db") == 1) * c("mz_n")),
        rt_n=c("route").is_not_null().cast(pl.Float64),
        screen=(c("route") == "SCREEN").fill_null(False).cast(pl.Float64),
        deep=c("route").is_in(DEEP).fill_null(False).cast(pl.Float64),
    )
    return j


def on_field(j: pl.DataFrame) -> pl.DataFrame:
    """Per player-game sums of what was around him on the field."""
    keep = ["game_id", "season", "week"]
    o = j.select(*keep, team="posteam", pid=c("offense_players").str.split(";"), side=pl.lit("O"),
                 form_n="form_n", gun="gun", pers_n="pers_n", p11="p11", heavy="heavy", db="db", ttt_n="ttt_n", ttt="ttt",
                 press="press", press_n="press_n", man_db="man_db", mz_db="mz_db",
                 dpers_n=pl.lit(0.0), nickel=pl.lit(0.0), dime=pl.lit(0.0))  # fmt: skip
    d = j.select(*keep, team="defteam", pid=c("defense_players").str.split(";"), side=pl.lit("D"),
                 form_n="form_n", gun="gun", pers_n="pers_n", p11="p11", heavy="heavy", db="db", ttt_n="ttt_n", ttt="ttt",
                 press="press", press_n="press_n", man_db="man_db", mz_db="mz_db",
                 dpers_n="dpers_n", nickel="nickel", dime="dime")  # fmt: skip
    x = pl.concat([o, d]).explode("pid").filter(c("pid").is_not_null() & (c("pid") != ""))
    s = ["form_n", "gun", "pers_n", "p11", "heavy", "db", "ttt_n", "ttt", "press", "press_n", "man_db", "mz_db", "dpers_n", "nickel", "dime"]
    return x.group_by("pid", "game_id", "season", "week", "team", "side").agg(*[c(k).sum() for k in s], snaps=pl.len())


def events(j: pl.DataFrame) -> pl.DataFrame:
    """Per player-game sums of what he did: targets, throws, runs, tackles, plays made."""
    keep = ["game_id", "season", "week"]
    caught = c("complete_pass") == 1
    tg = j.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null()).select(
        *keep, pid="receiver_player_id", targets=pl.lit(1.0),
        r_air=c("air_yards").fill_null(0.0), r_air_n=c("air_yards").is_not_null().cast(pl.Float64),
        r_catch=caught.cast(pl.Float64),
        r_yac=pl.when(caught).then(c("yards_after_catch")).otherwise(None).fill_null(0.0),
        r_yac_n=(caught & c("yards_after_catch").is_not_null()).cast(pl.Float64),
        r_yacoe=pl.when(caught & c("yards_after_catch").is_not_null() & c("xyac_mean_yardage").is_not_null()).then(c("yards_after_catch") - c("xyac_mean_yardage")).otherwise(0.0),
        r_yacoe_n=(caught & c("yards_after_catch").is_not_null() & c("xyac_mean_yardage").is_not_null()).cast(pl.Float64),
        r_coe=pl.when(c("cp").is_not_null()).then(caught.cast(pl.Float64) - c("cp")).otherwise(0.0),
        r_coe_n=c("cp").is_not_null().cast(pl.Float64),
        r_rt_n="rt_n", r_screen="screen", r_deep="deep",
        rec_yds=pl.when(caught).then(c("yards_gained")).otherwise(0.0),
    )  # fmt: skip
    qid = pl.coalesce("passer_player_id", "rusher_player_id")
    qb = j.filter(c("qb_dropback") == 1).select(
        *keep, pid=qid, dropbacks=pl.lit(1.0), scrambles=c("qb_scramble").fill_null(0).cast(pl.Float64),
        q_epa=c("epa").fill_null(0.0),
        q_ttt=c("ttt"), q_ttt_n=c("ttt_n"), q_press=c("press"), q_press_n=c("press_n"),
        q_att=((c("pass_attempt") == 1) & (c("sack") == 0)).cast(pl.Float64),
        q_air=pl.when((c("pass_attempt") == 1) & (c("sack") == 0)).then(c("air_yards")).otherwise(None).fill_null(0.0),
        q_air_n=((c("pass_attempt") == 1) & (c("sack") == 0) & c("air_yards").is_not_null()).cast(pl.Float64),
        q_yac=pl.when(caught).then(c("yards_after_catch")).otherwise(None).fill_null(0.0),
        q_yac_n=(caught & c("yards_after_catch").is_not_null()).cast(pl.Float64),
        q_yacoe=pl.when(caught & c("yards_after_catch").is_not_null() & c("xyac_mean_yardage").is_not_null()).then(c("yards_after_catch") - c("xyac_mean_yardage")).otherwise(0.0),
        q_yacoe_n=(caught & c("yards_after_catch").is_not_null() & c("xyac_mean_yardage").is_not_null()).cast(pl.Float64),
        q_coe=pl.when((c("sack") == 0) & c("cp").is_not_null()).then(caught.cast(pl.Float64) - c("cp")).otherwise(0.0),
        q_coe_n=((c("sack") == 0) & c("cp").is_not_null() & (c("pass_attempt") == 1)).cast(pl.Float64),
        q_rt_n="rt_n", q_screen="screen", q_deep="deep",
    ).filter(c("pid").is_not_null())  # fmt: skip
    ru = j.filter((c("play_type") == "run") & (c("qb_scramble").fill_null(0) == 0) & c("rusher_player_id").is_not_null()).select(
        *keep, pid="rusher_player_id", carries=pl.lit(1.0), rush_yds=c("yards_gained").fill_null(0.0),
        u_out=(c("run_gap") == "end").fill_null(False).cast(pl.Float64), u_gap_n=c("run_location").is_not_null().cast(pl.Float64),
        u_mid=(c("run_location") == "middle").fill_null(False).cast(pl.Float64),
    )  # fmt: skip
    tk = []
    for col, assisted in [("solo_tackle_1_player_id", 0.0), ("solo_tackle_2_player_id", 0.0), ("assist_tackle_1_player_id", 1.0),
                          ("assist_tackle_2_player_id", 1.0), ("assist_tackle_3_player_id", 1.0), ("assist_tackle_4_player_id", 1.0),
                          ("tackle_with_assist_1_player_id", 1.0), ("tackle_with_assist_2_player_id", 1.0)]:  # fmt: skip
        tk.append(j.filter(c(col).is_not_null()).select(
            *keep, pid=c(col), tackles=pl.lit(1.0), assisted=pl.lit(assisted),
            t_run=(c("play_type") == "run").cast(pl.Float64),
            t_out=((c("play_type") == "run") & (c("run_gap") == "end")).fill_null(False).cast(pl.Float64),
            t_gap_n=((c("play_type") == "run") & c("run_location").is_not_null()).cast(pl.Float64),
            t_mid=((c("play_type") == "run") & (c("run_location") == "middle")).fill_null(False).cast(pl.Float64)))
    tk = pl.concat(tk)
    mk = []
    for col, w, kind in [("sack_player_id", 1.0, "front"), ("half_sack_1_player_id", 0.5, "front"), ("half_sack_2_player_id", 0.5, "front"),
                         ("qb_hit_1_player_id", 1.0, "front"), ("qb_hit_2_player_id", 1.0, "front"),
                         ("tackle_for_loss_1_player_id", 1.0, "front"), ("tackle_for_loss_2_player_id", 1.0, "front"),
                         ("interception_player_id", 1.0, "cover"), ("pass_defense_1_player_id", 1.0, "cover"), ("pass_defense_2_player_id", 1.0, "cover")]:  # fmt: skip
        mk.append(j.filter(c(col).is_not_null()).select(*keep, pid=c(col), made_front=pl.lit(w if kind == "front" else 0.0), made_cover=pl.lit(w if kind == "cover" else 0.0)))
    mk = pl.concat(mk)
    out = None
    for f in (tg, qb, ru, tk, mk):
        g = f.group_by("pid", "game_id", "season", "week").agg(pl.all().exclude("pid", "game_id", "season", "week").sum())
        out = g if out is None else out.join(g, on=["pid", "game_id", "season", "week"], how="full", coalesce=True)
    keys = ["pid", "game_id", "season", "week"]
    return out.with_columns(*[c(k).cast(pl.Float64).fill_null(0.0) for k in out.columns if k not in keys])


def positions() -> pl.DataFrame:
    r = pl.concat([pl.scan_parquet(f).select("season", "gsis_id", "position") for f in files("rosters")], how="vertical_relaxed")
    r = r.filter(c("season") <= LAST).collect().drop_nulls()
    r = r.sort("gsis_id", "season", "position").unique(["gsis_id", "season"], keep="first", maintain_order=True)
    return r.select(pid="gsis_id", season=c("season").cast(pl.Int32), group=c("position").replace_strict(GROUP, default=None)).drop_nulls()


# ---------------------------------------------------------------- measures
# name -> (numerator, denominator, groups, floor column, floor)
ONF = OFF + DEF
MEASURES = {
    "air_target": ("r_air", "r_air_n", ["WR", "TE", "RB"], "targets", 30),
    "yac_catch": ("r_yac", "r_yac_n", ["WR", "TE", "RB"], "targets", 30),
    "yacoe_catch": ("r_yacoe", "r_yacoe_n", ["WR", "TE", "RB"], "targets", 30),
    "catch_oe": ("r_coe", "r_coe_n", ["WR", "TE", "RB"], "targets", 30),
    "screen_share": ("r_screen", "r_rt_n", ["WR", "TE", "RB"], "targets", 30),
    "deep_share": ("r_deep", "r_rt_n", ["WR", "TE", "RB"], "targets", 30),
    "qb_air": ("q_air", "q_air_n", ["QB"], "dropbacks", 150),
    "qb_yac": ("q_yac", "q_yac_n", ["QB"], "dropbacks", 150),
    "qb_yacoe": ("q_yacoe", "q_yacoe_n", ["QB"], "dropbacks", 150),
    "qb_cpoe": ("q_coe", "q_coe_n", ["QB"], "dropbacks", 150),
    "qb_scramble": ("scrambles", "dropbacks", ["QB"], "dropbacks", 150),
    "qb_ttt": ("q_ttt", "q_ttt_n", ["QB"], "dropbacks", 150),
    "qb_pressure": ("q_press", "q_press_n", ["QB"], "dropbacks", 150),
    "qb_screen": ("q_screen", "q_rt_n", ["QB"], "dropbacks", 150),
    "qb_deep": ("q_deep", "q_rt_n", ["QB"], "dropbacks", 150),
    "run_outside": ("u_out", "u_gap_n", ["RB", "QB"], "carries", 50),
    "run_middle": ("u_mid", "u_gap_n", ["RB", "QB"], "carries", 50),
    "tackle_outside": ("t_out", "t_gap_n", DEF, "t_gap_n", 20),
    "tackle_middle": ("t_mid", "t_gap_n", DEF, "t_gap_n", 20),
    "assisted_share": ("assisted", "tackles", DEF, "tackles", 20),
    "shotgun": ("gun", "form_n", OFF, "snaps", 200),
    "pers_11": ("p11", "pers_n", OFF, "snaps", 200),
    "pers_heavy": ("heavy", "pers_n", OFF, "snaps", 200),
    "nickel_share": ("nickel", "dpers_n", DEF, "snaps", 200),
    "dime_share": ("dime", "dpers_n", DEF, "snaps", 200),
    "field_ttt": ("ttt", "ttt_n", ONF, "db", 100),
    "field_pressure": ("press", "press_n", ONF, "db", 100),
    "field_man": ("man_db", "mz_db", ONF, "mz_db", 100),
}  # fmt: skip
EFF = {"WR": ("rec_yds", "db"), "TE": ("rec_yds", "db"), "RB": ("scrim", "snaps"), "QB": ("q_epa", "dropbacks"),
       "DL": ("made_front", "snaps"), "LB": ("made_front", "snaps"), "DB": ("made_cover", "snaps")}  # fmt: skip


def boot(f, seed=0, draws=DRAWS):
    """90% interval of f(idx) resampling players; f takes an index array."""
    return f


def r_boot(pid: np.ndarray, x: np.ndarray, y: np.ndarray, draws=DRAWS) -> tuple[float, float, float]:
    u, inv = np.unique(pid, return_inverse=True)
    est = owners.r(x, y)
    out = []
    for _ in range(draws):
        w = np.bincount(RNG.integers(0, len(u), len(u)), minlength=len(u))[inv]
        idx = np.repeat(np.arange(len(pid)), w)
        out.append(owners.r(x[idx], y[idx]))
    lo, hi = np.nanquantile(out, [0.05, 0.95])
    return est, float(lo), float(hi)


def race(pid, own, team, nxt, draws=DRAWS):
    """Standardized OLS of next on own and team; own minus team coefficient, with a players' bootstrap."""
    def fit(idx):
        X = np.column_stack([own[idx], team[idx]])
        y = nxt[idx]
        ok = np.isfinite(X).all(1) & np.isfinite(y)
        X, y = X[ok], y[ok]
        if len(y) < 10 or (X.std(0) == 0).any():
            return np.nan, np.nan
        X = (X - X.mean(0)) / X.std(0)
        y = (y - y.mean()) / y.std()
        b = np.linalg.lstsq(np.column_stack([np.ones(len(y)), X]), y, rcond=None)[0]
        return b[1], b[2]
    allidx = np.arange(len(pid))
    bo, bt = fit(allidx)
    u, inv = np.unique(pid, return_inverse=True)
    diffs = []
    for _ in range(draws):
        w = np.bincount(RNG.integers(0, len(u), len(u)), minlength=len(u))[inv]
        o, t = fit(np.repeat(allidx, w))
        diffs.append(o - t)
    lo, hi = np.nanquantile(diffs, [0.05, 0.95])
    return bo, bt, float(lo), float(hi)


def main() -> None:
    out = Out("first_look")
    j = plays()
    out(f"plays joined to participation, {FIRST}-{LAST} regular season: {j.height:,}; per season " + ", ".join(f"{s} {n}" for s, n in j.group_by("season").len().sort("season").rows()))
    f = on_field(j)
    e = events(j)
    g = f.join(e, on=["pid", "game_id", "season", "week"], how="full", coalesce=True)
    num_cols = [k for k, v in g.schema.items() if v in (pl.Float64, pl.UInt32, pl.Int64, pl.Int32) and k not in ("season", "week")]
    g = g.with_columns(*[c(k).fill_null(0).cast(pl.Float64) for k in num_cols])
    g = g.with_columns(scrim=c("rush_yds") + c("rec_yds"), half=(c("week") % 2))
    pos = positions()
    team = g.filter(c("team").is_not_null()).group_by("pid", "season", "team").agg(n=c("snaps").sum())
    team = team.sort(["pid", "season", "n", "team"], descending=[False, False, True, False]).unique(["pid", "season"], keep="first", maintain_order=True).select("pid", "season", "team")
    sums = [k for k in g.columns if k not in ("pid", "game_id", "season", "week", "team", "side", "half")]
    s = g.group_by("pid", "season").agg(*[c(k).sum() for k in sums]).join(pos, on=["pid", "season"], how="inner").join(team, on=["pid", "season"], how="left")
    h = g.group_by("pid", "season", "half").agg(*[c(k).sum() for k in sums])
    out(f"player-seasons with a position group: {s.height:,}; by group " + ", ".join(f"{k} {v}" for k, v in s.group_by("group").len().sort("group").rows()))

    # team-season rate of each group, for the horse race
    rows = []
    out("\n== every cell: measure x position group")
    out("split = split-half r (noise ceiling); st/mv = stayers'/movers' repeat; kept; race = own vs new team's last (std coef); eff = r with same-season effectiveness (next season's in brackets)")
    for m, (num, den, groups, fl_col, fl) in MEASURES.items():
        for grp in groups:
            a = s.filter((c("group") == grp) & (c(fl_col) >= fl) & (c(den) > 0)).with_columns(rate=c(num) / c(den))
            if a.height < 40:
                continue
            # noise ceiling
            hh = h.join(a.select("pid", "season"), on=["pid", "season"]).filter(c(den) >= max(1, fl / 4)).with_columns(rate=c(num) / c(den))
            hw = hh.pivot(on="half", index=["pid", "season"], values="rate").drop_nulls()
            if "0" in hw.columns and "1" in hw.columns:
                hw = hw.with_columns(c("0") - c("0").mean().over("season"), c("1") - c("1").mean().over("season"))
                split = owners.r(hw["0"], hw["1"])
            else:
                split = float("nan")
            # pairs
            nx = a.select("pid", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
            p = a.join(nx, on=["pid", "season"]).with_columns(moved=(c("team") != c("team_n")).fill_null(False))
            p = p.rename({"rate": m, "rate_n": f"{m}_n"})
            if p.filter(c("moved")).height < 8:
                continue
            k = owners.kept(p, m, seed=0, draws=DRAWS)
            k_lo, k_hi = owners.kept_interval(p, m, seed=0, draws=DRAWS)
            d = p.with_columns(c(m) - c(m).mean().over("season"), c(f"{m}_n") - c(f"{m}_n").mean().over("season"))
            mv = d.filter(c("moved"))
            mv_lo, mv_hi = owners._boot(mv, m, f"{m}_n", 0, DRAWS)
            follows = bool(k["stayers"] >= owners.REPEAT_BAR and k["share_kept"] >= owners.KEPT_BAR and mv_lo > 0)
            # horse race: new team's last-season rate for the group (he wasn't there)
            tg = s.filter((c("group") == grp) & (c(den) > 0)).group_by("team", "season").agg(tn=c(num).sum(), td=c(den).sum()).with_columns(team_rate=c("tn") / c("td"))
            rm = p.filter(c("moved")).join(tg.select(team_n="team", season="season", team_rate="team_rate"), on=["team_n", "season"], how="left")
            rm = rm.with_columns(c(m) - c(m).mean().over("season"), c(f"{m}_n") - c(f"{m}_n").mean().over("season"), c("team_rate") - c("team_rate").mean().over("season"))
            bo, bt, rlo, rhi = race(rm["pid"].to_numpy(), rm[m].to_numpy(), rm["team_rate"].to_numpy(), rm[f"{m}_n"].to_numpy())
            owned = bool(np.isfinite(rlo) and bo > bt and rlo > 0)
            # effectiveness
            en, ed = EFF.get(grp, (None, None))
            if en is not None:
                ef = a.filter(c(ed) > 0).with_columns(eff=c(en) / c(ed))
                ef = ef.with_columns(c("rate") - c("rate").mean().over("season"), c("eff") - c("eff").mean().over("season"))
                er, elo, ehi = r_boot(ef["pid"].to_numpy(), ef["rate"].to_numpy(), ef["eff"].to_numpy())
                effective = bool(abs(er) >= 0.3 and (elo > 0 or ehi < 0))
                # next season's effectiveness
                en2 = s.filter((c("group") == grp) & (c(ed) >= (fl if ed == fl_col else 0)) & (c(ed) > 0)).select("pid", season=c("season") - 1, eff_n=c(en) / c(ed))
                e2 = a.join(en2, on=["pid", "season"]).with_columns(c("rate") - c("rate").mean().over("season"), c("eff_n") - c("eff_n").mean().over("season"))
                er2 = owners.r(e2["rate"], e2["eff_n"])
            else:
                er = elo = ehi = er2 = float("nan")
                effective = None
            if split < 0.2 and k["stayers"] < 0.2:
                sort = "noise"
            elif effective is None:
                sort = "follows (no effectiveness measure)" if follows else "team's (no effectiveness measure)"
            else:
                sort = {(True, True): "TALENT", (True, False): "STYLE", (False, True): "system's", (False, False): "usage/scorer"}[(follows, effective)]
            row = dict(measure=m, group=grp, players=a["pid"].n_unique(), split=split, pairs=p.height, movers=int(p["moved"].sum()),
                       stayers=k["stayers"], movers_r=k["movers_r"], mv_lo=mv_lo, kept=k["share_kept"], kept_lo=k_lo, kept_hi=k_hi,
                       follows=follows, race_own=bo, race_team=bt, race_lo=rlo, race_hi=rhi, owned=owned,
                       eff_r=er, eff_lo=elo, eff_hi=ehi, eff_next=er2, effective=effective, sort=sort)  # fmt: skip
            rows.append(row)
            out(f"{m:15} {grp:3} split {split:+.2f} | st {k['stayers']:+.2f} mv {k['movers_r']:+.2f} ({mv_lo:+.2f}) n_mv {row['movers']:4d} kept {100 * k['share_kept']:4.0f}% ({100 * k_lo:.0f} to {100 * k_hi:.0f}) {'FOLLOWS' if follows else '-------'} | race own {bo:+.2f} team {bt:+.2f} diff ({rlo:+.2f} to {rhi:+.2f}) {'OWN' if owned else '---'} | eff {er:+.2f} ({elo:+.2f} to {ehi:+.2f}) [{er2:+.2f}] => {sort}")
    t = pl.DataFrame(rows)
    t.write_csv(HERE / "first_look_cells.csv")

    out("\n== the sort, counted")
    for row in t.group_by("sort").len().sort("len", descending=True).rows():
        out(f"  {row[0]}: {row[1]}")
    nf = t.filter(c("sort") != "noise")
    fol = nf.filter(c("follows"))
    out(f"cells that follow the player: {fol.height} of {nf.height} non-noise ({100 * fol.height / max(nf.height, 1):.0f}%; Claude's bet about 40%, 80% 25-55%)")
    fe = fol.filter(c("effective").is_not_null())
    out(f"following cells that go with being effective (talent): {fe.filter(c('effective')).height} of {fe.height} ({100 * fe.filter(c('effective')).height / max(fe.height, 1):.0f}%; bet about 30%, 80% 15-50%)")
    out(f"cells the player owns in the horse race: {t.filter(c('owned')).height} of {t.height}")
    for grp in OFF + DEF:
        a = t.filter(c("group") == grp)
        out(f"  {grp}: " + "; ".join(f"{r_['measure']} {r_['sort']}" for r_ in a.iter_rows(named=True)))

    # H194: assisted share, defenders pooled with position (DL, LB, DB) and season out
    out("\n== H194: assisted tackle share, all defenders pooled (position and season average out)")
    a = s.filter(c("group").is_in(DEF) & (c("tackles") >= 20)).with_columns(rate=c("assisted") / c("tackles"))
    nx = a.select("pid", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
    p = a.join(nx, on=["pid", "season"]).with_columns(moved=(c("team") != c("team_n")).fill_null(False))
    p = p.with_columns(c("rate") - c("rate").mean().over("season", "group"), c("rate_n") - c("rate_n").mean().over("season", "group")).rename({"rate": "ast", "rate_n": "ast_n"})
    k = owners.kept(p, "ast", seed=0, draws=DRAWS)
    k_lo, k_hi = owners.kept_interval(p, "ast", seed=0, draws=DRAWS)
    mv = p.filter(c("moved"))
    mv_lo, mv_hi = owners._boot(mv, "ast", "ast_n", 0, DRAWS)
    tg = s.filter(c("group").is_in(DEF) & (c("tackles") > 0)).group_by("team", "season", "group").agg(tn=c("assisted").sum(), td=c("tackles").sum()).with_columns(team_rate=c("tn") / c("td"))
    rm = mv.join(tg.select(team_n="team", season="season", group="group", team_rate="team_rate"), on=["team_n", "season", "group"], how="left")
    rm = rm.with_columns(c("team_rate") - c("team_rate").mean().over("season", "group"))
    bo, bt, rlo, rhi = race(rm["pid"].to_numpy(), rm["ast"].to_numpy(), rm["team_rate"].to_numpy(), rm["ast_n"].to_numpy())
    follows = bool(k["stayers"] >= 0.2 and k["share_kept"] >= 0.5 and mv_lo > 0)
    out(f"pairs {p.height}, movers {mv.height}; stayers r {k['stayers']:+.2f}, movers r {k['movers_r']:+.2f} (90% {mv_lo:+.2f} to {mv_hi:+.2f}); kept {100 * k['share_kept']:.0f}% ({100 * k_lo:.0f} to {100 * k_hi:.0f}); follows: {follows}")
    out(f"race (movers): own {bo:+.2f}, new team's last {bt:+.2f}; own minus team 90% {rlo:+.2f} to {rhi:+.2f}; owned by the player: {bool(bo > bt and rlo > 0)}")
    out(f"H194 as registered (follows AND the race won by the player): {'HELD' if follows and bo > bt and rlo > 0 else 'failed'}")
    # stadium (home scorer) check: a team's assisted share at home against on the road, by the defense's games
    hg = g.filter(c("side") == "D").join(pos, on=["pid", "season"]).filter(c("group").is_in(DEF))
    gm = j.select("game_id", "season", home=c("game_id").str.slice(-3).str.strip_chars("_"), defteam="defteam").unique(["game_id", "defteam"])
    tgg = hg.group_by("game_id", "season", "team").agg(tn=c("assisted").sum(), td=c("tackles").sum())
    sched = j.select("game_id", "posteam", "defteam").unique()
    home = j.select("game_id", home_team=c("game_id").str.split("_").list.get(3)).unique()
    tgg = tgg.join(home, on="game_id").with_columns(at_home=c("team") == c("home_team"))
    st_rate = tgg.group_by("home_team", "season").agg(rate=c("tn").sum() / c("td").sum())  # every team's tackles logged in that stadium
    st_n = st_rate.select(home_team="home_team", season=c("season") - 1, rate_n="rate")
    sp = st_rate.join(st_n, on=["home_team", "season"]).with_columns(c("rate") - c("rate").mean().over("season"), c("rate_n") - c("rate_n").mean().over("season"))
    road = tgg.filter(~c("at_home")).group_by("team", "season").agg(rate=c("tn").sum() / c("td").sum())
    rn = road.select("team", season=c("season") - 1, rate_n="rate")
    rp = road.join(rn, on=["team", "season"]).with_columns(c("rate") - c("rate").mean().over("season"), c("rate_n") - c("rate_n").mean().over("season"))
    out(f"the scorer (P35): a stadium's assisted share, all teams tackling there, repeats r {owners.r(sp['rate'], sp['rate_n']):+.2f} season to season ({sp.height} pairs); a defense's on the road r {owners.r(rp['rate'], rp['rate_n']):+.2f} ({rp.height})")
    del gm, sched
    # added after the first run (not in the pass rules): the player's road games only, so his home scorer drops out
    rg = hg.join(home, on="game_id").filter(c("team") != c("home_team"))
    rs = rg.group_by("pid", "season").agg(tk=c("tackles").sum(), ast=c("assisted").sum()).join(pos, on=["pid", "season"]).join(team, on=["pid", "season"], how="left")
    a = rs.filter(c("tk") >= 12).with_columns(rate=c("ast") / c("tk"))
    nx = a.select("pid", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
    p = a.join(nx, on=["pid", "season"]).with_columns(moved=(c("team") != c("team_n")).fill_null(False))
    p = p.with_columns(c("rate") - c("rate").mean().over("season", "group"), c("rate_n") - c("rate_n").mean().over("season", "group")).rename({"rate": "ast_r", "rate_n": "ast_r_n"})
    k = owners.kept(p, "ast_r", seed=0, draws=DRAWS)
    k_lo, k_hi = owners.kept_interval(p, "ast_r", seed=0, draws=DRAWS)
    mv_lo, mv_hi = owners._boot(p.filter(c("moved")), "ast_r", "ast_r_n", 0, DRAWS)
    out(f"added after the first run, road games only (12+ road tackles both seasons): pairs {p.height}, movers {int(p['moved'].sum())}; stayers {k['stayers']:+.2f}, movers {k['movers_r']:+.2f} (90% {mv_lo:+.2f} to {mv_hi:+.2f}); kept {100 * k['share_kept']:.0f}% ({100 * k_lo:.0f} to {100 * k_hi:.0f})")
    for grp in DEF:
        q = p.filter(c("group") == grp)
        kk = owners.kept(q, "ast_r", seed=0, draws=DRAWS)
        out(f"    {grp}: pairs {q.height}, movers {int(q['moved'].sum())}; stayers {kk['stayers']:+.2f}, movers {kk['movers_r']:+.2f}; kept {100 * kk['share_kept']:.0f}%")

    # H196: NGS separation, WR (and TE)
    out("\n== H196: NGS separation (target-weighted over NGS weeks), WR and TE")
    ngs = pl.scan_parquet(str(raw("ngs_receiving") / "*.parquet") if not list(raw("ngs_receiving").glob("season=*")) else files("ngs_receiving"))
    ngs = ngs.filter((c("season") <= LAST) & (c("season") >= FIRST) & (c("season_type") == "REG") & (c("week") > 0)).select(
        "season", pid="player_gsis_id", t=c("targets").cast(pl.Float64), sep=c("avg_separation").cast(pl.Float64)).collect()
    sep = ngs.filter(c("t") > 0).group_by("pid", "season").agg(sep_num=(c("sep") * c("t")).sum(), sep_t=c("t").sum())
    s2 = s.join(sep.with_columns(c("season").cast(pl.Int32)), on=["pid", "season"], how="inner")
    for grp in ["WR", "TE"]:
        a = s2.filter((c("group") == grp) & (c("targets") >= 30) & (c("sep_t") >= 20)).with_columns(rate=c("sep_num") / c("sep_t"), eff=c("rec_yds") / c("db"), adot=c("r_air") / c("r_air_n"))
        nx = a.select("pid", season=c("season") - 1, rate_n=c("rate"), team_n=c("team"))
        p = a.join(nx, on=["pid", "season"]).with_columns(moved=(c("team") != c("team_n")).fill_null(False)).rename({"rate": "sep", "rate_n": "sep_n"})
        k = owners.kept(p, "sep", seed=0, draws=DRAWS)
        k_lo, k_hi = owners.kept_interval(p, "sep", seed=0, draws=DRAWS)
        d = p.with_columns(c("sep") - c("sep").mean().over("season"), c("sep_n") - c("sep_n").mean().over("season"))
        mv_lo, mv_hi = owners._boot(d.filter(c("moved")), "sep", "sep_n", 0, DRAWS)
        follows = bool(k["stayers"] >= 0.2 and k["share_kept"] >= 0.5 and mv_lo > 0)
        ef = a.filter(c("db") > 0).with_columns(c("rate") - c("rate").mean().over("season"), c("eff") - c("eff").mean().over("season"), c("adot") - c("adot").mean().over("season"))
        er, elo, ehi = r_boot(ef["pid"].to_numpy(), ef["rate"].to_numpy(), ef["eff"].to_numpy())
        # depth held fixed: residualize both on depth of target
        x, y, z = ef["rate"].to_numpy(), ef["eff"].to_numpy(), ef["adot"].to_numpy()
        ok = np.isfinite(x) & np.isfinite(y) & np.isfinite(z)
        xr = x[ok] - np.polyval(np.polyfit(z[ok], x[ok], 1), z[ok])
        yr = y[ok] - np.polyval(np.polyfit(z[ok], y[ok], 1), z[ok])
        pr, plo, phi = r_boot(ef["pid"].to_numpy()[ok], xr, yr)
        rz = owners.r(x[ok], z[ok])
        effective = bool(abs(pr) >= 0.3 and (plo > 0 or phi < 0))
        out(f"{grp}: {a.height} player-seasons; pairs {p.height}, movers {int(p['moved'].sum())}; stayers {k['stayers']:+.2f}, movers {k['movers_r']:+.2f} (90% {mv_lo:+.2f} to {mv_hi:+.2f}); kept {100 * k['share_kept']:.0f}% ({100 * k_lo:.0f} to {100 * k_hi:.0f}); follows: {follows}")
        out(f"    with yards a pass snap: raw r {er:+.2f} ({elo:+.2f} to {ehi:+.2f}); depth held fixed r {pr:+.2f} ({plo:+.2f} to {phi:+.2f}); separation with depth r {rz:+.2f}; effective (depth fixed): {effective}")
        if grp == "WR":
            out(f"H196 as worded (follows AND effective, WR): {'HELD' if follows and effective else 'failed'}; follows part {'held' if follows else 'failed'}")
    out.save()


if __name__ == "__main__":
    main()
