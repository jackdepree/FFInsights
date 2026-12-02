# ruff: noqa: E501
"""team-strength, the third look (2026-12-02): H170, known changes and the unit they move. Pass rules: BRIEF.md
(committed 58ff60a before this ran). Discovery only, regular seasons 2016-2024; the 2025 vault untouched.

Each unit's outcome in a game (EPA a play: the offense's passes and runs, the defense's passes and runs allowed) is
forecast from team-efficiency's walk-forward unit ratings (the team's own and the opponent's opposite unit; ridge,
leave-one-season-out). The flags, all known before kickoff:
  - backup:    qb-talent's backup flag (the starter isn't the team's usual QB) -> offensive passing, the CEO: worse.
  - new coach: a head coach new to the team this season, in the team's first 4 games (pregame coaches) -> his
               defense allows more (F380) and, as a side, his offense.
  - OL out:    offensive linemen who started (top 5 by offensive snaps over the team's previous 3 games) listed Out or
               Doubtful on this game's injury report -> offensive rushing, the CEO: worse. The left tackle alone too
               (the depth chart's LT1 in the previous game).
  - DB out:    defensive backs who started (top 4 corners and safeties by defensive snaps over the previous 3 games)
               listed Out or Doubtful -> pass defense, the CEO: allows more (higher EPA a pass allowed).
Real?: each flag's shift of its unit's residual (actual less forecast), 90% interval from resampled season-weeks.
Pays?: the flags (home less away) beside top-down's margin forecast, and beside the market, leave-one-season-out.

Run from pcf/ (PCF_DATA_DIR set):  python projects/team-strength/explore/third_look.py > projects/team-strength/explore/third_look.txt
"""

from __future__ import annotations

import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/team-strength/explore")
from common import SEED, beside_market, c, fmt, gain, games, hist, lazy, loso, src, top_down_features  # noqa: E402

FIRST, LAST = 2016, 2024
g = games(FIRST, LAST)
pb = lazy(src.part("play", "pbp")).filter((c("season_type") == "REG") & c("season").is_between(FIRST, LAST) & c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null())
u = pb.group_by("game_id", team=c("posteam")).agg(o_pass=c("epa").filter(c("pass") == 1).mean(), o_run=c("epa").filter(c("rush") == 1).mean())
d = pb.group_by("game_id", team=c("defteam")).agg(d_pass=c("epa").filter(c("pass") == 1).mean(), d_run=c("epa").filter(c("rush") == 1).mean(), d_all=c("epa").mean())
tg = pl.concat([g.select("game_id", "season", "week", "sw", team=c("home_team"), opp=c("away_team"), coach=c("home_coach")),
                g.select("game_id", "season", "week", "sw", team=c("away_team"), opp=c("home_team"), coach=c("away_coach"))])
tg = tg.join(u, on=["game_id", "team"]).join(d, on=["game_id", "team"])
eff = hist("eff").select("game_id", "team", "off_pass", "off_run", "def_pass", "def_run").unique(["game_id", "team"])
tg = tg.join(eff, on=["game_id", "team"]).join(eff.rename({"team": "opp", "off_pass": "x_off_pass", "off_run": "x_off_run", "def_pass": "x_def_pass", "def_run": "x_def_run"}), on=["game_id", "opp"])
print(f"Team-games {FIRST}-{LAST} with ratings and outcomes: {tg.height:,}")

