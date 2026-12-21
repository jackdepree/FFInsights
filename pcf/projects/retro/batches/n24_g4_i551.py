"""N24 g4, I551 (built on N3b I139): read the COVID reserve codes right in availability's chains.

R62 (2020 opt-outs) is taken off the health record and out of the rows. R59 (Reserve/COVID-19)
is read as listed and Out that week (a short illness), not as injured reserve; the game still
counts as a health absence. No package change: the record builder and this week's reader are
wrapped here. Features are rebuilt for 2020-2024 only (no earlier row can hold either code);
2016-2019 come from the saved history. The old walks are the saved ones.

Run from pcf/: PYTHONPATH=src <venv python> projects/retro/batches/n24_g4_i551.py
"""

from pcf.core.seal import seal

seal()

import polars as pl
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from n3b_common import HERE, boot_gain, fmt

from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.availability import checks as K
from pcf.experts.availability import experts as X
from pcf.experts.availability import features as F
from pcf.experts.availability import targets as T
from pcf.experts.availability.common import INPUTS
from pcf.validation import backtest, scores

c = pl.col
LAST = 2024
KEYS = ["gsis_id", "game_id"]
CODES = ("R59", "R62")
open_ = c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST
orig_timeline, orig_week = F.timeline, F._this_week


def codes(view, seasons):
    rw = view.table("roster_week", seasons=list(seasons))
    return rw.filter(c("status_code").is_in(list(CODES)) & c("reserve")).select(*KEYS, code="status_code")


def relabel(rows, covid, extra):
    out = rows.join(covid, on=KEYS, how="left", maintain_order="left").filter(
        c("code").fill_null("") != "R62")
    is59 = c("code").fill_null("") == "R59"
    return out.with_columns(
        reserve=c("reserve") & ~is59,
        listed=c("listed") | is59,
        status=pl.when(is59).then(3).otherwise(c("status")).cast(rows.schema["status"]),
        state=pl.when(is59).then(pl.lit("o")).otherwise(c("state")),
        **extra,
    ).drop("code")


def timeline(view, season, sched):
    out = relabel(orig_timeline(view, season, sched), codes(view, range(2020, season + 1)) if season >= 2020 else codes(view, [season]), {})
    return out.sort("gsis_id", "season", "week")


def this_week(view, games, sched):
    return relabel(orig_week(view, games, sched), codes(view, games["season"].unique().to_list()), {})


F.timeline, F._this_week, T.timeline = timeline, this_week, timeline

gw = Gateway(TableSource(seasons=list(range(2012, LAST + 1))))
every = backtest.steps(gw.calendar, "in_season", range(2016, LAST + 1), "saturday")
cache = K.cache_dir() / "n3b_i139_features.parquet"
if cache.exists():
    new = pl.read_parquet(cache)
else:
    new = backtest.feature_history(X.RestTable(), gw, [s for s in every if s.season >= 2020])
    new.write_parquet(cache)
view = gw.view(END_OF_TIME, "in_season", INPUTS)


import numpy as np

ROWS = []
out_lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    out_lines.append(s)
    print(s, flush=True)


family = "rest"
saved = pl.scan_parquet(K.cache_dir() / family / "features.parquet").filter(open_).collect()
early = saved.filter(c("step_season") < 2020)
feats = pl.concat([early, new.select(early.columns)], how="vertical_relaxed").with_columns(n_window=c("left"))
targets = T.window_absent(view, None).filter(open_)
expert = X.VARIANTS["rest_chain"]()
test = [s.index for s in every if s.season >= 2020]
pred = backtest.walk(expert, feats, targets, every, test, "season", backtest.HALF_LIFE)
hist = backtest.standard(expert, pred).join(targets.select(*KEYS, "y"), on=KEYS, how="left")
hist = scores.row_losses(hist, expert.kind).filter(c("y").is_not_null())
old = pl.scan_parquet(K.cache_dir() / "hist_rest_chain.parquet").filter(open_).collect().filter(c("y").is_not_null())
hist = hist.join(feats.select(*KEYS, "state"), on=KEYS, how="left").with_columns(season=c("game_id").str.slice(0, 4).cast(pl.Int32))
say(f"rest chain: new walk {hist.height:,} rows 2020-2024; old saved rows {old.height:,}")

