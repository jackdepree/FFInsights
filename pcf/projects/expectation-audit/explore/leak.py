# ruff: noqa: E501, E731, E702
"""expectation-audit's leak look (2026-12-15): I875, and the R-squared scale for H260.

For each nflverse expectation column, three versions of the same quantity, scored on each season 2010-2024:
  nv   nflverse's column (fit through 2019 by its authors)
  pit  our refit, walk-forward: trained only on seasons before the scored one
  ins  our refit trained once on every season through 2019 (in-sample before 2020, frozen after), like nflverse's
The leak is what being in-sample buys: (pit - ins) loss before 2020, as a share of pit's loss.
nflverse's own in-sample edge: its edge over pit before 2020 against after (after, both are out of sample).
Downstream: team-season "over expected" (actual minus each version) correlated across versions.
Odds were written before this ran (IDEAS.md I875, commit 5556025).
Run from pcf/:  uv run python -u projects/expectation-audit/explore/leak.py > projects/expectation-audit/explore/leak.txt
"""

from pcf.core.seal import seal

seal()

import glob
import time

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

c = pl.col
RAW = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/"
LAST = 2024
T0 = time.time()
out = lambda *a: print(f"[{time.time() - T0:.0f}s]", *a, flush=True)
FR = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX", "WSH": "WAS"}

COLS = ["game_id", "play_id", "season", "season_type", "posteam", "defteam", "home_team", "away_team", "game_half", "qtr", "down", "ydstogo",
        "yardline_100", "goal_to_go", "half_seconds_remaining", "game_seconds_remaining", "score_differential", "posteam_timeouts_remaining",
        "defteam_timeouts_remaining", "spread_line", "result", "roof", "play_type", "pass", "pass_attempt", "sack", "complete_pass", "air_yards",
        "yards_after_catch", "qb_hit", "pass_location", "td_team", "touchdown", "field_goal_result", "safety", "ep", "wp", "vegas_wp", "cp",
        "xyac_mean_yardage", "xpass"]


def load():
    fr = []
    for s in range(1999, LAST + 1):
        for f in glob.glob(RAW + f"pbp/season={s}/*.parquet"):
            q = pl.scan_parquet(f)
            have = q.collect_schema().names()
            fr.append(q.select([x for x in COLS if x in have]).filter(c("season_type") == "REG").collect())
    p = pl.concat(fr, how="diagonal_relaxed").with_columns(c("season").cast(pl.Int64), c("play_id").cast(pl.Float64),
                                                          c("posteam").replace(FR), c("home_team").replace(FR))
    home = (c("posteam") == c("home_team")).cast(pl.Float64)
    p = p.with_columns(home=home, spread=pl.when(home == 1).then(c("spread_line")).otherwise(-c("spread_line")),
                       roof_out=(c("roof").is_in(["outdoors", "open"])).cast(pl.Float64),
                       loc_mid=(c("pass_location") == "middle").cast(pl.Float64),
                       win=pl.when(c("result") == 0).then(0.5).when((c("result") > 0) == (home == 1)).then(1.0).otherwise(0.0))
    # Next score in the half, signed for the play's offense (nflfastR's EP target, as points; a try isn't counted).
    pts = (pl.when(c("touchdown") == 1).then(7).when(c("field_goal_result") == "made").then(3).when(c("safety") == 1).then(2).otherwise(None))
    scorer = pl.when(c("touchdown") == 1).then(c("td_team").replace(FR)).when(c("field_goal_result") == "made").then(c("posteam")).when(c("safety") == 1).then(c("defteam").replace(FR))
    p = p.sort("game_id", "play_id").with_columns(_pts=pts, _who=scorer)
    p = p.with_columns(_pts_n=c("_pts").fill_null(strategy="backward").over("game_id", "game_half"),
                       _who_n=c("_who").fill_null(strategy="backward").over("game_id", "game_half"))
    p = p.with_columns(next_score=pl.when(c("_pts_n").is_null()).then(0.0)
                       .when(c("_who_n") == c("posteam")).then(c("_pts_n").cast(pl.Float64)).otherwise(-c("_pts_n").cast(pl.Float64)))
    return p


SIT = ["down", "ydstogo", "yardline_100", "half_seconds_remaining", "game_seconds_remaining", "score_differential",
       "posteam_timeouts_remaining", "defteam_timeouts_remaining", "home"]
TARGETS = {
    # name: (nflverse column, target, features, row filter, binary, first training season)
    "ep": ("ep", "next_score", ["down", "ydstogo", "yardline_100", "half_seconds_remaining", "goal_to_go", "posteam_timeouts_remaining", "defteam_timeouts_remaining", "home"],
           c("down").is_not_null() & c("play_type").is_in(["run", "pass", "punt", "field_goal"]), False, 1999),
    "wp": ("wp", "win", SIT, c("down").is_not_null() & c("play_type").is_in(["run", "pass", "punt", "field_goal"]), True, 1999),
    "vegas_wp": ("vegas_wp", "win", SIT + ["spread"], c("down").is_not_null() & c("play_type").is_in(["run", "pass", "punt", "field_goal"]) & c("spread").is_not_null(), True, 1999),
    "xpass": ("xpass", "pass", SIT + ["qtr", "spread"], c("down").is_not_null() & c("play_type").is_in(["run", "pass"]) & c("spread").is_not_null(), True, 1999),
    "cp": ("cp", "complete_pass", ["air_yards", "yardline_100", "ydstogo", "down", "qb_hit", "loc_mid", "half_seconds_remaining", "score_differential", "roof_out"],
           (c("pass_attempt") == 1) & (c("sack") == 0) & c("air_yards").is_not_null(), True, 2006),
    "xyac": ("xyac_mean_yardage", "yards_after_catch", ["air_yards", "yardline_100", "ydstogo", "down", "loc_mid", "half_seconds_remaining", "score_differential", "roof_out"],
             (c("complete_pass") == 1) & c("air_yards").is_not_null() & c("yards_after_catch").is_not_null(), False, 2006),
}
EVAL = range(2010, LAST + 1)
MAXN = 400_000


