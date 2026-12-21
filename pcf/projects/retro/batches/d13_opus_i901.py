# ruff: noqa: E501, I001
"""I901 (rewritten): a team's tight-end room before week 1 against a new coach, for the change in
12-personnel rate (D13_opus_bets.md). Run from pcf/ with PYTHONPATH=src."""
from d13_opus_common import Out, c, plays_ext, SEED, COPIES, DRAWS, np, pl, D, get_config
from pcf.data.clean import personnel as PERS
from pcf.data.gateway import Gateway, TableSource

o = Out("d13_opus_i901")
FIRST, LAST = 2016, 2024
import re

# ---- 12-personnel rate per team-season
p = plays_ext().filter((c("season") >= FIRST) & c("play_type").is_in(["pass", "run"]))
p = p.with_columns(g=PERS.offense_group(c("offense_personnel"))).drop_nulls("g")
rate = p.group_by("team", "season").agg(r=(c("g") == "12").mean(), n=pl.len()).filter(c("n") >= 400)

# ---- tight ends: week-1 roster and last season's snaps
view = Gateway(TableSource(seasons=list(range(2015, LAST + 1)))).view(D.AT, "retrospective", {"player_game": ("roster", "snaps")})
pg = view.table("player_game", seasons=list(range(2015, LAST + 1))).select("gsis_id", "season", "week", "team", "position", "on_roster", "offense_pct")
pg = pg.with_columns(team=c("team").replace(D.FRANCHISE), season=c("season").cast(pl.Int64))
reg = pg.filter(c("week") <= pl.when(c("season") <= 2020).then(17).otherwise(18))
G = pl.when(c("season") <= 2020).then(16).otherwise(17)
es_all = reg.group_by("gsis_id", "season").agg(es=c("offense_pct").fill_null(0).sum()).with_columns(es=c("es") / G)
es_team = reg.filter(c("position") == "TE").group_by("gsis_id", "team", "season").agg(es=c("offense_pct").fill_null(0).sum()).with_columns(es=c("es") / G)
# a team's first game of the season (Miami and Tampa Bay had no week 1 in 2017)
roster1 = pg.filter((c("week") == c("week").min().over("team", "season")) & (c("position") == "TE") & c("on_roster")).select("gsis_id", "team", "season").unique()


def top2(d: pl.DataFrame, names) -> pl.DataFrame:
    return d.group_by("team", "season").agg(v=c("es").sort(descending=True)).select(
        "team", "season", pl.col("v").list.get(0, null_on_oob=True).fill_null(0).alias(names[0]),
        pl.col("v").list.get(1, null_on_oob=True).fill_null(0).alias(names[1]))


prev = es_all.with_columns(season=c("season") + 1)
te_in = top2(roster1.join(prev, on=["gsis_id", "season"], how="left").with_columns(es=c("es").fill_null(0)), ("in1", "in2"))
te_out = top2(es_team, ("out1", "out2")).with_columns(season=c("season") + 1)
realized = top2(es_team, ("real1", "real2"))

# ---- coaches: a new head coach / offensive coordinator
st = pl.read_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet").filter(c("season") <= LAST).to_dicts()
key = {(r["team"], r["season"]): r for r in st}


def final_hc(s):
    parts = [x for x in re.sub(r"\(.*?\)|\[.*?\]", "", s or "").split(";") if x.strip()]
    return D.person(parts[-1]) if parts else None


flags = []
for r in st:
    q = key.get((r["team"], r["season"] - 1))
    if q is None:
        continue
    a, b = D.person(r["hc_open"]), final_hc(q["head_coach"])
    oa, ob = D.person(r["oc_open"]), D.person(q["oc_final"] or q["oc"])
    flags.append({"team": r["team"], "season": r["season"], "hc_new": bool(a and b and a != b),
                  "oc_new": bool(oa and ob and oa != ob and not r["oc_changed"])})
flags = pl.DataFrame(flags)

