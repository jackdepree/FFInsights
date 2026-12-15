# ruff: noqa: E501, E702, E731, I001, E402
"""known-truths, the situation hidden (2026-12-15): H255, H256, H257.
Pass rules committed before this ran (HUNCHES.md, bd01169 and 84e23ab).
Run from pcf/:  python -u projects/known-truths/explore/situation.py > projects/known-truths/explore/situation.txt
"""

from pcf.core.seal import seal

seal()

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

from common import boot_ratio, c, out, pbp

TRAIN_END = 2014  # fit 1999/2006-2014, score 2015-2024

P = pbp(["game_id", "play_id", "season", "posteam", "home_team", "play_type", "pass", "shotgun", "no_huddle", "down", "ydstogo",
         "score_differential", "game_seconds_remaining", "qtr", "air_yards", "spread_line"])
P = P.filter(c("play_type").is_in(["pass", "run"]) & c("posteam").is_not_null()).sort("game_id", "play_id")
P = P.with_columns(c("qtr").cast(pl.Int64), c("down").cast(pl.Int64), spread=pl.when(c("posteam") == c("home_team")).then(c("spread_line")).otherwise(-c("spread_line")),
                   pas=c("pass").cast(pl.Float64), sg=c("shotgun").cast(pl.Float64), nh=c("no_huddle").cast(pl.Float64))
g = ["game_id", "posteam"]
P = P.with_columns(
    k=pl.int_range(pl.len()).over(g),
    cum=(c("pas").cum_sum().over(g) - c("pas")),
    last8=c("pas").shift(1).rolling_mean(8, min_samples=1).over(g),
    fh=pl.when(c("qtr") <= 2).then(c("pas")).mean().over(g),
    **{f"{v}{i}": c(v).shift(i).over(g) for v in ["pas", "sg", "nh"] for i in (1, 2, 3)},
).with_columns(cumr=c("cum") / c("k"), chg=c("last8") - c("fh"))


def mse_gain(y, a, b, groups, label):
    """1 - mse(b)/mse(a), with a 90% interval resampling games."""
    ea, eb = (y - a) ** 2, (y - b) ** 2
    g0 = 1 - eb.sum() / ea.sum()
    lo, hi = boot_ratio(groups, [ea, eb], lambda A, B: 1 - B / A)
    out(f"  {label}: error cut {g0:+.1%} (90% {lo:+.1%} to {hi:+.1%})")
    return g0, lo, hi


def per_season(d, y, a, b):
    s = d["season"].to_numpy()
    return "  ".join(f"{k}: {1 - ((y - b)[s == k] ** 2).sum() / ((y - a)[s == k] ** 2).sum():+.1%}" for k in np.unique(s))


def fit_pred(tr, te, X, y, clf=False):
    m = (HistGradientBoostingClassifier if clf else HistGradientBoostingRegressor)(max_iter=300, learning_rate=0.08, random_state=0)
    m.fit(tr.select(X).to_numpy(), tr[y].to_numpy())
    return m.predict(te.select(X).to_numpy()) if clf else m.predict(te.select(X).to_numpy()), m


# ---------------------------------------------------------------- H255
out("== H255: pass rate and its changes give away the score (second half, score hidden) ==")
D = P.filter(c("qtr").is_in([3, 4]) & c("spread").is_not_null() & c("last8").is_not_null() & c("fh").is_not_null())
tr, te = D.filter(c("season") <= TRAIN_END), D.filter(c("season") > TRAIN_END)
y = te["score_differential"].to_numpy().astype(float)
out(f"plays: train {tr.height:,} (1999-{TRAIN_END}), test {te.height:,} (2015-2024); room: the margin's sd {y.std():.2f} points")
base = ["game_seconds_remaining", "spread"]
full = base + ["last8", "fh", "chg"]
pa, _ = fit_pred(tr, te, base, "score_differential")
pb, _ = fit_pred(tr, te, full, "score_differential")
gid = te["game_id"].to_numpy()
r = mse_gain(y, pa, pb, gid, "beside the clock and spread")
out(f"  rmse: baseline {np.sqrt(((y - pa) ** 2).mean()):.2f}, with pass rate {np.sqrt(((y - pb) ** 2).mean()):.2f} points")
out("  by season: " + per_season(te, y, pa, pb))
nz = y != 0
acc_a, acc_b = (np.sign(pa[nz]) == np.sign(y[nz])).mean(), (np.sign(pb[nz]) == np.sign(y[nz])).mean()
ca, cb = (np.sign(pa) == np.sign(y)) & nz, (np.sign(pb) == np.sign(y)) & nz
lo, hi = boot_ratio(gid, [cb.astype(float) - ca.astype(float), nz.astype(float)], lambda D_, N: D_ / N)
out(f"  second outcome, who leads (non-tied plays): baseline {acc_a:.1%}, with pass rate {acc_b:.1%}, gain {acc_b - acc_a:+.1%} (90% {lo:+.1%} to {hi:+.1%})")
for q in (3, 4):
    m = te["qtr"].to_numpy() == q
    out(f"  quarter {q}: error cut {1 - ((y - pb)[m] ** 2).sum() / ((y - pa)[m] ** 2).sum():+.1%}")
out(f"  H255 pass rule (cut 5%+, interval above zero): {'PASS' if r[0] >= 0.05 and r[1] > 0 else 'FAIL'}")
# no clock: the harder version the CEO was offered
pa2, _ = fit_pred(tr, te, ["spread"], "score_differential")
pb2, _ = fit_pred(tr, te, ["spread", "last8", "fh", "chg"], "score_differential")
mse_gain(y, pa2, pb2, gid, "side: without the clock, beside the spread alone")

