# ruff: noqa: E501
"""The last six rows: I30, I441, I1522, I260, I1247, H321. Run with run2.py.

Where the first code needs a model history that ends in 2024, this builds the smallest stand-in and the
note says what it replaced.
"""

from __future__ import annotations


import numpy as np
import polars as pl

import measure as M
import reader as R
from rows_a import patch
from rows_b import NEW, OLD

c = pl.col


def plays(cols: list[str], first: int = 2016, built: bool = False) -> pl.DataFrame:
    """Regular-season plays: the raw file, or (`built`) the cleaned play table some first tests read."""
    want = sorted(set(cols) | {"game_id", "play_id", "season", "week", "season_type"})
    p = (R.table("play/pbp", want, first=first) if built else R.raw("pbp", want, first=first)).filter(c("season_type") == "REG")
    p = p.with_columns(c("play_id").cast(pl.Int64), c("season").cast(pl.Int32), c("week").cast(pl.Int32),
                       *[c(k).replace(M.TEAM_FIX) for k in ("posteam", "defteam", "home_team", "away_team") if k in cols])  # fmt: skip
    return p.sort("game_id", "play_id")


def ftn_part() -> pl.DataFrame:
    d = R.raw("participation", ["game_id", "play_id", "defenders_in_box", "defense_players", "offense_players"], first=2016, rename={"nflverse_game_id": "game_id"})
    return d.with_columns(c("play_id").cast(pl.Int64), c("defenders_in_box").cast(pl.Float64, strict=False)).unique(["game_id", "play_id"])


