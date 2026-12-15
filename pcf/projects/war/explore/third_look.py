# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's third look (2026-12-14): the joint latent-ability model (option C) and I802's player-level Elo,
with the checks and expectations written in BRIEF.md before this ran (94ce6ed). Scores H233-H237 and
I797-I802. The absence, roster-sum and carry code is copied from second_look.py (exploration scripts).
Run from pcf/:  python projects/war/explore/third_look.py > projects/war/explore/third_look.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
import torch

import elo
import latent as L
from common import GROUPS, PPW, RAW, FR, c, ci, load, out, team_seasons, war_v0

TAU = float(sys.argv[1]) if len(sys.argv) > 1 else 0.01
L.TAU_DIR = 0.4
L.UV_SD = 3.0
rng = np.random.default_rng(20261216)
T0_ = time.time()
lap = lambda s: out(f"  [{s}: {time.time() - T0_:.0f}s]")
pbp, plays, on = load()
ts, tg = team_seasons(plays)
W, resid = war_v0(plays, on)
p, r = L.data()
w = L.worth(p)
names = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024)).select("gsis_id", "full_name").collect().unique("gsis_id")
out(f"plays with participation {p.height:,} (flag-wiped included); player-plays {r.height:,}; flags naming an on-field player {int(r['flag'].fill_null(0).sum()):,}")
out("each outcome's worth in EPA a play per unit (technical call 2): " + "; ".join(f"{k} {v:+.3f}" for k, v in L.dE(w).items() if v))
out(f"a flag's cost: on the offense {w['cost_o']:+.2f} EPA, on the defense {w['cost_d']:+.2f} (offense's view)")


def fit_all(D, tau=TAU, init=None):
    """The procedure: loading directions from a loose fit, then the abilities at the chosen prior with the directions fixed."""
    if init is None:
        L.TAU = L.TAU_DIR
        init = L.fitm(D, iters=600)
    L.TAU = tau
    return L.fitm(D, iters=1500, init=init, fix_L=True), init


def table(m, D):
    P = L.points(m, D, w)
    P = P.with_columns(team=c("team").fill_null(""))
    rep = P.filter(c("n").is_between(100, 400)).group_by("season", "grp").agg(repl=c("rate").quantile(0.25))
    P = P.join(rep, on=["season", "grp"], how="left").with_columns(pts=(c("rate") - c("repl")) * c("n"))
    return P.with_columns(wins=c("pts") / PPW, vc=c("rate") - c("rate").mean().over("season", "grp"),
                          vpc=(c("v_pass") - c("v_pass").mean().over("season", "grp")), vrc=(c("v_run") - c("v_run").mean().over("season", "grp")))


# ---------------------------------------------------------------- the main fit
out(f"\n== The latent model, 2016-2024, abilities season by season (prior sd {TAU}, chosen on odd/even weeks of 2022-2023: third_look_tuning.txt) ==")
DA = L.Data(p, r, list(range(2016, 2025)))
MA, MDIR = fit_all(DA)
lap("main fit")
PT = table(MA, DA)
Lm = MA.L.detach().numpy()
out("loadings (each row: a group's push on each outcome; pass part and run part each of length one):")
out("  " + " ".join(f"{j:>8}" for j in L.ITEMS))
for g in range(16):
    if (PT["g"] == g).sum() > 50:
        out(f"  {('off ' if g < 8 else 'def ') + L.GR[g % 8]:<7}" + " ".join(f"{x:+8.2f}" for x in Lm[g]) + f"   flag: own {MA.U[g].item():+.1f}, drawn {MA.V[g].item():+.1f}")
out(f"team terms' spread (logit or standardized units): offense sack {MA.To[:, 0].std():.2f}, comp {MA.To[:, 3].std():.2f}, run yards {MA.To[:, 6].std():.2f}; defense sack {MA.Td[:, 0].std():.2f}, comp {MA.Td[:, 3].std():.2f}, run yards {MA.Td[:, 6].std():.2f}")

out("\n== The latent WAR, 2023 (points over replacement; wins at 35.5 points) ==")
for g in GROUPS:
    top = PT.filter((c("season") == 2023) & (c("grp") == g) & (c("n") >= 200)).join(names, left_on="pid", right_on="gsis_id", how="left").sort("pts", descending=True).head(5)
    out(f"  {g}: " + "; ".join(f"{q['full_name']} ({q['team']}) {q['pts']:+.0f}" for q in top.iter_rows(named=True)))
