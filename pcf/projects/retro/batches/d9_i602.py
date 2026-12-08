# ruff: noqa: E501, I001, B026
"""D9, I602: the head coach's man rate plus the secondary's coverage value, on the defense's EPA a
pass allowed over its next 3 games (D9_bets.md).

Run from pcf/:  python projects/retro/batches/d9_i602.py > projects/retro/batches/d9_i602.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d9_common import COPIES, LAST, SEED, Saver, elo_margin, games, job_sums, shuffled, team_games, to_game, wf, wf_gain, with_ratings  # noqa: E402

from pcf.data.gateway import TableSource  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
TESTS = [2020, 2021, 2022, 2023, 2024]
FIRST = 2019

tg = team_games(2016)
# each season's head coach of each team (most games), and his team's man rate over expected
hc = tg.group_by("season", "team", "coach").len().sort(["season", "team", "len", "coach"], descending=[False, False, True, False]).group_by("season", "team", maintain_order=True).first()
man = pl.concat([TableSource(seasons=[s]).part("team_season", "charted").select("team", "def_man_rate_oe").with_columns(season=pl.lit(s, pl.Int32)) for s in range(2018, LAST + 1)])
cm = hc.join(man.with_columns(c("season").cast(hc["season"].dtype)), on=["season", "team"]).select("coach", ran="season", man="def_man_rate_oe").drop_nulls()
# for a game in season s: the coach's latest completed season as a head coach with charting
x = tg.select("game_id", "team", "season", "coach").join(cm, on="coach", how="left").filter(c("ran") < c("season"))
x = x.sort("ran").unique(["game_id", "team"], keep="last").select("game_id", "team", "man")
cov = job_sums(prefix="v_").select("game_id", "team", cover="v_cover")

# target: defense's EPA a pass allowed over this game and its next 2
allowed = tg.select("game_id", "season", "week", team="opponent", e="eff_pass_epa", n="eff_pass_plays").sort("team", "season", "week")
allowed = allowed.with_columns(
    e3=pl.sum_horizontal(c("e").shift(-k).over("team", "season") for k in range(3)),
    n3=pl.sum_horizontal(c("n").shift(-k).over("team", "season") for k in range(3)),
).with_columns(y=c("e3") / c("n3")).select("game_id", "team", "y")

d = with_ratings(tg).select("game_id", "team", "season", "sw", "def_pass").join(allowed, on=["game_id", "team"]).drop_nulls("y")
d = d.join(x, on=["game_id", "team"], how="left").join(cov, on=["game_id", "team"], how="left")
d = d.filter(c("season") >= FIRST).with_columns(has_man=c("man").is_not_null(), man=c("man").fill_null(0.0), cover=c("cover").fill_null(0.0), cl=pl.concat_str(["team", "season"], separator="_")).sort("game_id", "team")
print(f"team-games {d.height}; with a coach's man rate {d['has_man'].mean():.2f}; tests {TESTS}, fit from {FIRST}")
print(f"man rate sd {d['man'].std():.4f}; cover sum sd {d['cover'].std():.4f}; target sd {d['y'].std():.3f} EPA a pass")
save = Saver("d9_i602")
print("\n== Defense's EPA a pass allowed, next 3 games, beside team-efficiency's def_pass (team-seasons resampled)")
real = wf_gain(d, "y", ["def_pass"], ["man", "cover"], FIRST, save, "PASS RULE: man rate and coverage value", tests=TESTS, cluster="cl")
wf_gain(d, "y", ["def_pass"], ["man", "cover"], FIRST, None, "the same, season-weeks resampled", tests=TESTS, cluster="sw")
wf_gain(d, "y", ["def_pass"], ["man"], FIRST, save, "man rate alone", tests=TESTS, cluster="cl")
wf_gain(d, "y", ["def_pass"], ["cover"], FIRST, save, "coverage value alone", tests=TESTS, cluster="cl")
te = d["season"].is_in(TESTS).to_numpy()
yy = d["y"].to_numpy()[te]
a = (yy - wf(d, ["def_pass"], y="y", first_train=FIRST, tests=TESTS)[te]) ** 2
copies = []
for k in range(COPIES):
    s = shuffled(d, ["man", "cover"], ["sw"], SEED + k)
    copies.append(100 * (1 - ((yy - wf(s, ["def_pass", "man", "cover"], y="y", first_train=FIRST, tests=TESTS)[te]) ** 2).sum() / a.sum()))
print(f"  copies' best {max(copies):+.2f}%; the real gain {real[0]:+.2f}% beats {sum(real[0] > v for v in copies)} of {COPIES}")

print("\n== Second outcome: the margin, beside Elo (walk-forward from 2019, season-weeks)")
per = d.select("game_id", "team", "man", "cover")
g = games(2019, LAST).join(elo_margin().select("game_id", "elo"), on="game_id")
gg, feats = to_game(g, per, ["man", "cover"])
gg = gg.sort("game_id")
wf_gain(gg, "margin", ["elo"], feats, FIRST, save, "SECOND: man rate and coverage value beside Elo", tests=TESTS)
save.write()
