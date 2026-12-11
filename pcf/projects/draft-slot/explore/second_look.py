"""draft-slot's exploration, second look (2026-12-10): the causal question pushed further (the CEO: "Can you please
explore the causal question further? ... using draft capital to infer team's intent and to infer future usage outcomes").

Bets, odds and pass rules were committed before this ran (ec75e6f): H221 (draft capital x vacancy, the CEO 40%, Claude
35%), its plain twin I742, team intent I743, and I741 (within-team: round 2 against round 1 picks by year three).

Usage and relative usage are the first look's (first_look.py). Vacancy is new: one minus the summed relative usage
(capped at 1 each) of the team's top-N players at the rookie's coarse group the season before, over N. Coarse groups
come from roster labels for incumbents (QB, RB, WR, TE, OL, DL, LB, DB, ST) and from the draft table's raw position for
rookies (DE, DT, NT, DL -> DL; OLB, ILB, LB -> LB), since rosters call the front seven DL or LB. Teams are joined as
franchises (STL/LA, SD/LAC, OAK/LV are one each), so a move doesn't break the season-before join. 2025 stays sealed.

Run from pcf/:  python projects/draft-slot/explore/second_look.py > projects/draft-slot/explore/second_look.txt
"""

# ruff: noqa: E501, I001, E402
from pcf.core.seal import seal

seal()

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource

c = pl.col
rng = np.random.default_rng(20261211)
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
# coarse vacancy groups
VG = {"QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE",
      "T": "OL", "OT": "OL", "G": "OL", "OG": "OL", "C": "OL", "OL": "OL",
      "DT": "DL", "NT": "DL", "DL": "DL", "DE": "DL",
      "LB": "LB", "ILB": "LB", "MLB": "LB", "OLB": "LB",
      "DB": "DB", "CB": "DB", "S": "DB", "SS": "DB", "FS": "DB", "SAF": "DB",
      "K": "ST", "P": "ST", "LS": "ST"}
VN = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5, "DL": 4, "LB": 2, "DB": 5, "ST": 3}
VSIDE = {"QB": "off", "RB": "off", "WR": "off", "TE": "off", "OL": "off", "DL": "def", "LB": "def", "DB": "def", "ST": "st"}
FRANCHISE = {"STL": "LA", "LAR": "LA", "LA": "LA", "SD": "LAC", "SDG": "LAC", "LAC": "LAC", "OAK": "LV", "LVR": "LV", "LV": "LV",
             "GNB": "GB", "KAN": "KC", "NWE": "NE", "NOR": "NO", "SFO": "SF", "TAM": "TB"}


def fr(col):
    return col.replace(FRANCHISE)


def reg_week(s):
    return s.str.split("_").list.get(1).cast(pl.Int32)


# ---------------------------------------------------------------- frames (the first look's, plus teams and roster labels)
v = Gateway(TableSource(seasons=list(range(2012, LAST + 1)))).view(END_OF_TIME, "retrospective", {"player_game": ("snaps", "roster")})
snaps = v.table("player_game", seasons=list(range(2013, LAST + 1)))
snaps = snaps.filter(c("offense_pct").is_not_null() | c("defense_pct").is_not_null() | c("st_pct").is_not_null())
snaps = snaps.with_columns(wk=reg_week(c("game_id"))).filter(c("wk") <= pl.when(c("season") >= 2021).then(18).otherwise(17))
G = pl.when(c("season") >= 2021).then(17).otherwise(16)
ps = snaps.group_by("gsis_id", "season").agg(
    off=c("offense_pct").fill_null(0).sum(), deff=c("defense_pct").fill_null(0).sum(), st=c("st_pct").fill_null(0).sum(),
    team=fr(c("team")).drop_nulls().mode().first(), rpos=c("position").drop_nulls().mode().first(),
    teams=fr(c("team")).drop_nulls().unique())

raw = get_config().zone("raw") / "nflverse" / "draft_picks" / "draft_picks.parquet"
dall = pl.scan_parquet(raw).filter(c("season").is_between(2000, LAST)).collect()
rl = dall.group_by(c("season").alias("cls"), "round").agg(first=c("pick").min(), last=c("pick").max())
dp = (dall.filter(c("gsis_id").is_not_null())
      .with_columns(group=c("position").replace_strict(GROUP, default=None), vg=c("position").replace_strict(VG, default=None), dteam=fr(c("team")))
      .filter(c("group").is_not_null()).select("round", "pick", "gsis_id", "group", "vg", "dteam", cls="season"))