sp_ = PT.filter(c("n") >= 200).group_by("grp").agg(sd=c("pts").std(), pass_=c("v_pass").std(), run=c("v_run").std(), flag=c("v_flag").std())
out("  spread (200+ plays), points sd and per-play sd of the pass, run and flag parts: " + "; ".join(f"{q['grp']} {q['sd']:.0f} ({q['pass_']:.3f}/{q['run']:.3f}/{q['flag']:.4f})" for q in sp_.sort("grp").iter_rows(named=True)))

# ---------------------------------------------------------------- carry
VOE = W.select("pid", "side", "season", "team", "grp", n=c("plays"), vc=c("rate_own") - c("rate_own").mean().over("season", "grp"))


def carry(F, col="vc", gap=3, quiet=False, lab=""):
    nx = F.select("pid", "side", season=c("season") - gap, v2=col, team2="team", n2="n")
    P = F.join(nx, on=["pid", "side", "season"]).filter((c("n") >= 200) & (c("n2") >= 200)).with_columns(mover=c("team") != c("team2"))
    res = {}
    for g in GROUPS:
        q = P.filter(c("grp") == g)
        a, b, m = q[col].to_numpy(), q["v2"].to_numpy(), q["mover"].to_numpy()
        rr = np.corrcoef(a, b)[0, 1]
        bs = [np.corrcoef(a[kk], b[kk])[0, 1] for kk in rng.integers(0, len(a), (500, len(a)))]
        cop = [np.corrcoef(a, q.with_columns(sh=c("v2").shuffle(seed=int(rng.integers(1e9))).over("season"))["sh"].to_numpy())[0, 1] for _ in range(19)]
        rs, rm = np.corrcoef(a[~m], b[~m])[0, 1], np.corrcoef(a[m], b[m])[0, 1]
        kept = rm / rs if rs > 0 else np.nan
        res[g] = dict(r=rr, kept=kept, ok=bool(ci(bs)[0] > 0 and rr > max(cop) and kept >= 0.5), n=len(a), mv=int(m.sum()))
    if not quiet:
        out(f"  {lab}: {sum(x['ok'] for x in res.values())} of 8 | " + "; ".join(f"{g} r {x['r']:+.2f} kept {x['kept']:.0%}{'*' if x['ok'] else ''}" for g, x in res.items()))
    return res, P


out("\n== Carry with no shared seasons (s against s+3; 200+ plays both; * = carries: interval above zero, above 19 copies, movers keep half) ==")
C_tot, _ = carry(PT, lab="latent, all parts")
C_pass, Pp = carry(PT, "vpc", lab="latent, pass ability")
C_run, Pr = carry(PT, "vrc", lab="latent, run ability")
C_voe, _ = carry(VOE, lab="VOE credited only")
n797 = sum(x["ok"] for x in C_tot.values())
out(f"  I797 (6+ of 8 including OL): {n797} of 8, OL {'carries' if C_tot['OL']['ok'] else 'does not'} -> {'holds' if n797 >= 6 and C_tot['OL']['ok'] else 'fails'}")
out("  H237, the latent value's gain in repeat over VOE's (the better of pass and run), by group: " + "; ".join(f"{g} {max(C_pass[g]['r'], C_run[g]['r']) - C_voe[g]['r']:+.2f}" for g in GROUPS))
best = max(GROUPS, key=lambda g: max(C_pass[g]["r"], C_run[g]["r"]) - C_voe[g]["r"])
out(f"  H237: the largest gain is {best}'s -> {'holds' if best in ('DL', 'LB', 'DB') else 'fails'}")
# H236: pass against run, pooled over groups, resampled by player
pp = Pp.select("pid", "side", "season", a="vpc", b="v2"); pr_ = Pr.select("pid", "side", "season", a2="vrc", b2="v2")
J = pp.join(pr_, on=["pid", "side", "season"])
a, b, a2, b2 = (J[x].to_numpy() for x in ("a", "b", "a2", "b2"))
d0 = np.corrcoef(a, b)[0, 1] - np.corrcoef(a2, b2)[0, 1]
ds = [np.corrcoef(a[kk], b[kk])[0, 1] - np.corrcoef(a2[kk], b2[kk])[0, 1] for kk in rng.integers(0, len(a), (2000, len(a)))]
out(f"  H236, pooled over groups ({len(a):,} pairs): pass r {np.corrcoef(a, b)[0, 1]:+.2f}, run r {np.corrcoef(a2, b2)[0, 1]:+.2f}; difference {d0:+.2f} (90% {ci(ds)[0]:+.2f} to {ci(ds)[1]:+.2f}) -> {'holds' if ci(ds)[0] > 0 else 'fails'}")
lap("carry")

