# ruff: noqa: E501
"""dline-run exploration: shared frames (2026-12-02). Discovery only; regular seasons 2016-2024; the 2025 vault
untouched. Every rate is season to date, from games before the run's game (point-in-time). Scoring helpers are
team-strength's (projects/team-strength/explore/common.py, on main): season-week resampled intervals.
"""

from __future__ import annotations

import importlib.util

import numpy as np
import polars as pl

_spec = importlib.util.spec_from_file_location("ts_common", "projects/team-strength/explore/common.py")
_ts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ts)
OUTS, SEED, c, fmt, gain, lazy, src = _ts.OUTS, _ts.SEED, _ts.c, _ts.fmt, _ts.gain, _ts.lazy, _ts.src

MOVE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
FIRST, LAST = 2016, 2024
BINS = [(-99, 0), (1, 3), (4, 9), (10, 19), (20, 999)]  # yards: loss or none, short, medium, long, 20 or more
K = {"ypc": 60.0, "gap": 60.0, "r20": 150.0, "var": 100.0}  # shrinkage, in runs, to the league (a technical call)
TACKLE_COLS = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id",
               "assist_tackle_3_player_id", "assist_tackle_4_player_id", "tackle_with_assist_1_player_id",
               "tackle_with_assist_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]


def runs(first: int = FIRST, last: int = LAST) -> pl.DataFrame:
    """Designed runs: regular-season rushes, no scrambles or kneels, with a direction."""
    pb = lazy(src.part("play", "pbp")).filter(
        (c("season_type") == "REG") & c("season").is_between(first, last) & (c("rush") == 1) & (c("qb_scramble") == 0)
        & (c("qb_kneel") == 0) & c("run_location").is_not_null() & c("down").is_not_null() & c("epa").is_not_null())
    pb = pb.select("game_id", "play_id", "season", "week", "posteam", "defteam", "down", "ydstogo", "yardline_100", "qtr",
                   "game_seconds_remaining", "score_differential", "yards_gained", "epa", "run_location", "run_gap", *TACKLE_COLS)
    pb = pb.with_columns(c("posteam").replace(MOVE), c("defteam").replace(MOVE), y=c("yards_gained").cast(pl.Float64),
                         succ=(c("epa") > 0).cast(pl.Float64), sw=c("season") * 100 + c("week"),
                         cell=pl.when(c("run_location") == "middle").then(pl.lit("mid")).otherwise(c("run_location") + "_" + c("run_gap").fill_null("guard")))
    pb = pb.with_columns(r20=(c("y") >= 20).cast(pl.Float64), gap=c("y") - c("ydstogo"),
                         ybin=pl.sum_horizontal([(c("y") >= lo).cast(pl.Int32) for lo, _ in BINS[1:]]))
    return pb.sort("season", "week", "game_id", "play_id")


def to_date(df: pl.DataFrame, side: str, prefix: str, by_down: bool = True) -> pl.DataFrame:
    """Season-to-date rates for `side` (defteam or posteam), from games before this one, shrunk to the league's
    season-to-date rate. One row per team-game (and down): ypc, gap (yards less to go), r20, var."""
    keys = [side, "season"] + (["down"] if by_down else [])
    g = df.group_by([*keys, "game_id", "week"]).agg(n=pl.len(), sy=c("y").sum(), sy2=(c("y") ** 2).sum(), sg=c("gap").sum(), s20=c("r20").sum()).sort([*keys, "week"])
    cum = [c(k).cum_sum().shift(1, fill_value=0).over(keys) for k in ["n", "sy", "sy2", "sg", "s20"]]
    g = g.with_columns(*[x.alias("c_" + k) for x, k in zip(cum, ["n", "sy", "sy2", "sg", "s20"])])
    lg = df.group_by(["season", "week"] + (["down"] if by_down else [])).agg(n=pl.len(), sy=c("y").sum(), sy2=(c("y") ** 2).sum(), sg=c("gap").sum(), s20=c("r20").sum()).sort("season", "week")
    lk = ["season"] + (["down"] if by_down else [])
    ld = ["down"] if by_down else []  # the league to date runs across seasons, so week 1 has a value
    lg = lg.with_columns(*[(c(k).cum_sum().shift(1, fill_value=0).over(ld) if ld else c(k).cum_sum().shift(1, fill_value=0)).alias("L_" + k) for k in ["n", "sy", "sy2", "sg", "s20"]])
    lg = lg.with_columns(Lypc=c("L_sy") / c("L_n"), Lgap=c("L_sg") / c("L_n"), L20=c("L_s20") / c("L_n"), Lvar=c("L_sy2") / c("L_n") - (c("L_sy") / c("L_n")) ** 2)
    lg = lg.with_columns(*[c(x).fill_nan(None) for x in ["Lypc", "Lgap", "L20", "Lvar"]])
    g = g.join(lg.select([*lk, "week", "Lypc", "Lgap", "L20", "Lvar"]), on=[*lk, "week"], how="left").drop_nulls(["Lypc"])
    m = c("c_sy") / pl.max_horizontal(c("c_n"), pl.lit(1))
    rawvar = c("c_sy2") / pl.max_horizontal(c("c_n"), pl.lit(1)) - m**2
    out = g.with_columns(
        **{f"{prefix}ypc": (c("c_sy") + K["ypc"] * c("Lypc")) / (c("c_n") + K["ypc"]),
           f"{prefix}gap": (c("c_sg") + K["gap"] * c("Lgap")) / (c("c_n") + K["gap"]),
           f"{prefix}r20": (c("c_s20") + K["r20"] * c("L20")) / (c("c_n") + K["r20"]),
           f"{prefix}var": (pl.when(c("c_n") > 1).then(rawvar).otherwise(c("Lvar")) * c("c_n") + K["var"] * c("Lvar")) / (c("c_n") + K["var"]),
           f"{prefix}n": c("c_n").cast(pl.Float64)})
    return out.select([*keys, "game_id", *[f"{prefix}{k}" for k in ["ypc", "gap", "r20", "var", "n"]]])


