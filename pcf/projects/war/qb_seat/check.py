# ruff: noqa: E501
"""The deciding numbers of QB_SEAT_RULES.md again, from the parquet files. Imports nothing of PCF,
of qb_seat/, seat.py or qb_starts. Its own expected starter, value lookup, fits and resampling.
Not rebuilt: war's own predictors (uv0, std, Pv, Pg, P820, Pgu), read from its saved unit-games.

    python -u projects/war/qb_seat/check.py <data folder> <v1 build folder> <v3 build folder>
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import polars as pl

c = pl.col
D, V1, V3 = (Path(a) for a in sys.argv[1:4])
T, OUT = D / "tables", D / "outputs"
QB = "f31eed14ffa84ed88df83d4c144693e6"
TODAY = OUT / "war" / "a8774897749247efa568f2b4e8a69108"
ET = ZoneInfo("America/New_York")
YEARS = range(2016, 2025)
TEST = range(2020, 2025)


def read(folder, seasons=YEARS):
    return pl.concat([pl.read_parquet(T / folder / f"season={s}" / "data.parquet") for s in seasons], how="diagonal_relaxed")


def saturday(kick):
    """The latest weekly run (Tue 10, Thu 12, Sat 12, Eastern) before kickoff."""
    k = kick.astimezone(ET)
    for back in range(8):
        day = k.date() - timedelta(days=back)
        hour = {1: 10, 3: 12, 5: 12}.get(day.weekday())
        if hour is not None and (run := datetime(day.year, day.month, day.day, hour, tzinfo=ET)) < k:
            return run


# the expected starter
games = read("team_game/schedule").filter(c("game_type") == "REG")
pre = read("team_game/pregame").select("game_id", "team", "qb_id", pre_at="known_at")
games = games.join(pre, on=["game_id", "team"], how="left").sort("season", "week")
roster = read("player_game/roster").select("gsis_id", "game_id", "team", "position", "on_roster", at="known_at")
depth = read("player_game/depth").select("gsis_id", "game_id", "depth", "depth_position")
injury = read("player_game/injury").select("gsis_id", "game_id", "report_status", hurt_at="known_at")
qbs = roster.join(depth, on=["gsis_id", "game_id"], how="left").join(injury, on=["gsis_id", "game_id"], how="left")
qbs = qbs.filter((c("position") == "QB") | (c("depth_position") == "QB"))
listed_qbs = {}
for r in qbs.iter_rows(named=True):
    listed_qbs.setdefault((r["game_id"], r["team"]), []).append(r)
stats = read("player_game/stats").select("gsis_id", "game_id", stats_at="known_at", db=c("attempts").fill_null(0) + c("sacks_suffered").fill_null(0))
career = {}
for pid, _, at, n in stats.filter(c("db") > 0).iter_rows():
    career.setdefault(pid, []).append((at, n))

values = pl.read_parquet(OUT / "qb-talent" / "value" / QB / "history.parquet").filter((c("quantity") == "value_points_game") & (c("season") <= 2024))
own = {(r["game_id"], r["team"]): (r["gsis_id"], r["mean"]) for r in values.iter_rows(named=True)}
past_values = {}
for r in values.sort("as_of").iter_rows(named=True):
    past_values.setdefault(r["gsis_id"], []).append((r["as_of"], r["mean"]))

history, seat = {}, []
for g in games.iter_rows(named=True):
    team, season = g["team"], g["season"]
    if season >= 2017:
        now = saturday(g["kickoff"])
        open_ = {r["gsis_id"]: r for r in listed_qbs.get((g["game_id"], team), []) if r["on_roster"] and r["at"] <= now
                 and not (r["report_status"] in ("Out", "Doubtful") and r["hurt_at"] <= now)}
        this = [q for w, q, at in history.get((team, season), []) if at <= now]
        prior = [q for _, q, at in history.get((team, season - 1), []) if at <= now]
        last = this[-1] if this else (prior[-1] if prior else None)
        if this and last in open_:
            pick = last
        elif open_:
            pick = min(open_, key=lambda p: (open_[p]["depth"] or 99, p != last, -sum(n for at, n in career.get(p, []) if at <= now), p))
        else:
            pick = None
        mine = own.get((g["game_id"], team))
        if mine and mine[0] == pick:
            value = mine[1]
        else:
            earlier = [m for at, m in past_values.get(pick, []) if at < now]
            value = earlier[-1] if earlier else 0.0
        seat.append((g["game_id"], team, "o", value, pick, mine[0] if mine else None, mine[1] if mine else 0.0))
    if g["qb_id"] is not None:
        history.setdefault((team, season), []).append((g["week"], g["qb_id"], g["pre_at"]))
seat = pl.DataFrame(seat, schema=["game_id", "team", "side", "qb", "pick", "listed", "qb_listed"], orient="row")
print(f"expected starter is the listed starter in {float((seat['pick'] == seat['listed']).mean()):.1%} of {seat.height:,} team-games")

# the unit-games, checked against the raw play-by-play and against today's saved columns
pbp = read("play/pbp").filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null() & c("epa").is_not_nan())
off = pbp.group_by("game_id", team="posteam").agg(raw=c("epa").mean())
u1, u3 = (pl.read_parquet(p / "units_full.parquet") for p in (V1, V3))
j = u1.filter(c("side") == "o").join(off, on=["game_id", "team"], how="left")
print(f"unit-game target against raw play-by-play (offense): largest difference {float((j['uvg'] - j['raw']).abs().max()):.1e} over {j.height:,} rows")
saved = pl.read_parquet(TODAY / "units.parquet")
j = u1.join(saved, on=["game_id", "team", "side"], suffix="_saved")
print("predictors against today's saved units: " + ", ".join(f"{k} {float((j[k] - j[k + '_saved']).abs().max()):.1e}" for k in ("Pv", "Pg", "P820", "Pgu")))


def table(u):
    u = u.join(seat.select("game_id", "team", "side", "qb", "qb_listed"), on=["game_id", "team", "side"], how="left")
    return u.with_columns(c("qb").fill_null(0.0), c("qb_listed").fill_null(0.0)).sort("game_id", "team", "side")


def forecast(u, extra=(), y="uvg"):
    cols = ["uv0", "std", "Pv", "Pg", "P820", "Pgu", *extra]
    X = np.column_stack([np.ones(u.height), (u["side"] == "o").to_numpy().astype(float), *[u[k].to_numpy() for k in cols]])
    t, s = u[y].to_numpy(), u["season"].to_numpy()
    pred = np.full(u.height, np.nan)
    for year in TEST:
        coef = np.linalg.solve(X[s < year].T @ X[s < year], X[s < year].T @ t[s < year])
        pred[s == year] = X[s == year] @ coef
    return pred


def gain(u, a, b, keep, by, y="uvg", seed=11):
    t = u[y].to_numpy()[keep]
    _, who = np.unique(by[keep], return_inverse=True)
    ea, eb = np.bincount(who, (t - a[keep]) ** 2), np.bincount(who, (t - b[keep]) ** 2)
    idx = np.random.default_rng(seed).integers(0, len(ea), (4000, len(ea)))
    boot = 1 - eb[idx].sum(1) / ea[idx].sum(1)
    return 100 * (1 - eb.sum() / ea.sum()), 100 * np.percentile(boot, 5), 100 * np.percentile(boot, 95)


def pct(g, d=2):
    return f"{g[0]:+.{d}f}% (90% {g[1]:+.{d}f} to {g[2]:+.{d}f})"


a1, a3 = table(u1), table(u3)
week = (a1["season"].cast(pl.String) + "_" + a1["week"].cast(pl.String)).to_numpy()
season, side = a1["season"].to_numpy(), a1["side"].to_numpy()
test = np.isin(season, list(TEST))
o = test & (side == "o")
base = forecast(a1)
new = forecast(a1, ["qb"])
print(f"PART 1 offense, expected starter: {pct(gain(a1, base, new, o, week))}")
print("  seasons " + " ".join(f"{s} {gain(a1, base, new, o & (season == s), week)[0]:+.2f}" for s in TEST))
grp = (a1["season"].cast(pl.String) + a1["week"].cast(pl.String) + a1["side"]).to_numpy()
copies = []
for seed in range(19):
    rng = np.random.default_rng(100 + seed)
    q = a1["qb"].to_numpy().copy()
    for k in np.unique(grp[side == "o"]):
        i = np.flatnonzero(grp == k)
        q[i] = q[rng.permutation(i)]
    copies.append(gain(a1, base, forecast(a1.with_columns(qb=pl.Series(q)), ["qb"]), o, week)[0])
print(f"  beats {sum(gain(a1, base, new, o, week)[0] > x for x in copies)} of 19 shuffled copies (best {max(copies):+.2f}%)")
print(f"  listed starter: {pct(gain(a1, base, forecast(a1, ['qb_listed']), o, week))}")

v3 = forecast(a3)
both = forecast(a3, ["qb"])
every = test
for name, p in (("PART 2 version 3 against today, both sides", v3), ("ALL TOGETHER, both sides", both)):
    print(f"{name}: {pct(gain(a1, base, p, every, week), 3)}")
print(f"ALL TOGETHER, offense: {pct(gain(a1, base, both, o, week), 3)}")

# part 3: the target from the raw plays and who was on the field
part = read("play/participation").select("game_id", "play_id", "offense_players")
on = pbp.select("game_id", "play_id", "season", "epa").join(part, on=["game_id", "play_id"])
on = on.with_columns(pid=c("offense_players").str.split(";")).explode("pid")
y = on.group_by("pid", "season").agg(plays=pl.len(), y=c("epa").mean()).filter(c("plays") >= 200)
h = pl.read_parquet(V1 / "ratings.parquet").filter((c("grp") == "QB") & (c("side") == "o"))  # the saved history starts at 2017, one season short
wf = h.select("pid", season=c("season") + 1, warf="mean").drop_nulls("warf")
nxt = pl.read_parquet(OUT / "qb-talent" / "next_season" / QB / "history.parquet").filter(c("quantity") == "epa_per_dropback_next_season")
nxt = nxt.select(pid="gsis_id", season=c("season"), qbf="mean")
pairs = wf.with_columns(c("season").cast(pl.Int64)).join(nxt.with_columns(c("season").cast(pl.Int64)), on=["pid", "season"]).join(y.with_columns(c("season").cast(pl.Int64)), on=["pid", "season"])
pairs = pairs.filter(c("season").is_between(2017, 2024)).sort("season", "pid")
s, t = pairs["season"].to_numpy(), pairs["y"].to_numpy()


def mapped(col):
    X = np.column_stack([np.ones(pairs.height), pairs[col].to_numpy()])
    pred = np.full(pairs.height, np.nan)
    for year in range(2018, 2025):
        pred[s == year] = X[s == year] @ np.linalg.lstsq(X[s < year], t[s < year], rcond=None)[0]
    return pred


keep = s >= 2018
print(f"PART 3 qb-talent against WAR's own: {pct(gain(pairs, mapped('warf'), mapped('qbf'), keep, pairs['pid'].to_numpy(), y='y'), 1)}; {int(keep.sum())} pairs")
