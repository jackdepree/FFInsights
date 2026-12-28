# ruff: noqa: E501
"""Rebuild of the deciding numbers in pandas and numpy, sharing no code with h398.py, h396.py or h397.py.

H398: the spread inside the 20 minus elsewhere. H396, H397: these stopped at their planted checks, so what is rebuilt is the
sample each had and, by a formula instead of a simulation, how often it could have seen the planted size. No real link is
computed. Writes rebuild.txt. Run from pcf/ with PCF_DATA_DIR at the main checkout's data."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

DATA = Path(os.environ["PCF_DATA_DIR"])
HERE = Path(__file__).resolve().parent
YEARS = range(2016, 2025)
OLD_CODES = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX", "WSH": "WAS"}
lines = []


def say(text):
    lines.append(text)
    print(text, flush=True)


def load(year):
    cols = ["game_id", "play_id", "season_type", "posteam", "play_type", "qb_kneel", "qb_spike", "two_point_attempt",
            "aborted_play", "qb_scramble", "qb_dropback", "rusher_player_id", "passer_id", "passer_player_id", "ydstogo",
            "yardline_100", "run_location", "run_gap", "pass_attempt", "sack", "air_yards"]  # fmt: skip
    p = pd.read_parquet(
        DATA / f"raw/nflverse/pbp/season={year}/play_by_play_{year}.parquet", columns=cols
    )
    p = p[(p.season_type == "REG") & p.play_type.isin(["run", "pass"]) & p.posteam.notna()]
    for flag in ("qb_kneel", "qb_spike", "two_point_attempt", "aborted_play"):
        p = p[p[flag].fillna(0) == 0]
    t = pd.read_parquet(
        DATA / f"tables/play/participation/season={year}/data.parquet",
        columns=["game_id", "play_id", "time_to_throw"],
    )
    p = p.astype({"play_id": "int64"}).merge(
        t.astype({"play_id": "int64"}), how="left", on=["game_id", "play_id"]
    )
    p["season"] = year
    p["team"] = p.posteam.replace(OLD_CODES)
    p["passer"] = p.passer_id.fillna(p.passer_player_id)
    files = sorted((DATA / f"raw/nflverse/weekly_rosters/season={year}").glob("*.parquet"))
    r = pd.concat(pd.read_parquet(f, columns=["gsis_id", "position"]) for f in files).dropna()
    most = (
        r.value_counts()
        .reset_index()
        .sort_values("count", ascending=False)
        .drop_duplicates("gsis_id")
    )
    qbs = set(most[most.position == "QB"].gsis_id)
    p["qbrun"] = (
        (p.play_type == "run")
        & p.rusher_player_id.isin(qbs)
        & (p.qb_scramble.fillna(0) == 0)
        & (p.qb_dropback.fillna(0) == 0)
    )
    p["sneak"] = (
        p.qbrun & (p.ydstogo <= 1) & ((p.run_location == "middle") | (p.run_gap == "guard"))
    )
    return p


d = pd.concat(load(y) for y in YEARS)

# ---- H398
x = d[~d.sneak]
spread = {}
for name, part in (
    ("1-20", x[x.yardline_100 <= 20]),
    ("21+", x[x.yardline_100 > 20]),
    ("1-5", x[x.yardline_100 <= 5]),
    ("6-20", x[x.yardline_100.between(6, 20)]),
):
    g = part.groupby(["season", "team"]).qbrun.agg(["mean", "size"])
    seen = g.groupby("season")["mean"].var(ddof=1).mean()
    chance = (g["mean"] * (1 - g["mean"]) / (g["size"] - 1)).mean()
    spread[name] = np.sqrt(max(seen - chance, 0))
    say(f"H398 {name}: spread {100 * spread[name]:.2f} points over {len(g)} team-seasons")
say(
    f"H398 deciding number, inside 20 minus elsewhere: {100 * (spread['1-20'] - spread['21+']):+.2f} points ({spread['1-20'] / spread['21+']:.2f} times)"
)

# ---- H396: the movers it had, and what a correlation on that many can see
t = d[
    (d.pass_attempt == 1)
    & (d.sack.fillna(0) == 0)
    & d.passer.notna()
    & d.air_yards.notna()
    & d.time_to_throw.notna()
].copy()
t["long"] = t.time_to_throw >= t.groupby("season").time_to_throw.transform(
    lambda s: s.quantile(0.7, interpolation="nearest")
)
cell = t[t.long].groupby(["passer", "season", "team"]).size().rename("n").reset_index()
main = cell.sort_values(["passer", "season", "n"], ascending=[True, True, False]).drop_duplicates(
    ["passer", "season"]
)
total = cell.groupby(["passer", "season"]).n.sum()
movers, who = 0, set()
for q, s in total[total >= 30].index:
    earlier = [k for k in total[total >= 30].loc[q].index if k < s]
    if not earlier:
        continue
    team = main[(main.passer == q) & (main.season == s)].team.iloc[0]
    if team == main[(main.passer == q) & (main.season == max(earlier))].team.iloc[0]:
        continue
    mine = cell[cell.passer == q]
    before = mine[mine.season.between(s - 3, s - 1) & (mine.team != team)].n.sum()
    after = mine[(mine.season == s) & (mine.team == team)].n.sum()
    if before >= 30 and after >= 30:
        movers += 1
        who.add(q)
for r in (0.15, 0.25, 0.35):
    power = norm.cdf(np.arctanh(r) * np.sqrt(movers - 3) - norm.ppf(0.95))
    say(
        f"H396: {movers} movers, {len(who)} quarterbacks; a link of {r:+.2f} seen about {100 * power:.0f}% of the time (formula)"
    )

# ---- H397 and I1545: rows like theirs (without the caller-history filter's ask), and what a slope on that many can see
staff = pd.read_parquet(DATA / "interim/coordinators/coordinators.parquet")
staff = staff[staff.season <= 2024].assign(
    team=lambda f: f.team.replace(OLD_CODES), caller=lambda f: f.oc_open.fillna(f.hc_open)
)
pbp = []
for year in YEARS:
    p = pd.read_parquet(DATA / f"raw/nflverse/pbp/season={year}/play_by_play_{year}.parquet",
                        columns=["season_type", "posteam", "qb_dropback", "passer_id", "epa", "two_point_attempt"])  # fmt: skip
    p = p[
        (p.season_type == "REG")
        & (p.qb_dropback == 1)
        & (p.two_point_attempt.fillna(0) == 0)
        & p.passer_id.notna()
        & p.epa.notna()
    ]
    p = p.assign(season=year, team=p.posteam.replace(OLD_CODES), v=p.epa - p.epa.mean())
    pbp.append(p)
db = pd.concat(pbp)
qs = db.groupby(["passer_id", "season", "team"]).v.agg(["size", "mean"]).reset_index()
top = qs.sort_values(
    ["passer_id", "season", "size"], ascending=[True, True, False]
).drop_duplicates(["passer_id", "season"])
top = top.merge(staff[["team", "season", "caller"]], on=["team", "season"], how="left")
rows = []
for r in top[(top["size"] >= 150) & (top.season >= 2017)].itertuples():
    earlier = top[(top.passer_id == r.passer_id) & (top.season < r.season)].sort_values("season")
    if not len(earlier):
        continue
    last = earlier.iloc[-1]
    window = qs[(qs.passer_id == r.passer_id) & qs.season.between(r.season - 3, r.season - 1)]
    called = staff[(staff.caller == r.caller) & (staff.season < r.season) & (staff.season >= 2016)]
    if (
        (r.team, r.caller) == (last.team, last.caller)
        or window["size"].sum() < 150
        or not len(called)
    ):
        continue
    rows.append(
        (
            r.season,
            r.passer_id,
            r.mean,
            (window["size"] * window["mean"]).sum() / (window["size"].sum() + 200),
        )
    )
f = pd.DataFrame(rows, columns=["season", "q", "y", "prior"])
X = np.column_stack([np.ones(len(f)), f.prior])
res = f.y - X @ np.linalg.lstsq(X, f.y, rcond=None)[0]
se = res.std(ddof=2) / np.sqrt(len(f))
say(
    f"H397: about {len(f)} rows, {f.q.nunique()} quarterbacks; leftover spread {res.std():.3f} points a dropback; one standard error of a slope {se:.4f}"
)
for b in (0.01, 0.02, 0.03):
    say(
        f"H397: {b:+.3f} a standard deviation of fit seen about {100 * norm.cdf(b / se - norm.ppf(0.95)):.0f}% of the time (formula)"
    )
# ---- I1545: three made-up skills that explain 0.4% (and 8%) walk-forward, against no skills; counts only "error fell", which
# is easier than the rule (interval above zero and 19 copies), so it is a ceiling on how often the rule could pass
rng = np.random.default_rng(1545)
for size in (0.004, 0.08):
    fell, gains = 0, []
    for _ in range(2000):
        S = rng.standard_normal((len(f), 3))
        s = S.sum(1) / np.sqrt(3)
        y = X @ np.linalg.lstsq(X, f.y, rcond=None)[0] + res.std() * (
            np.sqrt(1 - size) * rng.standard_normal(len(f)) + np.sqrt(size) * s
        )
        e = np.zeros(2)
        for year in range(2019, 2025):
            tr, te = (f.season < year).to_numpy(), (f.season == year).to_numpy()
            for k, A in enumerate((X, np.column_stack([X, S]))):
                b = np.linalg.lstsq(A[tr], y[tr], rcond=None)[0]
                e[k] += ((A[te] @ b - y[te]) ** 2).sum()
        fell += e[1] < e[0]
        gains.append(1 - e[1] / e[0])
    say(
        f"I1545: {100 * size:.1f}% planted: error fell {100 * fell / 2000:.0f}% of the time, mean gain {100 * np.mean(gains):+.1f}%"
    )
(HERE / "rebuild.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