# ---------------------------------------------------------------- split halves: H233's stabilization point, H234's penalties
out("\n== Split halves, 2022-2024 (odd weeks against even; the main fit's loading directions) ==")
H = {}
for pen in (True, False):
    for half, wk in (("odd", list(range(1, 19, 2))), ("even", list(range(2, 19, 2)))):
        Dh = L.Data(p, r, [2022, 2023, 2024], weeks=wk, penalties=pen)
        L.TAU = TAU
        mh = L.fitm(Dh, iters=1500, init=MDIR, fix_L=True)
        H[(pen, half)] = L.points(mh, Dh, w).select("pid", "season", "side", "grp", "n", "rate", "th_pass", "th_run")
    lap(f"halves, penalties {pen}")
SH = {}
for pen in (True, False):
    j = H[(pen, "odd")].join(H[(pen, "even")], on=["pid", "season", "side"], suffix="_e").filter((c("n") >= 150) & (c("n_e") >= 150))
    SH[pen] = j
    line = []
    for g in GROUPS:
        q = j.filter(c("grp") == g)
        rh = np.corrcoef(q["rate"], q["rate_e"])[0, 1]
        line.append(f"{g} {rh:+.2f}")
    out(f"  penalties {'in' if pen else 'out'}: halves r " + "; ".join(line))
q = SH[True].filter(c("grp") == "OL")
rh = np.corrcoef(q["rate"], q["rate_e"])[0, 1]
rf = 2 * rh / (1 + rh) if rh > 0 else np.nan
nf = (q["n"] + q["n_e"]).mean()
K_ol = nf * (1 - rf) / rf if rf and rf > 0 else np.inf
out(f"  OL's stabilization point (Spearman-Brown on halves r {rh:+.2f}, {nf:,.0f} plays a season): K = {K_ol:,.0f} plays")
h233 = (C_pass["OL"]["ok"] or C_run["OL"]["ok"]) and K_ol < 2000
out(f"  H233: OL pass or run ability carries ({'yes' if (C_pass['OL']['ok'] or C_run['OL']['ok']) else 'no'}) and K under 2,000 ({'yes' if K_ol < 2000 else 'no'}) -> {'holds' if h233 else 'fails'}")
jo = SH[True].filter(c("grp") == "OL").join(SH[False].filter(c("grp") == "OL").select("pid", "season", "side", x="rate", x_e="rate_e"), on=["pid", "season", "side"])
a, b, a2, b2 = (jo[x].to_numpy() for x in ("rate", "rate_e", "x", "x_e"))
d0 = np.corrcoef(a, b)[0, 1] - np.corrcoef(a2, b2)[0, 1]
ds = [np.corrcoef(a[kk], b[kk])[0, 1] - np.corrcoef(a2[kk], b2[kk])[0, 1] for kk in rng.integers(0, len(a), (2000, len(a)))]
out(f"  H234: OL halves r with penalties {np.corrcoef(a, b)[0, 1]:+.2f}, without {np.corrcoef(a2, b2)[0, 1]:+.2f}; difference {d0:+.2f} (90% {ci(ds)[0]:+.2f} to {ci(ds)[1]:+.2f}; {len(a)} lineman-seasons) -> {'holds' if ci(ds)[0] > 0 else 'fails'}")

# ---------------------------------------------------------------- check 1 / I798 and check 3 / I799: the fake league
out("\n== Checks 1 and 3: a fake league from the fitted model on 2018-2020's real lineups ==")
D3 = L.Data(p, r, [2018, 2019, 2020])
M3, M3dir = fit_all(D3)
th3 = M3.thc(D3).detach().numpy()
gk = D3.ps["g"].to_numpy()
sd_g = {g: th3[gk == g].std(0) for g in np.unique(gk)}
truth = np.stack([rng.normal(0, 1, D3.K) * np.array([sd_g[g][a] for g in gk]) for a in (0, 1)], 1)
with torch.no_grad():
    M3.th.data = torch.tensor(truth, dtype=torch.float32)
