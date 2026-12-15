# ruff: noqa: E501, E731
"""expectation-audit, I874 (2026-12-15): the team-game pass rate over expected built on nflverse's `xpass`
(tendencies' neutral_pass_oe, read by schemes-v2, td-expert and stabilization) against the same measure on `pcf_xpass`.
Same neutral plays (tendencies.scrimmage), 2006-2024. Odds written before this ran (IDEAS.md I874, commit 5556025).
Run from pcf/:  uv run python -u projects/expectation-audit/explore/xpass_leftovers.py > projects/expectation-audit/explore/xpass_leftovers.txt
"""

from pcf.core.seal import seal

seal()

import glob

import numpy as np
import polars as pl

from pcf.data.tables.tendencies import PBP_COLUMNS, scrimmage

c = pl.col
T = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/tables/"
SEASONS = range(2006, 2025)


def read(part, cols=None):
    fs = [f for s in SEASONS for f in glob.glob(T + f"{part}/season={s}/*.parquet")]
    return pl.concat([pl.scan_parquet(f).select(cols or pl.all()).collect() for f in fs], how="diagonal_relaxed")


pbp = read("play/pbp").filter(c("season_type") == "REG") if "season_type" in pl.scan_parquet(glob.glob(T + "play/pbp/season=2010/*.parquet")[0]).collect_schema().names() else read("play/pbp")
have = [x for x in PBP_COLUMNS if x in pbp.columns]
missing = [x for x in PBP_COLUMNS if x not in pbp.columns]
print("missing pbp columns:", missing)
plays = scrimmage(pbp.select(have).with_columns(c("season").cast(pl.Int64), c("play_id").cast(pl.Float64)))
pace = read("play/pace", ["game_id", "play_id", "pcf_xpass"]).with_columns(c("play_id").cast(pl.Float64))
n = plays.filter(c("neutral")).join(pace, on=["game_id", "play_id"], how="left")
print("neutral plays", n.height, "with pcf_xpass", n["pcf_xpass"].is_not_null().sum())
n = n.filter(c("pcf_xpass").is_not_null() & c("xpass").is_not_null())
week = pbp.select("game_id", "week").unique().with_columns(c("week").cast(pl.Int64))
g = n.group_by("game_id", "season", team="posteam").agg(nv=(c("pass") - c("xpass")).mean(), pcf=(c("pass") - c("pcf_xpass")).mean(), pr=c("pass").mean(), k=pl.len()).join(week, on="game_id")

print("\n== Team-game: correlation and level gap (nflverse minus PCF, points of pass rate) by season")
by = g.group_by("season").agg(r=pl.corr("nv", "pcf"), gap=(c("nv") - c("pcf")).mean() * 100, sd_nv=c("nv").std() * 100, sd_pcf=c("pcf").std() * 100, games=pl.len()).sort("season")
with pl.Config(tbl_rows=30, float_precision=3):
    print(by)

ts = g.group_by("season", "team").agg(nv=(c("nv") * c("k")).sum() / c("k").sum(), pcf=(c("pcf") * c("k")).sum() / c("k").sum())
ts = ts.with_columns((c(x) - c(x).mean().over("season")).alias(x + "_c") for x in ("nv", "pcf"))
print("\n== Team-season: r raw", round(ts.select(pl.corr("nv", "pcf")).item(), 4), "| r centred by season", round(ts.select(pl.corr("nv_c", "pcf_c")).item(), 4))
nxt = ts.with_columns(season=c("season") - 1).rename({"nv_c": "nv_next", "pcf_c": "pcf_next"}).select("season", "team", "nv_next", "pcf_next")
j = ts.join(nxt, on=["season", "team"])
print("season-to-season repeat (centred): nflverse", round(j.select(pl.corr("nv_c", "nv_next")).item(), 3), "PCF", round(j.select(pl.corr("pcf_c", "pcf_next")).item(), 3))

# A consumer-shaped check: the team's pass rate over expected to date (this season, before the game) forecasting the next game's,
# each version against its own target and against the raw pass rate. Weeks 5+, 2010-2024.
g = g.sort("team", "season", "week").with_columns(
    [((c(x) * c("k")).cum_sum().shift(1).over("team", "season") / c("k").cum_sum().shift(1).over("team", "season")).alias(x + "_td") for x in ("nv", "pcf", "pr")])
e = g.filter((c("week") >= 5) & (c("season") >= 2010)).drop_nulls(["nv_td", "pcf_td", "pr_td"])


def r2(x, y):
    x, y = e[x].to_numpy(), e[y].to_numpy()
    b = np.polyfit(x, y, 1)
    return 1 - np.mean((y - np.polyval(b, x)) ** 2) / np.var(y)


print("\n== Next game, from the season to date (weeks 5+, 2010-2024, n", e.height, ")")
for a, b in (("nv_td", "nv"), ("pcf_td", "pcf"), ("nv_td", "pr"), ("pcf_td", "pr"), ("pr_td", "pr")):
    print(f"  {a:7s} -> {b:4s}: R2 {r2(a, b):.4f}")
rng = np.random.default_rng(1)
gm = e["game_id"].unique().to_numpy()
d = []
for _ in range(1000):
    pick = set(rng.choice(gm, len(gm)))
    sub = e.filter(c("game_id").is_in(list(pick)))
    f = lambda x, y: 1 - np.mean((sub[y].to_numpy() - np.polyval(np.polyfit(sub[x].to_numpy(), sub[y].to_numpy(), 1), sub[x].to_numpy())) ** 2) / np.var(sub[y].to_numpy())
    d.append(f("pcf_td", "pr") - f("nv_td", "pr"))
print("  PCF minus nflverse, forecasting the raw pass rate: R2 difference 90%", np.round(np.percentile(d, [5, 50, 95]), 5))
