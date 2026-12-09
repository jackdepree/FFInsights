# ruff: noqa: E501, I001
"""D10, I675: touchdown rate is noise, except a big receiver's in the red zone (D10_bets.md). Run from pcf/ with PYTHONPATH=src."""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import DRAWS, Out, c, owners, plays, positions, raw, receivers, season_files, teams_of  # noqa: E402

out = Out("d10_i675")
r = receivers(plays(2009))
teams = teams_of(r)
body = pl.concat([pl.scan_parquet(f).select("season", "gsis_id", "height", "weight") for f in season_files("rosters", 2009)], how="vertical_relaxed").collect()
body = body.drop_nulls("gsis_id").group_by(pid="gsis_id", season="season").agg(h=c("height").max(), w=c("weight").max()).with_columns(c("season").cast(pl.Int32))
s = r.group_by("pid", "season").agg(rz=c("rz").sum(), rz_td=c("rz_td").sum(), targets=c("targets").sum()).filter(c("rz") >= 8)
s = s.join(positions(), on=["pid", "season"], how="left").filter(c("position").is_in(["WR", "TE"])).join(body, on=["pid", "season"], how="left")
s = s.with_columns(big=((c("h") >= 75) | (c("w") >= 215)).fill_null(False))
p = owners.season_pairs(s, ["rz", "rz_td"], "rz", 8, {"tdr": ("rz_td", "rz")}, teams).join(s.select("pid", "season", "big", "position"), on=["pid", "season"])
p = p.with_columns(c("tdr") - c("tdr").mean().over("season"), c("tdr_n") - c("tdr_n").mean().over("season"))  # each season's mean out
out(f"WR/TE with 8+ red-zone targets both seasons, 2009-2024: {p.height} pairs; big {p.filter(c('big')).height}, the rest {p.filter(~c('big')).height}; big share of players {p.filter(c('big'))['pid'].n_unique()} / {p['pid'].n_unique()}")
out(f"mean red-zone targets a season: big {s.filter(c('big'))['rz'].mean():.1f}, rest {s.filter(~c('big'))['rz'].mean():.1f}; touchdown rate: big {s.filter(c('big'))['rz_td'].sum() / s.filter(c('big'))['rz'].sum():.3f}, rest {s.filter(~c('big'))['rz_td'].sum() / s.filter(~c('big'))['rz'].sum():.3f}")


def block(q: pl.DataFrame) -> tuple[float, float, float]:
    lo, hi = owners._boot(q, "tdr", "tdr_n", 0, DRAWS)
    return owners.r(q["tdr"], q["tdr_n"]), lo, hi


def diff_ci(q: pl.DataFrame, seed: int = 0) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    pid = q["pid"].to_numpy()
    u, inv = np.unique(pid, return_inverse=True)
    x, y, b = q["tdr"].to_numpy(), q["tdr_n"].to_numpy(), q["big"].to_numpy()
    d = []
    for _ in range(DRAWS):
        w = np.bincount(rng.integers(0, len(u), len(u)), minlength=len(u))[inv]
        idx = np.repeat(np.arange(len(pid)), w)
        bi = b[idx]
        d.append(owners.r(x[idx][bi], y[idx][bi]) - owners.r(x[idx][~bi], y[idx][~bi]))
    return owners.r(x[b], y[b]) - owners.r(x[~b], y[~b]), float(np.nanquantile(d, 0.05)), float(np.nanquantile(d, 0.95))


rb, rr = block(p.filter(c("big"))), block(p.filter(~c("big")))
out(f"\nbig group: {p.filter(c('big')).height} pairs, r {rb[0]:+.3f} (90% {rb[1]:+.3f} to {rb[2]:+.3f})")
out(f"the rest: {p.filter(~c('big')).height} pairs, r {rr[0]:+.3f} (90% {rr[1]:+.3f} to {rr[2]:+.3f})")
dd = diff_ci(p)
out(f"difference (big minus rest): {dd[0]:+.3f} (90% {dd[1]:+.3f} to {dd[2]:+.3f})")
rows = []
for yr in sorted(p["season"].unique().to_list()):
    a = p.filter(c("season") == yr)
    rows.append({"season": yr, "big_pairs": a.filter(c("big")).height, "rest_pairs": a.filter(~c("big")).height, "big_r": owners.r(a.filter(c("big"))["tdr"], a.filter(c("big"))["tdr_n"]), "rest_r": owners.r(a.filter(~c("big"))["tdr"], a.filter(~c("big"))["tdr_n"])})
t = pl.DataFrame(rows)
t.write_csv(Path(__file__).parent / "d10_i675_seasons.csv")
out(f"season pairs with 8+ in each group: {t.filter((c('big_pairs') >= 8) & (c('rest_pairs') >= 8)).height}; big r above the rest's in {t.filter((c('big_pairs') >= 8) & (c('rest_pairs') >= 8) & (c('big_r') > c('rest_r'))).height}")
out("\n== beside: stayers only")
st = p.filter(~c("moved"))
sb, sr = block(st.filter(c("big"))), block(st.filter(~c("big")))
out(f"big {st.filter(c('big')).height} pairs r {sb[0]:+.3f} ({sb[1]:+.3f} to {sb[2]:+.3f}); rest {st.filter(~c('big')).height} pairs r {sr[0]:+.3f} ({sr[1]:+.3f} to {sr[2]:+.3f})")
out("== beside: the cut at 6'3\" only, and 215 lb only")
for name, col in (("6'3\"+ only", (c("h") >= 75)), ("215 lb+ only", (c("w") >= 215))):
    q = p.join(s.select("pid", "season", "h", "w"), on=["pid", "season"]).with_columns(big=col.fill_null(False))
    x, y = block(q.filter(c("big"))), block(q.filter(~c("big")))
    out(f"{name}: in {q.filter(c('big')).height} r {x[0]:+.3f} ({x[1]:+.3f} to {x[2]:+.3f}); out {q.filter(~c('big')).height} r {y[0]:+.3f} ({y[1]:+.3f} to {y[2]:+.3f})")
ok = rb[0] >= 0.25 and rb[1] > 0 and not (rr[0] >= 0.25 and rr[1] > 0)
out(f"\nPASS RULE (big r 0.25+, interval above 0, the rest not): {'YES' if ok else 'no'}")
out.save()
