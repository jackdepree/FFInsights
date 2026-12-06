# ruff: noqa: E501
"""N13 / I442: dline-play's run rating net of the ball carrier, against v2. dline-play's checks (the target, the
shuffled copies, the earlier seasons, gains per season, no-noise on the rushing board) and team-strength's drop-one.
Pass rules: N13_bets.md (committed 5fd02f4 before this ran). Run from pcf/:  python projects/retro/batches/n13_i442.py"""

from __future__ import annotations

from pcf.core.seal import seal

seal()

import csv  # noqa: E402
import importlib.util  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.data.gateway import TableSource  # noqa: E402
from pcf.experts.dline_play import common as K  # noqa: E402
from pcf.experts.dline_play import data as D  # noqa: E402
from pcf.experts.dline_play import report as R  # noqa: E402
from pcf.experts.dline_play import rusher as RU  # noqa: E402

c = pl.col
LAST = 2024
TEST, EARLIER = tuple(range(2018, 2025)), tuple(range(2008, 2016))
OUTS = get_config().zone("outputs")
V2 = OUTS / "dline-play/in_season/e460feda30aa498c99791d5161e335b4/history.parquet"
LINES: list[str] = []


class Out:
    def __call__(self, *ls):
        for x in ls or ("",):
            print(x, flush=True)
            LINES.append(x)


out = Out()

runs = D.load("runs").join(D.carriers(), on=["game_id", "play_id"], how="left")
g = R.g_all()
net = RU.net_team_games(runs, g, D.FIRST)
g = RU.net_columns(g, net).with_columns(c("prior_sn").fill_null(0.0))
# Net of the carrier the offense has almost no repeatable stuff trait: its pull runs to ~2e11 runs (2007-2010), so
# o_sn is ~1e-12 there and the walk's least squares blows up. Such a column carries nothing: set it to 0.
ko = g.group_by("season").agg(k=c("k_o_sn").first()).sort("season")
out("pull on the offense's net stuff effect, runs, by season: " + ", ".join(f"{a} {b:.3g}" for a, b in ko.iter_rows()))
out("pull on the offense's raw stuff effect, runs, by season: " + ", ".join(f"{a} {b:.3g}" for a, b in g.group_by("season").agg(k=c("k_o_st").first()).sort("season").iter_rows()))
g = g.with_columns(o_sn=pl.when(c("k_o_sn") > 1e6).then(0.0).otherwise(c("o_sn")))
base_g = g.filter(c("season") >= 2008, c("r") > 0, c("d_st").is_not_null(), c("d_sn").is_not_null())
V = {"v2": ["d_st", "prior_st"], "v3": ["d_sn", "prior_sn"]}

out("== front_run_next_game (target fst, weighted by designed runs): v3 against v2")
q = base_g.filter(c("fst").is_not_null())
f = {k: K.walk(q, v, "fst", "r") for k, v in V.items()}
f0 = K.walk(q, [], "fst", "r")
for seasons, tag in ((TEST, "2018-2024"), (EARLIER, "2008-2015")):
    K.compare(out, q, "fst", "r", f["v2"], f["v3"], f"v3 vs v2, {tag}", "front stuffs", f"next game {tag}", seasons)
    for k in V:
        K.compare(out, q, "fst", "r", f0, f[k], f"{k} vs the league average, {tag}", "front stuffs", f"next game {tag}", seasons)
out("", "  shuffled copies and ranges (2018-2024):")
for k, v in V.items():
    K.bar(out, q, [], v, "fst", "r", f"{k}: the front's columns vs the league average", TEST, "front stuffs", "next game bar")

out("", "== the other run quantities")
for lab, y, w, a, b in (
    ("front_run_rest_of_season", "fst_rest", "rr", ["d_st"], ["d_sn"]),
    ("matchup_stuff_next_game (offense's side kept raw)", "st_t", "r", ["o_st", "d_st", "prior_st"], ["o_st", "d_sn", "prior_sn"]),
    ("matchup stuffs, both sides net", "st_t", "r", ["o_st", "d_st", "prior_st"], ["o_sn", "d_sn", "prior_sn"]),
):
    qq = base_g.filter(c(y).is_not_null(), c(w) > 0, c("o_sn").is_not_null(), c("o_st").is_not_null())
    fa, fb = K.walk(qq, a, y, w), K.walk(qq, b, y, w)
    for seasons, tag in ((TEST, "2018-2024"), (EARLIER, "2008-2015")):
        K.compare(out, qq, y, w, fa, fb, f"{lab}: net vs v2, {tag}", lab, tag, seasons)

