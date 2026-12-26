"""Each input hunch and idea: columns added to the best ECR-free model, with 19 copies of the same
columns shuffled within week and position, gains per season, and the planted-effect check.

    uv run python projects/fantasy-projections/explore/05_tests.py
"""

from __future__ import annotations

import glob
import importlib
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl

from common import KEYS, POSITIONS, compare, fmt, load, save, season_gains
from engine import on_rows, ranges, walk

warnings.filterwarnings("ignore")
c = pl.col
L = importlib.import_module("03_ladder")
BASE = ["r1", *L.EXPERT_COLS]
COPIES = 19


def test_frame() -> pl.DataFrame:
    f = load("model_frame")
    keys = ["game_id", "team"]
    yds = (c("l_rec_yds") + c("l_rush_yds")) * c("p_active").fill_null(0)
    f = f.with_columns(_y=yds).with_columns(
        sh_td=(c("td_skill") / c("td_skill").sum().over(keys)),
        sh_yds=(c("_y") / c("_y").sum().over(keys))).drop("_y")
    for src in ("close", "open"):
        imp = c(f"imp_{src}")
        f = f.with_columns(
            (imp * c("sh_td")).alias(f"{src}_td"), (imp * c("sh_yds")).alias(f"{src}_yds"),
            (c("elo_pts") - imp).alias(f"gap_{src}"))
        f = f.with_columns(
            (c(f"gap_{src}") * c("sh_td")).alias(f"gap_{src}_td"),
            (c(f"gap_{src}") * c("sh_yds")).alias(f"gap_{src}_yds"))
    own = lambda stem: pl.coalesce(  # noqa: E731  the defense's rate against this position
        *[pl.when(c("position") == p).then(c(f"{stem}_{p}")) for p in POSITIONS])
    f = f.with_columns(d_pts_own=own("d_pts"), d_td_own=own("d_td"))
    f = f.with_columns(
        d_x_tgt=c("d_pts_own") * c("po_targets_if_plays").fill_null(0),
        d_x_car=c("d_ypc_RB") * c("po_carries_if_plays").fill_null(0))
    f = f.with_columns(
        voe_missing=(c("voe_qb").is_null() & c("voe_back").is_null()
                     & c("voe_receiver").is_null()).cast(pl.Float64),
        war_missing=c("war_next").is_null().cast(pl.Float64))
    return f.join(kalman(), on=KEYS, how="left")


# ------------------------------------------------------------------ I997
def kalman() -> pl.DataFrame:
    """A local-level Kalman filter for each player's volume and points per touch: the level
    drifts (variance q a game, more between seasons) and each game measures it with noise r.
    q, r by likelihood on 2016-2018. The value on a row is the filter's state before the game."""
    fr = importlib.import_module("02_frame")
    st = fr.table("player_game/stats")
    ro = fr.table("player_game/roster").select(*KEYS, "position", "team")
    sched = fr.table("team_game/schedule").select("game_id", "team", "kickoff")
    st = st.join(ro, on=KEYS).join(sched, on=["game_id", "team"]).filter(
        c("position").is_in(POSITIONS))
    zero = lambda *x: pl.sum_horizontal(c(n).fill_null(0) for n in x)  # noqa: E731
    st = st.with_columns(
        half=(c("fantasy_points") + c("fantasy_points_ppr")) / 2,
        vol=pl.when(c("position") == "QB").then(zero("attempts", "carries"))
        .otherwise(zero("targets", "carries")))
    st = st.with_columns(ppt=c("half") / c("vol").clip(1)).sort("gsis_id", "kickoff")
    base = load("frame").select(*KEYS, "gsis_id", "kickoff", "season").unique(KEYS) \
        if False else load("frame").select(*KEYS, "kickoff", "season")
    out = base
    for metric, name in (("vol", "kf_vol"), ("ppt", "kf_ppt")):
        states = []
        for pos in POSITIONS:
            g = st.filter(c("position") == pos)
            y, ids, season = (g[metric].to_numpy(), g["gsis_id"].to_numpy(),
                              g["season"].to_numpy())
            early = season <= 2018
            mean0, var0 = float(y[early].mean()), float(y[early].var())
            best = None
            for r in (0.3, 0.5, 0.7, 0.9):
                for q in (0.005, 0.02, 0.05, 0.1, 0.2):
                    ll = _filter(y[early], ids[early], season[early], q * var0, r * var0,
                                 mean0, var0)[1]
                    if best is None or ll > best[0]:
                        best = (ll, q * var0, r * var0)
            level, _ = _filter(y, ids, season, best[1], best[2], mean0, var0)
            states.append(g.select("gsis_id", at="kickoff").with_columns(
                pl.Series(name, level), mean0=pl.lit(mean0)))
        s = pl.concat(states).sort("at")
        out = out.with_columns(_t=c("kickoff") - pl.duration(seconds=1)).sort("_t")
        out = out.join_asof(s.drop("mean0"), left_on="_t", right_on="at", by="gsis_id",
                            strategy="backward").drop("_t", "at")
    return out.select(*KEYS, "kf_vol", "kf_ppt")