def fit(d, x, y, binary, seed=0):
    if d.height > MAXN:
        d = d.sample(MAXN, seed=seed)
    X, Y = d.select(x).to_numpy().astype(float), d[y].to_numpy().astype(float)
    if binary:
        Yc = (Y >= 0.5).astype(int)  # a tie counts half: weight it into both classes
        w = np.where(Y == 0.5, 0.5, 1.0)
        X2, Y2, W2 = np.vstack([X, X[Y == 0.5]]), np.concatenate([Yc, np.zeros((Y == 0.5).sum(), int)]), np.concatenate([w, np.full((Y == 0.5).sum(), 0.5)])
        return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, random_state=seed).fit(X2, Y2, sample_weight=W2)
    return HistGradientBoostingRegressor(max_iter=300, learning_rate=0.08, random_state=seed).fit(X, Y)


def pred(m, d, x, binary):
    X = d.select(x).to_numpy().astype(float)
    return m.predict_proba(X)[:, 1] if binary else m.predict(X)


def loss(y, p, binary):
    if binary:
        p = np.clip(p, 1e-6, 1 - 1e-6)
        return float(np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p))))
    return float(np.mean((y - p) ** 2))


def r2(y, p, binary):
    """Held-out variance explained: 1 - SSE/SST (for a chance, the share of the Brier score removed against the season's rate)."""
    return float(1 - np.mean((y - p) ** 2) / np.var(y))


def main():
    P = load()
    out("plays", P.height)
    summary = []
    for name, (nv, y, x, filt, binary, first) in TARGETS.items():
        D = P.filter(filt & c(nv).is_not_null() & c(y).is_not_null()).drop_nulls(x)
        out(f"== {name}: {D.height} rows, {D['season'].min()}-{D['season'].max()}")
        ins = fit(D.filter(c("season").is_between(first, 2019)), x, y, binary)
        rows = []
        team = []
        for s in EVAL:
            te = D.filter(c("season") == s)
            pit = fit(D.filter(c("season").is_between(first, s - 1)), x, y, binary, seed=s)
            yy = te[y].to_numpy().astype(float)
            pv, pp, pi = te[nv].to_numpy().astype(float), pred(pit, te, x, binary), pred(ins, te, x, binary)
            pit2 = fit(D.filter(c("season").is_between(first, s - 1)), x, y, binary, seed=s + 1000)  # fitting noise: a second seed
            p2 = pred(pit2, te, x, binary)
            L = {k: loss(yy, v, binary) for k, v in (("nv", pv), ("pit", pp), ("ins", pi), ("pit2", p2))}
            rows.append(dict(season=s, n=te.height, **L, r2_pit=r2(yy, pp, binary), r2_nv=r2(yy, pv, binary),
                             bias_nv=float(np.mean(yy - pv)), bias_pit=float(np.mean(yy - pp)), corr_nv_pit=float(np.corrcoef(pv, pp)[0, 1])))
            t = te.select("season", "posteam").with_columns(r_nv=pl.Series(yy - pv), r_pit=pl.Series(yy - pp), r_ins=pl.Series(yy - pi))
            team.append(t.group_by("season", "posteam").agg(c("r_nv").mean(), c("r_pit").mean(), c("r_ins").mean(), n=pl.len()))
        R = pl.DataFrame(rows).with_columns(
            leak_ins=(c("pit") - c("ins")) / c("pit") * 100, nv_edge=(c("pit") - c("nv")) / c("pit") * 100, seed_noise=(c("pit2") - c("pit")).abs() / c("pit") * 100)
        with pl.Config(tbl_rows=30, tbl_cols=20, float_precision=4, tbl_width_chars=250):
            print(R.select("season", "n", "nv", "pit", "ins", "leak_ins", "nv_edge", "seed_noise", "r2_pit", "r2_nv", "bias_nv", "bias_pit", "corr_nv_pit"))
        T = pl.concat(team)
        pre, post = R.filter(c("season") <= 2019), R.filter(c("season") >= 2020)
        tc = lambda d, a, b: float(np.corrcoef(d[a], d[b])[0, 1])
        Tpre, Tpost = T.filter(c("season") <= 2019), T.filter(c("season") >= 2020)
        sm = dict(target=name, leak_ins_pre=pre["leak_ins"].mean(), seed_noise=R["seed_noise"].mean(),
                  nv_edge_pre=pre["nv_edge"].mean(), nv_edge_post=post["nv_edge"].mean(),
                  r2_pit=R["r2_pit"].mean(), bias_nv_post=post["bias_nv"].mean(), bias_pit_post=post["bias_pit"].mean(),
                  team_r_nv_pit_pre=tc(Tpre, "r_nv", "r_pit"), team_r_nv_pit_post=tc(Tpost, "r_nv", "r_pit"),
                  team_r_ins_pit_pre=tc(Tpre, "r_ins", "r_pit"),
                  team_mad_nv_pit_pre=float((Tpre["r_nv"] - Tpre["r_pit"]).abs().mean()), team_sd_pit=float(Tpre["r_pit"].std()))
        out(sm)
        summary.append(sm)
    with pl.Config(tbl_cols=20, float_precision=4, tbl_width_chars=300):
        print(pl.DataFrame(summary))


if __name__ == "__main__":
    main()
