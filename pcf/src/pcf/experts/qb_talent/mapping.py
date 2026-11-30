"""The map: each QB stat's two scores, refreshed on 2006-2024 (decision 0061, calls 24-27); I198
(do CPOE and EPA follow a mover?) and H129's interceptions re-read. Writes `map.txt` and
`map.parquet` (in the cache; the saved output is written by `history`).

- **Domain 1, does it follow him:** split halves (odd and even weeks) stepped up to a season;
  stayers' and movers' season-to-season r and the share kept (movers' r over stayers'), with 90%
  intervals from resampling QBs; at the 200 floor (100 as the second reading).
- **Domain 2, does it move his outcomes:** its out-of-fold share (leave one season out, QB games
  with 15+ dropbacks, weighted by dropbacks) of the spread of his game EPA per dropback and,
  apart, of his game CPOE, read alone. (The exploration's drop-one unique share isn't refreshed.)
- **The corners:** follows him = stayers' r 0.30+ and movers keep 50%+; matters = 2%+ of either.

The play-level stats come from the play-by-play (2006 on). Participation's (pressure, time to
throw, coverage, box: 2016 on), PFR's (bad throws, drops, pressures: 2018 on), NGS's (2016 on) and
FTN's (2022 on) come through a retrospective view: the map is a retrospective output.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import report as Rp

c = pl.col

# name: (group, numerator, denominator, first season)
STATS: dict[str, tuple[str, str, str, int]] = {
    "sack": ("choice", "sack", "db", 2006),
    "scramble": ("choice", "qb_scramble", "db", 2006),
    "depth": ("choice", "air", "att_air", 2006),
    "past_sticks": ("choice", "past_sticks", "att_air", 2006),
    "deep": ("choice", "deep", "att_air", 2006),
    "time_to_throw": ("choice", "ttt", "has_ttt", 2016),
    "ngs_aggressive": ("choice", "ngs_aggr_n", "ngs_att", 2016),
    "throwaway": ("choice", "f_throwaway", "f_db", 2022),
    "out_of_pocket": ("choice", "f_oop", "f_db", 2022),
    "first_read": ("choice", "f_read1", "f_read", 2022),
    "cpoe": ("throw", "cpoe_n", "has_cpoe", 2006),
    "completion": ("throw", "complete_pass", "att", 2006),
    "interception": ("throw", "interception", "att", 2006),
    "ngs_cpoe": ("throw", "ngs_cpoe_n", "ngs_att", 2016),
    "bad_throw": ("throw", "pfr_bad", "pfr_att", 2018),
    "catchable": ("throw", "f_catchable", "f_att", 2022),
    "int_worthy": ("throw", "f_intw", "f_att", 2022),
    "yac_over_exp": ("teammates", "yacoe_n", "has_xyac", 2006),
    "qb_hit": ("teammates", "qb_hit", "db", 2006),
    "pressure": ("teammates", "pressure", "has_pressure", 2016),
    "pressure_pfr": ("teammates", "pfr_pressured", "pfr_db", 2018),
    "drop_pfr": ("teammates", "pfr_drops", "pfr_att", 2018),
    "drop_ftn": ("teammates", "f_drop", "f_att", 2022),
    "man_coverage": ("defense", "man", "has_cov", 2018),
    "box": ("defense", "box", "has_box", 2016),
    "shotgun": ("defense", "shotgun", "db", 2006),
    "no_huddle": ("defense", "no_huddle", "db", 2006),
    "epa": ("results", "epa_x", "db", 2006),
    "success": ("results", "success", "db", 2006),
    "first_down": ("results", "first_down", "db", 2006),
    "td_rate": ("results", "pass_touchdown", "att", 2006),
    "fumble_lost": ("results", "fumble_lost", "db", 2006),
    "int_not_worthy": ("results", "f_int_lucky", "f_att", 2022),
}


def retro_games() -> pl.DataFrame:
    """Per QB game: the play-by-play sums plus participation's, FTN's, NGS's and PFR's (cached)."""
    path = D.cache_dir() / "map_games.parquet"
    if path.exists():
        return pl.read_parquet(path)
    d = D.load("dropbacks")
    v = D.view("retrospective")
    parts = []
    for s in range(2016, D.LAST + 1):
        pp = v.table("play", seasons=[s]).select("game_id", "play_id", "was_pressure", "time_to_throw", "defense_man_zone_type", "defenders_in_box",
                                               "is_interception_worthy", "is_throw_away", "read_thrown", "is_catchable_ball", "is_drop", "is_qb_out_of_pocket")  # fmt: skip
        parts.append(pp.unique(["game_id", "play_id"]))
    pp = pl.concat(parts, how="diagonal_relaxed")
    d = d.join(pp, on=["game_id", "play_id"], how="left")
    has_f = c("is_drop").is_not_null()
    att = c("att") == 1
    mz = c("defense_man_zone_type")
    d = d.with_columns(
        has_ttt=(c("time_to_throw").is_not_null() & (c("time_to_throw") > 0)).cast(pl.Float64),
        ttt=pl.when(c("time_to_throw") > 0).then(c("time_to_throw")).otherwise(0.0).fill_null(0.0),
        has_pressure=c("was_pressure").is_not_null().cast(pl.Float64),
        pressure=c("was_pressure").cast(pl.Float64).fill_null(0.0),
        has_cov=mz.is_in(["MAN_COVERAGE", "ZONE_COVERAGE"]).fill_null(False).cast(pl.Float64),
        man=(mz == "MAN_COVERAGE").fill_null(False).cast(pl.Float64),
        has_box=c("defenders_in_box").is_not_null().cast(pl.Float64),
        box=c("defenders_in_box").cast(pl.Float64).fill_null(0.0),
        f_db=has_f.cast(pl.Float64),
        f_att=(has_f & att).cast(pl.Float64),
        f_read=(has_f & att & c("read_thrown").is_in(["1", "2", "CHK"])).cast(pl.Float64),
        f_read1=(has_f & att & (c("read_thrown") == "1")).cast(pl.Float64),
        f_throwaway=(has_f & (c("is_throw_away") == 1)).cast(pl.Float64),
        f_oop=(has_f & (c("is_qb_out_of_pocket") == 1)).cast(pl.Float64),
        f_catchable=(has_f & att & (c("is_catchable_ball") == 1)).cast(pl.Float64),
        f_intw=(has_f & att & (c("is_interception_worthy") == 1)).cast(pl.Float64),
        f_drop=(has_f & att & (c("is_drop") == 1)).cast(pl.Float64),
        f_int_lucky=(has_f & att & (c("interception") == 1) & (c("is_interception_worthy") == 0)).cast(pl.Float64),
    )
    nums = sorted({x for v_ in STATS.values() for x in v_[1:3]} - {"ngs_aggr_n", "ngs_att", "ngs_cpoe_n", "pfr_bad", "pfr_att", "pfr_db", "pfr_pressured", "pfr_drops"})
    g = d.group_by("season", "week", "game_id", "id", "posteam", "defteam").agg(*[c(n).sum() for n in nums])
    pg = v.table("player_game", seasons=list(range(2016, D.LAST + 1)))
    ngs = pg.filter(c("ngs_pass_attempts") > 0).select(
        "game_id", c("gsis_id").alias("id"), ngs_att=c("ngs_pass_attempts").cast(pl.Float64),
        ngs_aggr_n=c("ngs_pass_aggressiveness") * c("ngs_pass_attempts"),
        ngs_cpoe_n=c("ngs_pass_completion_percentage_above_expectation") * c("ngs_pass_attempts"),
    ).unique(["game_id", "id"])
    pfr = pg.filter(c("pfr_pass_passing_bad_throws").is_not_null()).select(
        "game_id", c("gsis_id").alias("id"), pfr_bad=c("pfr_pass_passing_bad_throws").cast(pl.Float64),
        pfr_drops=c("pfr_pass_passing_drops").cast(pl.Float64), pfr_pressured=c("pfr_pass_times_pressured").cast(pl.Float64),
    ).unique(["game_id", "id"])
    g = g.join(ngs, on=["game_id", "id"], how="left").join(pfr, on=["game_id", "id"], how="left")
    has_pfr = c("pfr_bad").is_not_null()
    g = g.with_columns(
        pfr_att=pl.when(has_pfr).then(c("att")).otherwise(0.0), pfr_db=pl.when(has_pfr).then(c("db")).otherwise(0.0),
        *[c(x).fill_null(0.0) for x in ("ngs_att", "ngs_aggr_n", "ngs_cpoe_n", "pfr_bad", "pfr_drops", "pfr_pressured")],
    )
    g.write_parquet(path)
    return g


def seasons_of(g: pl.DataFrame) -> pl.DataFrame:
    cols = [x for x in g.columns if x not in ("season", "week", "game_id", "id", "posteam", "defteam")]
    main = (g.group_by("season", "id", "posteam").agg(n=c("db").sum()).sort(["n", "posteam"], descending=[True, False])
            .group_by("season", "id").agg(team=c("posteam").first()))  # fmt: skip
    return g.group_by("season", "id").agg(*[c(x).sum() for x in cols], n_games=pl.len()).join(main, on=["season", "id"])


def follows(g: pl.DataFrame, s: pl.DataFrame, num: str, den: str, first: int, floor: int, draws: int = 1000) -> dict:
    """Split halves, stayers' and movers' r, the share kept (with intervals)."""
    sf = s.filter(c("season") >= first, c("db") >= floor, c(den) > 0).with_columns(x=c(num) / c(den))
    sf = sf.with_columns(x=c("x") - (c(num).sum() / c(den).sum()).over("season"))
    h = g.filter(c("season") >= first).with_columns(odd=c("week") % 2 == 1).group_by("season", "id", "odd").agg(nn=c(num).sum(), dd=c(den).sum())
    h = h.filter(c("dd") > 0).with_columns(x=c("nn") / c("dd")).pivot(on="odd", index=["season", "id"], values="x")
    h = h.join(sf.select("season", "id"), on=["season", "id"]).drop_nulls()
    out = {}
    if h.height >= 10 and "true" in h.columns:
        rh = K.r(h["true"], h["false"])
        out["split"] = 2 * rh / (1 + rh) if np.isfinite(rh) else np.nan
    else:
        out["split"] = np.nan
    a = sf.select("season", "id", "team", "x")
    p = a.join(a.with_columns(c("season") - 1), on=["season", "id"], suffix="_b").with_columns(mover=c("team") != c("team_b"))
    stv, mv = p.filter(~c("mover")), p.filter(c("mover"))
    out["n_stay"], out["n_move"] = stv.height, mv.height
    out["r_stay"] = K.r(stv["x"], stv["x_b"])
    out["r_move"] = K.r(mv["x"], mv["x_b"]) if mv.height >= 5 else np.nan
    out["kept"] = out["r_move"] / out["r_stay"] if np.isfinite(out["r_move"]) and abs(out["r_stay"]) > 1e-9 else np.nan
    if stv.height >= 10:
        out["r_stay_lo"], out["r_stay_hi"] = K.boot_r(stv["id"].to_numpy(), stv["x"].to_numpy(), stv["x_b"].to_numpy(), draws)
    if mv.height >= 8:
        out["r_move_lo"], out["r_move_hi"] = K.boot_r(mv["id"].to_numpy(), mv["x"].to_numpy(), mv["x_b"].to_numpy(), draws)
        out["kept_lo"], out["kept_hi"] = K.boot_kept(stv["id"].to_numpy(), stv["x"].to_numpy(), stv["x_b"].to_numpy(),
                                                     mv["id"].to_numpy(), mv["x"].to_numpy(), mv["x_b"].to_numpy(), draws)  # fmt: skip
    return out


def impact(g: pl.DataFrame, num: str, den: str, first: int) -> tuple[float, float]:
    """The out-of-fold share (leave one season out) of game EPA per dropback and of game CPOE
    that the stat's game rate explains alone (QB games with 15+ dropbacks, dropback-weighted)."""
    q = g.filter(c("season") >= first, c("db") >= K.GAME_FLOOR, c(den) > 0).with_columns(
        x=c(num) / c(den), ye=c("epa_x") / c("db"),
        yc=pl.when(c("has_cpoe") > 0).then(c("cpoe_n") / c("has_cpoe")),
    )
    res = []
    for ycol in ("ye", "yc"):
        z = q.filter(c(ycol).is_not_null())
        x, y, w, s = z["x"].to_numpy(), z[ycol].to_numpy(), z["db"].to_numpy().astype(float), z["season"].to_numpy()
        if len(y) < 50 or len(np.unique(s)) < 2:
            res.append(np.nan)
            continue
        sse, sst = 0.0, 0.0
        for t in np.unique(s):
            tr, te = s != t, s == t
            X = np.column_stack([np.ones(tr.sum()), x[tr]])
            sw = np.sqrt(w[tr])
            b = np.linalg.lstsq(X * sw[:, None], y[tr] * sw, rcond=None)[0]
            f = b[0] + b[1] * x[te]
            mu = np.average(y[tr], weights=w[tr])
            sse += np.sum(w[te] * (y[te] - f) ** 2)
            sst += np.sum(w[te] * (y[te] - mu) ** 2)
        res.append(1 - sse / sst)
    return res[0], res[1]


