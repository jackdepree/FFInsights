# ruff: noqa: E501
"""A separate rebuild of I1256: raw play-by-play, numpy only, qb-talent's rate (no spread, no expected dropbacks) for the man listed to start, and for the starter of the team's last game (known by Tuesday)."""
import glob, os
import numpy as np, polars as pl
c = pl.col; B = os.environ["PCF_DATA_DIR"]; O = B + "/outputs/"
raw = sorted(glob.glob(B + "/raw/pbp/season=*/*.parquet")) or sorted(glob.glob(B + "/raw/**/pbp/season=*/*.parquet", recursive=True))
raw = [f for f in raw if 2016 <= int(f.replace("\\", "/").split("season=")[1][:4]) <= 2024]
x = pl.concat([pl.read_parquet(f, columns=["game_id", "season", "week", "season_type", "posteam", "play_type", "epa", "two_point_attempt"]) for f in raw], how="vertical_relaxed")
x = x.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null() & c("epa").is_not_nan())
g = x.group_by("game_id", "season", "week", team="posteam").agg(y=c("epa").mean(), n=pl.len(), e=c("epa").sum()).sort("team", "season", "week")
ls = g.group_by("team", season=c("season") + 1).agg(last=c("e").sum() / c("n").sum())
g = g.join(ls, on=["team", "season"], how="left").sort("team", "season", "week")
g = g.with_columns(E=c("e").cum_sum().over("team", "season") - c("e"), N=c("n").cum_sum().over("team", "season") - c("n")).with_columns(sofar=pl.when(c("N") > 0).then(c("E") / c("N")).otherwise(c("last")))
w = pl.read_parquet(O + "war/a8774897749247efa568f2b4e8a69108/units.parquet").filter(c("side") == "o").select("game_id", "team", "Pv", "Pg", up=pl.when(c("week") >= 5).then(c("Pgu") - c("Pg")).otherwise(0.0))
v = pl.read_parquet(max(glob.glob(O + "qb-talent/value/*/history.parquet"), key=os.path.getmtime)).filter(c("quantity") == "value_points_game").select("game_id", "team", "week", "season", "gsis_id", "mean", "pass_value", "run_value", "as_of", "train_end")
t = pl.read_parquet(max(glob.glob(O + "qb-talent/talent/*/history.parquet"), key=os.path.getmtime)).filter(c("quantity") == "talent_epa_per_dropback").select("game_id", "gsis_id", rate="mean")
v = v.join(t, on=["game_id", "gsis_id"], how="left").sort("team", "season", "week").with_columns(prev=c("gsis_id").shift(1).over("team", "season"))
print("as_of after training end in every row:", bool((v["as_of"] >= v["train_end"]).all()), "| rate missing", v["rate"].is_null().mean())
d = g.join(w, on=["game_id", "team"]).join(v.drop("season", "week"), on=["game_id", "team"], how="left").sort("season", "week", "team").with_columns(same=(c("prev") == c("gsis_id")).fill_null(False), rate=c("rate").fill_null(c("rate").mean()))
s = d["season"].to_numpy(); y = d["y"].to_numpy(); teams = d["team"].to_numpy()
def walk(cols):
    X = np.column_stack([np.ones(d.height), *[d[k].to_numpy() for k in cols]]); p = np.full(d.height, np.nan)
    for q in range(2020, 2025):
        A = X[s < q]; p[s == q] = X[s == q] @ np.linalg.solve(A.T @ A + 1e-9 * np.eye(X.shape[1]), A.T @ y[s < q])
    return (y - p) ** 2
def show(lab, a, b, m=None):
    k = (s >= 2020) if m is None else (s >= 2020) & m; u = np.unique(teams); ea = np.array([a[k & (teams == i)].sum() for i in u]); eb = np.array([b[k & (teams == i)].sum() for i in u])
    r = np.random.default_rng(7); j = r.integers(0, len(u), (3000, len(u))); z = 100 * (1 - eb[j].sum(1) / ea[j].sum(1)); print(f"{lab} (n {k.sum()}): {100*(1-eb.sum()/ea.sum()):+.2f}% (90% {np.percentile(z,5):+.2f} to {np.percentile(z,95):+.2f})")
base = ["last", "sofar", "Pv", "Pg", "up"]; b0 = walk(base)
show("value a game, listed starter", b0, walk([*base, "mean"])); show("pass and run value apart", b0, walk([*base, "pass_value", "run_value"])); show("rate a dropback only", b0, walk([*base, "rate"]))
b1 = walk([*base, "mean"]); show("  same starter as last game (known all week)", b0, b1, d["same"].to_numpy()); show("  new starter or week 1", b0, b1, ~d["same"].to_numpy())