def _filter(y, ids, season, q, r, mean0, var0):
    """States after each observation and the Gaussian log likelihood of the predictions."""
    out = np.empty_like(y, dtype=float)
    ll, prev, last = 0.0, None, None
    m, p = mean0, var0
    for i in range(len(y)):
        if ids[i] != prev:
            m, p, prev = mean0, var0, ids[i]
        else:
            p += q * (5 if season[i] != last else 1)
        s = p + r
        e = y[i] - m
        ll -= 0.5 * (np.log(s) + e * e / s)
        k = p / s
        m, p = m + k * e, (1 - k) * p
        out[i], last = m, season[i]
    return out, ll


# ------------------------------------------------------------------ the input tests
GRAINS = ["yps", "pps", "tgt_pp", "car_pr", "tgt_pd", "car_pd", "yds_pd", "tdpt"]
DEF = ["d_ypt_WR", "d_ypt_TE", "d_ypt_RB", "d_ypc_RB", "d_ypa_QB", "d_ptd_QB", "d_pts_own",
       "d_td_own", "te_def", "te_def_pass", "te_def_run", "elo_opp_def", "d_x_tgt", "d_x_car"]
VOE = ["voe_qb", "voe_qb_n", "voe_back", "voe_back_n", "voe_receiver", "voe_receiver_n",
       "voe_missing"]
WAR = ["war_next", "war_points", "war_missing", "warunit_o_prev", "warunit_d_prev"]
CLOSE = ["imp_close", "close_td", "close_yds", "r1_close"]
OPEN = ["imp_open", "open_td", "open_yds", "r1_open"]
GAPC = ["gap_close", "gap_close_td", "gap_close_yds"]
GAPO = ["gap_open", "gap_open_td", "gap_open_yds"]
ROLL = ["l4_vol", "l4_pts", "szn_pts"]
KF = ["kf_vol", "kf_ppt"]

# name: (base columns, added columns, seasons scored, rows)
TESTS = {
    "I990 closing total": (BASE, CLOSE, None),
    "I990 opener (2023-24)": (BASE, OPEN, [2023, 2024]),
    "H265 VOE+WAR": (BASE, VOE + WAR, None),
    "H265 VOE only": (BASE, VOE, None),
    "H265 WAR only": (BASE, WAR, None),
    "H265 VOE+WAR, unit projection 1h before kickoff": (
        BASE, VOE + ["war_next", "war_points", "war_missing", "warunit_o_kick",
                     "warunit_d_kick"], None),
    "H266 defense beside the best model": (BASE, DEF, None),
    "H266 defense beside it with the closing total": (BASE + CLOSE, DEF, None),
    "H266 defense beside the box-score lasso alone": ("LASSO", DEF, None),
    "H267 Elo gap beside the closing total": (BASE + CLOSE, GAPC, None),
    "H267 Elo gap beside the opener (2023-24)": (BASE + OPEN, GAPO, [2023, 2024]),
    "H268 more grains": (BASE, GRAINS, None),
    "H268 more grains beside the box-score lasso": ("LASSO", GRAINS, None),
    "I997 Kalman for rolling windows": (BASE + ROLL, ("SWAP", ROLL, KF), None),
    "I997 Kalman beside them": (BASE + ROLL, KF, None),
}


def lasso_cols() -> list[str]:
    from pcf.baselines.lasso import FEATURES

    return FEATURES


def data() -> pl.DataFrame:
    f = load("test_frame")
    return f


def shuffled(f: pl.DataFrame, cols: list[str], seed: int) -> pl.DataFrame:
    """The added columns permuted together among the rows of each week and position."""
    rng = np.random.default_rng(seed)
    order = f.select("week_id", "position").with_row_index("i").with_columns(
        _r=pl.Series(rng.random(f.height)))
    src = order.sort("week_id", "position", "_r")["i"].to_numpy()
    dst = order.sort("week_id", "position", "i")["i"].to_numpy()
    take = np.empty(f.height, dtype=np.int64)
    take[dst] = src
    return f.with_columns([f[col].gather(take).alias(col) for col in cols])


def scored(f: pl.DataFrame, cols: list[str], seasons) -> pl.DataFrame:
    d = on_rows(ranges(walk(f, cols), f), f)
    return d if seasons is None else d.filter(c("season").is_in(seasons))


def _copy(job):
    cols, added, seasons, seed, base_path = job
    f = shuffled(data(), added, seed)
    return compare(scored(f, cols, seasons), pl.read_parquet(base_path))["gain"]


