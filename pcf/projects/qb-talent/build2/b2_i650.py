# ruff: noqa: E501, I001
"""Build 2, I650: ESPN's QBR as an input to qb-talent's next-game EPA a dropback forecast.
Pass rule and odds: build/BUILD2_BETS.md. Run from pcf/:  python projects/qb-talent/build2/b2_i650.py"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import b2_common as B  # noqa: E402
from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import data as D  # noqa: E402
from pcf.experts.qb_talent import inseason as I  # noqa: E402
from pcf.experts.qb_talent import value as V  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
out = []


def say(s=""):
    print(s, flush=True)
    out.append(s)


g = D.qb_games()
o = I.run_all(g)
fr, x = o["frame"], o["next"]
v = V.values(o)
bk = v["team_games"].select("game_id", c("team").alias("posteam"), "qb_id", "bk_off")
fr = fr.join(g.select("game_id", "id", "week"), on=["game_id", "id"], how="left").join(bk, on=["game_id", "posteam"], how="left")
off = np.where(fr["id"].to_numpy() == fr["qb_id"].to_numpy(), fr["bk_off"].fill_null(0.0).to_numpy(), 0.0)
q = B.qbr_games()
season, y, w, scored = x["season"], x["y"], x["w"], x["scored"]
yf = np.where(scored, y, np.nan)
qb, qn = B.qbr_before(fr.select("id", "season", "week"), q, "qbr")
qr, _ = B.qbr_before(fr.select("id", "season", "week"), q, "qbr_raw")
say(f"rows {fr.height}; scored {int(scored.sum())}; with QBR before the game {int(np.isfinite(qb[scored]).sum())} ({np.isfinite(qb[scored]).mean():.3f})")
mean_by = {t: float(np.nanmean(qb[(season == t) & scored])) for t in np.unique(season) if np.isfinite(qb[(season == t) & scored]).any()}
# centre on earlier seasons' scored mean (walk-forward), missing -> 0 (the league average)
cen = np.array([np.nanmean(np.concatenate([[mean_by[u]] for u in mean_by if u < t])) if any(u < t for u in mean_by) else 50.0 for t in season])
qc = np.nan_to_num((qb - cen) / 10.0)
qrc = np.nan_to_num((qr - cen) / 10.0)
have = np.isfinite(qb).astype(float)
wk = (fr["season"].cast(pl.Utf8) + "_" + fr["week"].cast(pl.Utf8)).to_numpy()


def walk_design(cols_of, picks=x["r2_pick"]):
    """Per season T, the fit on earlier rows of the columns cols_of(dl, kd) gives; r2's picks."""
    fc = np.full(len(y), np.nan)
    for T, (dl, kd) in picks.items():
        X = np.column_stack(cols_of(dl, kd))
        ok = (season < T) & np.isfinite(yf) & np.isfinite(X).all(1)
        if ok.sum() < K.MIN_FIT:
            continue
        from pcf.validation import stabilize as st
        b = st.wls(X[ok], yf[ok], w[ok])
        te = season == T
        fc[te] = X[te] @ b
    return fc


base0 = walk_design(lambda dl, kd: [x["pools"][dl], x["opp"][kd]])
assert np.allclose(np.nan_to_num(base0), np.nan_to_num(x["r2"]), atol=1e-9), "base walk differs from rung 2"
base = base0 + off  # the shipped forecast: rung 2 plus the backup-start offset
variants = {
    "A: + QBR8 (pool, opp, QBR)": lambda dl, kd: [x["pools"][dl], x["opp"][kd], qc],
    "B: QBR8 in place of his pool (opp, QBR)": lambda dl, kd: [x["opp"][kd], qc],
    "C: + QBR8 raw": lambda dl, kd: [x["pools"][dl], x["opp"][kd], qrc],
    "D: + QBR8 and a had-QBR flag": lambda dl, kd: [x["pools"][dl], x["opp"][kd], qc, have],
}
TEST, EARLIER = np.isin(season, K.TEST), np.isin(season, K.EARLIER)
rows = []
say("\n== I650: next-game EPA a dropback, base = rung 2 + backup-start offset (the shipped forecast)")
res = {}
for name, f in variants.items():
    new = walk_design(f) + off
    res[name] = new
    gt = B.gain_by(yf[TEST], w[TEST], base[TEST], new[TEST], wk[TEST])
    ge = B.gain_by(yf[EARLIER], w[EARLIER], base[EARLIER], new[EARLIER], wk[EARLIER])
    say(f"  {name}: test {B.fmt(gt)}; earlier 2010-15 {B.fmt(ge)}")
    ps = K.per_season(yf, w, base, new, season)
    say("      by season: " + K.per_season_txt({k: v_ for k, v_ in ps.items() if k >= 2010}))
    rows += [{"test": name, "season": k, "value": 100 * v_} for k, v_ in ps.items() if k >= 2010]
    if name.startswith("A"):
        pos = sum(1 for k, v_ in ps.items() if k in K.TEST and v_ > 0)
        say(f"      positive in {pos} of 9 test seasons")
# 19 shuffled copies of QBR (within season), design A
say("\n== shuffled copies of QBR (design A), test seasons")
cps = []
for k, z in enumerate(K.shuffled_copies(qb, season, seed=650)):
    zc = np.nan_to_num((z - cen) / 10.0)
    new = walk_design(lambda dl, kd: [x["pools"][dl], x["opp"][kd], zc]) + off
    cps.append(B.gain_by(yf[TEST], w[TEST], base[TEST], new[TEST], wk[TEST], draws=200)["gain"])
say(f"  copies' gains: best {100 * max(cps):+.2f}%, mean {100 * np.mean(cps):+.2f}%, worst {100 * min(cps):+.2f}%; real design A {100 * B.gain_by(yf[TEST], w[TEST], base[TEST], res['A: + QBR8 (pool, opp, QBR)'][TEST], wk[TEST], draws=200)['gain']:+.2f}%")
# obvious-input check: QBR beside his own pooled rate (design A already) and QBR alone vs his pool alone
only = walk_design(lambda dl, kd: [qc]) + off
poolonly = walk_design(lambda dl, kd: [x["pools"][dl]]) + off
say("\n== obvious-input check: QBR8 alone against his pooled EPA rate alone (test seasons)")
say(f"  QBR8 alone vs pool alone: {B.fmt(B.gain_by(yf[TEST], w[TEST], poolonly[TEST], only[TEST], wk[TEST]))} (positive = QBR alone is better)")
say(f"  correlation of QBR8 with his pooled rate (rows with QBR): {np.corrcoef(qc[have > 0], x['pools'][0.5][have > 0])[0, 1]:+.2f}")
# by number of QBR games behind (thin history)
for lo_, hi_ in ((1, 3), (4, 7), (8, 8)):
    m = TEST & (qn >= lo_) & (qn <= hi_)
    say(f"  QBR games behind {lo_}-{hi_}: design A {B.fmt(B.gain_by(yf[m], w[m], base[m], res['A: + QBR8 (pool, opp, QBR)'][m], wk[m]))}")
# the slope
from pcf.validation import stabilize as st  # noqa: E402
T = 2024
dl, kd = x["r2_pick"][T]
X = np.column_stack([x["pools"][dl], x["opp"][kd], qc])
ok = (season < T) & np.isfinite(yf)
say(f"\n  2024 fit slopes (pool, opp, QBR per 10 points): {np.round(st.wls(X[ok], yf[ok], w[ok]), 4)}")
pl.DataFrame(rows).write_csv(HERE / "b2_i650_seasons.csv")
(HERE / "b2_i650.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
