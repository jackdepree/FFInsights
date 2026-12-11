"""draft-slot's exploration, first look (2026-12-10): the noise ceiling, then the three methods the CEO approved
("Please start to test all three"): (1) the plain curve for H216-H220 and the twins I739, I740; (2) the round-line
discontinuity for H215; (3) a difference in discontinuities around the 2011 rookie wage scale, on depth-chart starts.

Pass rules are the ones written in HUNCHES.md and IDEAS.md before this ran (commit f68c4ef). Usage = a player's share
of his team's regular-season snaps on his side (offense, defense; special teams for K, P, LS), summed over his games and
divided by the season's games (16, 17 from 2021); a drafted player with no snap row counts 0. Snap counts and rosters
are read through the gateway (retrospective); the draft table is the raw nflverse file (an offseason source with no
grain table yet; every column used here is known the day after the draft, except w_av, which only H220's second
value curve uses, as a description). The 2025 vault is never read.

Run from pcf/:  python projects/draft-slot/explore/first_look.py > projects/draft-slot/explore/first_look.txt
"""

# ruff: noqa: E501, I001, E402
from pcf.core.seal import seal

seal()

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
rng = np.random.default_rng(20261210)
LAST = 2024
GROUP = {"QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE",
         "T": "OL", "OT": "OL", "G": "OL", "OG": "OL", "C": "OL", "OL": "OL",
         "DT": "IDL", "NT": "IDL", "DL": "IDL", "DE": "EDGE", "OLB": "EDGE",
         "LB": "LB", "ILB": "LB", "MLB": "LB",
         "DB": "DB", "CB": "DB", "S": "DB", "SS": "DB", "FS": "DB", "SAF": "DB",
         "K": "ST", "P": "ST", "LS": "ST"}
SIDE = {"QB": "off", "RB": "off", "WR": "off", "TE": "off", "OL": "off",
        "IDL": "def", "EDGE": "def", "LB": "def", "DB": "def", "ST": "st"}
STARTERS = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5, "IDL": 2, "EDGE": 2, "LB": 2, "DB": 5, "ST": 3}
GROUPS = list(STARTERS)


def reg_week(s):
    return s.str.split("_").list.get(1).cast(pl.Int32)


def maxweek(season):
    return pl.when(season >= 2021).then(18).otherwise(17)


# ---------------------------------------------------------------- frames
v = Gateway(TableSource(seasons=list(range(2002, LAST + 1)))).view(END_OF_TIME, "retrospective", {"player_game": ("snaps", "roster", "depth")})
snaps = v.table("player_game", seasons=list(range(2013, LAST + 1)))
snaps = snaps.select("gsis_id", "game_id", "season", "offense_pct", "defense_pct", "st_pct", "position", "week", "team")
snaps = snaps.filter(c("offense_pct").is_not_null() | c("defense_pct").is_not_null() | c("st_pct").is_not_null())
snaps = snaps.with_columns(wk=reg_week(c("game_id"))).filter(c("wk") <= maxweek(c("season")))
games = pl.when(c("season") >= 2021).then(17).otherwise(16)

raw = get_config().zone("raw") / "nflverse" / "draft_picks" / "draft_picks.parquet"
dall = pl.scan_parquet(raw).filter(c("season").is_between(2000, LAST)).collect()
# round edges from the full draft (a pick with no gsis id still marks a round's edge)
rl = dall.group_by(c("season").alias("cls"), "round").agg(first=c("pick").min(), last=c("pick").max())
dp = dall.filter(c("gsis_id").is_not_null())
dp = dp.with_columns(group=c("position").replace_strict(GROUP, default=None)).filter(c("group").is_not_null())
dp = dp.select("round", "pick", "gsis_id", "group", "w_av", cls="season")
# round boundaries: the last pick of each round in each class
dp = dp.join(rl, on=["cls", "round"]).with_columns(in_round=c("pick") - c("first") + 1)

# season usage on the player's draft side, for every player-season with snaps
def side_pct(side):
    return {"off": c("offense_pct"), "def": c("defense_pct"), "st": c("st_pct")}[side]