def run_test(name, spec, f, pool):
    base_cols, added, seasons = spec
    if base_cols == "LASSO":
        base_cols = lasso_cols()
    if isinstance(added, tuple):  # swap some columns for others
        _, drop, new = added
        cols = [x for x in base_cols if x not in drop] + new
        added = new
    else:
        cols = base_cols + added
    g = f.filter(c("games").is_not_null()) if "games" in base_cols else f
    base = scored(g, base_cols, seasons)
    with_ = scored(g, cols, seasons)
    path = str(importlib.import_module("common").CACHE / "base_tmp.parquet")
    base.write_parquet(path)
    cmp = compare(with_, base)
    jobs = [(cols, added, seasons, s, path) for s in range(1, COPIES + 1)]
    copies = list(pool.map(_copy, jobs)) if "games" not in base_cols else \
        list(pool.map(_copy_played, jobs))
    seasons_g = season_gains(with_, base)
    pos = {p: round(compare(with_.filter(c("position") == p), base)["gain"], 2) for p in POSITIONS}
    best = max(copies)
    print(f"{name}\n   gain {fmt(cmp)}  cover {with_['cover'].mean():.3f}  largest of "
          f"{COPIES} shuffled {best:+.2f}%  copies beaten {sum(cmp['gain'] > x for x in copies)}/"
          f"{COPIES}\n   by season {seasons_g}  by position {pos}", flush=True)
    return {"test": name, "base": base["loss"].mean(), "with": with_["loss"].mean(), **cmp,
            "copy_max": best, **{f"s{k}": v for k, v in seasons_g.items()},
            **{f"p_{k}": v for k, v in pos.items()}}


def _copy_played(job):
    cols, added, seasons, seed, base_path = job
    f = shuffled(data().filter(c("games").is_not_null()), added, seed)
    return compare(scored(f, cols, seasons), pl.read_parquet(base_path))["gain"]


# ------------------------------------------------------------------ the planted-effect check
def planted(f: pl.DataFrame, pool):
    """Give some receivers a fixed extra share (3 extra targets' worth of half-PPR points, in
    every week they played) and ask the same test to find it through a flag column."""
    ecr = (load("bars").filter((c("variant") == "ecr_iso_half") & c("y").is_not_null())
           .join(f.filter(c("position") == "WR").select(KEYS, ), on=KEYS)
           .join(f.select(KEYS + []), on=KEYS, how="left"))
    counts = ecr.join(f.select(*KEYS), on=KEYS).group_by("gsis_id").len().sort(
        "len", "gsis_id", descending=[True, False])["gsis_id"].to_list()
    add = 3.45  # 3 targets x (0.5 x 0.65 catches + 0.1 x 8 yards)
    for label, ids in (("10 receivers", counts[:30:3]), ("1 receiver", counts[:1])):
        for amount in (add, 0.0):
            g = f.with_columns(plant=c("gsis_id").is_in(ids).cast(pl.Float64))
            g = g.with_columns(y=c("y") + amount * c("plant"))
            base_pred, with_pred = walk(g, BASE), walk(g, BASE + ["plant"])
            base = on_rows(ranges(base_pred, g), g)
            with_ = on_rows(ranges(with_pred, g), g)
            flagged = g.filter(c("plant") == 1).select(KEYS)
            moved = (with_.join(flagged, on=KEYS, how="semi")["mean"].mean()
                     - base.join(flagged, on=KEYS, how="semi")["mean"].mean())
            copies = []
            for seed in range(1, COPIES + 1):
                s = shuffled(g, ["plant"], seed)
                d = on_rows(ranges(walk(s, BASE + ["plant"]), s), s)
                copies.append(compare(d, base)["gain"])
            cmp = compare(with_, base)
            rows = with_.join(flagged, on=KEYS, how="semi")
            print(f"planted {amount:+.2f} on {label}: flag raises their forecast by {moved:+.2f}"
                  f" points ({rows.height} rows); gain {fmt(cmp)}, largest shuffled "
                  f"{max(copies):+.2f}%; their score {compare(rows, base)['gain']:+.2f}%",
                  flush=True)


def main():
    f = test_frame()
    f = f.join(load("lasso_features"), on=KEYS, how="left")
    save(f, "test_frame")
    print("base score (lasso on composed line and experts):",
          round(scored(f, BASE, None)["loss"].mean(), 4))
    out = []
    with ProcessPoolExecutor(max_workers=6) as pool:
        planted(f, pool)
        for name, spec in TESTS.items():
            out.append(run_test(name, spec, f, pool))
    pl.DataFrame(out).write_parquet(importlib.import_module("common").CACHE / "tests.parquet")


if __name__ == "__main__":
    main()
