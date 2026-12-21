# ruff: noqa: E501, I001
"""I905: coaches about to be fired go for it late (D13_opus_bets.md). Run from pcf/ with PYTHONPATH=src."""
from d13_opus_common import *  # noqa: F403  (seal() runs on import)
from d13_opus_common import Out, c, frames, boot_ci, plays_ext, D, get_config, SEED, COPIES, np, pl
from sklearn.linear_model import LogisticRegression

o = Out("d13_opus_i905")
pr, f4 = frames()
MINN, PTS = 20, 100.0
RETIRED = [("DAL", 2006, "parcells"), ("PIT", 2006, "cowher"), ("WAS", 2007, "gibbs"), ("IND", 2008, "dungy"),
           ("SEA", 2008, "holmgren"), ("NYG", 2015, "coughlin"), ("DEN", 2016, "kubiak"), ("TB", 2018, "arians"), ("SEA", 2023, "carroll")]

# ---- stints: late-minus-early go rate over expected
f = f4.filter((c("season") >= 2006) & (c("season") <= 2023) & c("p").is_not_null()).with_columns(oe=c("y") - c("p"), late=c("week") >= 10)
g = (f.group_by("unit", "team", "hc", "season")
     .agg(n_e=(~c("late")).sum(), n_l=c("late").sum(),
          e=c("oe").filter(~c("late")).mean(), l=c("oe").filter(c("late")).mean(),
          y_l=c("y").filter(c("late")).mean())
     .filter((c("n_e") >= MINN) & (c("n_l") >= MINN)).with_columns(rise=PTS * (c("l") - c("e"))))

# ---- fired: the team's next opening head coach is another man (the staff table; 2023 -> 2024 is the last label)
st = pl.read_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet").select("team", "season", "hc_open")
nxt = st.with_columns(next_hc=c("hc_open").map_elements(D.person, return_dtype=pl.String), season=c("season") - 1).select("team", "season", "next_hc")
g = g.join(nxt, on=["team", "season"], how="left").drop_nulls("next_hc").with_columns(fired=(c("hc") != c("next_hc")))

# ---- records of each stint (win share, points per game) from the final scores
p = plays_ext().select("game_id", "season", "home_team", "away_team", "home_score", "away_score", "home_coach", "away_coach", "play_id")
gm = (p.sort("game_id", "play_id").group_by("game_id", "season", "home_team", "away_team", "home_coach", "away_coach")
      .agg(hs=c("home_score").last(), as_=c("away_score").last()))
side = lambda t, k, s, so: gm.select("season", team=c(t).replace(D.FRANCHISE), hc=c(k).map_elements(D.person, return_dtype=pl.String), pf=c(s), pa=c(so))  # noqa: E731
res = pl.concat([side("home_team", "home_coach", "hs", "as_"), side("away_team", "away_coach", "as_", "hs")])
rec = res.group_by("team", "hc", "season").agg(win=(c("pf") > c("pa")).mean() + 0.5 * (c("pf") == c("pa")).mean(), margin=(c("pf") - c("pa")).mean(), gms=pl.len())
g = g.join(rec, on=["team", "hc", "season"], how="left").drop_nulls("win").sort("season", "team")
o(f"stints (20+ calls in weeks 1-9 and 10-18, 2006-2023): {g.height}; fired {int(g['fired'].sum())}, kept {int((~g['fired']).sum())}")
o(f"late rise, all stints: mean {g['rise'].mean():+.2f} points (early go rate over expected {PTS * g['e'].mean():+.2f}, late {PTS * g['l'].mean():+.2f})")
o(f"fired stints' record: win share {g.filter(c('fired'))['win'].mean():.3f}, margin {g.filter(c('fired'))['margin'].mean():+.1f}; kept {g.filter(~c('fired'))['win'].mean():.3f}, {g.filter(~c('fired'))['margin'].mean():+.1f}")

# ---- test 1
rise, fired, win, mar = (g[k].to_numpy().astype(float) for k in ("rise", "fired", "win", "margin"))
fired = fired.astype(bool)
cl = g["unit"].to_numpy()
diff = lambda r, fr: float(r[fr].mean() - r[~fr].mean())  # noqa: E731
d0 = diff(rise, fired)
lo, hi = boot_ci(lambda i: diff(rise[i], fired[i]), len(rise), clusters=cl)
o(f"\nTEST 1: late rise, fired minus kept: {d0:+.2f} points (90% {lo:+.2f} to {hi:+.2f}); fired {rise[fired].mean():+.2f}, kept {rise[~fired].mean():+.2f}")
by = {}
for s in sorted(set(g["season"])):
    m = (g["season"] == s).to_numpy()
    if fired[m].sum() and (~fired[m]).sum():
        by[s] = diff(rise[m], fired[m])