def corner(f: dict, imp: tuple[float, float]) -> str:
    his = np.isfinite(f.get("r_stay", np.nan)) and f["r_stay"] >= 0.30 and np.isfinite(f.get("kept", np.nan)) and f["kept"] >= 0.50
    matters = np.nanmax([imp[0], imp[1], -1]) >= 0.02
    return {(True, True): "his and matters", (True, False): "his but small", (False, True): "matters but not his", (False, False): "neither"}[(bool(his), bool(matters))]


def opp_adjusted(g: pl.DataFrame, s: pl.DataFrame, num: str, den: str) -> pl.DataFrame:
    """His season rate less the mean, over his games, of each opponent's allowed rate to other
    teams that season (against the league)."""
    tot = g.group_by("season", "defteam").agg(dn=c(num).sum(), dd=c(den).sum())
    own = g.group_by("season", "defteam", "posteam").agg(on_=c(num).sum(), od=c(den).sum())
    lg = g.group_by("season").agg(lm=c(num).sum() / c(den).sum())
    gg = g.filter(c(den) > 0).join(tot, on=["season", "defteam"]).join(own, on=["season", "defteam", "posteam"]).join(lg, on="season")
    gg = gg.with_columns(opp=((c("dn") - c("on_")) / (c("dd") - c("od"))) - c("lm"))
    adj = gg.group_by("season", "id").agg(oa=(c("opp") * c(den)).sum() / c(den).sum())
    return s.join(adj, on=["season", "id"], how="left").with_columns(c("oa").fill_null(0.0))


