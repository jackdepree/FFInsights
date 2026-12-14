# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's third look, the extra run (2026-12-14): (1) the split halves rerun after a missing-value fault in the
flag points (a group with no flag record gave a missing rate and blanked every flag value), for H233's
stabilization point and H234; (2) an unscored sensitivity: the main fit at a looser prior (0.1) and the fair
held-out comparison at 0.1, to see whether the shrink-to-zero result depends on the prior.
"""
from pcf.core.seal import seal

seal()
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import polars as pl

import latent as L
from common import GROUPS, PPW, RAW, c, ci, out

rng = np.random.default_rng(20261217)
L.UV_SD = 3.0
p, r = L.data(); w = L.worth(p)
names = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select("gsis_id", "full_name").collect().unique("gsis_id")

out("== (1) Split halves, 2022-2024 (odd weeks against even), prior 0.01, rerun ==")
L.TAU = 0.4
D3 = L.Data(p, r, [2022, 2023, 2024]); MDIR = L.fitm(D3, iters=600)
H = {}
for pen in (True, False):
    for half, wk in (("odd", list(range(1, 19, 2))), ("even", list(range(2, 19, 2)))):
        Dh = L.Data(p, r, [2022, 2023, 2024], weeks=wk, penalties=pen)
        L.TAU = 0.01
        mh = L.fitm(Dh, iters=1500, init=MDIR, fix_L=True)
        H[(pen, half)] = L.points(mh, Dh, w).select("pid", "season", "side", "grp", "n", "rate")
SH = {}
for pen in (True, False):
    j = H[(pen, "odd")].join(H[(pen, "even")], on=["pid", "season", "side"], suffix="_e").filter((c("n") >= 150) & (c("n_e") >= 150))
    SH[pen] = j
    out(f"  penalties {'in' if pen else 'out'}: halves r " + "; ".join(f"{g} {np.corrcoef(j.filter(c('grp') == g)['rate'], j.filter(c('grp') == g)['rate_e'])[0, 1]:+.2f}" for g in GROUPS))
q = SH[True].filter(c("grp") == "OL")
rh = np.corrcoef(q["rate"], q["rate_e"])[0, 1]; rf = 2 * rh / (1 + rh) if rh > 0 else np.nan
nf = (q["n"] + q["n_e"]).mean(); K = nf * (1 - rf) / rf if rf > 0 else np.inf
out(f"  OL's stabilization point (halves r {rh:+.2f}, {nf:,.0f} plays a season): K = {K:,.0f} plays -> H233's second part {'yes' if K < 2000 else 'no'}")
jo = SH[True].filter(c("grp") == "OL").join(SH[False].filter(c("grp") == "OL").select("pid", "season", "side", x="rate", x_e="rate_e"), on=["pid", "season", "side"])
a, b, a2, b2 = (jo[x].to_numpy() for x in ("rate", "rate_e", "x", "x_e"))
d0 = np.corrcoef(a, b)[0, 1] - np.corrcoef(a2, b2)[0, 1]
ds = [np.corrcoef(a[kk], b[kk])[0, 1] - np.corrcoef(a2[kk], b2[kk])[0, 1] for kk in rng.integers(0, len(a), (2000, len(a)))]
out(f"  H234: OL halves r with penalties {np.corrcoef(a, b)[0, 1]:+.2f}, without {np.corrcoef(a2, b2)[0, 1]:+.2f}; difference {d0:+.2f} (90% {ci(ds)[0]:+.2f} to {ci(ds)[1]:+.2f}; {len(a)} lineman-seasons) -> {'holds' if ci(ds)[0] > 0 else 'fails'}")

out("\n== (2) Sensitivity, unscored: prior 0.1 ==")
D = L.Data(p, r, [2022, 2023]); odd = D.p["week"].to_numpy() % 2 == 1
Dtr, Dte = L.restrict(D, odd), L.restrict(D, ~odd)
L.TAU = 0.4; mi = L.fitm(Dtr, iters=600)
m0 = L.fitm(Dtr, iters=1500, init=mi, fix_L=True, no_players=True); b0 = L.nll(m0, Dte)
L.TAU = 0.1; m1 = L.fitm(Dtr, iters=1500, init=mi, fix_L=True); o = L.nll(m1, Dte)
out(f"  held-out against no players (2022-2023 even weeks): items {sum(o[k] - b0[k] for k in L.ITEMS):+.1f}, flags {o['flag'] - b0['flag']:+.1f} | " + " ".join(f"{k} {o[k] - b0[k]:+.1f}" for k in L.ITEMS))
DA = L.Data(p, r, list(range(2016, 2025)))
L.TAU = 0.4; MD = L.fitm(DA, iters=600)
L.TAU = 0.1; MA = L.fitm(DA, iters=1500, init=MD, fix_L=True)
P = L.points(MA, DA, w)
rep = P.filter(c("n").is_between(100, 400)).group_by("season", "grp").agg(repl=c("rate").quantile(0.25))
P = P.join(rep, on=["season", "grp"], how="left").with_columns(pts=(c("rate") - c("repl")) * c("n"), vc=c("rate") - c("rate").mean().over("season", "grp"), team=c("team").fill_null(""))
for g in GROUPS:
    top = P.filter((c("season") == 2023) & (c("grp") == g) & (c("n") >= 200)).join(names, left_on="pid", right_on="gsis_id", how="left").sort("pts", descending=True).head(5)
    out(f"  2023 {g}: " + "; ".join(f"{q_['full_name']} ({q_['team']}) {q_['pts']:+.0f}" for q_ in top.iter_rows(named=True)))
sp = P.filter(c("n") >= 200).group_by("grp").agg(sd=c("pts").std(), f=c("v_flag").std(), pa=c("v_pass").std(), ru=c("v_run").std())
out("  points sd (pass/run/flag per play): " + "; ".join(f"{x['grp']} {x['sd']:.0f} ({x['pa']:.3f}/{x['ru']:.3f}/{x['f']:.4f})" for x in sp.sort("grp").iter_rows(named=True)))
nx = P.select("pid", "side", season=c("season") - 3, v2="vc", team2="team", n2="n")
PP = P.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).with_columns(mover=c("team") != c("team2"))
line = []
for g in GROUPS:
    q_ = PP.filter(c("grp") == g); a, b, m = q_["vc"].to_numpy(), q_["v2"].to_numpy(), q_["mover"].to_numpy()
    rr = np.corrcoef(a, b)[0, 1]; rs, rm = np.corrcoef(a[~m], b[~m])[0, 1], np.corrcoef(a[m], b[m])[0, 1]
    line.append(f"{g} r {rr:+.2f} kept {rm / rs if rs > 0 else np.nan:.0%}")
out("  carry s against s+3: " + "; ".join(line))
out("\nDone.")