# ---------------------------------------------------------------- I30: pass defense after a long first half
def i30():
    p = plays(["posteam", "defteam", "game_half", "qtr", "down", "ydstogo", "yardline_100", "score_differential", "wp", "epa", "play_type", "qb_dropback"], built=True)
    p = p.filter(c("play_type").is_in(["run", "pass"]) & c("posteam").is_not_null())
    by = p.group_by("season", "defteam").agg(d_sum=c("epa").sum(), d_n=c("epa").count())
    bg = p.group_by("season", "game_id", "defteam").agg(dg_sum=c("epa").sum(), dg_n=c("epa").count())
    ob = p.group_by("season", "posteam").agg(o_sum=c("epa").sum(), o_n=c("epa").count())
    og = p.group_by("season", "game_id", "posteam").agg(og_sum=c("epa").sum(), og_n=c("epa").count())
    half1 = p.filter(c("game_half") == "Half1")
    fh = half1.group_by("game_id", "defteam").agg(fh_snaps=pl.len())
    off_fh = half1.group_by("game_id", "posteam").agg(off_fh_epa=c("epa").mean())
    d = (p.join(by, on=["season", "defteam"]).join(bg, on=["season", "game_id", "defteam"]).join(ob, on=["season", "posteam"]).join(og, on=["season", "game_id", "posteam"])
         .with_columns(def_str=(c("d_sum") - c("dg_sum")) / (c("d_n") - c("dg_n")), off_str=(c("o_sum") - c("og_sum")) / (c("o_n") - c("og_n")))
         .join(fh, on=["game_id", "defteam"], how="left").join(off_fh, on=["game_id", "posteam"], how="left"))  # fmt: skip
    d = d.filter((c("game_half") == "Half2") & c("fh_snaps").is_not_null() & c("epa").is_not_null() & (c("qb_dropback") == 1))
    if not OLD:
        d = d.filter(c("season") == NEW)
    d = d.with_columns(yl=(c("yardline_100") // 20).cast(pl.Int32).clip(0, 4), sd=c("score_differential").cast(pl.Int32).clip(-21, 21) // 7,
                       dn=c("down").fill_null(1).cast(pl.Int32), q=c("qtr").cast(pl.Int32).clip(1, 5), wpb=(c("wp").fill_null(0.5) * 5).cast(pl.Int32).clip(0, 4))  # fmt: skip
    cols = [np.ones(d.height)]
    for k in ["dn", "yl", "q", "sd", "wpb"]:
        v = d[k].cast(pl.Utf8).fill_null("NA").to_numpy()
        cols += [(v == lev).astype(float) for lev in sorted(set(v))[1:]]
    num = d.select((c("fh_snaps") / 10).alias("fh10"), c("ydstogo").clip(1, 20).cast(pl.Float64), "def_str", "off_str", "off_fh_epa").fill_null(0.0)
    x = np.column_stack(cols + [num[k].to_numpy() for k in num.columns])
    b = np.linalg.lstsq(x, d["epa"].to_numpy().astype(float), rcond=None)[0]
    return float(b[len(cols)]), d.height, "second-half dropback EPA per 10 more first-half snaps faced, matchup held"


# ---------------------------------------------------------------- I441: the front's success to date at the game
def i441(with_fru: bool = False):
    """Without the dline-play forecast (`fru`, saved history ends 2024) on the new season."""
    p = plays(["defteam", "posteam", "down", "ydstogo", "yardline_100", "qtr", "score_differential", "yards_gained", "epa", "rush", "qb_scramble", "qb_kneel", "run_location", "run_gap"], built=True)
    r = p.filter((c("rush") == 1) & (c("qb_scramble") == 0) & (c("qb_kneel") == 0) & c("run_location").is_not_null() & c("down").is_not_null() & c("epa").is_not_null())
    r = r.join(ftn_part().select("game_id", "play_id", box="defenders_in_box"), on=["game_id", "play_id"], how="left")
    cell = pl.when(c("run_location") == "middle").then(pl.lit("mid")).otherwise(c("run_location") + "_" + c("run_gap").fill_null("guard"))
    cells = ["left_end", "left_tackle", "left_guard", "right_guard", "right_tackle", "right_end"]
    r = r.with_columns(y=c("yards_gained").cast(pl.Float64), succ=(c("epa") > 0).cast(pl.Float64), cell=cell, box_na=c("box").is_null().cast(pl.Float64), box=c("box").fill_null(7.0))
    r = r.with_columns(b5=(c("box") <= 5).cast(pl.Float64), b7=(c("box") == 7).cast(pl.Float64), b8=(c("box") >= 8).cast(pl.Float64),
                       dn2=(c("down") == 2).cast(pl.Float64), dn3=(c("down") >= 3).cast(pl.Float64), q4=(c("qtr") >= 4).cast(pl.Float64),
                       *[(c("cell") == k).cast(pl.Float64).alias(f"cl_{k}") for k in cells]).sort("season", "week", "game_id", "play_id")  # fmt: skip
    feats = ["dn2", "dn3", "ydstogo", "yardline_100", "score_differential", "q4", *[f"cl_{k}" for k in cells], "b5", "b7", "b8", "box_na"]

    def fitted(df: pl.DataFrame, fs: list[str], y: str, alpha: float = 1.0) -> np.ndarray:
        """The first code's ridge. Old: leave one season out. New: fit on earlier seasons only."""
        X, Y, s = df.select(fs).to_numpy().astype(float), df[y].to_numpy().astype(float), df["season"].to_numpy()
        out = np.full(len(Y), np.nan)
        for t in np.unique(s):
            tr = (s != t) if (OLD or t < NEW) else (s < t)
            mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
            Z = (X[tr] - mu) / sd
            beta = np.linalg.solve(Z.T @ Z + alpha * np.eye(Z.shape[1]), Z.T @ (Y[tr] - Y[tr].mean()))
            out[s == t] = Y[tr].mean() + (X[s == t] - mu) / sd @ beta
        return out

    r = r.with_columns(x=pl.Series(fitted(r, feats, "succ"))).with_columns(soe=c("succ") - c("x"))
    # the defense's yards a carry to date, pulled to the league's to date (the first code's to_date, 60 carries)
    g = r.group_by("defteam", "season", "game_id", "week").agg(n=pl.len(), sy=c("y").sum(), succ=c("succ").sum(), epa_run=c("epa").mean()).sort("defteam", "season", "week")
    lg = r.group_by("season", "week").agg(n=pl.len(), sy=c("y").sum()).sort("season", "week").with_columns(L=c("sy").cum_sum().shift(1) / c("n").cum_sum().shift(1))
    cum = lambda k: c(k).cum_sum().shift(1, fill_value=0).over("defteam", "season")  # noqa: E731
    if with_fru:  # the first code cumulated success over the games that have a forecast only
        kept = R.read("outputs/dline-play/in_season/e460feda30aa498c99791d5161e335b4/history.parquet", ["game_id", "defteam", "quantity", "mean"])
        kept = kept.filter((c("quantity") == "front_run_next_game") & c("mean").is_not_nan() & c("mean").is_not_null()).select("game_id", c("defteam").replace(M.TEAM_FIX)).unique()
        s = g.join(kept, on=["game_id", "defteam"], how="semi").join(lg.filter(c("L").is_not_null()).select("season", "week"), on=["season", "week"], how="semi").sort("defteam", "season", "week")
        s = s.with_columns(cn2=cum("n"), cs2=cum("succ")).select("game_id", "defteam", "cn2", "cs2")
    g = g.with_columns(cn=cum("n"), cy=cum("sy"), cs=cum("succ"))
    if with_fru:
        g = g.join(s, on=["game_id", "defteam"], how="left").with_columns(csn=c("cn2"), css=c("cs2"))
    else:
        g = g.with_columns(csn=c("cn"), css=c("cs"))
    g = g.join(lg.select("season", "week", "L"), on=["season", "week"], how="left").drop_nulls("L")
    g = g.with_columns(dA_ypc=(c("cy") + 60 * c("L")) / (c("cn") + 60), d_succ=(c("css") + 60 * 0.403) / (c("csn") + 60))
    base = ["dA_ypc"]
    if with_fru:
        h = R.read("outputs/dline-play/in_season/e460feda30aa498c99791d5161e335b4/history.parquet", ["game_id", "defteam", "quantity", "mean"])
        h = h.filter(c("quantity") == "front_run_next_game").select("game_id", c("defteam").replace(M.TEAM_FIX), fru="mean").unique(["game_id", "defteam"])
        g = g.join(h, on=["game_id", "defteam"]).drop_nulls("fru").filter(c("fru").is_not_nan())
        base = ["dA_ypc", "fru"]
    g = g.sort("game_id", "defteam")
    y = g["epa_run"].to_numpy()
    e0 = (y - fitted(g, base, "epa_run")) ** 2
    e1 = (y - fitted(g, [*base, "d_succ"], "epa_run")) ** 2
    m = np.ones(g.height, bool) if OLD else (g["season"].to_numpy() == NEW)
    note = "% less squared error on the front's run EPA" + (" (with the dline-play forecast)" if with_fru else " (dline-play forecast left out)")
    if OLD and not with_fru:
        note += f"; with it, as first run: {i441(True)[0]:+.4f}"
    return float(100 * (1 - e1[m].sum() / e0[m].sum())), int(m.sum()), note


# ---------------------------------------------------------------- I1522: hurries beside hits and sacks
def i1522():
    """Position held (the review's first way: an end marker in both forecasts)."""
    first = 2018
    p = plays(["qb_dropback", "defteam", "qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "play_type", "epa", "two_point_attempt"], first=first, built=True)
    db = p.filter((c("qb_dropback") == 1) & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null())
    ev = pl.concat([db.select("game_id", "play_id", pid=k).drop_nulls() for k in ["qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id"]]).unique()
    on = db.select("game_id", "play_id", "season").join(ftn_part().select("game_id", "play_id", "defense_players"), on=["game_id", "play_id"])
    on = on.with_columns(pid=c("defense_players").str.split(";")).explode("pid").filter(c("pid").str.len_chars() > 0)
    x = on.join(ev.with_columns(h=pl.lit(1.0)), on=["game_id", "play_id", "pid"], how="left").group_by("pid", "season").agg(drop=pl.len(), h=c("h").fill_null(0).sum())
    pg = R.table("player_game/pfr", ["gsis_id", "game_id", "season", "pfr_def_def_times_hurried", "pfr_def_def_pressures", "pfr_def_def_targets"], first=first)
    pos = R.table("player_game/roster", ["gsis_id", "game_id", "season", "team", "depth_chart_position"], first=first)
    pg = pg.join(p.select("game_id").unique(), on="game_id", how="semi")  # regular season
    pg = pg.with_columns(c("season").cast(pl.Int32)).join(pos.with_columns(c("season").cast(pl.Int32)), on=["gsis_id", "game_id", "season"], how="inner")
    pfr = pg.group_by(pid="gsis_id", season="season").agg(hur=c("pfr_def_def_times_hurried").sum(), rows=c("pfr_def_def_times_hurried").count(), press=c("pfr_def_def_pressures").sum(),
                                                         tgt=c("pfr_def_def_targets").sum(), pos=c("depth_chart_position").drop_nulls().mode().sort().first(), team=c("team").mode().sort().first())  # fmt: skip
    x = x.join(pfr, on=["pid", "season"]).filter((c("drop") >= 150) & (c("rows") > 0))
    share = c("press") / (c("press") + c("tgt"))
    x = x.with_columns(group=pl.when(c("pos").is_in(["DE", "DT", "NT", "DL"])).then(pl.lit("line")).when((c("pos") == "OLB") & (share > 0.5)).then(pl.lit("edge")))
    x = x.drop_nulls("group").with_columns(h=c("h") / c("drop"), u=c("hur") / c("drop"))
    x = x.with_columns(h=c("h") - c("h").mean().over("season", "group"), u=c("u") - c("u").mean().over("season", "group"))
    last = x.select("pid", season=c("season") + 1, group0="group", pos0="pos", h0="h", u0="u")
    pr = x.select("pid", "season", y="h").join(last, on=["pid", "season"]).sort("season", "group0", "pid")
    season, group, pos0 = pr["season"].to_numpy(), pr["group0"].to_numpy(), pr["pos0"].to_numpy()
    h, u, y = pr["h0"].to_numpy(), pr["u0"].to_numpy(), pr["y"].to_numpy()
    marks = np.column_stack([(pos0 == "DE").astype(float), (pos0 == "DL").astype(float)])
    se = np.full((2, len(y)), np.nan)
    for t in (range(2020, 2025) if OLD else (NEW,)):
        for g in ("line", "edge"):
            tr, te = np.flatnonzero((season < t) & (group == g)), np.flatnonzero((season == t) & (group == g))
            used = marks[tr].any(0)
            for k, hur in enumerate((False, True)):
                X = np.column_stack([np.ones(len(y)), marks[:, used], h, *([u] if hur else [])])
                se[k, te] = (y[te] - X[te] @ (np.linalg.pinv(X[tr]) @ y[tr])) ** 2
    m = ~np.isnan(se[0])
    return float(100 * (1 - se[1][m].sum() / se[0][m].sum())), int(m.sum()), "% less squared error on next season's hit-or-sack rate"


# ---------------------------------------------------------------- I260: the front's rating, adjusted for the offense
def i260():
    """The first test rebuilt from plays on the build's definitions (frame.py): both sides' last 8 games,
    pulled toward 0, the defense's taken less each offense's habit (adjusted) or not (raw)."""
    p = plays(["posteam", "defteam", "qb_dropback", "sack", "qb_hit", "down", "ydstogo", "shotgun"], first=2016)
    p = p.filter((c("qb_dropback") == 1) & c("posteam").is_not_null() & c("down").is_not_null())
    wp = R.raw("participation", ["game_id", "play_id", "was_pressure"], first=2016, rename={"nflverse_game_id": "game_id"})
    p = p.join(wp.with_columns(c("play_id").cast(pl.Int64), c("was_pressure").cast(pl.Float64, strict=False)).unique(["game_id", "play_id"]), on=["game_id", "play_id"], how="left")
    p = p.with_columns(sh=((c("sack") == 1) | (c("qb_hit") == 1)).cast(pl.Float64), dist=pl.when(c("ydstogo") <= 3).then(1).when(c("ydstogo") <= 7).then(2).otherwise(3),
                       sg=c("shotgun").fill_null(0), pres=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure")))  # fmt: skip
    cell = ["down", "dist", "sg"]
    rates = p.group_by("season", *cell).agg(last=c("sh").mean()).with_columns(season=c("season") + 1)
    p = p.join(rates.with_columns(c("season").cast(pl.Int32)), on=["season", *cell], how="left").with_columns(pe=c("pres").mean().over("season", *cell))
    g = p.group_by("game_id", "season", "week", "posteam", "defteam").agg(
        n=pl.len().cast(pl.Float64), res=(c("sh") - c("last")).sum(), y=(c("pres") - c("pe")).mean(), pn=c("pres").count().cast(pl.Float64))  # fmt: skip
    g = g.with_columns(res=pl.when(c("season") > 2016).then(c("res"))).sort("season", "week", "game_id", "posteam")

    def before(df: pl.DataFrame, who: str, col: str, n: str, window: int) -> pl.DataFrame:
        """`who`'s sums of `col` and `n` over its previous `window` games."""
        r = df.filter(c(col).is_not_null()).sort("season", "week", "game_id")
        r = r.select(c(who), "game_id", x=c(col).shift(1).rolling_sum(window, min_samples=1).over(who), m=c(n).shift(1).rolling_sum(window, min_samples=1).over(who))
        return df.join(r, on=[who, "game_id"], how="left").with_columns(c("x").fill_null(0.0), c("m").fill_null(0.0))

    def side(df: pl.DataFrame, who: str, col: str, k: float, out: str) -> pl.DataFrame:
        return before(df, who, col, "n", 8).with_columns((c("x") / (c("m") + k)).alias(out)).drop("x", "m")

    g = before(g, "posteam", "res", "n", 16).with_columns(oh=c("x") / (c("m") + 200.0)).drop("x", "m")
    g = before(g, "defteam", "res", "n", 16).with_columns(dh=c("x") / (c("m") + 200.0)).drop("x", "m")
    g = g.with_columns(da=c("res") - c("n") * c("oh"), oa=c("res") - c("n") * c("dh"))
    g = side(side(side(g, "defteam", "da", 650.0, "d"), "defteam", "res", 650.0, "draw"), "posteam", "oa", 200.0, "o")
    g = g.filter((c("pn") > 0) & (c("season") >= 2017))
    season, y, w = g["season"].to_numpy(), g["y"].to_numpy(), g["pn"].to_numpy()
    se = np.full((2, len(y)), np.nan)
    for t in (range(2018, 2025) if OLD else (NEW,)):
        tr, te = season < t, season == t
        for j, col in enumerate(("draw", "d")):
            X = np.column_stack([np.ones(len(y)), g["o"].to_numpy(), g[col].to_numpy()])
            sw = np.sqrt(w[tr])
            beta = np.linalg.lstsq(X[tr] * sw[:, None], y[tr] * sw, rcond=None)[0]
            se[j, te] = w[te] * (y[te] - X[te] @ beta) ** 2
    m = ~np.isnan(se[0])
    return float(100 * (1 - se[1][m].sum() / se[0][m].sum())), int(m.sum()), "% less squared error on the next game's pressure over expected (rebuilt)"


# ---------------------------------------------------------------- I1247: a running quarterback and the back
def i1247():
    """The first code's build() and fit, with the head coach as caller on the new season (no 2025 staff table)."""
    years = "range(2016, 2025)" if OLD else f"range({NEW}, {NEW + 1})"
    swaps = [
        ('def rd(d, s, cols=None):\n    return pl.read_parquet(glob.glob(f"{D}raw/nflverse/{d}/season={s}/*.parquet")[0], columns=cols)',
         'def rd(d, s, cols=None):\n    src = "weekly_rosters" if d == "rosters" else d\n    ren = {"nflverse_game_id": "game_id"} if d == "participation" else None\n'
         '    want = ["game_id" if k == "nflverse_game_id" else k for k in cols]\n    key = "game_id" if "game_id" in want else "season"\n'
         '    x = R.raw(src, sorted(set(want) | {key}), first=s, rename=ren).filter(c(key).cast(pl.String).str.slice(0, 4) == str(s)).select(want)\n'
         '    return x.rename({"game_id": "nflverse_game_id"}) if d == "participation" else x'),
        ("def build():\n    out = []\n    for s in range(2016, 2025):", f"def build():\n    out = []\n    for s in {years}:"),
        ("    r.write_parquet(OUT)\n", "    return r\n"),
    ]
    if not OLD:
        swaps.append((
            '    r = r.join(k.select("posteam", "season", "caller"), on=["posteam", "season"], how="left")\n',
            '    hc = M.team_rows().group_by(posteam="team", season="season").agg(caller=c("coach").mode().sort().first().str.to_lowercase())\n'
            '    r = r.join(hc, on=["posteam", "season"], how="left")\n',
        ))
    m = patch("player-or-team/run_credit.py", swaps, stop='if __name__ == "__main__":')
    r = m.build().with_columns(y=c("epa"))
    r = r.filter(c("oth").is_not_null() & c("oth").is_not_nan())
    z = r["oth"].to_numpy()
    f = m.Fit(r, extra=(z - z.mean()) / z.std())
    x = f.best()
    _, _, L, h = f.solve(x)
    b = m.linalg.solve_triangular(L.T, h, check_finite=False)
    note = f"points a carry per sd of the QB's own runs ({z.std():.1f} a game)" + ("" if OLD else "; head coach as caller")
    return float(b[f.p - 1]), r.height, note


# ---------------------------------------------------------------- H321: whose is the read order
def h321():
    """Head coach stands in for the play caller (the staff table ends in 2024); a changed head coach
    within a season drops that team-season."""
    labels = ["1", "2", "CHK", "SD", "DES"]
    f = R.raw("ftn_charting", ["game_id", "nflverse_play_id", "season", "week", "read_thrown"], first=2022, rename={"nflverse_game_id": "game_id"})
    f = f.select("game_id", play_id=c("nflverse_play_id").cast(pl.Int64), read=c("read_thrown").cast(pl.String))
    p = plays(["posteam", "qb_dropback", "passer_player_id", "rusher_player_id"], first=2022).filter(c("qb_dropback") == 1)
    d = p.join(f, on=["game_id", "play_id"]).filter(c("read").is_in(labels)).with_columns(qb=pl.coalesce("passer_player_id", "rusher_player_id")).drop_nulls("qb")
    q = d.group_by("season", "posteam", "qb").agg(n=pl.len(), first=(c("read") == "1").mean())
    q = q.filter(c("n") >= 150).sort("n", "qb", descending=True).unique(["season", "posteam"], keep="first", maintain_order=True)
    q = q.with_columns(z=(c("first") - c("first").mean().over("season")) / c("first").std().over("season"))
    hc = M.team_rows().group_by(posteam="team", season="season").agg(hc=c("coach").first(), k=c("coach").n_unique()).filter(c("k") == 1)

    def sets(staff: pl.DataFrame, keys: list[str]):
        x = q.join(staff.with_columns(c("season").cast(pl.Int32)), on=["posteam", "season"])
        nxt = x.with_columns(season=c("season") - 1)
        same = pl.all_horizontal([c(k) == c(f"{k}_n") for k in keys])
        a = x.join(nxt, on=["season", "qb"], suffix="_n").filter((c("posteam") != c("posteam_n")) | ~same)
        b = x.join(nxt, on=["season", "posteam"], suffix="_n").filter(same & (c("qb") != c("qb_n")))
        return a, b

    qb_kept, caller_kept = sets(hc.select("posteam", "season", "hc"), ["hc"])
    first_note = ""
    if OLD:
        k = R.read("interim/coordinators/coordinators.parquet", ["team", "season", "hc_open", "oc_open", "hc_changed", "oc_changed"])
        clean = lambda x: pl.when(c(x).is_in(["NaN", "nan", ""])).then(None).otherwise(c(x)).str.to_lowercase().str.replace_all(r"\(.*?\)|\[.*?\]|\b(jr|sr|ii|iii|iv)\b|[^a-z ]", "").str.strip_chars()  # noqa: E731
        k = k.filter(~c("hc_changed") & ~c("oc_changed")).with_columns(hc=clean("hc_open"), oc=clean("oc_open"))
        k = k.select(posteam=c("team").replace(M.TEAM_FIX), season="season", hc="hc", oc=pl.coalesce("oc", "hc"))
        a, b = sets(k, ["hc", "oc"])
        first_note = f"; with the staff table (head coach and coordinator): {M.corr(b['z'], b['z_n']) - M.corr(a['z'], a['z_n']):+.4f} on {a.height}+{b.height}"
    if not OLD:
        qb_kept, caller_kept = qb_kept.filter(c("season") == NEW - 1), caller_kept.filter(c("season") == NEW - 1)
    na, nb = qb_kept.height, caller_kept.height
    note = f"corr(caller kept, QB changed; {nb} pairs) less corr(QB kept, caller changed; {na} pairs), first-read share" + first_note
    if min(na, nb) < 5:
        return float("nan"), na + nb, note
    return M.corr(caller_kept["z"], caller_kept["z_n"]) - M.corr(qb_kept["z"], qb_kept["z_n"]), na + nb, note


ROWS = {"I30": (i30, 1), "I441": (i441, 1), "I1522": (i1522, 1), "I260": (i260, 1), "I1247": (i1247, 1), "H321": (h321, 1)}
OLDVAL = {"I30": 0.008, "I441": 0.25, "I1522": 1.41, "I260": 0.02, "I1247": 0.005 / 1.0, "H321": 0.36}
