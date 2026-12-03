# ruff: noqa: E501
"""dline-run, the sixth look (2026-12-03): the third round. H176 (adjust for the rusher), I440 (adjust for the
schedule), I441 (the front's success to date at the game). Pass rules: BRIEF.md, "The third round" (committed 181e241
before this ran). Discovery only, designed runs 2016-2024; the 2025 vault untouched. The frame (the expected run, the
base, the cuts) is the fourth look's, run here up to its tests.
Run from pcf/ (PCF_DATA_DIR set):  python projects/dline-run/explore/sixth_look.py > projects/dline-run/explore/sixth_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

src_text = open("projects/dline-run/explore/fourth_look.py", encoding="utf-8").read()
ns: dict = {}
exec(compile(src_text[: src_text.rindex(chr(10), 0, src_text.index("== H175: each cut"))], "fourth_look_head", "exec"), ns)
r, BASE, E, c, fmt, gain, loso_fit, lazy, src, in_bin_rate, halves, split_half = (ns[k] for k in ["r", "BASE", "E", "c", "fmt", "gain", "loso_fit", "lazy", "src", "in_bin_rate", "halves", "split_half"])
gm_rows = None

rid = lazy(src.part("play", "pbp")).select("game_id", "play_id", rusher=c("rusher_player_id"))
r = r.join(rid, on=["game_id", "play_id"], how="left")
r = r.with_columns(pl.Series("x_y", loso_fit(r, E, "y"))).with_columns(yoe=c("y") - c("x_y"))
print(f"Runs {r.height:,}; with a rusher id {r['rusher'].is_not_null().mean():.1%}")

print("\n== H176: the rusher's own rating (his yards and success over expected to date, all earlier games, shrunk by 100 carries)")
ru = r.drop_nulls("rusher").group_by("rusher", "game_id", "season", "week").agg(n=pl.len(), sy=c("yoe").sum(), ss=c("soe").sum()).sort("rusher", "season", "week")
ru = ru.with_columns(cn=c("n").cum_sum().shift(1, fill_value=0).over("rusher"), cy=c("sy").cum_sum().shift(1, fill_value=0).over("rusher"), cs=c("ss").cum_sum().shift(1, fill_value=0).over("rusher"))
ru = ru.with_columns(rus_yoe=c("cy") / (c("cn") + 100), rus_soe=c("cs") / (c("cn") + 100), rus_n=c("cn").cast(pl.Float64))
r = r.join(ru.select("rusher", "game_id", "rus_yoe", "rus_soe", "rus_n"), on=["rusher", "game_id"], how="left").with_columns(c("rus_yoe").fill_null(0.0), c("rus_soe").fill_null(0.0), c("rus_n").fill_null(0.0)).sort("game_id", "play_id")
# how a rusher's rating repeats: his success over expected in one season against the next (100+ carries both)
rs = r.drop_nulls("rusher").group_by("rusher", "season").agg(n=pl.len(), s=c("soe").mean(), y=c("yoe").mean()).sort("rusher", "season")
rs = rs.with_columns(ns_=c("s").shift(-1).over("rusher"), ny=c("y").shift(-1).over("rusher"), nn=c("n").shift(-1).over("rusher"), nx=c("season").shift(-1).over("rusher")).filter((c("n") >= 100) & (c("nn") >= 100) & (c("nx") == c("season") + 1))
print(f"  a rusher's rate, season to next season ({rs.height} pairs): success over expected {np.corrcoef(rs['s'], rs['ns_'])[0, 1]:.2f}, yards over expected {np.corrcoef(rs['y'], rs['ny'])[0, 1]:.2f}")
sw = r["sw"].to_numpy()
for y in ["y", "succ"]:
    yv = r[y].to_numpy()
    a = (yv - loso_fit(r, BASE, y)) ** 2
    b = (yv - loso_fit(r, BASE + ["rus_yoe", "rus_soe"], y)) ** 2
    h = halves(a, b, r)
    print(f"  {'yards' if y == 'y' else 'success'} per run: the rusher beside the base {fmt(gain(a, b, sw))} [halves {h[0][0]:+.3f}%, {h[1][0]:+.3f}%]")

# the front's rating, raw and rebuilt from runs less the rusher's rating; and the schedule (I440)
r = r.with_columns(soe_adj=c("soe") - c("rus_soe"))
fg = r.group_by("defteam", "season", "week", "game_id", "posteam").agg(n=pl.len(), s=c("soe").sum(), sa=c("soe_adj").sum(), succ=c("succ").sum(), epa_run=c("epa").mean(), dA_ypc=c("dA_ypc").first(), fru=c("fru").first()).sort("defteam", "season", "week")
og = r.group_by("posteam", "season", "week", "game_id").agg(n=pl.len(), s=c("soe").sum()).sort("posteam", "season", "week")
og = og.with_columns(opp_off=c("s").cum_sum().shift(1, fill_value=0).over("posteam", "season") / (c("n").cum_sum().shift(1, fill_value=0).over("posteam", "season") + 60))
fg = fg.join(og.select("posteam", "game_id", "opp_off"), on=["posteam", "game_id"], how="left").with_columns(c("opp_off").fill_null(0.0))
cum = lambda x: c(x).cum_sum().shift(1, fill_value=0).over("defteam", "season")  # noqa: E731
fg = fg.with_columns(raw=cum("s") / (cum("n") + 60), adj=cum("sa") / (cum("n") + 60), d_succ=(cum("succ") + 60 * 0.403) / (cum("n") + 60),
                     sched=(c("opp_off") * c("n")).cum_sum().shift(1, fill_value=0).over("defteam", "season") / pl.max_horizontal(cum("n"), pl.lit(1)))
fg = fg.with_columns(sadj=c("raw") - c("sched") * cum("n") / (cum("n") + 60)).with_columns(sw=c("season") * 100 + c("week")).sort("game_id", "defteam")
yv, gsw = fg["epa_run"].to_numpy(), fg["sw"].to_numpy()
P = ["dA_ypc", "fru"]
e0 = (yv - loso_fit(fg, P, "epa_run")) ** 2
eraw = (yv - loso_fit(fg, P + ["raw"], "epa_run")) ** 2
eadj = (yv - loso_fit(fg, P + ["adj"], "epa_run")) ** 2
esch = (yv - loso_fit(fg, P + ["sadj"], "epa_run")) ** 2
print(f"\n  at the game ({fg.height:,} team-games; the front's run EPA allowed): the raw front rating (success over expected) beside plain yards a carry and dline-play {fmt(gain(e0, eraw, gsw))}")
print(f"  H176 pays: the rusher-adjusted front rating against the raw {fmt(gain(eraw, eadj, gsw))}")
print(f"  I440: the schedule-adjusted front rating against the raw {fmt(gain(eraw, esch, gsw))}")
for lab, col in [("raw", "raw"), ("rusher-adjusted", "adj"), ("schedule-adjusted", "sadj")]:
    pass
# repeats: per game values
pg = fg.with_columns(v_raw=c("s") / c("n"), v_adj=c("sa") / c("n"))
print(f"  repeats within a season: the front's success over expected {split_half(pg, 'defteam', 'v_raw'):.2f}; less the rusher's rating {split_half(pg, 'defteam', 'v_adj'):.2f}")
# per run, the adjusted front rating beside the base and the rusher
rr = r.join(fg.select("game_id", "defteam", "raw", "adj", "sadj"), on=["game_id", "defteam"]).sort("game_id", "play_id")
for y in ["succ"]:
    yv2 = rr[y].to_numpy()
    b0 = BASE + ["rus_yoe", "rus_soe"]
    a = (yv2 - loso_fit(rr, b0 + ["raw"], y)) ** 2
    b = (yv2 - loso_fit(rr, b0 + ["adj"], y)) ** 2
    s_ = (yv2 - loso_fit(rr, b0 + ["sadj"], y)) ** 2
    print(f"  per run (success, beside the base and the rusher): rusher-adjusted against raw {fmt(gain(a, b, rr['sw'].to_numpy()))}; schedule-adjusted against raw {fmt(gain(a, s_, rr['sw'].to_numpy()))}")

print("\n== I441: the front's overall success allowed to date at the game")
e1 = (yv - loso_fit(fg, P + ["d_succ"], "epa_run")) ** 2
print(f"  beside plain yards a carry and dline-play: {fmt(gain(e0, e1, gsw))}")
for i, cut in [(0, "yards to go"), (3, "the box"), (6, "run direction")]:
    key = f"cut{i}"
    rt = in_bin_rate(r, key, "succ", 60.0)
    wide = rt.pivot(on=key, index=["defteam", "season", "game_id"], values="rate", aggregate_function="first")
    bc = [x for x in wide.columns if x not in ("defteam", "season", "game_id")]
    g2 = fg.join(wide, on=["defteam", "season", "game_id"], how="left").with_columns(*[c(x).fill_null(c(x).mean()) for x in bc]).sort("game_id", "defteam")
    e2 = (g2["epa_run"].to_numpy() - loso_fit(g2, P + ["d_succ", *bc], "epa_run")) ** 2
    e2b = (g2["epa_run"].to_numpy() - loso_fit(g2, P + ["d_succ"], "epa_run")) ** 2
    print(f"  {cut}'s success rates beside the overall success rate: {fmt(gain(e2b, e2, g2['sw'].to_numpy()))}")