def on_side(side_expr):
    return pl.when(side_expr == "off").then(c("off")).when(side_expr == "def").then(c("deff")).otherwise(c("st")) / G


# relative-usage benchmark (drafted players, draft groups), as the first look
allp = ps.join(dp.select("gsis_id", "group").unique("gsis_id"), on="gsis_id").with_columns(u=on_side(c("group").replace_strict(SIDE)))
allp = allp.with_columns(rk=c("u").rank("ordinal", descending=True).over("team", "season", "group"))
BENCH = dict(allp.filter(c("rk") <= c("group").replace_strict(STARTERS)).group_by("group").agg(c("u").median()).iter_rows())

# incumbents by coarse roster group, every rostered player
inc = ps.with_columns(vg=c("rpos").replace_strict(VG, default=None)).filter(c("vg").is_not_null()).with_columns(u=on_side(c("vg").replace_strict(VSIDE)))
inc = inc.with_columns(rk=c("u").rank("ordinal", descending=True).over("team", "season", "vg"))
VB = dict(inc.filter(c("rk") <= c("vg").replace_strict(VN)).group_by("vg").agg(c("u").median()).iter_rows())
inc = inc.with_columns(r=(c("u") / c("vg").replace_strict(VB)).clip(0, 1))
nxt = ps.select("gsis_id", season=c("season") - 1, nteams=c("teams"))
inc = inc.join(nxt, on=["gsis_id", "season"], how="left").with_columns(back=c("nteams").list.contains(c("team")).fill_null(False))


def vacancy(frame, label):
    top = frame.with_columns(rk=c("r").rank("ordinal", descending=True).over("team", "season", "vg")).filter(c("rk") <= c("vg").replace_strict(VN))
    return top.group_by("team", "season", "vg").agg(s=c("r").sum()).with_columns(
        **{label: 1 - c("s") / c("vg").replace_strict(VN)}).select(dteam="team", cls=c("season") + 1, vg="vg", **{label: c(label)})


vac = vacancy(inc, "vac").join(vacancy(inc.filter(c("back")), "vac_back"), on=["dteam", "cls", "vg"], how="full", coalesce=True)
vac = vac.with_columns(c("vac_back").fill_null(1.0))

# draft frame, career years 1-4
rows = [dp.filter(c("cls") >= 2014).with_columns(yr=pl.lit(k), season=c("cls") + k - 1).filter(c("season") <= LAST) for k in range(1, 5)]
f = pl.concat(rows).join(ps.select("gsis_id", "season", "off", "deff", "st"), on=["gsis_id", "season"], how="left").fill_null(0)
f = f.with_columns(u=on_side(c("group").replace_strict(SIDE)))
f = f.with_columns(rel=(c("u") / c("group").replace_strict(BENCH)).clip(0, 1.5), lp=c("pick").log())
f = f.join(vac, on=["dteam", "cls", "vg"], how="left")
miss = f.filter(c("yr") == 1)["vac"].null_count()
f = f.filter(c("vac").is_not_null())


# ---------------------------------------------------------------- helpers
def levels(d):
    return [(d["group"] == g).to_numpy().astype(float) for g in GROUPS[1:]]


def ols(X, y):
    return np.linalg.lstsq(X, y, rcond=None)[0]


def boot(e, n=2000):
    i = rng.integers(0, len(e), (n, len(e)))
    m = e[i].mean(1)
    return e.mean(), *np.percentile(m, [5, 95])


def shuffle_within(a, keys):
    out = a.copy()
    for k in np.unique(keys):
        i = np.where(keys == k)[0]
        out[i] = rng.permutation(a[i])
    return out


r1 = f.filter(c("yr") == 1)
print("== Data ==")
print(f"rookies, classes 2014-{LAST}, with a vacancy: {r1.height} (no team match for {miss})")
print("vacancy benchmarks (median usage of each coarse group's top-N):", {k: round(x, 2) for k, x in VB.items()})
print("strict vacancy by group (mean, sd):", {g: (round(s.mean(), 2), round(s.std(), 2)) for g in VN for s in [r1.filter(c("vg") == g)["vac"]] if len(s)})
print(f"strict against returning-only vacancy: r {np.corrcoef(r1['vac'].to_numpy(), r1['vac_back'].to_numpy())[0, 1]:.2f}")