Q = ["mean", "q10", "q50", "q90"]
# the new chain's series over all seasons: 2016-2019 are the old rows (unchanged by I139)
series = pl.concat([old.filter(c("season") < 2020).select(*KEYS, "season", "step", "y", *Q), hist.select(*KEYS, "season", "step", "y", *Q)])
state_all = pl.concat([saved.filter(c("step_season") < 2020).select(*KEYS, "state"), feats.filter(c("step_season") >= 2020).select(*KEYS, "state")]).unique(KEYS)
series = series.join(state_all, on=KEYS, how="left")


def recal(df, mode="ratio", by_state=False, plant=1.0, rnd=False):
    """Walk-forward: season t's rows are rescaled by what seasons < t (windows ended) show. `plant` multiplies the forecasts first."""
    df = df.with_columns(c(q) * plant for q in Q)
    res = []
    for t in sorted(df["season"].unique().to_list()):
        tr, te = df.filter(c("season") < t), df.filter(c("season") == t)
        if tr.is_empty():
            continue
        if by_state:
            g = tr.group_by("state").agg(r=c("y").sum() / c("mean").sum(), d=(c("y") - c("mean")).mean(), n=pl.len())
            allr, alld = tr["y"].sum() / tr["mean"].sum(), float((tr["y"] - tr["mean"]).mean())
            g = g.with_columns(r=pl.when(c("n") >= 500).then(c("r")).otherwise(allr), d=pl.when(c("n") >= 500).then(c("d")).otherwise(alld))
            te = te.join(g.select("state", "r", "d"), on="state", how="left").with_columns(c("r").fill_null(allr), c("d").fill_null(alld))
        else:
            te = te.with_columns(r=pl.lit(float(tr["y"].sum() / tr["mean"].sum())), d=pl.lit(float((tr["y"] - tr["mean"]).mean())))
        if mode == "ratio":
            te = te.with_columns((c(q) * c("r")).alias(q) for q in Q)
        else:
            te = te.with_columns((c(q) + c("d")).alias(q) for q in Q)
        if rnd:  # whole games, like the shipped quantiles (the pinball's best answer for a count is a whole number)
            te = te.with_columns(c(q).round(0) for q in ("q10", "q50", "q90"))
        res.append(te)
    return pl.concat(res)


def loss(df):
    return df.with_columns(loss=scores.mean_pinball(), se=(c("y") - c("mean")) ** 2)


say("\n== the ratios the walk would use (outcomes over forecast mean, seasons before t)")
ser = series.sort("season")
for t in range(2017, LAST + 1):
    tr = ser.filter(c("season") < t)
    if tr.is_empty():
        continue
    say(f"  {t}: ratio {tr['y'].sum() / tr['mean'].sum():.3f} (shift {float((tr['y'] - tr['mean']).mean()):+.3f} games)")
by_year = ser.group_by("season").agg(r=c("y").sum() / c("mean").sum()).sort("season")
say("  each season's own ratio: " + ", ".join(f"{s} {r:.3f}" for s, r in by_year.iter_rows()))

oldj = old.select(*KEYS, "step", ol="loss", om="mean", oy="y")
forms = {"ratio (primary)": dict(mode="ratio"), "ratio by state (reading)": dict(mode="ratio", by_state=True), "shift (reading)": dict(mode="shift"),
         "ratio, rounded to whole games (ADDED AFTER THE RESULT)": dict(mode="ratio", rnd=True),
         "ratio by state, rounded (ADDED AFTER THE RESULT)": dict(mode="ratio", by_state=True, rnd=True)}