# next season: the season rating, raw against net (target: next season's raw fst)
s = g.group_by("dft", "season").agg(a=(c("fst") * c("r")).sum(), b=(c("fsn") * c("r")).sum(), r=c("r").sum()).sort("dft", "season")
p = s.join(s.select("dft", season=c("season") - 1, y=c("a") / c("r"), r1="r"), on=["dft", "season"]).filter(c("season") >= 2007)
p = p.with_columns(x_st=c("a") / c("r"), x_sn=c("b") / c("r"), tgt=c("season") + 1).drop("season").rename({"tgt": "season"})
p = p.with_columns(ts_id=c("dft") + c("season").cast(pl.Utf8)).sort("dft", "season")
fa, fb = K.walk(p, ["x_st"], "y", "r1", 60), K.walk(p, ["x_sn"], "y", "r1", 60)
for seasons, tag in ((tuple(range(2019, 2025)), "2019-2024"), (tuple(range(2010, 2019)), "2010-2018")):
    K.compare(out, p, "y", "r1", fa, fb, f"front_run_next_season: net vs raw, {tag}", "next season", tag, seasons)


def split_half(col: str) -> float:
    x = g.filter(c("season") >= 2008, c(col).is_not_null(), c("r") > 0).with_columns(h=c("week") % 2)
    h = x.group_by("dft", "season", "h").agg(v=(c(col) * c("r")).sum() / c("r").sum()).pivot(on="h", index=["dft", "season"], values="v").drop_nulls().sort("dft", "season")
    rr = np.corrcoef(h["0"].to_numpy(), h["1"].to_numpy())[0, 1]
    return 2 * rr / (1 + rr)


ss = p.filter(c("season") >= 2009)
out("", f"  repeats within a season (split halves, stepped up): stuffs raw {split_half('fst'):.3f}, net {split_half('fsn'):.3f}")
out(f"  season to next season: raw {np.corrcoef(ss['x_st'], ss['y'])[0, 1]:.3f}; net to next net "
    f"{np.corrcoef(*[x.to_numpy() for x in s.join(s.select('dft', season=c('season') - 1, b1=c('b') / c('r')), on=['dft', 'season']).filter(c('season') >= 2008).select(c('b') / c('r'), 'b1').get_columns()])[0, 1]:.3f}")

out("", "== side variant (cannot ship): dline-run's form, the front's success over expected to date, net of the carrier")
sr = runs.with_columns(succ=(c("epa") > 0).cast(pl.Float64)).filter(c("epa").is_not_null())
cell = sr.group_by("season", "down", "dist").agg(cell=c("succ").mean())
sr = sr.join(cell.with_columns(season=c("season") + 1), on=["season", "down", "dist"]).with_columns(resid=c("succ") - c("cell"))
sr = sr.join(g.select("game_id", c("team").alias("posteam"), "kickoff"), on=["game_id", "posteam"])
who = RU.as_of_rating(sr, sr.select("game_id", "play_id", "rusher_id", "kickoff"))
sr = sr.join(who.select("game_id", "play_id", "rus"), on=["game_id", "play_id"])
fg = sr.group_by("defteam", "season", "game_id", "kickoff").agg(n=pl.len(), s=c("resid").sum(), sa=(c("resid") - c("rus")).sum()).sort("defteam", "season", "kickoff")
cum = lambda x: c(x).cum_sum().shift(1, fill_value=0).over("defteam", "season")  # noqa: E731
fg = fg.with_columns(sx_raw=cum("s") / (cum("n") + 60), sx_net=cum("sa") / (cum("n") + 60))
qs = q.join(fg.select("game_id", c("defteam").alias("dft"), "sx_raw", "sx_net"), on=["game_id", "dft"], how="left").with_columns(c("sx_raw", "sx_net").fill_null(0.0)).sort("kickoff", "dft")
w2 = {k: K.walk(qs, v, "fst", "r") for k, v in {"v2": V["v2"], "raw": [*V["v2"], "sx_raw"], "net": [*V["v2"], "sx_net"]}.items()}
K.compare(out, qs, "fst", "r", w2["v2"], w2["net"], "v2 + net success vs v2", "side", "next game", TEST)
K.compare(out, qs, "fst", "r", w2["raw"], w2["net"], "net success vs raw success (both beside v2)", "side", "next game", TEST)