TRUE = L.points(M3, D3, w).select("k", "grp", "n", true="rate")
TEAMS = ["SF", "BAL", "KC"]
mask = ((D3.p["season"] == 2019) & D3.p["posteam"].is_in(TEAMS)).to_numpy().astype(float)
DL_ = {"comp": 0.2, "sack": -0.2, "int": -0.2, "yac": 0.1, "ry": 0.1}
de = L.dE(w)
REC = {}
for lab, pl_ in (("no plant", None), ("plant", (mask, DL_))):
    Ds = L.simulate(M3, L.Data(p, r, [2018, 2019, 2020]), truth, plant=pl_, seed=7)
    ms, _ = fit_all(Ds)
    REC[lab] = L.points(ms, Ds, w).select("k", rate="rate", n="n")
    lap(f"fake league, {lab}")
F1 = TRUE.join(REC["no plant"].select("k", "rate"), on="k").filter(c("n") >= 200)
res1 = []
for g in GROUPS:
    q = F1.filter(c("grp") == g)
    x, y = q["true"].to_numpy(), q["rate"].to_numpy()
    sl = np.polyfit(x, y, 1)[0]; rr = np.corrcoef(x, y)[0, 1]
    res1.append((g, sl, rr))
out("  check 1, how much of a true difference comes back (slope) and rank r: " + "; ".join(f"{g} {sl:.0%}, r {rr:+.2f}" for g, sl, rr in res1))
out(f"  I798 (every group 50%+ and r .5+): median {np.median([x[1] for x in res1]):.0%}, r {np.median([x[2] for x in res1]):+.2f} -> {'holds' if all(x[1] >= 0.5 and x[2] >= 0.5 for x in res1) else 'fails'}")
pdb = (D3.m["sack"] & (mask > 0)).sum(); prn = (D3.m["ry"] & (mask > 0)).sum()
planted = pdb * sum(DL_[j] * de[j] for j in ("comp", "sack", "int", "yac")) + prn * DL_["ry"] * de["ry"]
on3 = D3.r.filter((c("season") == 2019) & c("team").is_in(TEAMS) & (c("side") == "o")).group_by("k").agg(nt=pl.len())
dd = REC["plant"].join(REC["no plant"].select("k", r0="rate"), on="k").join(on3, on="k")
absorbed = ((dd["rate"] - dd["r0"]) * dd["nt"]).sum() / planted
out(f"  check 3 / I799: a planted team effect worth {planted / (pdb + prn):+.3f} EPA a play on SF, BAL and KC's 2019 offense; the players absorb {absorbed:.0%} -> {'holds' if absorbed < 0.10 else 'fails'} (under 10%)")

# ---------------------------------------------------------------- W27: the shared parts' look-ahead
out("\n== W27: refit on 2016-2020 only; its 2017-2020 values against the full fit's ==")
DW = L.Data(p, r, list(range(2016, 2021)))
MW, _ = fit_all(DW)
PW = L.points(MW, DW, w).select("pid", "season", "side", rw="rate")
jw = PT.join(PW, on=["pid", "season", "side"]).filter((c("season") >= 2017) & (c("n") >= 200))
out(f"  r {np.corrcoef(jw['rate'], jw['rw'])[0, 1]:+.3f} over {jw.height:,} player-seasons (above .9 means the shared parts don't leak)")
lap("W27")

# ---------------------------------------------------------------- roster sums and check 4
out("\n== The coming roster's sum against last season's team rate (walk-forward 2019-2024; a week-1 roster, last season's playing time) ==")
ros = pl.scan_parquet(RAW + "weekly_rosters/season=*/*.parquet").filter(c("season").is_between(2016, 2024) & (c("week") == 1) & (c("game_type") == "REG")).select("season", "team", "gsis_id").collect()
ros = ros.with_columns(c("team").replace(FR), c("season").cast(pl.Int32)).unique()
tplays = plays.group_by("posteam", "season").agg(tp=pl.len(), tgm=c("game_id").n_unique()).rename({"posteam": "team"})


def roster_sum(F):
    x = F.join(tplays, on=["team", "season"], how="left").with_columns(share=(c("n") / (c("tp") / c("tgm") * 17)).clip(0, 1), season=c("season") + 1)
    q = ros.join(x, left_on=["gsis_id", "season"], right_on=["pid", "season"], suffix="_old").with_columns(ct=c("vc") * c("share"))
    return q.group_by("season", "team").agg(o_sum=c("ct").filter(c("side") == "o").sum(), d_sum=c("ct").filter(c("side") == "d").sum())