t = (rate.join(rate.with_columns(season=c("season") + 1).select("team", "season", r0="r"), on=["team", "season"])
     .join(te_in, on=["team", "season"]).join(te_out, on=["team", "season"]).join(realized, on=["team", "season"])
     .join(flags, on=["team", "season"])
     .with_columns(dy=100 * (c("r") - c("r0")), r0=100 * c("r0"), d1=c("in1") - c("out1"), d2=c("in2") - c("out2"))
     .sort("season", "team"))
o(f"team-season changes: {t.height} ({t['season'].min()}-{t['season'].max()}); new head coach {int(t['hc_new'].sum())}, new OC {int(t['oc_new'].sum())}, either {int((t['hc_new'] | t['oc_new']).sum())}")
o(f"12-personnel rate: mean {t['r'].mean() * 100:.1f}%, change sd {t['dy'].std():.1f} points; expected-TE changes sd: d1 {t['d1'].std():.3f}, d2 {t['d2'].std():.3f}")

seas = t["season"].to_numpy()
S_d = np.column_stack([(seas == s).astype(float) for s in np.unique(seas)])
team = t["team"].to_numpy()
y = t["dy"].to_numpy()
r0 = t["r0"].to_numpy()
TE = t.select("d1", "d2").to_numpy().astype(float)
CO = t.select("hc_new", "oc_new").to_numpy().astype(float)
BASE = np.column_stack([S_d, r0])


def r2(X, yy):
    b = np.linalg.lstsq(X, yy, rcond=None)[0]
    res = yy - X @ b
    return 1 - res @ res / ((yy - yy.mean()) @ (yy - yy.mean())), b


def partial(idx, te=TE, yy=y):
    Xf = np.column_stack([BASE[idx], te[idx], CO[idx]])
    full, b = r2(Xf, yy[idx])
    no_te = r2(np.column_stack([BASE[idx], CO[idx]]), yy[idx])[0]
    no_co = r2(np.column_stack([BASE[idx], te[idx]]), yy[idx])[0]
    return full - no_te, full - no_co, b


ALL = np.arange(len(y))
pte, pco, b = partial(ALL)
nb = BASE.shape[1]
o(f"\nPARTIAL R2 (gained beside last rate, season dummies and the other block): tight ends {pte:.3f}, coach {pco:.3f}, gap {pte - pco:+.3f}")
o(f"  coefficients (points of 12 rate): per unit of expected TE1 change {b[nb]:+.2f}, TE2 {b[nb + 1]:+.2f}; per sd: TE1 {b[nb] * TE[:, 0].std():+.2f}, TE2 {b[nb + 1] * TE[:, 1].std():+.2f}; new head coach {b[nb + 2]:+.2f}, new OC {b[nb + 3]:+.2f}; last year's rate {b[nb - 1]:+.3f} a point")
teams = np.unique(team)
members = {u: np.where(team == u)[0] for u in teams}
rng = np.random.default_rng(SEED)
boots = []
for _ in range(DRAWS):
    pick = teams[rng.integers(0, len(teams), len(teams))]
    idx = np.concatenate([members[u] for u in pick])
    a, bb, _ = partial(idx)
    boots.append((a, bb, a - bb))
boots = np.array(boots)
q = lambda k: np.quantile(boots[:, k], [0.05, 0.95])  # noqa: E731
o(f"  90% intervals (teams resampled): tight ends {q(0)[0]:.3f} to {q(0)[1]:.3f}, coach {q(1)[0]:.3f} to {q(1)[1]:.3f}, gap {q(2)[0]:+.3f} to {q(2)[1]:+.3f}")
o("  (a partial R2 is never negative, so its own interval can't include zero; the copies are its zero line)")
by = {}
for s in np.unique(seas):
    m = np.where(seas == s)[0]
    X = np.column_stack([np.ones(len(m)), r0[m], TE[m], CO[m]])
    by[int(s)] = float(r2(X, y[m])[0] - r2(np.column_stack([np.ones(len(m)), r0[m], CO[m]]), y[m])[0] - (r2(X, y[m])[0] - r2(np.column_stack([np.ones(len(m)), r0[m], TE[m]]), y[m])[0]))
o("by season, gap (in-sample, 32 rows each, noisy):", ", ".join(f"{s} {v:+.3f}" for s, v in by.items()))
o.season("partial R2 gap", by)