out("", "== no-noise: the yardstick's rushing board, next game (19 copies)")
board = Y.load_board("rushing", "next")
rows = board.features.select(*board.keys, "team").join(g.select("game_id", "team", *V["v2"], *V["v3"]), on=["game_id", "team"], how="left")
for k, v in V.items():
    r = Y.score_input(board, rows.select(*board.keys, *v), f"dline-play run {k}", copies=19)
    out(f"- {k}: {100 * r['alone']:+.2f}% ({100 * r['alone_lo']:+.2f}% to {100 * r['alone_hi']:+.2f}%); copies' best {100 * r['copies_max']:+.2f}%; counts {r['counts']}")

out("", "== team-strength's drop-one (bottom-up margin, 2021-2024, leave one season out)")
spec = importlib.util.spec_from_file_location("ts_common", "projects/team-strength/explore/common.py")
TS = importlib.util.module_from_spec(spec)
spec.loader.exec_module(TS)
TS.src = TableSource(seasons=list(range(2016, LAST + 1)))  # filtered at the read
TS.hist = lambda name: pl.scan_parquet(OUTS / TS.RUNS[name] / "history.parquet").filter(c("game_id").str.slice(0, 4) <= str(LAST)).collect()
games = TS.games(2016, LAST)
td, _ = TS.top_down_features(games)
bu, buf = TS.bottom_up_features(td)

# v2's forecast as pinned, and v3's from the same walk the history uses
h = pl.scan_parquet(V2).filter(c("season") <= LAST).collect().filter(c("quantity") == "front_run_next_game").select("game_id", c("defteam").alias("dft"), pinned="mean")
live = g.filter(c("season") >= 2008, c("r") > 0, c("d_st").is_not_null(), c("d_sn").is_not_null())
live = live.with_columns(v2=pl.Series(K.walk(live, V["v2"], "fst", "r")), v3=pl.Series(K.walk(live, V["v3"], "fst", "r")))
chk = live.join(h, on=["game_id", "dft"])
out(f"  reproduction: v2 re-walked against the pinned history, largest gap {np.nanmax(np.abs((chk['v2'] - chk['pinned']).to_numpy())):.2e} over {chk.height:,} rows")
v3 = live.select("game_id", "dft", "v3")
for side, team in (("h", "home_team"), ("a", "away_team")):
    bu = bu.join(v3.rename({"dft": team, "v3": f"{side}_v3"}), on=["game_id", team], how="left")
bu = bu.filter(c("season") >= 2021).drop_nulls([*buf, "h_v3", "a_v3"]).sort("game_id")
y, sw, ssn = bu["margin"].to_numpy(), bu["sw"].to_numpy(), bu["season"].to_numpy()
nr = [x for x in buf if not x.endswith("_fru")]
se = {k: (y - TS.loso(bu, v)) ** 2 for k, v in {"none": nr, "v2": buf, "v3": [*nr, "h_v3", "a_v3"]}.items()}
rows_ds = []
for lab, a, b in (("v2 against no run part", "none", "v2"), ("v3 against no run part", "none", "v3"), ("v3 against v2", "v2", "v3")):
    per = {int(t): 100 * (1 - se[b][ssn == t].sum() / se[a][ssn == t].sum()) for t in np.unique(ssn)}
    out(f"- {lab} ({bu.height} games): {TS.fmt(TS.gain(se[a], se[b], sw))}; by season " + ", ".join(f"{t} {v:+.2f}%" for t, v in per.items()))
    rows_ds += [{"target": "margin", "horizon": "drop-one", "comparison": lab, "season": t, "gain": round(v / 100, 6)} for t, v in per.items()]

# gains per season (W13)
rows_all = [r for r in K.GAINS] + rows_ds
with open("projects/retro/batches/n13_i442_seasons.csv", "w", encoding="utf-8", newline="") as fh:
    wr = csv.DictWriter(fh, fieldnames=["target", "horizon", "comparison", "season", "gain", "lo", "hi"])
    wr.writeheader()
    wr.writerows(rows_all)
open("projects/retro/batches/n13_i442.txt", "w", encoding="utf-8").write("\n".join(LINES) + "\n")