T0 = ts.join(ts.select("team", season=c("season") + 1, m0="margin", o0="off", d0="dfn"), on=["team", "season"])


def walk_err(t, y, base_, extra, years=range(2019, 2025)):
    e0, e1 = [], []
    for yr in years:
        tr, te = t["season"].to_numpy() < yr, t["season"].to_numpy() == yr
        X0 = np.column_stack([np.ones(t.height)] + [t[b_].to_numpy() for b_ in base_]); X1 = np.column_stack([X0] + [t[x_].to_numpy() for x_ in extra])
        yy = t[y].to_numpy()
        e0 += list((yy[te] - X0[te] @ np.linalg.lstsq(X0[tr], yy[tr], rcond=None)[0]) ** 2); e1 += list((yy[te] - X1[te] @ np.linalg.lstsq(X1[tr], yy[tr], rcond=None)[0]) ** 2)
    return np.array(e0), np.array(e1)


SUMS = {"latent": roster_sum(PT.select("pid", "side", "season", "team", "n", "vc")), "VOE credited only": roster_sum(VOE)}
ERR = {}
for k, S in SUMS.items():
    t = T0.join(S, on=["team", "season"]).sort("season")
    line = []
    for y, b_, ex, lab in (("margin", ["m0"], ["o_sum", "d_sum"], "margin"), ("off", ["o0"], ["o_sum"], "offense"), ("dfn", ["d0"], ["d_sum"], "defense")):
        e0, e1 = walk_err(t, y, b_, ex)
        ERR[(k, lab)] = e1
        g = 1 - e1.sum() / e0.sum(); bs = [1 - e1[kk].sum() / e0[kk].sum() for kk in rng.integers(0, len(e0), (2000, len(e0)))]
        line.append(f"{lab} {g:+.1%} ({ci(bs)[0]:+.1%} to {ci(bs)[1]:+.1%})")
    out(f"  {k}: " + "; ".join(line))
out("  the latent sum against VOE's (paired, same team-seasons):")
I801b = {}
for lab in ("margin", "offense", "defense"):
    a, b = ERR[("latent", lab)], ERR[("VOE credited only", lab)]
    d = [1 - a[kk].sum() / b[kk].sum() for kk in rng.integers(0, len(a), (2000, len(a)))]
    I801b[lab] = ci(d)
    out(f"    {lab}: {1 - a.sum() / b.sum():+.1%} ({ci(d)[0]:+.1%} to {ci(d)[1]:+.1%})")
out(f"  I801 (OL and TE carry, and the margin sum ties or beats VOE's): OL {'yes' if (C_tot['OL']['ok'] or C_pass['OL']['ok'] or C_run['OL']['ok']) else 'no'}, TE {'yes' if (C_tot['TE']['ok'] or C_pass['TE']['ok'] or C_run['TE']['ok']) else 'no'}, margin interval {I801b['margin'][0]:+.1%} to {I801b['margin'][1]:+.1%} -> {'holds' if (C_tot['OL']['ok'] or C_pass['OL']['ok'] or C_run['OL']['ok']) and (C_tot['TE']['ok'] or C_pass['TE']['ok'] or C_run['TE']['ok']) and I801b['margin'][1] >= 0 else 'fails'}")
out("\n== Check 4: the wrong side ==")
t = T0.join(SUMS["latent"], on=["team", "season"])
for y, b_, wrong, lab in (("off", "o0", "d_sum", "defense sum -> offense"), ("dfn", "d0", "o_sum", "offense sum -> defense")):
    X = np.column_stack([np.ones(t.height), t[b_], t[wrong]]); yy = t[y].to_numpy()
    bb = [np.linalg.lstsq(X[kk], yy[kk], rcond=None)[0][2] for kk in rng.integers(0, t.height, (2000, t.height))]
    sdx = t[wrong].std(); sdy = np.std(yy)
    out(f"  latent, {lab}: {np.linalg.lstsq(X, yy, rcond=None)[0][2] * sdx / sdy:+.2f} sd per sd (90% {ci(bb)[0] * sdx / sdy:+.2f} to {ci(bb)[1] * sdx / sdy:+.2f})")

