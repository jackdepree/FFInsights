"""PLAN2 part A (METHOD2.md): 19 stats that need no lineup, old era against new.
python part_a.py <cache dir> > part_a.txt"""

# ruff: noqa: E501
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from common2 import FR, GROUP, SEASONS, c, out, pl, read
from scipy.stats import spearmanr

from pcf.validation import owners as O

CACHE = Path(sys.argv[1])
CACHE.mkdir(parents=True, exist_ok=True)
NB = 2000


def season_table(s: int) -> pl.DataFrame:
    """One row per player and game he is named in: the sums behind every stat."""
    p = read("pbp", s).filter((c("season_type") == "REG") & c("down").is_not_null())
    p = p.with_columns(c("posteam").replace(FR), c("defteam").replace(FR), c("play_id").cast(pl.Int64))
    ex = read("ff_opportunity_rush", s, ["game_id", "play_id", "rushing_yards", "rushing_yards_exp"])
    ex = ex.with_columns(c("play_id").cast(pl.Int64)).unique(["game_id", "play_id"], keep="first", maintain_order=True)
    p = p.join(ex.rename({"rushing_yards": "ff_yds"}), on=["game_id", "play_id"], how="left")
    ids = [x for x in p.columns if x.endswith("_player_id")]
    app = (p.select("game_id", "week", *ids).unpivot(index=["game_id", "week"], on=ids, value_name="gsis_id")
           .filter(c("gsis_id").is_not_null() & (c("gsis_id") != "")).select("gsis_id", "game_id", "week").unique())  # fmt: skip
    w = read("weekly_rosters", s).filter((c("game_type") == "REG") & c("gsis_id").is_not_null())
    w = w.with_columns(team=c("team").replace(FR), rank=c("status").replace_strict({"ACT": 0, "INA": 1}, default=2, return_dtype=pl.Int8))
    team = w.sort("gsis_id", "week", "rank", "team").unique(["gsis_id", "week"], keep="first", maintain_order=True).select("gsis_id", c("week").cast(pl.Int32), "team")
    grp = w.with_columns(position=c("position").replace_strict(GROUP, default=None, return_dtype=pl.Utf8)).filter(c("position").is_not_null())
    grp = grp.group_by("gsis_id", "position").len().sort(["gsis_id", "len", "position"], descending=[False, True, False]).unique("gsis_id", keep="first", maintain_order=True).drop("len")
    app = app.with_columns(c("week").cast(pl.Int32))
    n_app = app.height
    app = app.join(team, on=["gsis_id", "week"], how="inner")
    out(f"  {s}: {n_app} player-games named, {1 - app.height / n_app:.2%} without a roster row (dropped)")
    app = app.join(grp, on="gsis_id", how="inner")

    def tot(frame, who, **sums):
        return frame.filter(c(who).is_not_null()).group_by(c(who).alias("gsis_id"), "game_id").agg(**sums)

    flag = lambda x: c(x).fill_null(0).cast(pl.Float64)
    db = p.filter((c("qb_dropback") == 1) & (flag("qb_spike") != 1) & (flag("qb_kneel") != 1)).with_columns(qb=pl.coalesce("passer_player_id", "rusher_player_id"))
    att = (c("pass_attempt") == 1) & (c("sack") == 0) & (flag("qb_scramble") == 0)
    yacok = (att & (c("complete_pass") == 1) & c("yards_after_catch").is_not_null() & c("xyac_mean_yardage").is_not_null()).fill_null(False)
    qb = tot(db, "qb", db=pl.len().cast(pl.Float64), att=att.sum().cast(pl.Float64),
             air=pl.when(att).then(c("air_yards")).sum(), air_n=(att & c("air_yards").is_not_null()).sum().cast(pl.Float64),
             hit=flag("qb_hit").sum(), sk=flag("sack").sum(), scr=flag("qb_scramble").sum(),
             cpoe_s=pl.when(att).then(c("cpoe")).sum(), cpoe_n=(att & c("cpoe").is_not_null()).sum().cast(pl.Float64),
             yacoe_s=pl.when(yacok).then(c("yards_after_catch") - c("xyac_mean_yardage")).sum(), yacoe_n=yacok.sum().cast(pl.Float64),
             ints=pl.when(att).then(flag("interception")).sum())  # fmt: skip
    tg = p.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null())
    caught = c("complete_pass") == 1
    yok = caught & c("yards_after_catch").is_not_null()
    rec = tot(tg, "receiver_player_id", tg=pl.len().cast(pl.Float64), tair=c("air_yards").sum(), tair_n=c("air_yards").is_not_null().sum().cast(pl.Float64),
              yac=pl.when(yok).then(c("yards_after_catch")).sum(), ryds=pl.when(yok).then(c("yards_gained")).sum(),
              coe_s=pl.when(c("cp").is_not_null()).then(flag("complete_pass") - c("cp")).sum(), coe_n=c("cp").is_not_null().sum().cast(pl.Float64),
              tds=flag("pass_touchdown").sum())  # fmt: skip
    run = p.filter((c("play_type") == "run") & (flag("qb_scramble") == 0) & c("rusher_player_id").is_not_null())
    rb = tot(run, "rusher_player_id", car=pl.len().cast(pl.Float64), ryoe_s=(c("ff_yds") - c("rushing_yards_exp")).sum(),
             ryoe_n=(c("ff_yds") - c("rushing_yards_exp")).is_not_null().sum().cast(pl.Float64), stuff=(c("yards_gained") <= 0).sum().cast(pl.Float64))  # fmt: skip

    def credit(frame, cols, value, name):
        x = pl.concat([frame.filter(c(k).is_not_null()).select("game_id", gsis_id=c(k), v=pl.lit(value)) for k in cols])
        return x.group_by("gsis_id", "game_id").agg(c("v").sum().alias(name))

    sacks = pl.concat([credit(p, ["sack_player_id"], 1.0, "sacks"), credit(p, ["half_sack_1_player_id", "half_sack_2_player_id"], 0.5, "sacks")]).group_by("gsis_id", "game_id").agg(c("sacks").sum())
    parts = [qb, rec, rb, sacks, credit(db, ["qb_hit_1_player_id", "qb_hit_2_player_id"], 1.0, "hits_made"),
             credit(p, ["pass_defense_1_player_id", "pass_defense_2_player_id"], 1.0, "pd"),
             credit(p, ["tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"], 1.0, "tfl")]  # fmt: skip
    for x in parts:
        app = app.join(x, on=["gsis_id", "game_id"], how="left")
    app = app.join(tg.group_by("game_id", team="posteam").agg(team_tg=pl.len().cast(pl.Float64)), on=["game_id", "team"], how="left")
    app = app.join(db.group_by("game_id", team="defteam").agg(opp_db=pl.len().cast(pl.Float64)), on=["game_id", "team"], how="left")
    keys = ["gsis_id", "game_id", "week", "team", "position"]
    app = app.with_columns([c(x).cast(pl.Float64).fill_null(0.0) for x in app.columns if x not in keys])
    return app.with_columns(season=pl.lit(s, pl.Int32), games=pl.lit(1.0))