per_side = snaps.group_by("gsis_id", "season").agg(
    off=c("offense_pct").fill_null(0).sum(), deff=c("defense_pct").fill_null(0).sum(), st=c("st_pct").fill_null(0).sum(),
    off_h1=c("offense_pct").fill_null(0).filter(c("wk") % 2 == 1).sum(), off_h2=c("offense_pct").fill_null(0).filter(c("wk") % 2 == 0).sum(),
    def_h1=c("defense_pct").fill_null(0).filter(c("wk") % 2 == 1).sum(), def_h2=c("defense_pct").fill_null(0).filter(c("wk") % 2 == 0).sum(),
    st_h1=c("st_pct").fill_null(0).filter(c("wk") % 2 == 1).sum(), st_h2=c("st_pct").fill_null(0).filter(c("wk") % 2 == 0).sum(),
)
G = games


def usage_on(side, suffix=""):
    col = {"off": "off", "def": "deff", "st": "st"}[side] if not suffix else {"off": "off", "def": "def", "st": "st"}[side] + suffix
    return c(col)


# benchmark: the median usage of each group's starters (top-N per team-season by usage), all rostered players 2013-2024
pos = snaps.group_by("gsis_id", "season").agg(position=c("position").drop_nulls().mode().first(), team=c("team").drop_nulls().mode().first())
# positions from the draft table (rosters label most of the front seven "DL" or "LB", so edge rushers vanish there);
# so the benchmark is drafted players only (classes 2000 on), which leaves undrafted starters out
allp = per_side.join(pos.drop("position"), on=["gsis_id", "season"]).join(dp.select("gsis_id", "group").unique("gsis_id"), on="gsis_id")
allp = allp.with_columns(
    u=pl.when(c("group").replace_strict(SIDE) == "off").then(c("off")).when(c("group").replace_strict(SIDE) == "def").then(c("deff")).otherwise(c("st")) / G)
allp = allp.with_columns(rk=c("u").rank("ordinal", descending=True).over("team", "season", "group"))
bench = (allp.filter(c("rk") <= c("group").replace_strict(STARTERS)).group_by("group").agg(bench=c("u").median()))
BENCH = dict(bench.iter_rows())
spots = allp.filter(c("u") >= 0.5).group_by("group").len().with_columns(share=c("len") / c("len").sum())

# draft frame: classes 2013-2024, career years 1-4, usage 0 when absent
rows = []
for k in range(1, 5):
    rows.append(dp.filter(c("cls") >= 2013).with_columns(yr=pl.lit(k), season=c("cls") + k - 1).filter(c("season") <= LAST))
f = pl.concat(rows).join(per_side, on=["gsis_id", "season"], how="left").fill_null(0)
side = c("group").replace_strict(SIDE)
f = f.with_columns(
    u=pl.when(side == "off").then(c("off")).when(side == "def").then(c("deff")).otherwise(c("st")) / G,
    u1=pl.when(side == "off").then(c("off_h1")).when(side == "def").then(c("def_h1")).otherwise(c("st_h1")) / (G / 2),
    u2=pl.when(side == "off").then(c("off_h2")).when(side == "def").then(c("def_h2")).otherwise(c("st_h2")) / (G / 2),
)
f = f.with_columns(rel=(c("u") / c("group").replace_strict(BENCH)).clip(0, 1.5), lp=c("pick").log())

# ---------------------------------------------------------------- helpers
def design(d, inter=None, levels=True):
    X = [np.ones(d.height), d["lp"].to_numpy()]
    if levels:
        for g in GROUPS[1:]:
            X.append((d["group"] == g).to_numpy().astype(float))
    if inter is not None:
        for g in GROUPS[1:]:
            X.append((inter == g).astype(float) * d["lp"].to_numpy())
    return np.column_stack(X)


def fitpred(Xa, ya, Xb):
    b = np.linalg.lstsq(Xa, ya, rcond=None)[0]
    return Xb @ b


def boot_ci(e, n=2000, q=(5, 95)):
    idx = rng.integers(0, len(e), (n, len(e)))
    m = e[idx].mean(1)
    return e.mean(), *np.percentile(m, q)


def shuffle_within(labels, keys):
    out = labels.copy()
    for k in np.unique(keys):
        i = np.where(keys == k)[0]
        out[i] = rng.permutation(labels[i])
    return out