# ---- sanity
o(f"\nSANITY: expected TE2 (week-1 roster, last year's snaps) against realized TE2 share: r {np.corrcoef(t['in2'], t['real2'])[0, 1]:+.2f}; change d2 against change in realized TE2: r {np.corrcoef(t['d2'], t['real2'] - t['out2'])[0, 1]:+.2f}")
real_d2 = (t["real2"] - t["out2"]).to_numpy()
o(f"  change in 12 rate against change in realized TE2 share (the circular link the rewrite removes): r {np.corrcoef(real_d2, y)[0, 1]:+.2f}; its partial R2 {partial(ALL, np.column_stack([real_d2]))[0]:.3f}")

# ---- null: the TE block shuffled within season
cop = []
for k in range(COPIES):
    r = np.random.default_rng(SEED + k)
    te = TE.copy()
    for s in np.unique(seas):
        m = np.where(seas == s)[0]
        te[m] = TE[r.permutation(m)]
    cop.append(partial(ALL, te)[0])
o(f"\nNULL: 19 copies, TE partial R2 {min(cop):.3f} to {max(cop):.3f} (mean {np.mean(cop):.3f}); real {pte:.3f} beats the best: {pte > max(cop)}")

# ---- W37
chg = (t["hc_new"] | t["oc_new"]).to_numpy().astype(float)


def coach_any(yy):
    X = np.column_stack([BASE, TE, chg])
    return r2(X, yy)[1][-1]


base_any = coach_any(y)
yp = y + 5.0 * chg
a1, _, _ = partial(ALL, TE, yp)
o(f"\nW37 coach: +5 points planted on team-seasons with a new HC or OC: coach term {base_any:+.2f} -> {coach_any(yp):+.2f} (recovered {coach_any(yp) - base_any:+.2f}); TE partial R2 {pte:.3f} -> {a1:.3f}")
sdz = TE[:, 1].std()
found, none = [], []
for k in range(20):
    r = np.random.default_rng(SEED + 700 + k)
    te = TE.copy()
    for s in np.unique(seas):
        m = np.where(seas == s)[0]
        te[m] = TE[r.permutation(m)]
    yk = y + 3.0 * (te[:, 1] - te[:, 1].mean()) / sdz
    found.append(partial(ALL, te, yk)[2][nb + 1] * sdz)
    none.append(partial(ALL, te, y)[2][nb + 1] * sdz)
o(f"W37 tight end: +3 points per sd of d2 planted on a shuffled d2: found {np.mean(found):+.2f} (draws {min(found):+.2f} to {max(found):+.2f}); nothing planted {np.mean(none):+.2f}")
coach_ok = 4 <= coach_any(yp) - base_any <= 6 and a1 - pte <= 0.02
te_ok = 2 <= np.mean(found) - np.mean(none) <= 4
o(f"  plants recovered: coach {coach_ok}, tight end {te_ok}")
sanity = np.corrcoef(t["d2"], t["real2"] - t["out2"])[0, 1]
passrule = pte > pco and q(2)[0] > 0 and pte > max(cop)
o(f"\nPASS RULE: TE partial R2 above coach's: {pte > pco}; gap's interval above zero: {q(2)[0] > 0}; TE beats the best copy: {pte > max(cop)}; all: {passrule}; sanity r(in2, real2) above +0.30: {np.corrcoef(t['in2'], t['real2'])[0, 1] > 0.30}")
o(f"coach block's partial R2 above zero's noise line (side bet): beside TE block {pco:.3f}; 19 copies of the coach block below")
ccop = []
for k in range(COPIES):
    r = np.random.default_rng(SEED + 300 + k)
    co = CO.copy()
    for s in np.unique(seas):
        m = np.where(seas == s)[0]
        co[m] = CO[r.permutation(m)]
    full = r2(np.column_stack([BASE, TE, co]), y)[0]
    ccop.append(full - r2(np.column_stack([BASE, TE]), y)[0])
o(f"  coach copies {min(ccop):.3f} to {max(ccop):.3f}; real beats the best: {pco > max(ccop)}")
o.save()
