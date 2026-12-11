"""coaching-choices' exploration, first look (2026-12-11; the CEO: "Test all three").

Bets, odds and pass rules were committed before this ran: H222-H224 (HUNCHES.md), I745-I747 (IDEAS.md).

- **Situation models** (W27: earlier seasons only): for each season, gradient-boosted trees fit on the up to 4
  seasons before (at least 3; at least 1 for the participation-era defensive models). Pass or run on downs 1-3
  (dropbacks, scrambles included, against designed runs; kneels, spikes and two-point tries out); go or kick on
  fourth downs (pass or run against punt or field goal). Inputs: quarter, clock (game and half), score margin,
  down, distance, field position, both teams' timeouts and the win chance.
- **Leverage** (`play.leverage`'s own cached fits, earlier seasons only) is applied to every play's pre-snap
  situation, punts and field goals included, as `wpa_sd`.
- **A coach's surprise** in a season: his choices' mean log loss under the situation model after his own
  intercept (solved so his predicted rate equals his real one), minus the log loss the model expects there.
  Positive: harder to read than the situation says; negative: easier.

Run from pcf/:  python projects/coaching-choices/explore/first_look.py > projects/coaching-choices/explore/first_look.txt
"""

# ruff: noqa: E501, I001, E402
from pcf.core.seal import seal

seal()

import pickle

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier as HGC
from sklearn.ensemble import HistGradientBoostingRegressor as HGR
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from pcf.config import get_config
from pcf.data.sources import wikipedia_staff
from pcf.data.tables import leverage as LV

c = pl.col
rng = np.random.default_rng(20261211)
LAST = 2024
FR = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX"}
FEAT = ["qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential", "down", "ydstogo",
        "yardline_100", "posteam_timeouts_remaining", "defteam_timeouts_remaining", "wp"]
P = {"max_iter": 200, "learning_rate": 0.1, "max_leaf_nodes": 31, "min_samples_leaf": 100, "random_state": 0}
raw = get_config().zone("raw") / "nflverse"
COLS = sorted(set(FEAT) | {"season", "week", "game_id", "play_id", "posteam", "defteam", "home_team", "away_team", "home_coach",
                           "away_coach", "play_type", "pass", "rush", "qb_kneel", "qb_spike", "two_point_attempt", "epa",
                           "home_score", "away_score", "vegas_home_wp", "spread_line", "season_type"})
pbp = (pl.scan_parquet(str(raw / "pbp" / "season=*" / "*.parquet")).filter((c("season") <= LAST) & (c("season") >= 1999) & (c("season_type") == "REG"))
       .select(COLS).collect())
pbp = pbp.with_columns(c("down").fill_null(0)).with_columns(c(FEAT).cast(pl.Float64), c("play_id").cast(pl.Int64))
pbp = pbp.filter(c("wp").is_not_null() & c("wp").is_not_nan())

# ---------------------------------------------------------------- leverage on every play (its own earlier-season fits)
parts = []
for s in range(2002, LAST + 1):
    with (get_config().zone("interim") / "leverage" / f"season={s}" / LV.CACHE_FILE).open("rb") as fh:
        fitted = pickle.load(fh)["fitted"]  # PCF's own interim file
    LV.check_fit(fitted, s)
    d = pbp.filter(c("season") == s)
    sd = np.sqrt(np.clip(fitted["model"].predict(d.select(LV.X).to_numpy()), 1e-8, None))
    parts.append(d.select("game_id", "play_id").with_columns(wpa_sd=pl.Series(sd)))
pbp = pbp.join(pl.concat(parts), on=["game_id", "play_id"], how="left")

base = pbp.filter(c("two_point_attempt").fill_null(0) == 0).with_columns(
    team=c("posteam").replace(FR), dteam=c("defteam").replace(FR),
    coach=pl.when(c("posteam") == c("home_team")).then(c("home_coach")).otherwise(c("away_coach")))
PR = base.filter(c("down").is_between(1, 3) & c("play_type").is_in(["pass", "run"]) & ((c("pass") == 1) | (c("rush") == 1))
                 & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0)).with_columns(y=(c("pass") == 1).cast(pl.Float64))
