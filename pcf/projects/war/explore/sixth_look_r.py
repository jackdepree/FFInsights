# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's sixth look, R (2026-12-14): matchup opponents (H248, the CEO 40%). Each play's EPA adjusted by the
opposing unit's quality on the field (on-field defenders' VOE values that season: coverage = DBs, front = DL
and LB, whole = all 11), slopes fit on earlier seasons (2016 on itself). Pass rule committed in 90b107d.
Run from pcf/:  python -u projects/war/explore/sixth_look_r.py > projects/war/explore/sixth_look_r.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl

from common import RAW, c, ci, load, out, voe_values

rng = np.random.default_rng(20261215)
pbp, plays, on = load()
X_ = pl.concat([pl.scan_parquet(x).select("game_id", c("play_id").cast(pl.Int64), "qb_dropback", "passer_player_id", "receiver_player_id", "sack").collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"pbp/season={s}/*.parquet")], how="vertical_relaxed")
P = plays.select("row", "game_id", "play_id", "season", "epa").join(X_, on=["game_id", "play_id"], how="left")
V = voe_values(on).with_columns(rate=c("own") / c("plays")).select("pid", "season", "side", "rate")
d = on.filter(c("side") == "d").join(V, on=["pid", "season", "side"], how="left").with_columns(c("rate").fill_null(c("rate").quantile(0.25).over("season")))
Q = d.group_by("row").agg(cov=c("rate").filter(c("grp") == "DB").mean(), front=c("rate").filter(c("grp").is_in(["DL", "LB"])).mean(), whole=c("rate").mean())
P = P.join(Q, on="row", how="left").with_columns([c(k).fill_null(c(k).mean()) for k in ("cov", "front", "whole")])


def adjust(D, q):
    """EPA minus slope x (quality - season mean), the slope from earlier seasons (2016 on itself)."""
    D = D.with_columns(qc=c(q) - c(q).mean().over("season"))
    sl = {}
    for s in range(2016, 2025):
        t = D.filter((c("season") < s) if s > 2016 else (c("season") == 2016))
        x, y = t["qc"].to_numpy(), t["epa"].to_numpy(); sl[s] = np.cov(x, y)[0, 1] / np.var(x)
    return D.with_columns(**{f"a_{q}": c("epa") - c("season").replace_strict(sl, return_dtype=pl.Float64) * c("qc")}), sl


grp = on.group_by("pid", "season", "side").agg(team=c("team").mode().first(), grp=c("grp").first())
tg = P.filter((c("qb_dropback") == 1) & (c("sack").fill_null(0) == 0) & c("receiver_player_id").is_not_null())
db = P.filter(c("qb_dropback") == 1)
out("== R: matchup opponents (H248) ==")
for q in ("cov", "front", "whole"):
    tg, s1 = adjust(tg, q); db, s2 = adjust(db, q)
    out(f"  slope of EPA on the opposing {q} quality (fit on 2021-2023, for 2024): targets {s1[2024]:+.2f}, dropbacks {s2[2024]:+.2f} EPA per unit of quality; quality sd {P[q].std():.3f}")

REC = tg.group_by(pid="receiver_player_id", season="season").agg(n=pl.len(), raw=c("epa").mean(), cov=c("a_cov").mean(), whole=c("a_whole").mean(), front=c("a_front").mean()).with_columns(side=pl.lit("o"))
REC = REC.join(grp, on=["pid", "season", "side"]).filter(c("grp").is_in(["WR", "TE"])).with_columns(grp=pl.lit("REC"))
QB = db.group_by(pid="passer_player_id", season="season").agg(n=pl.len(), raw=c("epa").mean(), cov=c("a_cov").mean(), whole=c("a_whole").mean(), front=c("a_front").mean()).with_columns(side=pl.lit("o"))
QB = QB.join(grp, on=["pid", "season", "side"]).filter(c("grp") == "QB")


def pairs(F, nmin, gap=3):
    nx = F.select("pid", season=c("season") - gap, **{f"{k}2": k for k in ("raw", "cov", "whole", "front")}, n2="n", team2="team")
    return F.join(nx, on=["pid", "season"]).filter((c("n") >= nmin) & (c("n2") >= nmin))


def rdiff(q, a, b, nb=2000):
    """r(a) - r(b) at s against s+3, resampled by player; and each r."""
    x1, x2, y1, y2, pid = q[a].to_numpy(), q[a + "2"].to_numpy(), q[b].to_numpy(), q[b + "2"].to_numpy(), q["pid"].to_numpy()
    r = lambda u, v, w=None: np.cov(u, v, aweights=w)[0, 1] / np.sqrt(np.cov(u, u, aweights=w)[0, 1] * np.cov(v, v, aweights=w)[0, 1])
    up_, inv = np.unique(pid, return_inverse=True); ds = []
    for _ in range(nb):
        wt = np.bincount(rng.integers(0, len(up_), len(up_)), minlength=len(up_))[inv].astype(float)
        ds.append(r(x1, x2, wt) - r(y1, y2, wt))
    return r(x1, x2), r(y1, y2), r(x1, x2) - r(y1, y2), ci(ds)


RES = {}
for lab, F, nmin, a, b in (("receivers (WR and TE), a target, 50+ targets both seasons", REC, 50, "cov", "whole"), ("QBs, a dropback, 200+ dropbacks both seasons", QB, 200, "whole", "cov")):
    q = pairs(F, nmin)
    out(f"\n  {lab}: {q.height} pairs")
    for k in ("raw", "cov", "front", "whole"):
        out(f"    {k:6s} r {np.corrcoef(q[k], q[k + '2'])[0, 1]:+.3f}")
    ra, rb, dd, (lo, hi) = rdiff(q, a, b); RES[lab] = lo > 0
    out(f"    the claim: {a}-adjusted minus {b}-adjusted {dd:+.4f} (90% {lo:+.4f} to {hi:+.4f}) -> {'holds' if lo > 0 else 'fails'}")
    ra, rb, dd, (lo, hi) = rdiff(q, a, "raw")
    out(f"    {a}-adjusted minus raw (unscored) {dd:+.4f} (90% {lo:+.4f} to {hi:+.4f})")
    out(f"    how much the adjustment moves a player: sd of ({a} - raw) {(q[a] - q['raw']).std():.4f} against sd of raw {q['raw'].std():.4f} EPA a play")
out(f"\n  H248 (both parts) -> {'holds' if all(RES.values()) else 'fails'}")
# W37-style check on the method: plant a fake coverage effect (EPA on targets lowered 0.3 per unit of coverage quality above the mean) and see the slope recover it
t2 = tg.with_columns(epa=c("epa") - 0.3 * (c("cov") - c("cov").mean().over("season")))
_, sl = adjust(t2, "cov")
out(f"  planted check: coverage slope on targets after planting -0.30 more: {sl[2024] - adjust(tg, 'cov')[1][2024]:+.2f} (should be about -0.30)")
