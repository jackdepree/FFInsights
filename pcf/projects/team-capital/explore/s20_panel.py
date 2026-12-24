"""Second look, the shared tables. (1) Single-season values from WAR's own readers, whole season and odd/even weeks
(WAR's saved LB/DB rate pools three seasons, so it can't be used to measure repeat). (2) Snap shares, coverage numbers.
(3) Veterans on a deal signed in an earlier year. Seasons 2025+ are dropped at load."""
import glob, types, numpy as np, pandas as pd, polars as pl, common as C
from concurrent.futures import ProcessPoolExecutor
RAW = C.D + "/raw/nflverse/"
LAST = 2024
OFF = ["QB", "RB", "WR", "TE", "LT", "LG", "C", "RG", "RT"]


def values_one(s):
    """WAR's readers on one season's plays only: full season, odd weeks, even weeks."""
    from pcf.experts.war import data as WD, ratings as R, board as B
    got = WD._season(s)
    on = got["on"].drop_nulls(["side", "gsis_id"])
    pos = WD.positions_of(pl.concat([got["positions"], on.select("gsis_id", "season", "position")]))
    of = R.on_field(types.SimpleNamespace(on=on, positions=pos))
    plays = R.with_field(got["plays"], of)
    out = []
    for half, p in [("all", plays), ("odd", plays.filter(pl.col("week") % 2 == 1)), ("even", plays.filter(pl.col("week") % 2 == 0))]:
        o = of.join(p.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")
        m = R.meta(o)
        x = pl.concat([R.touch(p, m), R.season_fits(p, o, m, [s], R.ONE_SEASON + R.POOLED, 1)], how="vertical_relaxed").join(m, on=R.KEYS)
        if half == "all":
            x = B.replacement(x).with_columns(points=(pl.col("rate") - pl.col("repl")) * pl.col("n"))
        else:
            x = x.with_columns(repl=pl.lit(None, pl.Float64), points=pl.lit(None, pl.Float64))
        out.append(x.select(pl.col("pid").alias("gsis_id"), "season", "side", "grp", "n", "rate", "points", pl.lit(half).alias("half")).to_pandas())
    # coverage snaps: on the field on defence on a pass play, by week
    pp = plays.filter(pl.col("play_type") == "pass").select("game_id", "play_id", "week")
    cov = of.filter(pl.col("side") == "d").join(pp.drop("week"), on=["game_id", "play_id"], how="semi")
    cov = cov.join(plays.select("game_id", "play_id", "week"), on=["game_id", "play_id"], how="left", suffix="_p")
    wk = "week_p" if "week_p" in cov.columns else "week"
    cov = cov.group_by(pl.col("pid").alias("gsis_id"), "season", pl.col(wk).alias("week")).agg(cov=pl.len()).to_pandas()
    return pd.concat(out, ignore_index=True), cov


def snaps():
    ids = pd.read_parquet(RAW + "players/players.parquet")[["gsis_id", "pfr_id"]].dropna().drop_duplicates("pfr_id")
    n = pd.concat([pd.read_parquet(glob.glob(RAW + f"snap_counts/season={y}/*.parquet")[0]) for y in range(2012, LAST + 1)])
    n = n[n.game_type == "REG"].copy()
    tm = n.groupby(["season", "week", "team"])[["offense_snaps", "defense_snaps"]].max().rename(columns={"offense_snaps": "to", "defense_snaps": "td"}).reset_index()
    n = n.merge(tm, on=["season", "week", "team"]).merge(ids, left_on="pfr_player_id", right_on="pfr_id")
    return n[["gsis_id", "season", "week", "team", "offense_snaps", "defense_snaps", "st_snaps", "offense_pct", "defense_pct", "to", "td"]], tm, ids


def main():
    with ProcessPoolExecutor(4) as ex:
        R = list(ex.map(values_one, range(2016, LAST + 1)))
    val = pd.concat([a for a, _ in R], ignore_index=True)
    cov = pd.concat([b for _, b in R], ignore_index=True)
    val.to_pickle(C.OUT + "/s20_values.pkl")
    sn, tm, ids = snaps()
    sn.to_pickle(C.OUT + "/s20_snaps.pkl")
    ids.to_pickle(C.OUT + "/s20_ids.pkl")
    tot = tm.groupby(["season", "team"])[["to", "td"]].sum().groupby("season").mean()
    tot.to_pickle(C.OUT + "/s20_teamtot.pkl")
    # coverage: PFR targets by week (2018+), joined to coverage snaps
    w = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(RAW + "pfr_week_def/**/*.parquet", recursive=True))])
    w = w[w.season.between(2018, LAST) & (w.game_type == "REG")]
    w = w.merge(ids, left_on="pfr_player_id", right_on="pfr_id")
    w = w.groupby(["gsis_id", "season", "week"])[["def_targets", "def_completions_allowed", "def_yards_allowed"]].sum().reset_index()
    cv = cov[cov.season >= 2018].merge(w, on=["gsis_id", "season", "week"], how="left").fillna(0)
    cv.to_pickle(C.OUT + "/s20_coverage.pkl")

    print("single-season values: rows", len(val[val.half == "all"]), val[val.half == "all"].groupby("season").size().to_dict())
    h = pd.read_parquet(C.WAR_RUN + "/history.parquet")[["gsis_id", "season", "side", "group", "rate"]]
    j = val[val.half == "all"].merge(h, on=["gsis_id", "season", "side"], suffixes=("", "_war"))
    print("check against WAR's saved rate (same reader for QB..TE, OL, DL; LB and DB pool three seasons there):")
    for g, x in j.groupby("grp"):
        print(f"  {g}: r {x.rate.corr(x.rate_war):.3f}, n {len(x)}")
    print("coverage rows", len(cv), "| targets per coverage snap, all defenders", round(cv.def_targets.sum() / cv["cov"].sum(), 3))
    print("snap rows", len(sn), "| team side snaps a season (mean over teams):", tot.round(0).to_dict("index"))


if __name__ == "__main__":
    main()