print("== Data ==")
r1 = f.filter(c("yr") == 1)
print(f"drafted players with a gsis id, classes 2013-{LAST}: {r1.height}; with any rookie snap: {(r1['u'] > 0).sum()}")
print("starter benchmark (median usage of each group's top-N per team-season):", {k: round(v, 2) for k, v in BENCH.items()})
print("rookies by group:", dict(r1.group_by("group").len().sort("group").iter_rows()))

# ---------------------------------------------------------------- noise ceiling
print("\n== Noise ceiling ==")
a = r1.filter(c("u") > 0)
rh = np.corrcoef(a["u1"].to_numpy(), a["u2"].to_numpy())[0, 1]
print(f"rookie usage, odd weeks against even weeks (players with snaps): r {rh:.3f}; Spearman-Brown reliability of the season {2 * rh / (1 + rh):.3f}")
y = r1["rel"].to_numpy()
tr = (r1["cls"] <= 2020).to_numpy()
var = y[~tr].var()
for name, X in (("position only", design(r1).take([0] + list(range(2, 2 + len(GROUPS) - 1)), axis=1)), ("pick + position", design(r1))):
    p = fitpred(X[tr], y[tr], X[~tr])
    print(f"  held-out (classes 2021-{LAST}) R2 of relative rookie usage, {name}: {1 - ((y[~tr] - p) ** 2).mean() / var:.3f}")
b0 = []
for _ in range(50):
    i = rng.integers(0, tr.sum(), tr.sum())
    X = design(r1)
    b0.append(fitpred(X[tr][i], y[tr][i], X[~tr]))
print(f"  fitting noise (50 resamples of the training rows): sd of a held-out forecast {np.std(b0, 0).mean():.4f} against the target's sd {y[~tr].std():.3f}")

# ---------------------------------------------------------------- method 1: the plain curve
print("\n== Method 1: the plain curve ==")
# I740: log pick beside position levels, held out
X0 = design(r1).take([0] + list(range(2, 2 + len(GROUPS) - 1)), axis=1)
X1 = design(r1)
e0 = (y[~tr] - fitpred(X0[tr], y[tr], X0[~tr])) ** 2
e1 = (y[~tr] - fitpred(X1[tr], y[tr], X1[~tr])) ** 2
m, lo, hi = boot_ci((e0 - e1) / e0.mean())
print(f"I740 log pick beside position levels: gain {100 * m:+.1f}% of squared error (90% {100 * lo:+.1f} to {100 * hi:+.1f})")

# H216: rounds 1-3 relative usage by group
e3 = r1.filter(c("round") <= 3)
print("H216 rookies from rounds 1-3, relative usage by group (mean, 90% interval, n):")
cis = {}
for g in GROUPS:
    z = e3.filter(c("group") == g)["rel"].to_numpy()
    if len(z) < 5:
        print(f"  {g:5} n {len(z)} (too few)")
        continue
    cis[g] = boot_ci(z)
    print(f"  {g:5} {cis[g][0]:.2f} ({cis[g][1]:.2f} to {cis[g][2]:.2f}), n {len(z)}, raw usage {e3.filter(c('group') == g)['u'].mean():.2f}")
labs, rel3, key = e3["group"].to_numpy(), e3["rel"].to_numpy(), (e3["cls"] * 10 + e3["round"]).to_numpy()


def between(lb):
    mu = rel3.mean()
    return sum((lb == g).sum() * (rel3[lb == g].mean() - mu) ** 2 for g in np.unique(lb)) / len(rel3)


bv = between(labs)
cp = [between(shuffle_within(labs, key)) for _ in range(19)]
apart = sum(1 for g in cis for h in cis if g < h and (cis[g][1] > cis[h][2] or cis[h][1] > cis[g][2]))
print(f"  between-group variance {bv:.4f}; 19 copies max {max(cp):.4f}; pairs with intervals apart: {apart}")
print(f"  H216 {'HOLDS' if bv > max(cp) and apart >= 1 else 'FAILS'} by its rule")