def report() -> dict:
    out = K.Report("map")
    t0 = datetime.now()
    out("# qb-talent build: the map, refreshed on 2006-2024; I198 and H129's re-read", "", f"Started {t0:%Y-%m-%d %H:%M} local.",
        "Each row: split halves (stepped up), stayers' r (90%), movers' r, kept (90%), the share of game EPA per dropback / of game CPOE (out of fold), the corner. Floor 200 (100 below).")  # fmt: skip
    g = retro_games()
    s = seasons_of(g)
    rows = []
    for floor in (K.FLOOR, K.FLOOR2):
        out("", f"## Floor {floor}")
        for name, (grp, num, den, first) in STATS.items():
            f = follows(g, s, num, den, first, floor, draws=500 if floor == K.FLOOR else 300)
            imp = impact(g, num, den, first) if floor == K.FLOOR else (np.nan, np.nan)
            cr = corner(f, imp) if floor == K.FLOOR else ""
            rows.append({"stat": name, "group": grp, "first": first, "floor": floor, **f, "share_epa": imp[0], "share_cpoe": imp[1], "corner": cr})
            out(f"  {name:15s} {grp:9s} {first}+  split {f['split']:+.2f}  stayers {f['r_stay']:+.2f} ({f.get('r_stay_lo', np.nan):+.2f} to {f.get('r_stay_hi', np.nan):+.2f}, n {f['n_stay']})  movers {f['r_move']:+.2f} (n {f['n_move']})  kept {f['kept']:+.0%} ({f.get('kept_lo', np.nan):+.0%} to {f.get('kept_hi', np.nan):+.0%})"
                + (f"  shares {100 * imp[0]:.1f}% / {100 * imp[1]:.1f}%  -> {cr}" if floor == K.FLOOR else ""))
    mp = pl.DataFrame(rows)
    mp.write_parquet(D.cache_dir() / "map.parquet")
    # I198
    out("", "## I198: do CPOE and EPA per dropback follow a mover? (2006-2024)")
    res = {}
    for name in ("cpoe", "epa"):
        for floor in (K.FLOOR, K.FLOOR2):
            r_ = mp.filter(c("stat") == name, c("floor") == floor).row(0, named=True)
            out(f"  {name} floor {floor}: stayers {r_['r_stay']:+.2f} (n {r_['n_stay']}), movers {r_['r_move']:+.2f} ({r_.get('r_move_lo', np.nan):+.2f} to {r_.get('r_move_hi', np.nan):+.2f}, n {r_['n_move']}), kept {r_['kept']:.0%} ({r_.get('kept_lo', np.nan):.0%} to {r_.get('kept_hi', np.nan):.0%})")
            res[f"i198_{name}_{floor}"] = {k: r_.get(k) for k in ("r_stay", "r_move", "kept", "kept_lo", "kept_hi", "n_move")}
    # by era: 2006-2015 movers against 2016-2024
    for name, (grp, num, den, first) in (("cpoe", STATS["cpoe"]), ("epa", STATS["epa"])):
        for lab, yrs in (("2006-2015", (2006, 2015)), ("2016-2024", (2016, 2024))):
            gg = g.filter(c("season").is_between(*yrs))
            f = follows(gg, seasons_of(gg), num, den, yrs[0], K.FLOOR, draws=300)
            out(f"    {name} {lab} (200 floor): stayers {f['r_stay']:+.2f} (n {f['n_stay']}), movers {f['r_move']:+.2f} (n {f['n_move']}), kept {f['kept']:.0%}")
    # H129 re-read
    out("", "## H129's interceptions, re-read on 2006-2024 (raw and opponent-adjusted)")
    for floor in (K.FLOOR, K.FLOOR2):
        so = opp_adjusted(g, s, "interception", "att")
        sa = so.with_columns(interception=c("interception") - c("oa") * c("att"))
        f_raw = follows(g, s, "interception", "att", 2006, floor, 500)
        f_adj = follows(g, sa, "interception", "att", 2006, floor, 500)
        out(f"  floor {floor}: raw stayers {f_raw['r_stay']:+.3f} ({f_raw.get('r_stay_lo', np.nan):+.2f} to {f_raw.get('r_stay_hi', np.nan):+.2f}), movers {f_raw['r_move']:+.3f}; opponent-adjusted stayers {f_adj['r_stay']:+.3f} ({f_adj.get('r_stay_lo', np.nan):+.2f} to {f_adj.get('r_stay_hi', np.nan):+.2f}), movers {f_adj['r_move']:+.3f} (n {f_adj['n_move']})")
        res[f"h129_{floor}"] = {"raw": f_raw["r_stay"], "adj": f_adj["r_stay"], "adj_move": f_adj["r_move"]}
    ie = mp.filter(c("stat") == "interception", c("floor") == K.FLOOR).row(0, named=True)
    out(f"  interceptions' share of game EPA per dropback alone: {100 * ie['share_epa']:.1f}%")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    Rp.save_verdicts({"map": res})
    return res
