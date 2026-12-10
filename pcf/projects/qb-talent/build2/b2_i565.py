# ruff: noqa: E501, I001
"""Build 2, I565: qb-talent's backtest re-walked against the season so far (BUILD2_BETS.md).
Every dropback's EPA is set against its situation cell's league mean over *earlier weeks of its own season*
(shrunk to last season's full-season cell mean with a prior of 50 plays), not the whole season's mean. The
whole walk (rating, rungs 1-3, offsets) then reruns on that cache. Both forecasts are scored on both targets.
Run from pcf/:  python projects/qb-talent/build2/b2_i565.py"""

from pcf.core.seal import seal

seal()

import shutil  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import b2_common as B  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import data as D  # noqa: E402
from pcf.experts.qb_talent import inseason as I  # noqa: E402

c = pl.col
PRIOR = 50.0
out = []
rows_out = []


def say(s=""):
    print(s, flush=True)
    out.append(s)


def so_far_cells(d: pl.DataFrame) -> pl.DataFrame:
    """epa_x re-set against the season-so-far cell mean (earlier weeks only)."""
    sw = d.group_by("season", "cell", "week").agg(S=c("epa").sum(), N=pl.len().cast(pl.Float64)).sort("season", "cell", "week")
    sw = sw.with_columns(Sb=c("S").cum_sum().over("season", "cell") - c("S"), Nb=c("N").cum_sum().over("season", "cell") - c("N"))
    full = d.group_by("season", "cell").agg(m=c("epa").mean()).with_columns(c("season") + 1).rename({"m": "m0"})
    sw = sw.join(full, on=["season", "cell"], how="left").with_columns(c("m0").fill_null(0.0))
    sw = sw.with_columns(mu=(c("Sb") + PRIOR * c("m0")) / (c("Nb") + PRIOR)).select("season", "cell", "week", "mu")
    return d.join(sw, on=["season", "cell", "week"], how="left").with_columns(epa_x=c("epa") - c("mu")).drop("mu")


src_dir = D.cache_dir()
alt = get_config().data_dir / "interim" / "qb_talent_build_i565"
alt.mkdir(parents=True, exist_ok=True)
for f in ("runs", "team_games", "team_runs", "roster"):
    shutil.copy(src_dir / f"{f}.parquet", alt / f"{f}.parquet")
d0 = pl.read_parquet(src_dir / "dropbacks.parquet")
d1 = so_far_cells(d0)
say(f"dropbacks {d0.height}; mean |epa_x pinned - epa_x season-so-far| = {float((d0['epa_x'] - d1['epa_x']).abs().mean()):.4f} EPA a play; mean difference {float((d1['epa_x'] - d0['epa_x']).mean()):+.4f}")
d1.write_parquet(alt / "dropbacks.parquet")
(alt / "qb_games.parquet").unlink(missing_ok=True)

# the pinned walk (this build's cache), then the re-walk (alt cache)
g0 = D.qb_games()
o0 = I.run_all(g0)
D._live_cache = alt
try:
    g1 = D.qb_games()
    o1 = I.run_all(g1)
finally:
    D._live_cache = None
f0, f1 = o0["frame"], o1["frame"]
assert f0.height == f1.height and (f0["game_id"] == f1["game_id"]).all() and (f0["id"] == f1["id"]).all()
season = o0["next"]["season"]
wk = (f0["season"].cast(pl.Utf8) + "_" + f0["week"].cast(pl.Utf8)).to_numpy() if "week" in f0.columns else (f0["game_id"].str.slice(0, 7)).to_numpy()
if "week" not in f0.columns:
    wk = f0.join(g0.select("game_id", "id", "week"), on=["game_id", "id"], how="left").select(s=c("season").cast(pl.Utf8) + "_" + c("week").cast(pl.Utf8))["s"].to_numpy()
TEST, EARLIER = np.isin(season, K.TEST), np.isin(season, K.EARLIER)
x0, x1 = o0["next"], o1["next"]
sc = x0["scored"] & x1["scored"]
w = x0["w"]
say(f"scored games (both walks) {int(sc.sum())}")
for hz in ("next", "rest"):
    a, b = o0[hz], o1[hz]
    say(f"\n== {hz}: the saved forecast (rung 2) re-walked against the season so far")
    d = np.abs(a["r2"] - b["r2"])
    say(f"  |rung 2 pinned - rung 2 re-walked|: median {np.nanmedian(d[sc]):.4f}, 90th pct {np.nanpercentile(d[sc], 90):.4f} EPA a dropback (live-experts round 2 saw a median 0.008 live vs backtest)")
    for tgt_name, y in (("pinned target (whole-season cell means)", a["y"]), ("re-walked target (season-so-far cell means)", b["y"])):
        yf = np.where(sc, y, np.nan)
        ww = a["w"]
        for lab, m in (("test 2016-2024", TEST), ("earlier 2010-2015", EARLIER)):
            gd = B.gain_by(yf[m], ww[m], a["r2"][m], b["r2"][m], wk[m])
            say(f"  re-walked rung 2 over pinned rung 2, scored on the {tgt_name}, {lab}: {B.fmt(gd)}")
            if hz == "next" and lab.startswith("test"):
                ps = K.per_season(yf, ww, a["r2"], b["r2"], season)
                say("      by season: " + K.per_season_txt({k: v_ for k, v_ in ps.items() if k in K.TEST}))
                rows_out += [{"test": f"I565 {tgt_name[:6]}", "season": k, "value": 100 * v_} for k, v_ in ps.items() if k in K.TEST]
say("\n== the ladder's verdicts, pinned against re-walked (each scored on its own target; next game, test seasons)")
for lab, o in (("pinned", o0), ("re-walked", o1)):
    n = o["next"]
    yf = np.where(sc, n["y"], np.nan)
    m = TEST
    g12 = B.gain_by(yf[m], n["w"][m], n["r1"][m], n["r2"][m], wk[m])
    g23 = B.gain_by(yf[m], n["w"][m], n["r2"][m], n["r3"][m], wk[m])
    say(f"  {lab}: rung 2 over rung 1 {B.fmt(g12)}; rung 3 over rung 2 {B.fmt(g23)}")
    avg = float(np.nanmean(np.where(m & sc, n["r2"], np.nan)))
    say(f"      mean forecast {avg:+.4f}; mean target {np.nanmean(yf[m]):+.4f}")
(HERE / "b2_i565.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
pl.DataFrame(rows_out).write_csv(HERE / "b2_i565_seasons.csv")