def table() -> pl.DataFrame:
    path = CACHE / "player_game.parquet"
    if not path.exists():
        pl.concat([season_table(s) for s in SEASONS], how="vertical").sort("season", "gsis_id", "game_id").write_parquet(path)
    return pl.read_parquet(path)


# name: (groups, numerator, denominator, floor column, floor, first season)
QB, REC, RB = ["QB"], ["WR", "TE"], ["RB"]
STATS = {
    "qb_depth": (QB, "air", "air_n", "db", 200, 2006),
    "rec_depth": (REC, "tair", "tair_n", "tg", 30, 2009),
    "qb_hit_taken": (QB, "hit", "db", "db", 200, 2006),
    "qb_hit_made": (["DL", "LB"], "hits_made", "opp_db", "games", 8, 2006),
    "sack_rate": (QB, "sk", "db", "db", 200, 2006),
    "scramble_rate": (QB, "scr", "db", "db", 200, 2006),
    "cpoe": (QB, "cpoe_s", "cpoe_n", "db", 200, 2006),
    "qb_yacoe": (QB, "yacoe_s", "yacoe_n", "db", 200, 2006),
    "yac_share": (REC, "yac", "ryds", "tg", 30, 2009),
    "catch_oe": (REC, "coe_s", "coe_n", "tg", 30, 2009),
    "target_share": (REC, "tg", "team_tg", "tg", 30, 2009),
    "ryoe": (RB, "ryoe_s", "ryoe_n", "car", 50, 2006),
    "stuffed": (RB, "stuff", "car", "car", 50, 2006),
    "rb_targets": (RB, "tg", "games", "car", 50, 2009),
    "sacks_game": (["DL", "LB"], "sacks", "games", "games", 8, 2006),
    "pd_game": (["DB", "LB"], "pd", "games", "games", 8, 2006),
    "tfl_game": (["DL", "LB", "DB"], "tfl", "games", "games", 8, 2008),
    "int_rate": (QB, "ints", "att", "db", 200, 2006),
    "td_target": (REC, "tds", "tg", "tg", 30, 2009),
}
LUCK = ["int_rate", "td_target"]