# ---------------------------------------------------------------- I742 and H221
print("\n== I742 (vacancy beside pick and position) and H221 (draft capital x vacancy) ==")
for k in (1, 2):
    d = f.filter(c("yr") == k)
    y = d["rel"].to_numpy()
    tr = (d["cls"] <= 2020).to_numpy()
    lp, vv = d["lp"].to_numpy(), d["vac"].to_numpy()
    keys = (d["group"] + "_" + d["cls"].cast(pl.Utf8)).to_numpy()
    base = np.column_stack([np.ones(len(y)), lp] + levels(d))
    add = np.column_stack([base, vv])
    full = np.column_stack([add, lp * vv])

    def err(X):
        return (y[~tr] - X[~tr] @ ols(X[tr], y[tr])) ** 2

    e0, e1, e2 = err(base), err(add), err(full)
    m1 = boot((e0 - e1) / e0.mean())
    m2 = boot((e1 - e2) / e1.mean())
    c1, c2 = [], []
    for _ in range(19):
        sv = shuffle_within(vv, keys)
        c1.append(((e0 - err(np.column_stack([base, sv]))) / e0.mean()).mean())
        c2.append(((e1 - err(np.column_stack([add, lp * sv]))) / e1.mean()).mean())
    b = ols(full, y)
    bv = ols(add, y)
    print(f"career year {k} (n {len(y)}; test {(~tr).sum()}):")
    print(f"  I742 vacancy beside pick and position: {100 * m1[0]:+.2f}% (90% {100 * m1[1]:+.2f} to {100 * m1[2]:+.2f}); copies' max {100 * max(c1):+.2f}%; slope {bv[-1]:+.3f} of a starter's usage per unit of vacancy")
    print(f"  H221 log pick x vacancy beside both: {100 * m2[0]:+.2f}% (90% {100 * m2[1]:+.2f} to {100 * m2[2]:+.2f}); copies' max {100 * max(c2):+.2f}%; interaction {b[-1]:+.3f} (negative = vacancy matters more for higher picks)")
    for p_ in (5, 32, 100, 200):
        print(f"    vacancy's effect at pick {p_}: {b[-2] + b[-1] * np.log(p_):+.3f} per unit of vacancy")
    if k == 1:
        i742 = m1[1] > 0 and m1[0] > max(c1)
        h221 = m2[1] > 0 and m2[0] > max(c2) and b[-1] < 0
        print(f"  I742 {'HOLDS' if i742 else 'FAILS'} by its rule; H221 {'HOLDS' if h221 else 'FAILS'} by its rule")

print("the CEO's example, rookies picked in round 1-2, relative rookie usage by the room they joined (strict vacancy, thirds within group):")
e = r1.filter(c("round") <= 2).with_columns(t=c("vac").rank().over("vg") / c("vac").count().over("vg"))
e = e.with_columns(room=pl.when(c("t") <= 1 / 3).then(pl.lit("1 full")).when(c("t") <= 2 / 3).then(pl.lit("2 middle")).otherwise(pl.lit("3 empty")))
print(e.group_by("room").agg(n=pl.len(), rel=c("rel").mean(), vac=c("vac").mean()).sort("room"))
te = r1.filter((c("group") == "TE") & (c("round") <= 3)).sort("vac")
print(f"  tight ends from rounds 1-3 (n {te.height}): usage in the fullest third {te.head(te.height // 3)['rel'].mean():.2f}, emptiest third {te.tail(te.height // 3)['rel'].mean():.2f}")
print("  later rounds (4-7), the same split:", end=" ")
l = r1.filter(c("round") >= 4).with_columns(t=c("vac").rank().over("vg") / c("vac").count().over("vg"))
print(f"full third {l.filter(c('t') <= 1 / 3)['rel'].mean():.2f}, empty third {l.filter(c('t') > 2 / 3)['rel'].mean():.2f}")