# ---------------------------------------------------------------- flags
qb = hist("qbv").filter(c("quantity") == "value_points_game").select("game_id", "team", backup=c("backup").cast(pl.Float64)).unique(["game_id", "team"])
tg = tg.join(qb, on=["game_id", "team"], how="left").with_columns(c("backup").fill_null(0.0))
# a new head coach: this season's coach differs from the team's coach in its last game of the season before
allg = games(FIRST - 1, LAST)
co = pl.concat([allg.select("season", "week", team=c("home_team"), coach=c("home_coach")), allg.select("season", "week", team=c("away_team"), coach=c("away_coach"))])
last = co.sort("week").group_by("team", "season").agg(c("coach").last().alias("prev_coach")).with_columns(season=c("season") + 1)
tg = tg.join(last, on=["team", "season"], how="left").sort("team", "season", "week").with_columns(gno=pl.int_range(pl.len()).over("team", "season"))
tg = tg.with_columns(newcoach=((c("coach") != c("prev_coach")) & (c("gno") < 4)).cast(pl.Float64).fill_null(0.0))
# starters out
ro = lazy(src.part("player_game", "roster")).filter(c("season").is_between(FIRST - 1, LAST)).select("gsis_id", "game_id", "season", "week", "team", "position", "depth_chart_position")
sn = lazy(src.part("player_game", "snaps")).filter(c("season").is_between(FIRST - 1, LAST)).select("gsis_id", "game_id", "offense_snaps", "defense_snaps")
ps = ro.join(sn, on=["gsis_id", "game_id"], how="inner")
order = pl.concat([allg.select("game_id", "season", "week", team=c("home_team")), allg.select("game_id", "season", "week", team=c("away_team"))]).sort("team", "season", "week").with_columns(k=pl.int_range(pl.len()).over("team"))
ps = ps.join(order.select("game_id", "team", "k"), on=["game_id", "team"])
inj = lazy(src.part("player_game", "injury")).filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id").unique().with_columns(out=pl.lit(1.0))


def starters_out(pos: list[str], snapcol: str, top: int, name: str) -> pl.DataFrame:
    p = ps.filter(c("position").is_in(pos))
    rows = []
    for kk in range(1, 4):  # the previous 3 games: game k's starters come from games k-1..k-3
        rows.append(p.with_columns(k=c("k") + kk))
    w = pl.concat(rows).group_by("team", "k", "gsis_id").agg(s=c(snapcol).sum())
    w = w.sort(["team", "k", "s", "gsis_id"], descending=[False, False, True, False]).group_by("team", "k", maintain_order=True).head(top)
    w = w.join(order.select("game_id", "team", "k"), on=["team", "k"]).join(inj, on=["gsis_id", "game_id"], how="left")
    return w.group_by("game_id", "team").agg(c("out").fill_null(0.0).sum().alias(name))


ol = starters_out(["T", "G", "C", "OL", "OT", "OG"], "offense_snaps", 5, "ol_out")
db = starters_out(["CB", "S", "FS", "SS", "DB"], "defense_snaps", 4, "db_out")
# the left tackle: the depth chart's LT in the team's previous game
dep = lazy(src.part("player_game", "depth")).filter(c("season").is_between(FIRST - 1, LAST) & (c("position_label") == "LT1")).select("gsis_id", "game_id")
lt = dep.join(ps.select("gsis_id", "game_id", "team", "k"), on=["gsis_id", "game_id"]).group_by("team", "k").agg(c("gsis_id").sort().first()).with_columns(k=c("k") + 1).select("team", "k", "gsis_id")
lt = lt.join(order.select("game_id", "team", "k"), on=["team", "k"]).join(inj, on=["gsis_id", "game_id"], how="left").select("game_id", "team", lt_out=c("out").fill_null(0.0))
tg = tg.join(ol, on=["game_id", "team"], how="left").join(db, on=["game_id", "team"], how="left").join(lt, on=["game_id", "team"], how="left").with_columns(c("ol_out", "db_out", "lt_out").fill_null(0.0))
tg = tg.with_columns(ol_any=(c("ol_out") > 0).cast(pl.Float64), db_any=(c("db_out") > 0).cast(pl.Float64))
for f in ["backup", "newcoach", "ol_any", "lt_out", "db_any"]:
    print(f"  {f:9}: {tg[f].mean():.1%} of team-games")
print(f"  OL starters out per team-game: mean {tg['ol_out'].mean():.2f}; DB starters out: mean {tg['db_out'].mean():.2f}")

# ---------------------------------------------------------------- real?: each flag on its unit's residual
print("\n== Real? Each flag's shift of its unit's residual (EPA a play; actual less the ratings' forecast)")
units = {"o_pass": ["off_pass", "x_def_pass"], "o_run": ["off_run", "x_def_run"], "d_pass": ["def_pass", "x_off_pass"], "d_run": ["def_run", "x_off_run"], "d_all": ["def_pass", "def_run", "x_off_pass", "x_off_run"]}
tg = tg.drop_nulls(["o_pass", "o_run", "d_pass", "d_run"]).sort("game_id", "team")
for unit, feats in units.items():
    tg = tg.with_columns(pl.Series(f"r_{unit}", tg[unit].to_numpy() - loso(tg, feats, y=unit)))
