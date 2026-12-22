"""N24 group 3, I510a: the lineman-absence column in VOE's offense roster sums, fixed 0.49 slope against a
walk-forward fit, plus the I611-driven kinds (inactive-only, dressed-only). Odds and pass rules: N24_g3_bets.md
(committed first). Same frame as n17_voe.py's I510a section.

Run from pcf/ with PCF_DATA_DIR set: <venv python> projects/retro/batches/n24_g3_voe.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n8b_lib as NL  # noqa: E402
from n17_common import LAST, Out, by_season_diff, data_dir, harness, read_to_last, seasons_txt, versus_txt  # noqa: E402

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe.run import fmt  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
OFF, DEF = ["qb", "back", "receiver"], ["rush", "run_d"]
out = Out("n24_g3_voe")
t0 = time.time()

d = D.load()
p = read_to_last(D.cache_dir() / "outcomes.parquet")
inp = L.Inputs(p, d["on_field"])
ship = L.ship_vals(inp)
S = rct.sums_of(inp.on, {k: ship[k] for k in OFF + DEF})
S = S.with_columns(c("season").cast(pl.Int32))


def gains(s, cols, seasons=rct.TEST, early=True):
    t = rct.gain(inp.tr, s, "offense", cols, seasons=seasons)
    e = rct.gain(inp.tr, s, "offense", cols, seasons=rct.EARLIER, others=True) if early else None
    return t, e


base, base_e = gains(S, OFF)
out(f"== the shipped offense sums (reproduced): {fmt(base)}; earlier seasons {fmt(base_e)}")

f, _, ms = NL.build("offense")
miss = f.group_by("team", "season").agg(a=c("xs").mean()).sort("team", "season")
slopes = {s: float(100 * NL.wfit(f.filter(c("season") < s), ["xs", "xb"], nboot=1)[0][0]) for s in range(2017, LAST + 1)}
out("  I81's slope fit on earlier seasons (points a missing starter): " + ", ".join(f"{s} {v:+.2f}" for s, v in slopes.items()))


def with_col(col: pl.DataFrame, name: str = "abs") -> pl.DataFrame:
    ab = col.select("team", c("season").cast(pl.Int32), side=pl.lit("offense"), **{name: name})
    return S.join(ab, on=["team", "season", "side"], how="left").with_columns(c(name).fill_null(0.0))


def report(label: str, new, new_e, ref, ref_e):
    txt, dd, lo, hi = versus_txt(rct, new, ref)
    etxt, _, _, ehi = ("n/a", 0, 0, 1) if new_e is None else versus_txt(rct, new_e, ref_e)
    by = by_season_diff(new, ref)
    out(f"  {label}: {fmt(new)}; over reference {txt}; harness: {harness(new, ref)}; earlier seasons over reference {etxt}{' REVERSES' if ehi < 0 else ''}")
    out(f"      per season, points: {seasons_txt(by)}")
    out.season(label, by)
    return dd, lo, hi, ehi < 0


out("\n== I510a, the two forms (same data as N17: should reproduce)")
fixed = miss.with_columns(abs=0.49 * c("a"))
walk = miss.filter(c("season") >= 2017).with_columns(abs=c("a") * c("season").replace_strict(slopes, default=0.0, return_dtype=pl.Float64))
res = {}
for lab, col in (("fixed 0.49", fixed), ("walk-forward slope", walk)):
    Sx = with_col(col)
    new, new_e = gains(Sx, [*OFF, "abs"])
    res[lab] = (new, new_e, report(f"I510a {lab}", new, new_e, base, base_e))
    ab = col.select("team", c("season").cast(pl.Int32), side=pl.lit("offense"), abs="abs")
    nulls = []
    for sd in range(20):
        sh = ab.with_columns(abs=c("abs").shuffle(seed=sd).over("season"))
        Sn = S.join(sh, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
        nulls.append(100 * rct.versus(rct.gain(inp.tr, Sn, "offense", [*OFF, "abs"]), base)[0])
    out(f"      20 shuffled copies: mean {np.mean(nulls):+.2f}, best {max(nulls):+.2f}")
    dd, lo, hi, rev = res[lab][2]
    res[lab] = (*res[lab][:2], (dd, lo, hi, rev, max(nulls)))
dd, lo, hi, rev, mx = res["fixed 0.49"][2]
ok = lo > 0 and 100 * dd > mx and not rev
out(f"  VERDICT I510a (fixed form): {'passes' if ok else 'does not pass'}: {100 * dd:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f}); best shuffle {mx:+.2f}; earlier seasons {'reverse' if rev else 'do not reverse'}")
wt, wt_e, _ = res["walk-forward slope"]
ft, ft_e, _ = res["fixed 0.49"]
out("  walk-forward over fixed:")
report("I510a walk-forward over fixed", wt, wt_e, ft, ft_e)

# ---------------------------------------------------------------- kinds (I611's split), 2019+
out(f"\n== readings by kind (game_status starts in 2019: training uses 2019 on, tests 2020-2024) ({time.time() - t0:.0f}s)")
status = pl.scan_parquet(data_dir() / "tables" / "player_game" / "game_status" / "season=*" / "data.parquet").filter(c("season") <= LAST).select("gsis_id", "game_id", "status").collect()
mk = ms.filter(c("season") >= 2019).join(status, on=["gsis_id", "game_id"], how="left").with_columns(kind=pl.when(c("status") == "INA").then(pl.lit("inactive")).when(c("status") == "ACT").then(pl.lit("dressed")).otherwise(pl.lit("other")))
kk = mk.group_by("game_id", "team").agg(xi=(c("kind") == "inactive").sum(), xd=(c("kind") == "dressed").sum())
ff = f.filter(c("season") >= 2019).join(kk, on=["game_id", "team"], how="left").with_columns(c("xi", "xd").fill_null(0))
kinds = ff.group_by("team", "season").agg(ai=c("xi").mean(), ad=c("xd").mean(), aa=c("xs").mean()).sort("team", "season")
S19 = S.filter(c("season") >= 2019)
T = tuple(range(2020, 2025))
b19, _ = gains(S19, OFF, seasons=T, early=False)
out(f"  reference (shipped offense, 2019-on training): {fmt(b19)}")
out("  planted-effect-free readings; each is 0.49 x mean a game, beside the shipped sums")
vals = {}
for lab, colname in (("all absences", "aa"), ("inactive only", "ai"), ("dressed only", "ad")):
    col = kinds.select("team", "season", abs=0.49 * c(colname))
    ab = col.select("team", c("season").cast(pl.Int32), side=pl.lit("offense"), abs="abs")
    Sx = S19.join(ab, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
    new, _ = gains(Sx, [*OFF, "abs"], seasons=T, early=False)
    vals[lab] = report(f"I510a kind: {lab}", new, None, b19, None)
    nulls = []
    for sd in range(20):
        sh = ab.with_columns(abs=c("abs").shuffle(seed=sd).over("season"))
        Sn = S19.join(sh, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
        nulls.append(100 * rct.versus(rct.gain(inp.tr, Sn, "offense", [*OFF, "abs"], seasons=T), b19)[0])
    out(f"      20 shuffled copies: mean {np.mean(nulls):+.2f}, best {max(nulls):+.2f}")
    vals[lab] = (*vals[lab], max(nulls))
dd, lo, hi, _, mx = vals["inactive only"]
out(f"  VERDICT I510a inactive-only (pre-game usable): {'passes' if lo > 0 and 100 * dd > mx else 'does not pass'} ({100 * dd:+.2f}, {100 * lo:+.2f} to {100 * hi:+.2f}; best shuffle {mx:+.2f}). Short window (2020-2024, trained on 2019 on): a reading of what is possible, with no earlier-seasons check")

# ---------------------------------------------------------------- planted effect (W37)
out(f"\n== planted-effect check ({time.time() - t0:.0f}s): the fixed column's own effect planted at 0, 0.5 and 1.0 sd of the target a sd of the column")
Sx = with_col(fixed)
dsx = rct.table(inp.tr, Sx, "offense")
z = (dsx["abs"] - dsx["abs"].mean()) / dsx["abs"].std()
sd_rate = float(dsx["rate"].std())
for planted in (0.0, 0.5, 1.0):
    dsp = dsx.with_columns(rate=c("rate") + planted * sd_rate * z)
    se0, se1, keys, ss = [], [], [], []
    for t in rct.TEST:
        a, b = dsp.filter(c("season") < t), dsp.filter(c("season") == t)
        y = b["rate"].to_numpy()
        se0.append((y - rct._fit_predict("ols", a, b, ["last"])) ** 2)
        se1.append((y - rct._fit_predict("ols", a, b, ["last", *OFF, "abs"])) ** 2)
        se0b = se0[-1]
        keys.append(b["team"].to_numpy()); ss.append(np.full(b.height, t))
    s0, s1, k_, s_ = (np.concatenate(x) for x in (se0, se1, keys, ss))
    # gain of the column over the shipped sums: refit without the column
    se_base = []
    for t in rct.TEST:
        a, b = dsp.filter(c("season") < t), dsp.filter(c("season") == t)
        se_base.append((b["rate"].to_numpy() - rct._fit_predict("ols", a, b, ["last", *OFF])) ** 2)
    sb = np.concatenate(se_base)
    g_new = rct.summarize(s0, s1, k_, s_)
    g_old = rct.summarize(s0, sb, k_, s_)
    dd_, lo_, hi_ = rct.versus(g_new, g_old)
    out(f"  planted {planted:.1f} sd of the target a sd of the column: column over shipped sums {100 * dd_:+.2f} ({100 * lo_:+.2f} to {100 * hi_:+.2f})")
# planted effect for the inactive-only null (2020-2024 window)
ab = kinds.select("team", c("season").cast(pl.Int32), side=pl.lit("offense"), abs=0.49 * c("ai"))
Si = S19.join(ab, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
dsi = rct.table(inp.tr, Si, "offense")
zi = (dsi["abs"] - dsi["abs"].mean()) / dsi["abs"].std()
for planted in (0.0, 0.5, 1.0):
    dsp = dsi.with_columns(rate=c("rate") + planted * float(dsi["rate"].std()) * zi)
    a0, a1, ks, sn = [], [], [], []
    for t in T:
        a, b = dsp.filter(c("season") < t), dsp.filter(c("season") == t)
        y = b["rate"].to_numpy()
        a0.append((y - rct._fit_predict("ols", a, b, ["last", *OFF])) ** 2)
        a1.append((y - rct._fit_predict("ols", a, b, ["last", *OFF, "abs"])) ** 2)
        ks.append(b["team"].to_numpy()); sn.append(np.full(b.height, t))
    s0_, s1_, k_, s_ = (np.concatenate(x) for x in (a0, a1, ks, sn))
    g1, g0 = rct.summarize(s0_, s1_, k_, s_), rct.summarize(s0_, s0_, k_, s_)
    dd_, lo_, hi_ = rct.versus(g1, g0)
    out(f"  inactive-only column, 2020-2024, planted {planted:.1f} sd: over shipped sums {100 * dd_:+.2f} ({100 * lo_:+.2f} to {100 * hi_:+.2f})")
out(f"\ndone ({time.time() - t0:.0f}s)")
out.save()