print("read: the returning-only vacancy (flagged: post-draft cuts can follow the pick), year 1:")
d = r1
y, tr, lp = d["rel"].to_numpy(), (d["cls"] <= 2020).to_numpy(), d["lp"].to_numpy()
base = np.column_stack([np.ones(len(y)), lp] + levels(d))
for col in ("vac", "vac_back"):
    X = np.column_stack([base, d[col].to_numpy()])
    eb = (y[~tr] - base[~tr] @ ols(base[tr], y[tr])) ** 2
    ex = (y[~tr] - X[~tr] @ ols(X[tr], y[tr])) ** 2
    m = boot((eb - ex) / eb.mean())
    print(f"  {col}: {100 * m[0]:+.2f}% (90% {100 * m[1]:+.2f} to {100 * m[2]:+.2f})")

# ---------------------------------------------------------------- I743: team intent
print("\n== I743: do teams spend early picks where the room is empty? ==")
teams = dp.filter(c("cls") >= 2014).select("dteam").unique()
panel = vac.join(teams, on="dteam").filter(c("cls").is_between(2014, LAST) & c("vg").is_in(list(VN)))
early = dp.filter(c("round") <= 3).group_by("dteam", "cls", "vg").agg(n=pl.len())
panel = panel.join(early, on=["dteam", "cls", "vg"], how="left").with_columns(y=(c("n").fill_null(0) > 0).cast(pl.Float64))
panel = panel.with_columns(z=(c("vac") - c("vac").mean().over("vg")) / c("vac").std().over("vg")).filter(c("z").is_not_null())
yv, zv = panel["y"].to_numpy(), panel["z"].to_numpy()
lev = [(panel["vg"] == g).to_numpy().astype(float) for g in list(VN)[1:]]
X = np.column_stack([np.ones(len(yv)), zv] + lev)
slope = ols(X, yv)[1]
tc = (panel["dteam"] + "_" + panel["cls"].cast(pl.Utf8)).to_numpy()
ut = np.unique(tc)
bs = []
for _ in range(1000):
    pick_ = rng.choice(ut, len(ut))
    idx = np.concatenate([np.flatnonzero(tc == t) for t in pick_])
    bs.append(ols(X[idx], yv[idx])[1])
keys = (panel["vg"] + "_" + panel["cls"].cast(pl.Utf8)).to_numpy()
cp = [ols(np.column_stack([np.ones(len(yv)), shuffle_within(zv, keys)] + lev), yv)[1] for _ in range(19)]
lo, hi = np.percentile(bs, [5, 95])
print(f"team-class-group cells: {len(yv)}; share with a round 1-3 pick {yv.mean():.3f}")
print(f"  slope: {100 * slope:+.1f} points of probability per sd of vacancy (90% {100 * lo:+.1f} to {100 * hi:+.1f}); copies' max {100 * max(cp):+.1f}")
for g in VN:
    s = panel.filter(c("vg") == g)
    if s.height > 50:
        Xg = np.column_stack([np.ones(s.height), s["z"].to_numpy()])
        print(f"    {g:3} {100 * ols(Xg, s['y'].to_numpy())[1]:+.1f} points per sd (base rate {s['y'].mean():.2f})")
print(f"  I743 {'HOLDS' if lo > 0 and slope > max(cp) else 'FAILS'} by its rule")

# ---------------------------------------------------------------- I741: within team, round 2 against round 1
print("\n== I741: the same team's round-1 and round-2 picks, residual from the pick curve ==")
res_all = []
for k in range(1, 5):
    d = f.filter(c("yr") == k)
    X = np.column_stack([np.ones(d.height), d["lp"].to_numpy()] + levels(d))
    res_all.append(d.with_columns(res=pl.Series(d["rel"].to_numpy() - X @ ols(X, d["rel"].to_numpy()))))
fr_ = pl.concat(res_all)
for k in range(1, 5):
    d = fr_.filter((c("yr") == k) & c("round").is_in([1, 2]))
    one = d.sort("pick").group_by("dteam", "cls", "round").agg(res=c("res").first(), pick=c("pick").first())
    w = one.pivot(on="round", index=["dteam", "cls"], values="res").drop_nulls()
    diff = (w["2"] - w["1"]).to_numpy()
    m, lo, hi = boot(diff)
    flips = [np.abs((diff * rng.choice([-1, 1], len(diff))).mean()) for _ in range(19)]
    print(f"  year {k}: round 2 minus round 1, same team and draft: {m:+.3f} (90% {lo:+.3f} to {hi:+.3f}), {len(diff)} team-drafts; copies' max |mean| {max(flips):.3f}")
    if k == 3:
        print(f"  I741 {'HOLDS' if lo > 0 and m > max(flips) else 'FAILS'} by its rule")