# ---------------------------------------------------------------- H256
out("\n== H256: depth of target gives away the yards to go (distance hidden) ==")
D = P.filter((c("pas") == 1) & c("air_yards").is_not_null() & c("down").is_not_null() & (c("season") >= 2006))
tr, te = D.filter(c("season") <= TRAIN_END), D.filter(c("season") > TRAIN_END)
y = te["ydstogo"].to_numpy().astype(float)
means = tr.group_by("down").agg(m=c("ydstogo").mean())
pa = te.join(means, on="down", how="left")["m"].to_numpy()
pb, _ = fit_pred(tr, te, ["down", "air_yards"], "ydstogo")
out(f"targeted passes: train {tr.height:,} (2006-{TRAIN_END}), test {te.height:,}; room: yards to go sd {y.std():.2f}")
r = mse_gain(y, pa, pb, te["game_id"].to_numpy(), "beside the down alone")
for d in (1, 2, 3, 4):
    m = te["down"].to_numpy() == d
    rr = np.corrcoef(te["air_yards"].to_numpy()[m], y[m])[0, 1]
    out(f"  down {d}: error cut {1 - ((y - pb)[m] ** 2).sum() / ((y - pa)[m] ** 2).sum():+.1%}  (r air yards with yards to go {rr:+.2f}, n {m.sum():,})")
out("  by season: " + per_season(te, y, pa, pb))
out(f"  H256 pass rule (cut 5%+, interval above zero): {'PASS' if r[0] >= 0.05 and r[1] > 0 else 'FAIL'}")

# ---------------------------------------------------------------- H257
out("\n== H257: the calls give away the down, the distance and the score (situation hidden) ==")
CALLS = ["pas", "sg", "nh", "pas1", "pas2", "pas3", "sg1", "sg2", "sg3", "nh1", "nh2", "nh3", "cumr", "last8"]
D = P.filter((c("season") >= 2006) & c("down").is_not_null() & c("shotgun").is_not_null())
tr, te = D.filter(c("season") <= TRAIN_END), D.filter(c("season") > TRAIN_END)
gid = te["game_id"].to_numpy()
out(f"plays: train {tr.height:,} (2006-{TRAIN_END}), test {te.height:,}; inputs: this call and the 3 before (pass, shotgun, no-huddle), the game's pass rate so far and over the last 8")
ok = []
# down
yd = te["down"].to_numpy()
common = tr["down"].mode()[0]
pdn, _ = fit_pred(tr, te, CALLS, "down", clf=True)
ca, cb = (yd == common).astype(float), (pdn == yd).astype(float)
lo, hi = boot_ratio(gid, [cb - ca, np.ones_like(ca)], lambda D_, N: D_ / N)
out(f"  down: accuracy {cb.mean():.1%} against {ca.mean():.1%} for always 'down {common}': {cb.mean() - ca.mean():+.1%} points (90% {lo:+.1%} to {hi:+.1%})")
ok.append(cb.mean() - ca.mean() >= 0.05 and lo > 0)
for d in (1, 2, 3, 4):
    m = yd == d
    out(f"    true down {d}: called right {(pdn[m] == d).mean():.1%}")
for tgt in ("ydstogo", "score_differential"):
    y = te[tgt].to_numpy().astype(float)
    pa = np.full_like(y, tr[tgt].mean())
    pb, _ = fit_pred(tr, te, CALLS, tgt)
    r = mse_gain(y, pa, pb, gid, f"{tgt} beside its mean")
    ok.append(r[0] >= 0.05 and r[1] > 0)
out(f"  H257 pass rule (all three 5%+, intervals above zero): {'PASS' if all(ok) else 'FAIL'} ({sum(ok)} of 3)")

# side: personnel and formation (participation, 2016-2024; fit 2016-2020, score 2021-2024)
from common import season_glob
pa_ = season_glob("participation", range(2016, 2025)).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Float64), form="offense_formation", pers="offense_personnel")
D2 = D.filter(c("season") >= 2016).with_columns(c("play_id").cast(pl.Float64)).join(pa_, on=["game_id", "play_id"], how="inner")
D2 = D2.with_columns(**{f"n_{k}": c("pers").str.extract(rf"(\d)\s*{k}").cast(pl.Float64) for k in ("RB", "TE", "WR")},
                     form_c=c("form").fill_null("NA").cast(pl.Categorical).to_physical().cast(pl.Float64))
X2 = CALLS + ["n_RB", "n_TE", "n_WR", "form_c"]
tr2, te2 = D2.filter(c("season") <= 2020), D2.filter(c("season") > 2020)
out(f"  side, with personnel and formation (2016-2020 fit, 2021-2024 scored, {te2.height:,} plays):")
yd = te2["down"].to_numpy()
for X, lab in ((CALLS, "calls only"), (X2, "calls + personnel + formation")):
    pdn, _ = fit_pred(tr2, te2, X, "down", clf=True)
    out(f"    {lab}: down accuracy {(pdn == yd).mean():.1%} (always 'down 1': {(yd == 1).mean():.1%})", end="")
    for tgt in ("ydstogo", "score_differential"):
        y = te2[tgt].to_numpy().astype(float); pb, _ = fit_pred(tr2, te2, X, tgt)
        print(f"; {tgt} cut {1 - ((y - pb) ** 2).sum() / ((y - tr2[tgt].mean()) ** 2).sum():+.1%}", end="")
    print(flush=True)
