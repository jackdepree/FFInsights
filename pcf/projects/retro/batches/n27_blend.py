# ruff: noqa: E501, I001
"""N27 part A, item 1: opportunity-quality's rest-of-season forecast as the blend (I553, I965), from
the package's own class. Walks the saved features, checks it against version 1 and N25's record, and
writes the version 2 history under this checkout's data (never the main one). Bets: N27_A_bets.md.

    PYTHONPATH=src <python> projects/retro/batches/n27_blend.py
"""
import uuid

from n24_g2_common import Out, boot_gain, fmt, c, pl, np

from pcf.data.gateway import Gateway, TableSource, history_run
from pcf.config import get_config
from pcf.experts.opportunity_quality import downstream as D
from pcf.experts.opportunity_quality import horizons as H
from pcf.validation import backtest
from pcf.validation.scores import row_losses

out = Out("n27_blend")
KEYS = D.KEYS
LAST = 2024
QS = ("q10", "q50", "q90")
before = c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST
gw = Gateway(TableSource(seasons=list(range(2012, LAST + 1))))
expert = H.HORIZONS["eff_rest"]()
feats = pl.scan_parquet(D.saved_dir("eff_rest") / "features.parquet").filter(before).collect()
outs = pl.scan_parquet(D.saved_dir("eff_rest") / "targets.parquet").filter(before).collect()
every = backtest.steps(gw.calendar, expert.cadence, range(2013, LAST + 1), expert.run)
season_of = {s.index: s.season for s in every}
test = [s.index for s in every if s.season >= 2015]
pred = backtest.walk(expert, feats, outs, every, test, "season", backtest.HALF_LIFE)
run_id = uuid.uuid4().hex
new = backtest.standard(expert, pred, run_id=run_id).join(outs.select(*KEYS, "y"), on=KEYS, how="left")
new = row_losses(new, expert.kind).with_columns(season=c("step").replace_strict(season_of))

v1_run = history_run("opportunity-quality/eff_rest", 1)
v1 = pl.read_parquet(get_config().zone("outputs") / "opportunity-quality" / "eff_rest" / v1_run / "history.parquet")
v1 = v1.join(outs.select(*KEYS, "y"), on=KEYS, how="left").join(new.select(*KEYS, "step", "season"), on=KEYS, how="inner")
v1 = row_losses(v1, expert.kind)
j = new.join(v1.select(*KEYS, old="loss", old_mean="mean", old_q10="q10", old_q90="q90"), on=KEYS, how="left")


def cover(d, lo="q10", hi="q90"):
    return float(((d["y"] >= d[lo]) & (d["y"] <= d[hi])).mean())


scored = j.filter(c("season") >= 2016)
out(f"version 2 rows 2016-{LAST}: {scored.height:,} (version 1: {v1.filter(c('season') >= 2016).height:,}; "
    f"without a version 1 row: {scored['old'].null_count()})")
for name, d in (("2016-2024", scored), ("earlier 2015 (version 1 has none)", j.filter(c("season") == 2015))):
    out(f"\n== {name}: {d.height:,} rows, coverage {cover(d):.1%}")
    out("  coverage by season: " + ", ".join(f"{s} {100 * cover(g):.1f}" for (s,), g in d.sort("season").group_by("season", maintain_order=True)))
    out("  coverage by position: " + ", ".join(f"{p} {100 * cover(d.join(feats.select(*KEYS, 'position'), on=KEYS).filter(c('position') == p)):.1f}" for p in ("RB", "WR", "TE")))
    if d["old"].null_count() == 0:
        step, season = d["step"].to_numpy(), d["season"].to_numpy()
        a, b = d["loss"].to_numpy(), d["old"].to_numpy()
        out(f"  range score over version 1: {fmt(boot_gain(a, b, step))}; version 1's coverage {cover(d, 'old_q10', 'old_q90'):.1%}")
        out("  by season: " + ", ".join(f"{s} {100 * (1 - a[season == s].sum() / b[season == s].sum()):+.2f}" for s in sorted(set(season.tolist()))))
        y = d["y"].to_numpy()
        ea, eb = (y - d["mean"].to_numpy()) ** 2, (y - d["old_mean"].to_numpy()) ** 2
        out(f"  reading, the mean's squared error over version 1's: {fmt(boot_gain(ea, eb, step))}")

path = get_config().zone("outputs") / "opportunity-quality" / "eff_rest" / run_id / "history.parquet"
path.parent.mkdir(parents=True, exist_ok=True)
v1_cols = pl.read_parquet_schema(get_config().zone("outputs") / "opportunity-quality" / "eff_rest" / v1_run / "history.parquet")
new.filter(c("season") >= 2016).select(list(v1_cols)).write_parquet(path)
out(f"\nversion 2 history: {path} (run {run_id})")
out.save()