o("by season (fired minus kept):", ", ".join(f"{s} {v:+.1f}" for s, v in by.items()))
o(f"seasons with a positive difference: {sum(v > 0 for v in by.values())} of {len(by)}")
o.season("late rise gap", by)

# ---- test 2: firing logit, leave-one-season-out log loss
def z(x): return (x - x.mean()) / x.std()
Xb = np.column_stack([z(win), z(mar)])
Xr = np.column_stack([Xb, z(rise)])
seas = g["season"].to_numpy()
def loo(X, y):
    pp = np.zeros(len(y))
    for s in np.unique(seas):
        t = seas != s
        m = LogisticRegression(C=1.0, max_iter=1000).fit(X[t], y[t])
        pp[~t] = m.predict_proba(X[~t])[:, 1]
    return pp
def ll(pp, y): pp = np.clip(pp, 1e-6, 1 - 1e-6); return -(y * np.log(pp) + (1 - y) * np.log(1 - pp))
yf = fired.astype(float)
l0, l1 = ll(loo(Xb, yf), yf), ll(loo(Xr, yf), yf)
gain = float((l0 - l1).mean())
glo, ghi = boot_ci(lambda i: float((l0[i] - l1[i]).mean()), len(yf), clusters=cl)
mm = LogisticRegression(C=1.0, max_iter=1000).fit(Xr, yf)
o(f"TEST 2: firing logit on win share and margin, log loss {l0.mean():.4f}; adding the late rise {l1.mean():.4f}; gain {gain:+.5f} (90% {glo:+.5f} to {ghi:+.5f}); rise's slope {mm.coef_[0][2]:+.3f} per sd (record: {mm.coef_[0][0]:+.2f}, {mm.coef_[0][1]:+.2f})")

# ---- sensitivity: drop the named retirements and step-asides
keep = np.ones(len(g), bool)
for t, s, nm in RETIRED:
    keep &= ~((g["team"] == t) & (g["season"] == s) & g["hc"].str.contains(nm)).to_numpy()
o(f"\nSENSITIVITY (dropping {int((~keep).sum())} named retirements/step-asides, from memory): fired {int(fired[keep].sum())}; gap {diff(rise[keep], fired[keep]):+.2f} (90% {boot_ci(lambda i: diff(rise[keep][i], fired[keep][i]), int(keep.sum()), clusters=cl[keep])[0]:+.2f} to {boot_ci(lambda i: diff(rise[keep][i], fired[keep][i]), int(keep.sum()), clusters=cl[keep])[1]:+.2f})")

# ---- null: fired label shuffled within record bands
band = np.digitize(win, np.quantile(win, [0.2, 0.4, 0.6, 0.8]))
cop = []
for k in range(COPIES):
    rng = np.random.default_rng(SEED + k)
    fk = fired.copy()
    for b in np.unique(band):
        ix = np.where(band == b)[0]
        fk[ix] = fired[rng.permutation(ix)]
    cop.append(diff(rise, fk))
o(f"NULL: 19 copies (label shuffled within five record bands): gap range {min(cop):+.2f} to {max(cop):+.2f}, mean {np.mean(cop):+.2f}; real {d0:+.2f} beats the best copy: {d0 > max(cop)}")

# ---- W37: plant +5 points of late go rate on fired stints
fl = f.join(g.select("unit", "season", "fired"), on=["unit", "season"], how="inner")
yv, late, fi = fl["y"].to_numpy(), fl["late"].to_numpy(), fl["fired"].to_numpy()
base_rate = yv[late & fi].mean()
def plant(delta, seed):
    r = np.random.default_rng(seed)
    flip = late & fi & (yv == 0) & (r.random(len(yv)) < delta / (1 - base_rate))
    y2 = np.where(flip, 1.0, yv)
    t = fl.with_columns(oe=pl.Series(y2 - fl["p"].to_numpy())).group_by("unit", "season").agg(
        e=c("oe").filter(~c("late")).mean(), l=c("oe").filter(c("late")).mean())
    t = g.select("unit", "season", "fired").join(t, on=["unit", "season"])
    rr = PTS * (t["l"] - t["e"]).to_numpy(); ff = t["fired"].to_numpy()
    return diff(rr, ff)
found = [plant(0.05, SEED + 100 + k) for k in range(20)]
none = plant(0.0, SEED)
o(f"W37: planted +5 points: gap {np.mean(found):+.2f} (draws {min(found):+.2f} to {max(found):+.2f}); nothing planted {none:+.2f} (the real {d0:+.2f}); recovered plant {np.mean(found) - none:+.2f}")
ok = abs(np.mean(found) - none - 5) <= 1.5
passrule = (d0 >= 4 and lo > 0) and (glo > 0)
o(f"\nPASS RULE: rise gap >= +4 with interval above zero: {d0 >= 4 and lo > 0}; adds to the logit: {glo > 0}; both: {passrule}; plant recovered: {ok}; beats copies: {d0 > max(cop)}")
o.save()