# ---------------------------------------------------------------- absences: H235 / I800, checks 5, 8, 9
out("\n== Absences (a starter with 60%+ of the 3 games before, out this game; values from the season before) ==")
gp = on.group_by("pid", "side", "season", "team", "game_id", "week").agg(n=pl.len())
tgp = pl.concat([plays.group_by("posteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                 plays.group_by("defteam", "season", "game_id", "week").agg(tp=pl.len()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))])
gp = gp.join(tgp, on=["team", "season", "game_id", "week", "side"]).with_columns(sh=c("n") / c("tp"))
reg = gp.select("pid", "side", "season", "team").unique()
grid = tgp.join(reg, on=["season", "team", "side"]).join(gp.select("pid", "side", "season", "team", "week", "sh"), on=["pid", "side", "season", "team", "week"], how="left").with_columns(c("sh").fill_null(0)).sort("pid", "side", "season", "team", "week")
grid = grid.with_columns(prior=c("sh").shift(1).rolling_mean(3).over("pid", "side", "season", "team"), ng=c("sh").shift(1).cum_count().over("pid", "side", "season", "team"),
                         prev_game=c("game_id").shift(1).over("pid", "side", "season", "team"), prev_sh=c("sh").shift(1).over("pid", "side", "season", "team"))
ab = grid.filter((c("ng") >= 3) & (c("prior") >= 0.6) & (c("sh") == 0) & (c("week") > 3))
inj = pl.concat([pl.scan_parquet(f).select(c("season").cast(pl.Int32), c("week").cast(pl.Int32), "gsis_id", "report_status", "game_type").collect() for s in range(2017, 2025) for f in glob.glob(RAW + f"injuries/season={s}/*.parquet")])
inj = inj.filter(c("game_type") == "REG").with_columns(announced=c("report_status").is_in(["Out", "Doubtful"])).group_by("gsis_id", "season", "week").agg(c("announced").any())
ab = ab.join(inj, left_on=["pid", "season", "week"], right_on=["gsis_id", "season", "week"], how="left").with_columns(c("announced").fill_null(False))
gE = pl.concat([plays.group_by("posteam", "season", "game_id").agg(e=c("epa").mean()).rename({"posteam": "team"}).with_columns(side=pl.lit("o")),
                plays.group_by("defteam", "season", "game_id").agg(e=-c("epa").mean()).rename({"defteam": "team"}).with_columns(side=pl.lit("d"))]).filter(c("season") >= 2017)


def absence_slope(vals, lab, sel=None, fake=False, quiet=False):
    a = ab if sel is None else ab.filter(sel)
    if fake:
        a = a.filter(c("prev_sh") > 0).with_columns(game_id=c("prev_game"))
    a = a.join(vals.with_columns(season=c("season") + 1), on=["pid", "side", "season"])
    m = a.with_columns(cost=c("v") * c("prior")).group_by("season", "team", "game_id", "side").agg(c("cost").sum())
    g = gE.join(m, on=["season", "team", "game_id", "side"], how="left").with_columns(c("cost").fill_null(0))
    g = g.with_columns(ed=c("e") - c("e").mean().over("season", "team", "side"), cd=c("cost") - c("cost").mean().over("season", "team", "side"))
    x, y = -g["cd"].to_numpy(), g["ed"].to_numpy(); gid = g["game_id"].to_numpy()
    s = np.polyfit(x, y, 1)[0]
    ug, inv = np.unique(gid, return_inverse=True)
    order = np.argsort(inv); bounds = np.searchsorted(inv[order], np.arange(len(ug) + 1))
    bs = []
    for _ in range(500):
        pk = rng.integers(0, len(ug), len(ug))
        kk = np.concatenate([order[bounds[q]:bounds[q + 1]] for q in pk])
        bs.append(np.polyfit(x[kk], y[kk], 1)[0])
    if not quiet:
        out(f"  {lab}: slope {s:+.2f} (90% {ci(bs)[0]:+.2f} to {ci(bs)[1]:+.2f}); {a.height:,} absences")
    return s, np.array(bs)


lv = PT.select("pid", "side", "season", "grp", v=c("rate") - c("repl"))
s_real, b_real = absence_slope(lv, "latent, all")
s_fake, b_fake = absence_slope(lv, "check 5, latent, fake dates", fake=True)
dd_ = b_real - b_fake
out(f"  H235 / I800: real minus fake {s_real - s_fake:+.2f} (90% {ci(dd_)[0]:+.2f} to {ci(dd_)[1]:+.2f}) -> {'holds' if 0.5 <= s_real - s_fake <= 2.0 and ci(dd_)[0] > 0 else 'fails'} (0.5-2.0, interval above zero)")
s_ea, _ = absence_slope(lv, "check 9, announced", sel=c("announced"))
s_un, _ = absence_slope(lv, "check 9, unannounced", sel=~c("announced"))
qa = absence_slope(lv, "check 8, QB absences", sel=c("pid").is_in(PT.filter(c("grp") == "QB")["pid"].unique().to_list()))
out("  (the team's EPA a play, the outcome below the margin (W32), is the slope's own unit)")

out("\n== Check 6: known truths; check 7: the books; check 8 ==")
top = PT.filter(c("n") >= 200).with_columns(rk=c("pts").rank("ordinal", descending=True).over("season")).filter(c("rk") <= 20)
out(f"  QBs in each season's top 20: {top.filter(c('grp') == 'QB').height / 9:.1f} of 20; groups in the top 20: " + ", ".join(f"{q['grp']} {q['len']}" for q in top.group_by("grp").len().sort("len", descending=True).iter_rows(named=True)))
qbs = on.filter((c("side") == "o") & (c("grp") == "QB")).group_by("team", "season", "pid").agg(n=pl.len()).sort("n", descending=True).unique(["team", "season"], keep="first").select("team", "season", qb="pid")
ch = qbs.join(qbs.select("team", season=c("season") + 1, qb_old="qb"), on=["team", "season"]).filter(c("qb") != c("qb_old"))
qv = PT.filter(c("grp") == "QB").select("pid", season=c("season") + 1, qv="rate")
ch = ch.join(qv.rename({"pid": "qb"}), on=["qb", "season"]).join(qv.rename({"pid": "qb_old", "qv": "qv_old"}), on=["qb_old", "season"])
ch = ch.join(ts.select("team", "season", "off"), on=["team", "season"]).join(ts.select("team", season=c("season") + 1, off0="off"), on=["team", "season"])
x, y = (ch["qv"] - ch["qv_old"]).to_numpy(), (ch["off"] - ch["off0"]).to_numpy()
s6 = np.polyfit(x, y, 1)[0]; bs6 = [np.polyfit(x[kk], y[kk], 1)[0] for kk in rng.integers(0, len(x), (2000, len(x)))]
out(f"  a QB change ({len(x)} team-seasons): offense EPA a play moves {s6:+.2f} per EPA a play of QB difference (90% {ci(bs6)[0]:+.2f} to {ci(bs6)[1]:+.2f})")
qlo, qhi = ci(qa[1])
out(f"  check 8: QB absences {qa[0]:+.2f} ({qlo:+.2f} to {qhi:+.2f}) against QB changes {s6:+.2f} ({ci(bs6)[0]:+.2f} to {ci(bs6)[1]:+.2f}) -> {'overlap' if max(qlo, ci(bs6)[0]) <= min(qhi, ci(bs6)[1]) else 'apart'}")
bk = PT.group_by("team", "season", "side").agg(t=c("tot").sum()).join(resid.select("team", "season", "side", "teamtot"), on=["team", "season", "side"])
for sd_ in ("o", "d"):
    q = bk.filter(c("side") == sd_)
    out(f"  check 7, {'offense' if sd_ == 'o' else 'defense'}: players' points add up to {np.polyfit(q['teamtot'], q['t'], 1)[0]:.0%} of the team-season total beyond the league (r {np.corrcoef(q['teamtot'], q['t'])[0, 1]:+.2f})")

# ---------------------------------------------------------------- I802: the player-level Elo
out("\n== I802: a player-level Elo (a Kalman filter over plays in date order, team-season units as the control) ==")
E = elo.prep(plays, on)
res, _ = elo.run(E, "reset")
ent = E["ents"]
n_ = on.group_by("pid", "side", "season", "team").agg(n=pl.len()).sort("n", descending=True).unique(["pid", "side", "season"], keep="first")
rows = []
for s, mu in res:
    rows.append(ent.with_columns(season=pl.lit(s, pl.Int32), v=pl.Series(elo.MIX * mu[:E["nE"], 0] + (1 - elo.MIX) * mu[:E["nE"], 1])))
EL = pl.concat(rows).join(n_, on=["pid", "side", "season"]).with_columns(vc=c("v") - c("v").mean().over("season", "grp"))
C_elo, _ = carry(EL, lab="Elo, reset each season")
ne = sum(x["ok"] for x in C_elo.values())
out(f"  carries in {ne} of 8 against the latent model's {n797}")
# W37 for the Elo: +0.1 EPA on every play of 30 offensive players, 2019
cand = on.filter((c("season") == 2019) & (c("side") == "o")).group_by("pid").agg(n=pl.len()).filter(c("n") >= 400)["pid"].to_list()
pick = list(rng.choice(cand, 30, replace=False))
prow = on.filter((c("season") == 2019) & c("pid").is_in(pick))["row"].unique()
bump = E["p"].select(x=c("row").is_in(prow.to_list()).cast(pl.Float64) * 0.1)["x"].to_numpy()
r0, _ = elo.run(E, "reset", seasons={2019}); r1, _ = elo.run(E, "reset", r=E["r"] + bump, seasons={2019})
ix = ent.with_row_index("j").filter(c("pid").is_in(pick) & (c("side") == "o"))["j"].to_numpy()
mv = lambda mu: elo.MIX * mu[ix, 0] + (1 - elo.MIX) * mu[ix, 1]
out(f"  W37: a planted +0.10 EPA a play comes back at {(mv(r1[0][1]) - mv(r0[0][1])).mean() / 0.1:.0%}")
# the next-game test: ratings just before a game against the same players' ratings at the season's start
gs = {}
gq = on.group_by("game_id", "season", "team", "side", "pid").agg(n=pl.len()).join(on.group_by("game_id", "team", "side").agg(tp=c("row").n_unique()), on=["game_id", "team", "side"])
gq = gq.join(ent.with_row_index("j").select("pid", "side", "j"), on=["pid", "side"])
tid = E["tid"].with_row_index("jj").select(team="t", season="s", side="sd", e=(c("tu").cast(pl.Int64) + E["nE"]))
for (gid, tm, sd_), d in gq.group_by(["game_id", "team", "side"]):
    s = d["season"][0]
    tu = tid.filter((c("team") == tm) & (c("season") == s) & (c("side") == sd_))["e"]
    ixs = np.concatenate([d["j"].to_numpy().astype(np.int64), tu.to_numpy()]); sh = np.concatenate([(d["n"] / d["tp"]).to_numpy(), np.ones(len(tu))])
    gs.setdefault(gid, {})[(tm, sd_)] = (ixs, sh)
_, fc = elo.run(E, "carry", game_shares=gs)
F = pl.DataFrame(fc, schema=["game_id", "team", "side", "cur", "pre"], orient="row")
off = F.filter(c("side") == "o").join(plays.group_by("game_id", "posteam").agg(y=c("epa").mean(), dt=c("defteam").first(), season=c("season").first()), left_on=["game_id", "team"], right_on=["game_id", "posteam"])
off = off.join(F.filter(c("side") == "d").select("game_id", dt="team", dcur="cur", dpre="pre"), on=["game_id", "dt"]).filter(c("season") >= 2017)
off = off.with_columns(xc=c("cur") - c("dcur"), xp=c("pre") - c("dpre"))
tr = off.filter(c("season") <= 2020); te = off.filter(c("season") >= 2021)
errs = {}
for xcol in ("xc", "xp"):
    bb = np.polyfit(tr[xcol].to_numpy(), tr["y"].to_numpy(), 1)
    errs[xcol] = (te["y"].to_numpy() - np.polyval(bb, te[xcol].to_numpy())) ** 2
ug, inv = np.unique(te["game_id"].to_numpy(), return_inverse=True)
d = []
for _ in range(2000):
    wts = np.bincount(rng.integers(0, len(ug), len(ug)), minlength=len(ug))[inv]
    d.append(1 - (wts * errs["xc"]).sum() / (wts * errs["xp"]).sum())
g802 = 1 - errs["xc"].sum() / errs["xp"].sum()
out(f"  the next game's offense EPA a play, 2021-2024 ({te.height:,} team-games): ratings before the game against the season's start: {g802:+.2%} (90% {ci(d)[0]:+.2%} to {ci(d)[1]:+.2%})")
out(f"  I802 (carries within one group of the latent model, and the in-season ratings forecast better): {'holds' if abs(ne - n797) <= 1 and ci(d)[0] > 0 else 'fails'}")
lap("done")
out("\nDone.")