# H217: position x log pick
inter = r1["group"].to_numpy()
X2 = design(r1, inter=inter)
e2 = (y[~tr] - fitpred(X2[tr], y[tr], X2[~tr])) ** 2
m, lo, hi = boot_ci((e1 - e2) / e1.mean())
copies = []
for _ in range(19):
    sh = shuffle_within(inter, r1["cls"].to_numpy())
    Xs = design(r1, inter=sh)
    es = (y[~tr] - fitpred(Xs[tr], y[tr], Xs[~tr])) ** 2
    copies.append(((e1 - es) / e1.mean()).mean())
print(f"H217 position x log pick beside levels: gain {100 * m:+.2f}% (90% {100 * lo:+.2f} to {100 * hi:+.2f}); 19 copies max {100 * max(copies):+.2f}%")
print(f"  H217 {'HOLDS' if m > max(copies) and lo > 0 else 'FAILS'} by its rule")
bfull = np.linalg.lstsq(X2, y, rcond=None)[0]
sl = {GROUPS[0]: bfull[1]}
for j, g in enumerate(GROUPS[1:]):
    sl[g] = bfull[1] + bfull[1 + len(GROUPS) - 1 + 1 + j]
print("  slope of relative rookie usage on log pick, by group (all classes):", {g: round(s, 3) for g, s in sl.items()})
wr = r1.filter(c("group") == "WR").with_columns(rd_mean=c("rel").mean().over("round"))
allr = r1.with_columns(rd_mean=c("rel").mean().over("round"))
for rd in (1, 2, 3):
    print(f"  round {rd}: WR relative usage {r1.filter((c('group') == 'WR') & (c('round') == rd))['rel'].mean():.2f} against the round's mean {r1.filter(c('round') == rd)['rel'].mean():.2f}")

# H218: |Spearman| year 2 vs year 1, same players (classes to 2023)
w = f.filter(c("yr") <= 2).pivot(on="yr", index=["gsis_id", "pick", "group", "cls"], values="u").drop_nulls()
w = w.rename({"1": "y1", "2": "y2"})


