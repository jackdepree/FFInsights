"""N3b, I139: read the COVID reserve codes right in availability's chains.

R62 (2020 opt-outs) is taken off the health record and out of the rows. R59 (Reserve/COVID-19)
is read as listed and Out that week (a short illness), not as injured reserve; the game still
counts as a health absence. No package change: the record builder and this week's reader are
wrapped here. Features are rebuilt for 2020-2024 only (no earlier row can hold either code);
2016-2019 come from the saved history. The old walks are the saved ones.

Run from pcf/: python projects/retro/batches/n3b_i139.py > projects/retro/batches/n3b_i139.txt
"""

from pcf.core.seal import seal

seal()

import polars as pl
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

rows = []
for family, n in (("next3", 3), ("rest", None)):
    saved = pl.scan_parquet(K.cache_dir() / family / "features.parquet").filter(open_).collect()
    early = saved.filter(c("step_season") < 2020)
    feats = pl.concat([early, new.select(early.columns)], how="vertical_relaxed")
    n_window = c("left") if n is None else pl.min_horizontal(c("left"), pl.lit(float(n)))
    feats = feats.with_columns(n_window=n_window)
    targets = T.window_absent(view, n).filter(open_)
    old_t = pl.scan_parquet(K.cache_dir() / family / "targets.parquet").filter(open_).collect()
    both = old_t.join(targets, on=KEYS, how="inner", suffix="_new")
    print(f"{family}: rows old {saved.height:,}, new {feats.height:,}; outcomes that differ on shared rows: {both.filter(c('y') != c('y_new')).height}")
    expert = X.VARIANTS[f"{family}_chain"]()
    test = [s.index for s in every if s.season >= 2020]
    pred = backtest.walk(expert, feats, targets, every, test, "season", backtest.HALF_LIFE)
    hist = backtest.standard(expert, pred).join(targets.select(*KEYS, "y"), on=KEYS, how="left")
    hist = scores.row_losses(hist, expert.kind).filter(c("y").is_not_null())
    old = pl.scan_parquet(K.cache_dir() / f"hist_{family}_chain.parquet").filter(open_).collect()
    old = old.filter(c("y").is_not_null())
    j = old.select(*KEYS, "season", "step", ol="loss", om="mean", oy="y").join(
        hist.select(*KEYS, nl="loss", nm="mean", ny="y"), on=KEYS, how="inner")
    flags = pl.concat([saved.select(*KEYS, os="state"), ], how="vertical")
    j = j.join(flags, on=KEYS, how="left").join(feats.select(*KEYS, ns="state"), on=KEYS, how="left")
    # old rows of 2017-2019 cannot change; they enter the whole-backtest figure unchanged
    base = old.filter(c("season") < 2020)
    for label, f in (("2020-2021", j.filter(c("season") <= 2021)), ("2022-2024", j.filter(c("season") >= 2022)),
                     ("2020-2021, rows whose state changed", j.filter((c("season") <= 2021) & (c("os") != c("ns"))))):
        if not f.height:
            continue
        g = boot_gain(f["nl"].to_numpy(), f["ol"].to_numpy(), f["step"].to_numpy())
        se = boot_gain((f["ny"] - f["nm"]).to_numpy() ** 2, (f["oy"] - f["om"]).to_numpy() ** 2, f["step"].to_numpy())
        print(f"  {family} {label}: range score {fmt(g)}; squared error {fmt(se)}; {f.height:,} rows; mean forecast old {f['om'].mean():.3f}, new {f['nm'].mean():.3f}, actual {f['ny'].mean():.3f}")
    whole = 100 * (1 - (j["nl"].sum() + base["loss"].sum()) / (j["ol"].sum() + base["loss"].sum()))
    print(f"  {family} whole backtest 2017-2024: range score {whole:+.3f}%")
    for s in range(2020, LAST + 1):
        f = j.filter(c("season") == s)
        rows.append({"family": family, "season": s, "rows": f.height, "range_score_gain_pct": 100 * (1 - f["nl"].sum() / f["ol"].sum())})
    print("   by season: " + ", ".join(f"{r['season']}:{r['range_score_gain_pct']:+.2f}" for r in rows[-5:]))
pl.DataFrame(rows).write_csv(HERE / "n3b_i139_seasons.csv")