def make_pairs(G: pl.DataFrame, teams: pl.DataFrame, name: str) -> pl.DataFrame:
    """Season pairs with the season x position average taken out."""
    groups, num, den, floor_col, floor, first = STATS[name]
    g = G.join(teams.select("pid", "season", "position"), left_on=["gsis_id", "season"], right_on=["pid", "season"], how="inner", suffix="_main")
    g = g.filter((c("season") >= first) & c("position_main").is_in(groups)).rename({"gsis_id": "pid"})
    sums = list(dict.fromkeys([num, den, floor_col]))
    p = O.season_pairs(g.select("pid", "season", *sums), sums, floor_col, floor, {name: (num, den)}, teams)
    n = f"{name}_n"
    p = p.filter(c(name).is_finite() & c(n).is_finite()).join(teams.select("pid", "season", "position"), on=["pid", "season"], how="left")
    p = p.with_columns(c(name) - c(name).mean().over("season", "position"), c(n) - c(n).mean().over("season", "position"))
    return p.sort("pid", "season")


def wr(W: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Pearson r of (x, y) under each row of weights (draws x rows); y may be draws x rows too."""
    s = W.sum(1)
    mx, my = (W @ x) / s, (W * y).sum(1) / s
    cov = (W * x * y).sum(1) / s - mx * my
    vx, vy = (W @ (x * x)) / s - mx * mx, (W * y * y).sum(1) / s - my * my
    with np.errstate(invalid="ignore", divide="ignore"):
        return cov / np.sqrt(vx * vy)


def era(p: pl.DataFrame, lo: int, hi: int) -> pl.DataFrame:
    return p.filter((c("season") >= lo) & (c("season") + 1 <= hi))


def label(lo: float, hi: float) -> str:
    if lo > 0 or hi < 0:
        return "clear difference"
    return "match" if lo >= -0.15 and hi <= 0.15 else "can't tell"


G = table()
teams = O.main_team(G.select("gsis_id", "season", "team", "position"), pl.DataFrame(schema={"gsis_id": pl.Utf8, "season": pl.Int32, "position": pl.Utf8}))
pairs = {k: make_pairs(G, teams, k) for k in STATS}
pl.concat([p.select(stat=pl.lit(k), pid="pid", season="season", position="position", moved="moved", x=c(k), y=c(f"{k}_n"), new_team="new_team") for k, p in pairs.items()]).write_parquet(CACHE / "pairs.parquet")

universe = np.unique(np.concatenate([p["pid"].to_numpy() for p in pairs.values()]))
rng = np.random.default_rng(0)
DRAWS = rng.multinomial(len(universe), np.full(len(universe), 1 / len(universe)), size=NB).astype(np.float32)

res, boots = {}, {}
out(f"\nplayer universe {len(universe)}; {NB} resamples of players")
for name, p in pairs.items():
    row = {}
    for lab, (lo, hi) in (("old", (2006, 2015)), ("new", (2016, 2024))):
        e = era(p, lo, hi)
        k = O.kept(e, name, seed=0, draws=200)
        k["kept_lo"], k["kept_hi"] = O.kept_interval(e, name, seed=0, draws=NB)
        m = e.filter(c("moved"))
        W = DRAWS[:, np.searchsorted(universe, m["pid"].to_numpy())].astype(float)
        x, y = m[name].to_numpy(), m[f"{name}_n"].to_numpy()
        boots[(name, lab)] = wr(W, x, y)
        k["x"], k["y"], k["pid"] = x, y, m["pid"].to_numpy()
        row[lab] = k
    d = boots[(name, "old")] - boots[(name, "new")]
    row["diff"] = row["old"]["movers_r"] - row["new"]["movers_r"]
    row["lo"], row["hi"] = np.nanpercentile(d, [5, 95])
    row["label"] = label(row["lo"], row["hi"])
    res[name] = row
    out(f"done {name}")

out("\n=== Read (a): stayers' r, movers' r, share movers keep; difference in movers' r (old - new), 90% interval ===")
out(f"{'stat':14s} | {'era':3s} {'pairs':>5s} {'movers':>6s} {'stay r':>7s} {'move r':>7s} {'kept':>6s} {'kept 90%':>15s}")
for name, r in res.items():
    for lab in ("old", "new"):
        k = r[lab]
        out(f"{name:14s} | {lab} {k['pairs']:5d} {k['movers']:6d} {k['stayers']:+7.2f} {k['movers_r']:+7.2f} {k['share_kept']:6.2f} {k['kept_lo']:+6.2f} to {k['kept_hi']:+5.2f}")
    out(f"{'':14s} | old - new movers' r {r['diff']:+.2f} (90% {r['lo']:+.2f} to {r['hi']:+.2f}) -> {r['label']}")
n = {x: sum(r["label"] == x for r in res.values()) for x in ("clear difference", "match", "can't tell")}
read_a = "unclear" if n["can't tell"] > len(res) / 2 else ("pass" if n["clear difference"] <= len(res) / 4 else "fail")
out(f"\nlabels over {len(res)} stats: {n}; clear differences {n['clear difference']} of {len(res)} (limit {len(res) // 4}); read (a): {read_a.upper()}")
if n["clear difference"] > len(res) / 4:
    out("note: clear differences alone are over the limit")

out("\n=== Read (b): does each era rank the stats the same by movers' r? ===")
rank = {}
for lab, names in (("all 19", list(res)), ("without the two luck stats", [k for k in res if k not in LUCK])):
    point = spearmanr([res[k]["old"]["movers_r"] for k in names], [res[k]["new"]["movers_r"] for k in names]).statistic
    A = np.column_stack([boots[(k, "old")] for k in names])
    B = np.column_stack([boots[(k, "new")] for k in names])
    v = [spearmanr(a, b).statistic for a, b in zip(A, B, strict=True) if np.isfinite(a).all() and np.isfinite(b).all()]
    lo, hi = np.percentile(v, [5, 95])
    rank[lab] = (point, lo, hi)
    out(f"  {lab}: rank r {point:+.2f} (90% {lo:+.2f} to {hi:+.2f}, {len(v)} resamples)")
read_b = "pass" if rank["all 19"][0] >= 0.7 else "fail"
out(f"read (b): {read_b.upper()} (rank r {rank['all 19'][0]:+.2f} against 0.7)")
part = "pass" if read_a == "pass" and read_b == "pass" else ("unclear" if read_a == "unclear" and read_b == "pass" else "fail")
out(f"\nPART A: {part.upper()}")
out("\nstats ranked by movers' r (new era):")
for k in sorted(res, key=lambda k: -res[k]["new"]["movers_r"]):
    out(f"  {k:14s} new {res[k]['new']['movers_r']:+.2f}  old {res[k]['old']['movers_r']:+.2f}")

out("\n=== Rival story: movers' r (movers) by window ===")
for name, p in pairs.items():
    cells = []
    for lo, hi in ((2006, 2010), (2011, 2015), (2016, 2020), (2021, 2024)):
        m = era(p, lo, hi).filter(c("moved"))
        cells.append(f"{lo}-{hi} {O.r(m[name], m[name + '_n']):+.2f} ({m.height:3d})")
    out(f"  {name:14s} " + "  ".join(cells))

out("\n=== Extra look: depth of a moved receiver, his own last depth against the new team's QB's ===")
qbd = G.group_by(c("gsis_id").alias("qb"), "season").agg(air=c("air").sum(), air_n=c("air_n").sum(), db=c("db").sum())
main_qb = G.filter(c("db") > 0).group_by("season", "team", c("gsis_id").alias("qb")).agg(n=c("db").sum()).sort(["season", "team", "n", "qb"], descending=[False, False, True, False]).unique(["season", "team"], keep="first", maintain_order=True)
qbd = qbd.filter(c("db") >= 200).with_columns(q=c("air") / c("air_n")).with_columns(q=c("q") - c("q").mean().over("season"))


def partial(y, a, b):
    Z = np.column_stack([np.ones(len(y)), b])
    res_ = lambda v: v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
    return float(np.corrcoef(res_(y), res_(a))[0, 1])


for lab, (lo, hi) in (("old", (2006, 2015)), ("new", (2016, 2024))):
    m = era(pairs["rec_depth"], lo, hi).filter(c("moved")).with_columns(next=c("season") + 1)
    m = m.join(main_qb.select(next="season", new_team="team", qb="qb"), on=["next", "new_team"], how="left").join(qbd.select("qb", "season", "q"), on=["qb", "season"], how="inner")
    y, a, b = m["rec_depth_n"].to_numpy(), m["rec_depth"].to_numpy(), m["q"].to_numpy()
    u, inv = np.unique(m["pid"].to_numpy(), return_inverse=True)
    g = np.random.default_rng(0)
    bt = []
    for _ in range(NB):
        i = np.repeat(np.arange(len(y)), np.bincount(g.integers(0, len(u), len(u)), minlength=len(u))[inv])
        bt.append((partial(y[i], a[i], b[i]), partial(y[i], b[i], a[i])))
    q = np.percentile(np.array(bt), [5, 95], axis=0)
    out(f"  {lab}: n {m.height}; own depth {partial(y, a, b):+.2f} ({q[0][0]:+.2f} to {q[1][0]:+.2f}); new QB's depth {partial(y, b, a):+.2f} ({q[0][1]:+.2f} to {q[1][1]:+.2f})")

json.dump({k: {"old": r["old"]["movers_r"], "new": r["new"]["movers_r"], "n_old": r["old"]["movers"], "n_new": r["new"]["movers"], "diff": r["diff"], "lo": r["lo"], "hi": r["hi"], "label": r["label"]} for k, r in res.items()},
          (CACHE / "part_a.json").open("w"), indent=1)  # fmt: skip

out("\n=== Planted checks: synthetic movers on the real players and counts, 200 draws, 300 resamples ===")
out(f"{'stat':14s} | nothing planted: clear  match | gap -0.30 planted: clear (power)  mean gap")
totals = []
g = np.random.default_rng(1)
for name, r in res.items():
    z = {}
    for lab in ("old", "new"):
        x = r[lab]["x"]
        u, inv = np.unique(r[lab]["pid"], return_inverse=True)
        z[lab] = ((x - x.mean()) / x.std(), r[lab]["pid"])
    allp = np.unique(np.concatenate([z["old"][1], z["new"][1]]))
    D = g.multinomial(len(allp), np.full(len(allp), 1 / len(allp)), size=300).astype(float)
    W = {lab: D[:, np.searchsorted(allp, z[lab][1])] for lab in z}
    base = float(np.clip(r["new"]["movers_r"], 0.0, 0.9))
    cells = []
    for gap in (0.0, -0.30):
        clear = match = 0
        gaps = []
        for _ in range(200):
            bt, pt = {}, {}
            for lab, rr in (("old", base + gap), ("new", base)):
                x = z[lab][0]
                y = rr * x + np.sqrt(1 - rr * rr) * g.standard_normal(len(x))
                bt[lab] = wr(W[lab], x, y)
                pt[lab] = np.corrcoef(x, y)[0, 1]
            lo, hi = np.nanpercentile(bt["old"] - bt["new"], [5, 95])
            lb = label(lo, hi)
            clear += lb == "clear difference"
            match += lb == "match"
            gaps.append(pt["old"] - pt["new"])
        cells.append((clear / 200, match / 200, float(np.mean(gaps))))
    totals.append((cells[0][0], cells[0][1], cells[1][0]))
    out(f"{name:14s} | {cells[0][0]:22.2f} {cells[0][1]:6.2f} | {cells[1][0]:32.2f}  {cells[1][2]:+.2f}")
t = np.array(totals).mean(0)
out(f"mean: nothing planted clear {t[0]:.2f}, match {t[1]:.2f}; a 0.30 gap found {t[2]:.2f} of the time")