def bin_shape(df: pl.DataFrame, side: str, prefix: str, k: float = 100.0) -> pl.DataFrame:
    """Season-to-date shares of each yards bin (method 3), shrunk to the league."""
    keys = [side, "season"]
    d = df.with_columns(*[(c("ybin") == i).cast(pl.Float64).alias(f"b{i}") for i in range(len(BINS))])
    g = d.group_by([*keys, "game_id", "week"]).agg(n=pl.len(), *[c(f"b{i}").sum() for i in range(len(BINS))]).sort([*keys, "week"])
    g = g.with_columns(*[c(x).cum_sum().shift(1, fill_value=0).over(keys).alias("c_" + x) for x in ["n", *[f"b{i}" for i in range(len(BINS))]]])
    lg = d.group_by("season", "week").agg(n=pl.len(), *[c(f"b{i}").sum() for i in range(len(BINS))]).sort("season", "week")
    lg = lg.with_columns(*[(c(x).cum_sum().shift(1) / c("n").cum_sum().shift(1)).alias("L" + x) for x in [f"b{i}" for i in range(len(BINS))]])
    g = g.join(lg.select("season", "week", *[f"Lb{i}" for i in range(len(BINS))]), on=["season", "week"]).drop_nulls("Lb0")
    return g.select(*keys, "game_id", *[((c(f"c_b{i}") + k * c(f"Lb{i}")) / (c("c_n") + k)).alias(f"{prefix}b{i}") for i in range(len(BINS))])


def tackle_sides(r: pl.DataFrame) -> pl.DataFrame:
    """Each defender's past run tackles by direction, season-to-date plus all earlier seasons (from games before this
    one). Offense's left = the defense's right. Returns per (gsis_id, game_id): n tackles before, shares to the
    offense's left outside (end or tackle gap), left inside (guard), middle, right inside, right outside."""
    cellmap = {"left_end": "LO", "left_tackle": "LO", "left_guard": "LI", "mid": "M", "right_guard": "RI", "right_tackle": "RO", "right_end": "RO"}
    # a player in two tackle columns on one play is counted once
    t =pl.concat([r.select("game_id", "play_id", "season", "week", "cell", pid=c(k)) for k in TACKLE_COLS]).drop_nulls("pid").unique(["game_id", "play_id", "pid"])
    t = t.with_columns(z=c("cell").replace_strict(cellmap, default="M"))
    g = t.group_by("pid", "game_id", "season", "week").agg(*[(c("z") == z).sum().cast(pl.Float64).alias(z) for z in ["LO", "LI", "M", "RI", "RO"]]).sort("pid", "season", "week")
    g = g.with_columns(*[c(z).cum_sum().shift(1, fill_value=0).over("pid").alias("c" + z) for z in ["LO", "LI", "M", "RI", "RO"]])
    g = g.with_columns(tn=pl.sum_horizontal(*[c("c" + z) for z in ["LO", "LI", "M", "RI", "RO"]]))
    return g.select(gsis_id=c("pid"), game_id=c("game_id"), season=c("season"), week=c("week"), tn=c("tn"), cLO=c("cLO"), cLI=c("cLI"), cM=c("cM"), cRI=c("cRI"), cRO=c("cRO"))