sw = tg["sw"].to_numpy()
rng = np.random.default_rng(SEED)
uu, inv = np.unique(sw, return_inverse=True)
W = rng.multinomial(len(uu), np.full(len(uu), 1 / len(uu)), size=2000)


def shift(flag: str, unit: str) -> tuple[float, float, float]:
    f = tg[flag].to_numpy() > 0
    r = tg[f"r_{unit}"].to_numpy()
    a1, n1 = np.bincount(inv, r * f, minlength=len(uu)), np.bincount(inv, f.astype(float), minlength=len(uu))
    a0, n0 = np.bincount(inv, r * ~f, minlength=len(uu)), np.bincount(inv, (~f).astype(float), minlength=len(uu))
    est = r[f].mean() - r[~f].mean()
    bs = (W @ a1) / (W @ n1) - (W @ a0) / (W @ n0)
    return est, np.quantile(bs, 0.05), np.quantile(bs, 0.95)


tests = [("backup", "o_pass", "worse: lower"), ("newcoach", "d_all", "worse: higher allowed"), ("newcoach", "d_pass", "side"), ("newcoach", "d_run", "side"),
         ("newcoach", "o_pass", "side, his offense"), ("newcoach", "o_run", "side, his offense"), ("ol_any", "o_run", "worse: lower"), ("lt_out", "o_run", "worse: lower"),
         ("ol_any", "o_pass", "side"), ("db_any", "d_pass", "worse: higher allowed"), ("db_any", "d_run", "side")]
for flag, unit, want in tests:
    e = shift(flag, unit)
    print(f"  {flag:9} -> {unit:6} ({want}): {e[0]:+.4f} (90% {e[1]:+.4f} to {e[2]:+.4f}) EPA a play")
print("  Dose: OL starters out 0/1/2+ and DB starters out 0/1/2+ (mean residual of the named unit)")
for col, unit in [("ol_out", "o_run"), ("db_out", "d_pass")]:
    v = tg[col].to_numpy()
    r = tg[f"r_{unit}"].to_numpy()
    print("   " + col + ": " + ", ".join(f"{lab} {r[m].mean():+.4f} (n {m.sum()})" for lab, m in [("0", v == 0), ("1", v == 1), ("2+", v >= 2)]))

# ---------------------------------------------------------------- pays?
print("\n== Pays? The flags beside top-down's margin forecast (home less away), next game's margin")
td, tdf = top_down_features(g)
td = td.with_columns(td=pl.Series(loso(td, tdf)))
fl = tg.select("game_id", "team", "backup", "newcoach", "ol_out", "lt_out", "db_out")
gm = td.join(fl.rename({k: f"h_{k}" for k in ["backup", "newcoach", "ol_out", "lt_out", "db_out"]}).rename({"team": "home_team"}), on=["game_id", "home_team"]).join(
    fl.rename({k: f"a_{k}" for k in ["backup", "newcoach", "ol_out", "lt_out", "db_out"]}).rename({"team": "away_team"}), on=["game_id", "away_team"])
gm = gm.with_columns([(c(f"h_{k}") - c(f"a_{k}")).alias(f"d_{k}") for k in ["backup", "newcoach", "ol_out", "lt_out", "db_out"]]).sort("game_id")
y = gm["margin"].to_numpy()
sw2 = gm["sw"].to_numpy()
base = (y - loso(gm, ["td"], alpha=1e-6)) ** 2
dfl = ["d_backup", "d_newcoach", "d_ol_out", "d_lt_out", "d_db_out"]
for f in dfl + ["all"]:
    cols = dfl if f == "all" else [f]
    print(f"  {f:10}: " + fmt(gain(base, (y - loso(gm, ["td", *cols], alpha=1e-6)) ** 2, sw2)))
gm = gm.with_columns(flags=pl.Series(loso(gm, ["td", *dfl], alpha=1e-6) - loso(gm, ["td"], alpha=1e-6)))
real, cop = beside_market(gm, "flags")
print(f"  beside the market, the flags' part: {fmt(real)}; copies' best {max(cop):+.2f}%, beats {sum(real[0] > x for x in cop)} of 19")