# ---------------------------------------------------------------- side readings (disclosed; not part of any pass rule)
print("\n== Side readings ==")
print("I741 against a flexible pick curve (means by bins of 8 picks, plus position levels) instead of log pick:")
fb = f.with_columns(bin=((c("pick") - 1) // 8).clip(0, 31))
for k in (1, 3):
    d = fb.filter(c("yr") == k)
    B = [(d["bin"] == b_).to_numpy().astype(float) for b_ in range(1, 32)]
    X = np.column_stack([np.ones(d.height)] + B + levels(d))
    d = d.with_columns(res=pl.Series(d["rel"].to_numpy() - X @ ols(X, d["rel"].to_numpy())))
    one = d.filter(c("round").is_in([1, 2])).sort("pick").group_by("dteam", "cls", "round").agg(res=c("res").first())
    w = one.pivot(on="round", index=["dteam", "cls"], values="res").drop_nulls()
    m, lo, hi = boot((w["2"] - w["1"]).to_numpy())
    print(f"  year {k}: {m:+.3f} (90% {lo:+.3f} to {hi:+.3f})")
for k in (1, 3):
    d = fr_.filter(c("yr") == k)
    print(f"  log-curve residual by round, year {k}:", {r: round(d.filter(c("round") == r)["res"].mean(), 3) for r in range(1, 8)})

print("vacancy counting players who left for another team as gone (free agency and trades, mostly before the draft; flagged: some are cuts after it):")
inc2 = inc.with_columns(gone=(c("nteams").is_not_null() & ~c("back")))
vl = vacancy(inc2.filter(~c("gone")), "vac_left")
f2 = f.join(vl, on=["dteam", "cls", "vg"], how="left").with_columns(c("vac_left").fill_null(1.0))
d = f2.filter(c("yr") == 1)
print(f"  mean {d['vac_left'].mean():.2f}, sd {d['vac_left'].std():.2f}; r with strict {np.corrcoef(d['vac'].to_numpy(), d['vac_left'].to_numpy())[0, 1]:.2f}")
y, tr, lp, vv = d["rel"].to_numpy(), (d["cls"] <= 2020).to_numpy(), d["lp"].to_numpy(), d["vac_left"].to_numpy()
base = np.column_stack([np.ones(len(y)), lp] + levels(d))
add = np.column_stack([base, vv])
full = np.column_stack([add, lp * vv])


def err2(X):
    return (y[~tr] - X[~tr] @ ols(X[tr], y[tr])) ** 2


e0, e1, e2 = err2(base), err2(add), err2(full)
m1, m2 = boot((e0 - e1) / e0.mean()), boot((e1 - e2) / e1.mean())
b = ols(full, y)
print(f"  vacancy (left) beside pick and position: {100 * m1[0]:+.2f}% (90% {100 * m1[1]:+.2f} to {100 * m1[2]:+.2f}); slope {ols(add, y)[-1]:+.3f}")
print(f"  x log pick beside both: {100 * m2[0]:+.2f}% (90% {100 * m2[1]:+.2f} to {100 * m2[2]:+.2f}); interaction {b[-1]:+.3f}; effect at pick 5 {b[-2] + b[-1] * np.log(5):+.3f}, at pick 100 {b[-2] + b[-1] * np.log(100):+.3f}")
print("rounds 1-2, rookie usage on vacancy thirds with pick and position held (strict vacancy):")
e = r1.filter(c("round") <= 2).with_columns(t=c("vac").rank().over("vg") / c("vac").count().over("vg"))
X = np.column_stack([np.ones(e.height), e["lp"].to_numpy(), (e["t"] > 2 / 3).to_numpy().astype(float), ((e["t"] > 1 / 3) & (e["t"] <= 2 / 3)).to_numpy().astype(float)] + levels(e))
yy = e["rel"].to_numpy()
bb = [ols(X[i], yy[i])[2] for i in (rng.integers(0, len(yy), len(yy)) for _ in range(1000))]
print(f"  emptiest third minus fullest: {ols(X, yy)[2]:+.3f} (90% {np.percentile(bb, 5):+.3f} to {np.percentile(bb, 95):+.3f}), n {len(yy)}")