def spear(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return np.corrcoef(ra, rb)[0, 1]


pk, y1v, y2v = w["pick"].to_numpy(), w["y1"].to_numpy(), w["y2"].to_numpy()
d0 = abs(spear(pk, y2v)) - abs(spear(pk, y1v))
bs = []
for _ in range(1000):
    i = rng.integers(0, len(pk), len(pk))
    bs.append(abs(spear(pk[i], y2v[i])) - abs(spear(pk[i], y1v[i])))
lo, hi = np.percentile(bs, [5, 95])
print(f"H218 Spearman with pick: year 1 {spear(pk, y1v):+.3f}, year 2 {spear(pk, y2v):+.3f} (n {len(pk)}); |year 2| - |year 1| {d0:+.3f} (90% {lo:+.3f} to {hi:+.3f})")
print(f"  H218 {'HOLDS' if lo > 0 else 'FAILS'} by its rule")
for g in GROUPS:
    s = w.filter(c("group") == g)
    if s.height >= 30:
        print(f"    {g:5} year 1 {spear(s['pick'].to_numpy(), s['y1'].to_numpy()):+.2f}, year 2 {spear(s['pick'].to_numpy(), s['y2'].to_numpy()):+.2f} (n {s.height})")

# H219 and I739: one curve on log pick over career years 1-4 pooled; residuals by career year
yy, Xc = f["rel"].to_numpy(), np.column_stack([np.ones(f.height), f["lp"].to_numpy()])
res = yy - Xc @ np.linalg.lstsq(Xc, yy, rcond=None)[0]
f = f.with_columns(res=pl.Series(res))
print("I739 pooled residual by career year (relative usage; cut players at 0):")
pooled = {}
for k in range(1, 5):
    z = f.filter(c("yr") == k)["res"].to_numpy()
    pooled[k] = boot_ci(z)
    print(f"  year {k}: {pooled[k][0]:+.3f} ({pooled[k][1]:+.3f} to {pooled[k][2]:+.3f}), n {len(z)}")
pp = f.filter(c("cls") <= LAST - 2).pivot(on="yr", index=["gsis_id", "group", "cls"], values="res", aggregate_function="first").drop_nulls(["1", "3"])
ch = (pp["3"] - pp["1"]).to_numpy()
m, lo, hi = boot_ci(ch)
print(f"  year 1 to 3 change, same players (classes to {LAST - 2}): {m:+.3f} ({lo:+.3f} to {hi:+.3f})")
print(f"  I739 {'HOLDS' if pooled[1][2] < 0 and lo > 0 else 'FAILS'} by its rule")
print("H219 residual by group and career year, and the year 1 to 3 change (same players):")
chg = {}
grp = pp["group"].to_numpy()
for g in GROUPS:
    rowv = []
    for k in range(1, 5):
        z = f.filter((c("yr") == k) & (c("group") == g))["res"].to_numpy()
        rowv.append(f"{z.mean():+.3f}")
    zc = ch[grp == g]
    chg[g] = boot_ci(zc) if len(zc) > 5 else (np.nan, np.nan, np.nan)
    y1ci = boot_ci(f.filter((c("yr") == 1) & (c("group") == g))["res"].to_numpy())
    print(f"  {g:5} years 1-4 {' '.join(rowv)}; year 1 interval {y1ci[1]:+.3f} to {y1ci[2]:+.3f}; change 1->3 {chg[g][0]:+.3f} ({chg[g][1]:+.3f} to {chg[g][2]:+.3f}), n {len(zc)}")
    chg[g] = (*chg[g], y1ci[2])
cmax = []
keys = pp["cls"].to_numpy()
for _ in range(19):
    sh = shuffle_within(grp, keys)
    cmax.append(max(ch[sh == g].mean() for g in GROUPS if (sh == g).sum() > 5))
passing = [g for g in GROUPS if chg[g][3] < 0 and chg[g][1] > 0 and chg[g][0] > max(cmax)]
print(f"  19 copies' largest group change: max {max(cmax):+.3f}; groups passing every part: {passing or 'none'}")
print(f"  H219 {'HOLDS' if passing else 'FAILS'} by its rule")

# H220: draft value share over starting-spot share (classes 2000-2024)
JJ = [(1, 3000), (2, 2600), (3, 2200), (4, 1800), (5, 1700), (6, 1600), (7, 1500), (8, 1400), (9, 1350), (10, 1300), (16, 1000),
      (20, 850), (25, 720), (32, 590), (33, 580), (40, 500), (48, 420), (50, 400), (64, 270), (65, 265), (75, 215), (96, 116),
      (97, 112), (100, 100), (128, 44), (129, 43), (160, 27), (161, 26.4), (192, 14), (193, 13.6), (224, 2), (256, 1)]
jx, jv = np.array([p for p, _ in JJ], float), np.array([v for _, v in JJ], float)
dv = dp.with_columns(jj=pl.Series(np.interp(dp["pick"].to_numpy(), jx, jv)))
av = dp.filter(c("cls") <= 2015).group_by("pick").agg(av=c("w_av").fill_null(0).mean()).sort("pick")
avs = np.convolve(av["av"].to_numpy(), np.ones(11) / 11, mode="same")
dv = dv.with_columns(avv=pl.Series(np.interp(dv["pick"].to_numpy(), av["pick"].to_numpy(), avs)))
sp_measured = dict(spots.select("group", "share").iter_rows())
sp = {g: n / sum(STARTERS.values()) for g, n in STARTERS.items()}  # fixed starting spots (25 a team), the main reading
print("  starting spots: fixed counts", {g: round(100 * s, 1) for g, s in sp.items()}, "; measured (drafted, usage 0.5+)", {g: round(100 * s, 1) for g, s in sp_measured.items()})
print("H220 share of draft value over share of starting spots (fixed: QB1 RB1 WR3 TE1 OL5 IDL2 EDGE2 LB2 DB5 ST3; disclosed change from usage 0.5+, see the side readings), classes 2000-2024; 90% interval by class:")
cls = dv["cls"].unique().sort().to_numpy()
out = {}
for vcol, name in (("jj", "Jimmy Johnson chart (approximate)"), ("avv", "weighted career AV (w_av) by pick (classes 2000-2015)")):
    tab = dv.group_by("cls", "group").agg(v=c(vcol).sum())
    res = {}
    for g in GROUPS:
        def ratio(cs):
            t = tab.filter(c("cls").is_in(cs.tolist()))
            return t.filter(c("group") == g)["v"].sum() / t["v"].sum() / sp[g]
        bsr = [ratio(rng.choice(cls, len(cls))) for _ in range(500)]
        res[g] = (ratio(cls), *np.percentile(bsr, [5, 95]))
    out[name] = res
    print(f"  {name}:")
    for g in GROUPS:
        print(f"    {g:5} {res[g][0]:.2f} ({res[g][1]:.2f} to {res[g][2]:.2f}); spots {100 * sp[g]:.1f}%")
jjr = out["Jimmy Johnson chart (approximate)"]
print(f"  H220 {'HOLDS' if any(jjr[g][1] > 1.5 for g in GROUPS) and jjr['QB'][0] > 1 else 'FAILS'} by its rule")

# ---------------------------------------------------------------- method 2: round-line discontinuity
print("\n== Method 2: the round-line discontinuity (H215) ==")
BW = 12


def rd(d, center_col, outcome="rel"):
    x = (d["pick"] - d[center_col]).to_numpy().astype(float)
    k = np.abs(x) <= BW
    if k.sum() < 30:
        return np.nan, np.nan, np.nan, 0
    dd = d.filter(pl.Series(k))
    x = x[k]
    D = (x > 0).astype(float)
    Xg = np.column_stack([np.ones(len(x)), D, x, x * D] + [(dd["group"] == g).to_numpy().astype(float) for g in GROUPS[1:]])
    yv = dd[outcome].to_numpy()
    b = np.linalg.lstsq(Xg, yv, rcond=None)[0][1]
    bb = []
    for _ in range(300):
        i = rng.integers(0, len(x), len(x))
        bb.append(np.linalg.lstsq(Xg[i], yv[i], rcond=None)[0][1])
    lo, hi = np.percentile(bb, [5, 95])
    return b, lo, hi, len(x)


def lines(d, rounds=range(1, 7)):
    out = {}
    for r in rounds:
        lastp = rl.filter(c("round") == r).select("cls", lp_=c("last") + 0.5)
        dd = d.join(lastp, on="cls")
        out[r] = rd(dd, "lp_")
    return out


def placebos(d, outcome="rel"):
    taus = []
    for r in range(1, 8):
        for off in range(8, 25):
            cen = rl.filter(c("round") == r).select("cls", lp_=c("first") + off - 0.5)
            dd = d.join(cen, on="cls").filter(c("round") == r)
            t = rd(dd, "lp_", outcome)[0]
            if not np.isnan(t):
                taus.append(t)
    return np.array(taus)


for k in (1, 2, 3, 4):
    d = f.filter(c("yr") == k)
    real = lines(d)
    pl_ = placebos(d)
    thr = np.percentile(np.abs(pl_), 95)
    print(f"career year {k} (relative usage; a negative jump = the next round's first picks play less): placebo |jump| 95th percentile {thr:.3f} over {len(pl_)} placebo lines")
    for r, (t, lo, hi, n) in real.items():
        flag = "*" if (lo > 0 or hi < 0) and abs(t) > thr else ""
        print(f"  round {r}/{r + 1}: jump {t:+.3f} (90% {lo:+.3f} to {hi:+.3f}), n {n} {flag}")
    if k == 1:
        h215 = any((lo > 0 or hi < 0) and abs(t) > thr for t, lo, hi, n in real.values())
        print(f"  H215 {'HOLDS' if h215 else 'FAILS'} by its rule (rookie year)")

# ---------------------------------------------------------------- method 3: difference in discontinuities, 2011
print("\n== Method 3: difference in discontinuities around the 2011 wage scale (depth-chart starts) ==")
dep = v.table("player_game", seasons=list(range(2002, LAST + 1)))
dep = dep.filter(c("depth").is_not_null()).with_columns(wk=reg_week(c("game_id"))).filter(c("wk") <= maxweek(c("season")))
st1 = dep.filter(c("depth") == 1).group_by("gsis_id", "season").agg(starts=c("game_id").n_unique())
# 2004's depth charts are empty (every rookie 0), so the class is left out
r1d = dp.filter((c("cls") >= 2002) & (c("cls") != 2004)).with_columns(season=c("cls")).join(st1, on=["gsis_id", "season"], how="left").fill_null(0)
r1d = r1d.with_columns(ss=c("starts") / pl.when(c("season") >= 2021).then(17).otherwise(16))
chk = r1d.filter(c("cls") >= 2013).join(r1.select("gsis_id", "u"), on="gsis_id")
print(f"the depth-chart outcome against snaps (rookies 2013-{LAST}): r {np.corrcoef(chk['ss'].to_numpy(), chk['u'].to_numpy())[0, 1]:.3f}")
yrly = r1d.group_by("cls").agg(c("ss").mean()).sort("cls")
print("mean rookie starter share by class:", " ".join(f"{a}:{b:.2f}" for a, b in yrly.iter_rows()))
for era, lo_, hi_ in (("2002-2010 (not 2004)", 2002, 2010), (f"2011-{LAST}", 2011, LAST)):
    d = r1d.filter(c("cls").is_between(lo_, hi_))
    res = lines(d.with_columns(rel=c("ss")), rounds=[1, 2, 3])
    print(f"  {era}: " + "; ".join(f"round {r}/{r + 1} {t:+.3f} ({lo:+.3f} to {hi:+.3f}), n {n}" for r, (t, lo, hi, n) in res.items()))
# the difference at the round 1/2 line, bootstrapped by player within era
d_pre = r1d.filter(c("cls").is_between(2002, 2010)).with_columns(rel=c("ss"))
d_post = r1d.filter(c("cls").is_between(2011, LAST)).with_columns(rel=c("ss"))
lastp = rl.filter(c("round") == 1).select("cls", lp_=c("last") + 0.5)


def tau(d):
    dd = d.join(lastp, on="cls")
    x = (dd["pick"] - dd["lp_"]).to_numpy().astype(float)
    k = np.abs(x) <= BW
    dd, x = dd.filter(pl.Series(k)), x[k]
    D = (x > 0).astype(float)
    Xg = np.column_stack([np.ones(len(x)), D, x, x * D] + [(dd["group"] == g).to_numpy().astype(float) for g in GROUPS[1:]])
    return Xg, dd["rel"].to_numpy()


Xa, ya = tau(d_pre)
Xb, yb = tau(d_post)
t0 = np.linalg.lstsq(Xb, yb, rcond=None)[0][1] - np.linalg.lstsq(Xa, ya, rcond=None)[0][1]
bb = []
for _ in range(1000):
    i, j = rng.integers(0, len(ya), len(ya)), rng.integers(0, len(yb), len(yb))
    bb.append(np.linalg.lstsq(Xb[j], yb[j], rcond=None)[0][1] - np.linalg.lstsq(Xa[i], ya[i], rcond=None)[0][1])
lo, hi = np.percentile(bb, [5, 95])
print(f"  the round 1/2 jump, after 2011 minus before: {t0:+.3f} (90% {lo:+.3f} to {hi:+.3f})")


# ---------------------------------------------------------------- side readings (disclosed; not part of any pass rule)
print("\n== Side readings ==")
print("H219, each group against 19 copies of its own label (positions shuffled within class), year 1 to 3 change:")
own = {g: [] for g in GROUPS}
for _ in range(19):
    sh = shuffle_within(grp, keys)
    for g in GROUPS:
        if (sh == g).sum() > 5:
            own[g].append(ch[sh == g].mean())
for g in GROUPS:
    print(f"  {g:5} real {ch[grp == g].mean():+.3f}; its copies' max {max(own[g]):+.3f}; year-1 upper {chg[g][3]:+.3f}")
print("H215 round 1/2 line, other bandwidths and without QBs (relative usage):")
for k in (1, 3):
    d = f.filter(c("yr") == k)
    for bw, lab, dd in ((8, "bw 8", d), (16, "bw 16", d), (12, "bw 12, no QBs", d.filter(c("group") != "QB"))):
        BW = bw
        t_, lo_, hi_, n_ = lines(dd, rounds=[1])[1]
        print(f"  year {k}, {lab}: {t_:+.3f} ({lo_:+.3f} to {hi_:+.3f}), n {n_}")
    BW = 12
d3 = f.filter((c("yr") == 3)).join(rl.filter(c("round") == 1).select("cls", e=c("last")), on="cls").filter((c("pick") - c("e")).abs() <= 12)
print("year 3, picks within 12 of the round 1/2 line: mean usage and share cut (usage 0) by side of the line")
print(d3.group_by(late=(c("pick") > c("e"))).agg(n=pl.len(), u=c("u").mean(), zero=(c("u") == 0).mean(), qb=(c("group") == "QB").mean()).sort("late"))
print("roster labels: 2013-2024 rosters call most of the front seven DL (2,835 player-seasons) or LB (2,778), against DE 445 and OLB 436, so positions come from the draft table")
print("H215 round 1/2 line, a plain difference of means within 6 picks either side (no slopes):")
for k in (1, 2, 3, 4):
    d = f.filter(c("yr") == k).join(rl.filter(c("round") == 1).select("cls", e=c("last")), on="cls").with_columns(x=c("pick") - c("e"))
    a_ = d.filter(c("x").is_between(-5, 0))["rel"].to_numpy()
    b_ = d.filter(c("x").is_between(1, 6))["rel"].to_numpy()
    bs_ = [rng.choice(b_, len(b_)).mean() - rng.choice(a_, len(a_)).mean() for _ in range(1000)]
    print(f"  year {k}: round 2's first six minus round 1's last six {b_.mean() - a_.mean():+.3f} (90% {np.percentile(bs_, 5):+.3f} to {np.percentile(bs_, 95):+.3f}), n {len(a_)} and {len(b_)}")

# the round line also resets the draft order: pick 32 is the best team's, pick 33 the worst's. Control for the
# rookie team's win share the season before (his team from the roster table in his rookie season; schedules' results)
gv = Gateway(TableSource(seasons=list(range(2001, LAST + 1)))).view(END_OF_TIME, "retrospective", {"game": ("schedule", "result")})
gm = gv.table("game", seasons=list(range(2001, LAST + 1))).filter(c("game_type") == "REG")
tw = pl.concat([gm.select("season", team="home_team", w=(c("result") > 0).cast(pl.Float64) + 0.5 * (c("result") == 0)),
                gm.select("season", team="away_team", w=(c("result") < 0).cast(pl.Float64) + 0.5 * (c("result") == 0))])
tw = tw.group_by("season", "team").agg(wp=c("w").mean()).with_columns(season=c("season") + 1)
rt = v.table("player_game", seasons=list(range(2013, LAST + 1))).group_by("gsis_id", "season").agg(team=c("team").drop_nulls().mode().first())
rook_team = dp.filter(c("cls") >= 2013).select("gsis_id", season=c("cls")).join(rt, on=["gsis_id", "season"]).join(tw, on=["season", "team"]).select("gsis_id", "wp")
print("H215 side reading: the round 1/2 line within 6 picks, with and without the rookie team's previous win share (rookies with a roster row):")
for k in (1, 2, 3, 4):
    d = (f.filter(c("yr") == k).join(rl.filter(c("round") == 1).select("cls", e=c("last")), on="cls").with_columns(x=c("pick") - c("e"))
         .filter(c("x").is_between(-5, 6)).join(rook_team, on="gsis_id"))
    D = (d["x"] > 0).to_numpy().astype(float)
    yv, wpv = d["rel"].to_numpy(), d["wp"].to_numpy()
    def coef(withwp, i=None):
        i = np.arange(len(yv)) if i is None else i
        X = np.column_stack([np.ones(len(i)), D[i]] + ([wpv[i]] if withwp else []))
        return np.linalg.lstsq(X, yv[i], rcond=None)[0]
    for w_ in (False, True):
        bb = [coef(w_, rng.integers(0, len(yv), len(yv)))[1] for _ in range(1000)]
        b_ = coef(w_)
        extra = f", win share slope {b_[2]:+.3f}" if w_ else f", previous win share {wpv[D == 0].mean():.2f} (round 1's last six) against {wpv[D == 1].mean():.2f} (round 2's first six)"
        print(f"  year {k}, {'with' if w_ else 'without'} the control: {b_[1]:+.3f} (90% {np.percentile(bb, 5):+.3f} to {np.percentile(bb, 95):+.3f}), n {len(yv)}{extra}")