unrecal = loss(hist)
results = {}
for lab, kw in forms.items():
    rc = loss(recal(series, **kw)).filter(c("season") >= 2020)
    j = rc.join(oldj.drop("step"), on=KEYS, how="inner").join(unrecal.select(*KEYS, ul="loss", um="mean"), on=KEYS, how="left")
    for per, f in (("2020-2021", j.filter(c("season") <= 2021)), ("2022-2024", j.filter(c("season") >= 2022))):
        g_old = boot_gain(f["loss"].to_numpy(), f["ol"].to_numpy(), f["step"].to_numpy())
        g_un = boot_gain(f["loss"].to_numpy(), f["ul"].to_numpy(), f["step"].to_numpy())
        se_old = boot_gain(f["se"].to_numpy(), ((f["oy"] - f["om"]) ** 2).to_numpy(), f["step"].to_numpy())
        g_cov = boot_gain(f["ul"].to_numpy(), f["ol"].to_numpy(), f["step"].to_numpy())
        say(f"  {lab}, {per}: range score vs shipped {fmt(g_old)}; vs the unrecalibrated COVID fix {fmt(g_un)}; (the unrecalibrated fix vs shipped {fmt(g_cov)}); squared error vs shipped {fmt(se_old)}; {f.height:,} rows")
        results[(lab, per)] = (g_old, g_un, g_cov)
    for s in range(2020, LAST + 1):
        f = j.filter(c("season") == s)
        ROWS.append({"form": lab, "season": s, "rows": f.height, "gain_vs_shipped_pct": 100 * (1 - f["loss"].sum() / f["ol"].sum()), "gain_vs_unrecal_pct": 100 * (1 - f["loss"].sum() / f["ul"].sum())})
    if lab.startswith("ratio (primary)"):
        say("   by season vs shipped: " + ", ".join(f"{r['season']}:{r['gain_vs_shipped_pct']:+.2f}" for r in ROWS[-5:]))

p = results[("ratio (primary)", "2022-2024")]
e = results[("ratio (primary)", "2020-2021")]
ok = p[0][1] > 0 and p[1][1] > 0 and e[0][1] > 0
say(f"  VERDICT I551: {'passes' if ok else 'does not pass'} (2022-2024 vs shipped interval above 0: {p[0][1] > 0}; vs unrecalibrated above 0: {p[1][1] > 0}; 2020-2021 vs shipped above 0: {e[0][1] > 0})")

say("\n== planted check: the new chain's forecasts multiplied by 0.85 in every season (a known 15% under-forecast)")
base_l = loss(recal(series, plant=1.0)).filter(c("season") >= 2020)
pl_l = loss(recal(series, plant=0.85)).filter(c("season") >= 2020)
raw_pl = loss(series.with_columns(c(q) * 0.85 for q in Q)).filter(c("season") >= 2020)
raw_un = loss(series).filter(c("season") >= 2020)
say(f"  mean loss 2020-2024: unplanted unrecalibrated {raw_un['loss'].mean():.4f}; unplanted recalibrated {base_l['loss'].mean():.4f}; planted unrecalibrated {raw_pl['loss'].mean():.4f}; planted recalibrated {pl_l['loss'].mean():.4f}")
dmg = raw_pl["loss"].mean() - raw_un["loss"].mean()
rec = raw_pl["loss"].mean() - pl_l["loss"].mean()
say(f"  the plant's damage {dmg:+.4f}; recalibration recovers {rec:+.4f} ({100 * rec / dmg:.0f}% of it) (the bet: within 1/5, i.e. at least 80% recovered, against the unplanted chain's own loss {base_l['loss'].mean():.4f})")
for lab, kw in (("rounded form", dict(rnd=True)),):
    a = loss(recal(series, plant=0.85, **kw)).filter(c("season") >= 2020)["loss"].mean()
    b = loss(recal(series, plant=1.0, **kw)).filter(c("season") >= 2020)["loss"].mean()
    r85 = loss(series.with_columns(c(q) * 0.85 for q in Q).with_columns(c(q).round(0) for q in ("q10", "q50", "q90"))).filter(c("season") >= 2020)["loss"].mean()
    say(f"  {lab} (planted forecasts also rounded to whole games): planted unrecalibrated {r85:.4f}; planted then recalibrated {a:.4f}; unplanted recalibrated {b:.4f}; unplanted unrecalibrated {raw_un['loss'].mean():.4f}")
pl.DataFrame(ROWS).write_csv(HERE / "n24_g4_i551_seasons.csv")
(HERE / "n24_g4_i551.txt").write_text("\n".join(out_lines) + "\n", encoding="utf-8")