F4 = base.filter((c("down") == 4) & c("play_type").is_in(["pass", "run", "punt", "field_goal"])).with_columns(
    y=c("play_type").is_in(["pass", "run"]).cast(pl.Float64))


def walk(df, feats, seasons, minprior=3, maxprior=4, cat=None, params=P):
    out, have = [], sorted(df["season"].unique().to_list())
    for s in seasons:
        tr = [t for t in have if t < s][-maxprior:]
        if len(tr) < minprior:
            continue
        T, V = df.filter(c("season").is_in(tr)), df.filter(c("season") == s)
        m = HGC(**params, categorical_features=cat).fit(T.select(feats).to_numpy(), T["y"].to_numpy())
        p = np.clip(m.predict_proba(V.select(feats).to_numpy())[:, 1], 1e-4, 1 - 1e-4)
        out.append(V.select("game_id", "play_id").with_columns(p=pl.Series(p), prior=pl.lit(float(T["y"].mean()))))
    return pl.concat(out)


PR = PR.join(walk(PR, FEAT, range(2002, LAST + 1)), on=["game_id", "play_id"])
F4 = F4.join(walk(F4, FEAT, range(2002, LAST + 1)), on=["game_id", "play_id"])


def ll(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def surprise(z, y, g, ng):
    a = np.zeros(ng)
    for _ in range(40):
        q = 1 / (1 + np.exp(-(z + a[g])))
        a -= np.bincount(g, q - y, ng) / np.maximum(np.bincount(g, q * (1 - q), ng), 1e-9)
        a = np.clip(a, -10, 10)
    q = np.clip(1 / (1 + np.exp(-(z + a[g]))), 1e-6, 1 - 1e-6)
    el = -(q * np.log(q) + (1 - q) * np.log(1 - q))
    return np.bincount(g, ll(y, q) - el, ng) / np.bincount(g, minlength=ng), a


def shuffle_in(y, key):
    o1 = np.lexsort((rng.random(len(y)), key))
    o0 = np.lexsort((np.arange(len(y)), key))
    out = np.empty_like(y)
    out[o0] = y[o1]
    return out


def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def boot_r(a, b, n=2000):
    i = rng.integers(0, len(a), (n, len(a)))
    rs = [corr(a[k], b[k]) for k in i]
    return np.percentile(rs, [5, 95])


print("== Data ==")
print(f"regular-season plays with a win chance 1999-{LAST}: {pbp.height:,}; pass-or-run snaps (downs 1-3) with a fit {PR.height:,}; fourth downs with a fit {F4.height:,} (2002 on)")

# ---------------------------------------------------------------- noise ceiling
print("\n== Noise ceiling ==")
for name, d in (("pass or run", PR), ("go or kick", F4)):
    y, p = d["y"].to_numpy(), d["p"].to_numpy()
    print(f"{name}: held-out log loss {ll(y, p).mean():.3f} against the training rate's {ll(y, d['prior'].to_numpy()).mean():.3f} ({100 * (1 - ll(y, p).mean() / ll(y, d['prior'].to_numpy()).mean()):.0f}% removed); AUC {roc_auc_score(y, p):.3f}")

staff = wikipedia_staff.table().filter(c("season") <= LAST)


def units(d, side="team"):
    hc = d.with_columns(unit=c("coach"))
    oc = d.join(staff.filter(c("oc_open").is_not_null() & ~c("oc_changed")).select(team="team", season="season", unit="oc_open"), left_on=[side, "season"], right_on=["team", "season"])
    return {"HC": hc, "OC": oc}


def coach_table(d, ymin, y=None):
    key = d.select(k=c("unit") + "|" + c("season").cast(pl.Utf8))["k"]
    codes, g = np.unique(key.to_numpy(), return_inverse=True)
    yy = d["y"].to_numpy() if y is None else y
    z = np.log(d["p"].to_numpy() / (1 - d["p"].to_numpy()))
    s, _ = surprise(z, yy, g, len(codes))
    n = np.bincount(g, minlength=len(codes))
    t = pl.DataFrame({"k": codes, "s": s, "n": n}).with_columns(unit=c("k").str.split("|").list.get(0), season=c("k").str.split("|").list.get(1).cast(pl.Int64))
    return t.filter(c("n") >= ymin), g, z


def pairs(t, col="s"):
    a = t.join(t.with_columns(season=c("season") - 1), on=["unit", "season"], suffix="_n")
    return a[col].to_numpy(), a[col + "_n"].to_numpy(), a


# split-half (odd and even weeks) reliability of the surprise, head coaches
for name, d, nmin in (("pass or run", PR, 400), ("go or kick", F4, 60)):
    hc = d.with_columns(unit=c("coach"))
    t1, _, _ = coach_table(hc.filter(c("week") % 2 == 1), nmin // 2)
    t2, _, _ = coach_table(hc.filter(c("week") % 2 == 0), nmin // 2)
    j = t1.join(t2, on="k")
    r = corr(j["s"].to_numpy(), j["s_right"].to_numpy())
    print(f"{name}: a head coach's surprise, odd weeks against even, r {r:+.2f} over {j.height} coach-seasons (whole-season reliability {2 * r / (1 + r):+.2f} by Spearman-Brown)")

# fitting noise: refit 2015's pass-or-run model on a resample of its training rows
tr = PR.filter(c("season").is_between(2011, 2014))
V = PR.filter(c("season") == 2015).with_columns(unit=c("coach"))
ps = []
for k in range(3):
    i = rng.integers(0, tr.height, tr.height)
    m = HGC(**P).fit(tr.select(FEAT).to_numpy()[i], tr["y"].to_numpy()[i])
    ps.append(np.clip(m.predict_proba(V.select(FEAT).to_numpy())[:, 1], 1e-4, 1 - 1e-4))
ss = [coach_table(V.with_columns(p=pl.Series(p)), 400)[0].sort("k")["s"].to_numpy() for p in ps]
print(f"fitting noise (2015, three resampled fits): the pass chance moves by sd {np.std(ps, axis=0).mean():.3f}; a coach's surprise agrees across fits at r {corr(ss[0], ss[1]):+.2f}, {corr(ss[0], ss[2]):+.2f}")

# ---------------------------------------------------------------- H222
print("\n== H222: predictable and unpredictable coaches ==")
res = {}
for name, d, nmin in (("pass or run", PR, 400), ("go or kick", F4, 60)):
    out, cmax = {}, []
    for u, du in units(d).items():
        du = du.filter(c("season") >= (2006 if u == "OC" else 2002))
        t, g, z = coach_table(du, nmin)
        a, b, _ = pairs(t)
        r = corr(a, b)
        lo, hi = boot_r(a, b)
        dec = np.minimum((du["p"].to_numpy() * 10).astype(int), 9)
        key = g * 10 + dec
        cps = []
        for _ in range(19):
            tc, _, _ = coach_table(du, nmin, shuffle_in(du["y"].to_numpy(), key))
            ac, bc, _ = pairs(tc)
            cps.append(corr(ac, bc))
        cmax.append(max(cps))
        out[u] = (r, lo, hi, len(a), t["s"].std(), max(cps))
        print(f"{name}, {u}: {t.height} coach-seasons, {len(a)} consecutive pairs; surprise sd {1000 * t['s'].std():.1f} thousandths of a nat a call; repeats r {r:+.2f} (90% {lo:+.2f} to {hi:+.2f}); copies' max {max(cps):+.2f}")
    bar = max(cmax)
    held = any(v[1] > 0 and v[0] > bar for v in out.values())
    res[name] = held
    print(f"  {name} {'HOLDS' if held else 'FAILS'} (bar: either unit's interval above zero and r above both units' copies' max {bar:+.2f})")
print(f"H222 as worded (both choices): {'HOLDS' if all(res.values()) else 'FAILS'}")

t, _, _ = coach_table(PR.with_columns(unit=c("coach")), 400)
m = t.group_by("unit").agg(s=c("s").mean(), n=pl.len()).filter(c("n") >= 5).sort("s")
print("head coaches with 5+ seasons, pass or run, easiest to read (lowest surprise):", [(r["unit"], round(1000 * r["s"], 1)) for r in m.head(5).iter_rows(named=True)])
print("  hardest to read:", [(r["unit"], round(1000 * r["s"], 1)) for r in m.tail(5).iter_rows(named=True)])

# ---------------------------------------------------------------- H223
print("\n== H223: a leverage-weighted fourth-down measure against the plain go rate ==")
f = F4.with_columns(unit=c("coach"), w=c("wpa_sd").fill_null(c("wpa_sd").median()), r=c("y") - c("p"))
hs = f["wpa_sd"].quantile(0.8)
t = f.group_by("unit", "season").agg(n=pl.len(), team=c("team").mode().first(), plain=c("y").mean(), goe=c("r").mean(),
                                    wgoe=(c("w") * c("r")).sum() / c("w").sum(), hgoe=c("r").filter(c("wpa_sd") >= hs).mean()).filter(c("n") >= 60)
a = t.join(t.with_columns(season=c("season") - 1), on=["unit", "season"], suffix="_n")
i = rng.integers(0, a.height, (2000, a.height))
for col in ("plain", "goe", "wgoe", "hgoe"):
    x, y = a[col].to_numpy(), a[col + "_n"].to_numpy()
    ok = ~(np.isnan(x) | np.isnan(y))
    print(f"  {col:5}: repeats r {corr(x[ok], y[ok]):+.2f} over {ok.sum()} pairs")
x0, y0, x1, y1 = a["plain"].to_numpy(), a["plain_n"].to_numpy(), a["wgoe"].to_numpy(), a["wgoe_n"].to_numpy()
dif = np.array([corr(x1[k], y1[k]) - corr(x0[k], y0[k]) for k in i])
dd = corr(x1, y1) - corr(x0, y0)
print(f"  weighted minus plain: {dd:+.2f} (90% {np.percentile(dif, 5):+.2f} to {np.percentile(dif, 95):+.2f}); H223 {'HOLDS' if np.percentile(dif, 5) > 0 else 'FAILS'}")
mv = a.filter(c("team") != c("team_n"))
print(f"  team to team (a head coach on a new team the next season, {mv.height} pairs): plain r {corr(mv['plain'].to_numpy(), mv['plain_n'].to_numpy()):+.2f}, weighted {corr(mv['wgoe'].to_numpy(), mv['wgoe_n'].to_numpy()):+.2f}, unweighted over expected {corr(mv['goe'].to_numpy(), mv['goe_n'].to_numpy()):+.2f}")
trl = f.group_by("unit", "season").agg(trail=(c("score_differential") < 0).mean()).join(t, on=["unit", "season"])
print(f"  the plain go rate's link to the game's course: r {corr(trl['plain'].to_numpy(), trl['trail'].to_numpy()):+.2f} with the share of his fourth downs played while trailing")

# ---------------------------------------------------------------- H224, I746: the choice's future swing
print("\n== H224 and I746: choices that add (or remove) future swing ==")
scrim = base.filter(c("play_type").is_in(["pass", "run", "punt", "field_goal", "qb_kneel", "qb_spike"]) & c("wpa_sd").is_not_null()).sort("game_id", "play_id")
scrim = scrim.with_columns(nxt=c("wpa_sd").shift(-1).over("game_id")).select("game_id", "play_id", "nxt")


def future(d):
    d = d.join(scrim, on=["game_id", "play_id"]).filter(c("nxt").is_not_null())
    out, have = [], sorted(d["season"].unique().to_list())
    F = FEAT + ["y"]
    for s in range(2006, LAST + 1):
        tr = [t for t in have if t < s][-4:]
        T, V = d.filter(c("season").is_in(tr)), d.filter(c("season") == s)
        m = HGR(max_iter=150, learning_rate=0.1, max_leaf_nodes=31, min_samples_leaf=200, random_state=0).fit(T.select(F).to_numpy(), T["nxt"].to_numpy())
        X1 = V.select(F).with_columns(y=pl.lit(1.0)).to_numpy()
        X0 = V.select(F).with_columns(y=pl.lit(0.0)).to_numpy()
        out.append(V.with_columns(diff=pl.Series(m.predict(X1) - m.predict(X0))))
    return pl.concat(out).with_columns(vc=(c("y") - c("p")) * c("diff"))


pr, f4 = future(PR), future(F4)
print(f"next snap's swing, pass minus run: mean {pr['diff'].mean():+.4f} (sd {pr['diff'].std():.4f}); go minus kick: mean {f4['diff'].mean():+.4f} (sd {f4['diff'].std():.4f}); the average snap's swing {pr['wpa_sd'].mean():.4f}")
both = pl.concat([pr.select("game_id", "season", "team", "wp", "vc", r=c("y") - c("p"), kind=pl.lit("pr"), epa=c("epa")), f4.select("game_id", "season", "team", "wp", "vc", r=c("y") - c("p"), kind=pl.lit("f4"), epa=pl.lit(None, pl.Float64))])
tg = both.group_by("game_id", "season", "team").agg(vc=c("vc").sum(), vb=c("vc").filter(c("wp") < 0.5).sum(), va=c("vc").filter(c("wp") >= 0.5).sum(),
                                                   poe=c("r").filter(c("kind") == "pr").sum(), goe=c("r").filter(c("kind") == "f4").sum(), epa=c("epa").drop_nulls().mean())
gm = pbp.filter(c("vegas_home_wp").is_not_null()).sort("play_id").group_by("game_id").agg(c("vegas_home_wp").first(), c("spread_line").first(), c("home_score").first(), c("away_score").first(),
                                                                                         home=c("home_team").first().replace(FR), away=c("away_team").first().replace(FR))
rows = pl.concat([gm.select("game_id", team="home", pwp="vegas_home_wp", margin=c("home_score") - c("away_score"), exp="spread_line"),
                  gm.select("game_id", team="away", pwp=1 - c("vegas_home_wp"), margin=c("away_score") - c("home_score"), exp=-c("spread_line"))])
tg = tg.join(rows, on=["game_id", "team"]).filter(c("margin") != 0).with_columns(win=(c("margin") > 0).cast(pl.Float64), lp=(c("pwp") / (1 - c("pwp"))).log(), mres=c("margin") - c("exp"))
trn = (tg["season"] <= 2018).to_numpy()
for col in ("vc", "vb", "va", "poe", "goe"):
    mu, sdv = tg.filter(c("season") <= 2018)[col].mean(), tg.filter(c("season") <= 2018)[col].std()
    tg = tg.with_columns(((c(col) - mu) / sdv).alias("z" + col))
tg = tg.with_columns(zsm=c("zvb") - c("zva"))
yv = tg["win"].to_numpy()
gid = np.unique(tg["game_id"].to_numpy(), return_inverse=True)[1]
ng = gid.max() + 1


def gain(cols, X=None):
    X0 = tg.select("lp").to_numpy()
    X1 = np.column_stack([X0] + [tg[col].to_numpy() for col in cols]) if X is None else np.column_stack([X0, X])
    m0 = LogisticRegression(C=1e6).fit(X0[trn], yv[trn])
    m1 = LogisticRegression(C=1e6).fit(X1[trn], yv[trn])
    e0 = ll(yv[~trn], m0.predict_proba(X0[~trn])[:, 1])
    e1 = ll(yv[~trn], m1.predict_proba(X1[~trn])[:, 1])
    return e0, e1, m1


def report(label, cols, shuffle_col):
    e0, e1, m1 = gain(cols)
    g_ = gid[~trn]
    s0, s1 = np.bincount(g_, e0, ng), np.bincount(g_, e1, ng)
    used = np.unique(g_)
    bs = []
    for _ in range(2000):
        k = rng.choice(used, len(used))
        bs.append((s0[k].sum() - s1[k].sum()) / s0[k].sum())
    m = (e0.sum() - e1.sum()) / e0.sum()
    seas = tg["season"].to_numpy()
    cps = []
    for _ in range(19):
        X = np.column_stack([shuffle_in(tg[col].to_numpy(), seas) if col == shuffle_col else tg[col].to_numpy() for col in cols])
        a0, a1, _ = gain(cols, X)
        cps.append((a0.sum() - a1.sum()) / a0.sum())
    lo, hi = np.percentile(bs, [5, 95])
    print(f"{label}: {100 * m:+.2f}% of held-out log loss (90% {100 * lo:+.2f} to {100 * hi:+.2f}); copies' max {100 * max(cps):+.2f}%; slopes {np.round(m1.coef_[0][1:], 3).tolist()}")
    return lo > 0 and m > max(cps), m1


ok224, _ = report("H224 variance choice beside the pregame win chance (fit 2006-2018, held out 2019-2024)", ["zvc"], "zvc")
print(f"  H224 {'HOLDS' if ok224 else 'FAILS'} by its rule")
report("  read: beside the pass and go rates over expected", ["zvc", "zpoe", "zgoe"], "zvc")


def slope(yname, xs):
    X = np.column_stack([np.ones(tg.height)] + [tg[x].to_numpy() for x in xs])
    yy = tg[yname].to_numpy()
    ok = ~np.isnan(yy)
    b = np.linalg.lstsq(X[ok], yy[ok], rcond=None)[0]
    bs = []
    for _ in range(500):
        k = rng.choice(ng, ng)
        cnt = np.bincount(k, minlength=ng)[gid]
        W = cnt * ok
        bs.append(np.linalg.lstsq(X[W > 0] * np.sqrt(W[W > 0])[:, None], np.nan_to_num(yy)[W > 0] * np.sqrt(W[W > 0]), rcond=None)[0][1])
    return b[1], np.percentile(bs, [5, 95])


for yname, lab in (("mres", "margin beyond the spread, points per sd"), ("epa", "offense EPA a snap per sd")):
    b, (lo, hi) = slope(yname, ["zvc"])
    b2, (lo2, hi2) = slope(yname, ["zvc", "zpoe", "zgoe"])
    print(f"  below the margin (W32), {lab}: {b:+.3f} (90% {lo:+.3f} to {hi:+.3f}); beside the pass and go rates over expected {b2:+.3f} ({lo2:+.3f} to {hi2:+.3f})")

ok746, m746 = report("I746 sign-matched (adding swing when behind, removing it when ahead)", ["zsm"], "zsm")
_, _, mh = gain(["zvb", "zva"])
print(f"  the halves' slopes in one model: behind {mh.coef_[0][1]:+.3f}, ahead {mh.coef_[0][2]:+.3f}; I746 {'HOLDS' if ok746 and mh.coef_[0][1] > 0 > mh.coef_[0][2] else 'FAILS'} by its rule")

# ---------------------------------------------------------------- I745
print("\n== I745: does a readable play-caller lose EPA? ==")
hc = PR.with_columns(unit=c("coach"))
t, _, _ = coach_table(hc, 400)
e = hc.group_by("unit", "season").agg(e=c("epa").mean())
t = t.join(e, on=["unit", "season"])
a = t.join(t.with_columns(season=c("season") - 1), on=["unit", "season"], suffix="_n")
zs = (a["s"] - a["s"].mean()) / a["s"].std()
X = np.column_stack([np.ones(a.height), a["e"].to_numpy(), zs.to_numpy()])
yy = a["e_n"].to_numpy()
b = np.linalg.lstsq(X, yy, rcond=None)[0][2]
bs = [np.linalg.lstsq(X[k], yy[k], rcond=None)[0][2] for k in rng.integers(0, a.height, (2000, a.height))]
cps = [np.linalg.lstsq(np.column_stack([X[:, :2], shuffle_in(zs.to_numpy(), a["season"].to_numpy())]), yy, rcond=None)[0][2] for _ in range(19)]
same = corr(((t["s"] - t["s"].mean()) / t["s"].std()).to_numpy(), t["e"].to_numpy())
lo, hi = np.percentile(bs, [5, 95])
print(f"next season's EPA a snap on this season's surprise, beside this season's EPA (team-strength's adjusted level replaced by the offense's own EPA: disclosed): {b:+.4f} per sd (90% {lo:+.4f} to {hi:+.4f}); copies' max {max(cps):+.4f}; same-season r {same:+.2f}")
print(f"  I745 {'HOLDS' if lo > 0 and b > max(cps) else 'FAILS'} by its rule")

# ---------------------------------------------------------------- I747
print("\n== I747: readable defenses (defensive coordinators) ==")
pp = pl.concat([pl.scan_parquet(str(p)).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Int64), rushers="number_of_pass_rushers", mz="defense_man_zone_type",
                                                form="offense_formation", pers="offense_personnel").collect()
                for p in sorted((raw / "participation").glob("season=*/*.parquet")) if int(p.parent.name.split("=")[1]) <= LAST], how="diagonal_relaxed")
db = base.filter(c("play_type").is_in(["pass", "run"]) & (c("pass") == 1) & c("down").is_between(1, 4) & (c("season") >= 2016)).join(pp, on=["game_id", "play_id"])
top = db["pers"].value_counts().sort("count", descending=True).head(14)["pers"].to_list()
forms = db["form"].drop_nulls().unique().sort().to_list()
db = db.with_columns(pc=pl.when(c("pers").is_in(top)).then(c("pers")).otherwise(pl.lit("other")))
pmap = {k: i for i, k in enumerate(top + ["other"])}
db = db.with_columns(pci=c("pc").replace_strict(pmap).cast(pl.Float64), fci=c("form").replace_strict({k: i for i, k in enumerate(forms)}, default=len(forms)).cast(pl.Float64))
F2 = FEAT + ["pci", "fci"]
cat = [len(FEAT), len(FEAT) + 1]
DU = {}
for name, d in (("man coverage", db.filter(c("mz").is_in(["MAN_COVERAGE", "ZONE_COVERAGE"])).with_columns(y=(c("mz") == "MAN_COVERAGE").cast(pl.Float64))),
                ("5+ pass rushers", db.filter(c("rushers").is_not_null()).with_columns(y=(c("rushers") >= 5).cast(pl.Float64)))):
    d = d.join(walk(d, F2, range(2016, LAST + 1), minprior=1, cat=cat), on=["game_id", "play_id"])
    print(f"{name}: {d.height:,} dropbacks with a fit, {d['season'].min()}-{d['season'].max()}; held-out log loss {ll(d['y'].to_numpy(), d['p'].to_numpy()).mean():.3f} against the rate's {ll(d['y'].to_numpy(), d['prior'].to_numpy()).mean():.3f}; AUC {roc_auc_score(d['y'].to_numpy(), d['p'].to_numpy()):.3f}")
    du = d.join(staff.filter(c("dc_open").is_not_null() & ~c("dc_changed")).select(team="team", season="season", unit="dc_open"), left_on=["dteam", "season"], right_on=["team", "season"])
    DU[name] = du
    t, g, _ = coach_table(du, 200)
    a_, b_, aa = pairs(t)
    r = corr(a_, b_)
    lo, hi = boot_r(a_, b_)
    key = g * 10 + np.minimum((du["p"].to_numpy() * 10).astype(int), 9)
    cps = []
    for _ in range(19):
        tc, _, _ = coach_table(du, 200, shuffle_in(du["y"].to_numpy(), key))
        ac, bc, _ = pairs(tc)
        cps.append(corr(ac, bc))
    print(f"  defensive coordinators: {t.height} coordinator-seasons, {len(a_)} pairs; surprise repeats r {r:+.2f} (90% {lo:+.2f} to {hi:+.2f}); copies' max {max(cps):+.2f}; {'HOLDS' if lo > 0 and r > max(cps) else 'FAILS'}")
    ea = du.group_by("unit", "season").agg(e=c("epa").mean())
    tt = t.join(ea, on=["unit", "season"])
    p2 = tt.join(tt.with_columns(season=c("season") - 1), on=["unit", "season"], suffix="_n")
    if p2.height > 20:
        zz = ((p2["s"] - p2["s"].mean()) / p2["s"].std()).to_numpy()
        X = np.column_stack([np.ones(p2.height), p2["e"].to_numpy(), zz])
        bb = np.linalg.lstsq(X, p2["e_n"].to_numpy(), rcond=None)[0][2]
        bs = [np.linalg.lstsq(X[k], p2["e_n"].to_numpy()[k], rcond=None)[0][2] for k in rng.integers(0, p2.height, (1000, p2.height))]
        print(f"  read: next season's EPA allowed a dropback on this season's surprise, beside this season's: {bb:+.4f} per sd (90% {np.percentile(bs, 5):+.4f} to {np.percentile(bs, 95):+.4f}); positive = a harder-to-read defense allows more")

# ---------------------------------------------------------------- side readings (added after the first run; disclosed)
print("\n== Side readings (added after the first run) ==")
print("The pass rules' copies shuffled choices within a coach-season's tenths of the situation model's chance, which keeps how a")
print("coach's rate bends across those tenths: the very trait H222 asks about. A signal-free copy draws every choice from the")
print("situation model with the coach's own average (the coach exactly as readable as the model says). Both are reported.")


def param_copies(du, nmin, k=19):
    key = du.select(k=c("unit") + "|" + c("season").cast(pl.Utf8))["k"].to_numpy()
    codes, g = np.unique(key, return_inverse=True)
    z = np.log(du["p"].to_numpy() / (1 - du["p"].to_numpy()))
    _, a = surprise(z, du["y"].to_numpy(), g, len(codes))
    q = 1 / (1 + np.exp(-(z + a[g])))
    rs, sds = [], []
    for _ in range(k):
        tc, _, _ = coach_table(du, nmin, (rng.random(len(q)) < q).astype(float))
        ac, bc, _ = pairs(tc)
        rs.append(corr(ac, bc))
        sds.append(tc["s"].std())
    return max(rs), float(np.mean(sds))


for name, d, nmin in (("pass or run", PR, 400), ("go or kick", F4, 60)):
    for u, du in units(d).items():
        du = du.filter(c("season") >= (2006 if u == "OC" else 2002))
        t, _, _ = coach_table(du, nmin)
        a, b, _ = pairs(t)
        mx, sdn = param_copies(du, nmin)
        print(f"{name}, {u}: real r {corr(a, b):+.2f}, surprise sd {1000 * t['s'].std():.1f}; model-drawn copies' max r {mx:+.2f}, their surprise sd {1000 * sdn:.1f}")
for name, du in DU.items():
    t, _, _ = coach_table(du, 200)
    a, b, _ = pairs(t)
    mx, sdn = param_copies(du, 200)
    print(f"{name}, DC: real r {corr(a, b):+.2f}, surprise sd {1000 * t['s'].std():.1f}; model-drawn copies' max r {mx:+.2f}, their surprise sd {1000 * sdn:.1f}")

print("\nWhose trait is the pass-or-run surprise? Consecutive seasons, by what changed:")
for u in ("HC", "OC"):
    du = units(PR)[u].filter(c("season") >= (2006 if u == "OC" else 2002))
    t, _, _ = coach_table(du, 400)
    t = t.join(du.group_by("unit", "season").agg(team=c("team").mode().first()), on=["unit", "season"])
    tt = t.join(t.with_columns(season=c("season") - 1), on=["team", "season"], suffix="_n")
    same = tt.filter(c("unit") == c("unit_n"))
    new = tt.filter(c("unit") != c("unit_n"))
    mv = t.join(t.with_columns(season=c("season") - 1), on=["unit", "season"], suffix="_n").filter(c("team") != c("team_n"))
    for lab, x in (("same team, same " + u, same), ("same team, new " + u, new), ("same " + u + ", new team", mv)):
        if x.height >= 8:
            lo, hi = boot_r(x["s"].to_numpy(), x["s_n"].to_numpy())
            print(f"  {lab}: r {corr(x['s'].to_numpy(), x['s_n'].to_numpy()):+.2f} (90% {lo:+.2f} to {hi:+.2f}), {x.height} pairs")
        else:
            print(f"  {lab}: {x.height} pairs, too few")