def roles_prior() -> pl.DataFrame:
    """Last completed season's role for each defender (in-season use, rule m): run-specialist score = minus the
    z-score of rushes a pass (t1_rush_per_pass) within the front groups (DL, OLB, ILB), and the label."""
    r = pl.read_parquet(OUTS / "roles-archetypes/696a3f0b827f48549dfc9e3393655df1/history.parquet").filter((c("side") == "defense") & c("group").is_in(["DL", "OLB", "ILB"]))
    r = r.sort("snaps", descending=True).unique(["gsis_id", "season"], keep="first")
    r = r.with_columns(spec=-(c("t1_rush_per_pass") - c("t1_rush_per_pass").mean().over("season")) / c("t1_rush_per_pass").std().over("season"),
                       is_run=(c("role") == "run defender").cast(pl.Float64), is_rush=(c("role") == "pass rusher").cast(pl.Float64))
    return r.select("gsis_id", season=c("season") + 1, grp=c("group"), spec=c("spec"), is_run=c("is_run"), is_rush=c("is_rush"))


def depth_sides() -> pl.DataFrame:
    """Each game's depth-chart spot for front players. The depth charts from 2016 rarely list a side (DE, not LE or
    RE), so they give inside or edge: dinside 1 for DT, NT, MLB and ILB; 0 for DE, OLB and EDGE. dside, where a side
    is listed: +1 for the defense's right (RE, RDE, ROLB: over the offense's left), -1 for its left."""
    d = lazy(src.part("player_game", "depth")).select("gsis_id", "game_id", "season", "depth_position", "depth")
    ins = {"DT": 1, "NT": 1, "MLB": 1, "ILB": 1, "DE": 0, "OLB": 0, "EDGE": 0, "LDE": 0, "RDE": 0, "LE": 0, "RE": 0, "LOLB": 0, "ROLB": 0}
    side = {"RE": 1, "RDE": 1, "ROLB": 1, "LE": -1, "LDE": -1, "LOLB": -1}
    d = d.filter(c("depth_position").is_in(list(ins)))
    return d.with_columns(dinside=c("depth_position").replace_strict(ins, default=None).cast(pl.Float64),
                          dside=c("depth_position").replace_strict(side, default=None).cast(pl.Float64)).select("gsis_id", "game_id", "dinside", "dside", "depth_position")


def loso_fit(df: pl.DataFrame, feats: list[str], y: str, alpha: float = 1.0) -> np.ndarray:
    """Leave-one-season-out ridge on standardized features (discovery)."""
    from sklearn.linear_model import Ridge

    X = df.select(feats).to_numpy().astype(float)
    Y = df[y].to_numpy().astype(float)
    s = df["season"].to_numpy()
    p = np.full(len(Y), np.nan)
    for t in np.unique(s):
        tr = s != t
        mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
        m = Ridge(alpha=alpha).fit((X[tr] - mu) / sd, Y[tr])
        p[~tr] = m.predict((X[~tr] - mu) / sd)
    return p


def coef_ci(df: pl.DataFrame, feats: list[str], y: str, target: str, draws: int = 1000) -> tuple[float, float, float]:
    """OLS coefficient of `target` (per sd) with a 90% interval from resampled season-weeks."""
    feats = [f for f in feats if f == target or df[f].std() > 1e-9]  # constant columns dropped
    X = df.select(feats).to_numpy().astype(float)
    X = (X - X.mean(0)) / (X.std(0) + 1e-9)
    X = np.c_[np.ones(len(X)), X]
    Y = df[y].to_numpy().astype(float)
    j = 1 + feats.index(target)
    u, inv = np.unique(df["sw"].to_numpy(), return_inverse=True)
    XtX = np.zeros((len(u), X.shape[1], X.shape[1]))
    Xty = np.zeros((len(u), X.shape[1]))
    np.add.at(XtX, inv, np.einsum("ij,ik->ijk", X, X))
    np.add.at(Xty, inv, X * Y[:, None])
    b = np.linalg.solve(XtX.sum(0), Xty.sum(0))[j]
    rng = np.random.default_rng(SEED)
    bs = [np.linalg.solve(np.tensordot(w, XtX, 1), w @ Xty)[j] for w in (rng.multinomial(len(u), np.full(len(u), 1 / len(u))) for _ in range(draws))]
    lo, hi = np.quantile(bs, [0.05, 0.95])
    return b, lo, hi


def split_half(df: pl.DataFrame, side: str, val: str, n_col: str = "n") -> float:
    """Within-season repeat of a per-game measure: odd games against even games, team-season level, stepped up
    to a whole season (Spearman-Brown). df: per team-game rows with a game order."""
    d = df.sort(side, "season", "week").with_columns(o=pl.int_range(pl.len()).over(side, "season") % 2)
    h = d.group_by(side, "season", "o").agg(v=(c(val) * c(n_col)).sum() / c(n_col).sum()).pivot(on="o", index=[side, "season"], values="v").drop_nulls()
    r = np.corrcoef(h["0"].to_numpy(), h["1"].to_numpy())[0, 1]
    return 2 * r / (1 + r)
