# ruff: noqa: E501, I001, E402
"""Retro 12, step 5 (rehearsal, 2026-12-13): F726 against the I752 spot-check.

F726 (the coaching build, I749): pass-or-run readability follows a man from coordinator to head coach on another team
(r +0.33, copies +0.22, 57 pairs). The spot-check of I752: for 34 head coaches whose card came from coordinator jobs,
the old card carries nothing once the new team's own past is held fixed (+0.03, -0.29 to +0.39), while 43 re-hired
head coaches carry (+0.43). Re-run here with coaching-choices' first-look frame (situation models from the four
earlier seasons; a coach's surprise after his own average), pass or run, 2006-2024:
(1) F726's pairs: his last offensive-coordinator season, then his first head-coach season on another team (within 3);
(2) the same with the new team's previous season held fixed (standardized least squares; 2,000 resamples);
(3) the re-hired head coaches (an earlier head-coach season elsewhere), the same two ways.
Signal-free copies draw every call from the situation model with the coach's own average.
Run from pcf/:  python projects/retro/explore/retro12_rehearsal.py > projects/retro/explore/retro12_rehearsal.txt
"""

from pcf.core.seal import seal

seal()

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier as HGC

from pcf.config import get_config
from pcf.data.sources import wikipedia_staff

c = pl.col
rng = np.random.default_rng(20261213)
FR = {"STL": "LA", "LAR": "LA", "SD": "LAC", "OAK": "LV", "JAC": "JAX"}
FEAT = ["qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential", "down", "ydstogo",
        "yardline_100", "posteam_timeouts_remaining", "defteam_timeouts_remaining", "wp"]
raw = get_config().zone("raw") / "nflverse"
cols = FEAT + ["season", "season_type", "game_id", "play_id", "posteam", "home_team", "home_coach", "away_coach", "play_type", "pass", "rush", "qb_kneel", "qb_spike", "two_point_attempt"]
d = pl.scan_parquet(str(raw / "pbp" / "season=*" / "*.parquet")).filter(c("season").is_between(2001, 2024) & (c("season_type") == "REG")).select(cols).collect()
d = d.filter(c("wp").is_not_null() & c("wp").is_not_nan() & c("down").is_between(1, 3) & c("play_type").is_in(["pass", "run"])
             & ((c("pass") == 1) | (c("rush") == 1)) & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0) & (c("two_point_attempt").fill_null(0) == 0))
d = d.with_columns(c(FEAT).cast(pl.Float64), y=(c("pass") == 1).cast(pl.Float64), team=c("posteam").replace(FR),
                   coach=pl.when(c("posteam") == c("home_team")).then(c("home_coach")).otherwise(c("away_coach")))
out = []
for s in range(2005, 2025):
    T, V = d.filter(c("season").is_between(s - 4, s - 1)), d.filter(c("season") == s)
    m = HGC(max_iter=200, learning_rate=0.1, max_leaf_nodes=31, min_samples_leaf=100, random_state=0).fit(T.select(FEAT).to_numpy(), T["y"].to_numpy())
    out.append(V.with_columns(p=pl.Series(np.clip(m.predict_proba(V.select(FEAT).to_numpy())[:, 1], 1e-4, 1 - 1e-4))))
d = pl.concat(out)


def surprise(z, y, g, ng):
    a = np.zeros(ng)
    for _ in range(40):
        q = 1 / (1 + np.exp(-(z + a[g])))
        a -= np.bincount(g, q - y, ng) / np.maximum(np.bincount(g, q * (1 - q), ng), 1e-9)
        a = np.clip(a, -10, 10)
    q = np.clip(1 / (1 + np.exp(-(z + a[g]))), 1e-6, 1 - 1e-6)
    ll = -(y * np.log(q) + (1 - y) * np.log(1 - q))
    el = -(q * np.log(q) + (1 - q) * np.log(1 - q))
    return np.bincount(g, ll - el, ng) / np.bincount(g, minlength=ng), a


def table(frame, y=None):
    key = (frame["unit"] + "|" + frame["season"].cast(pl.Utf8) + "|" + frame["team"]).to_numpy()
    codes, g = np.unique(key, return_inverse=True)
    z = np.log(frame["p"].to_numpy() / (1 - frame["p"].to_numpy()))
    s, a = surprise(z, frame["y"].to_numpy() if y is None else y, g, len(codes))
    n = np.bincount(g, minlength=len(codes))
    t = pl.DataFrame({"k": codes, "s": s, "n": n}).with_columns(parts=c("k").str.split("|"))
    t = t.with_columns(unit=c("parts").list.get(0), season=c("parts").list.get(1).cast(pl.Int64), team=c("parts").list.get(2)).filter(c("n") >= 400)
    return t.select("unit", "season", "team", "s"), z, g, a


staff = wikipedia_staff.table().filter(c("season") <= 2024)
hcf = d.filter(c("season") >= 2006).with_columns(unit=c("coach"))
ocf = d.filter(c("season") >= 2006).join(staff.filter(c("oc_open").is_not_null() & ~c("oc_changed")).select("team", "season", unit="oc_open"), on=["team", "season"])


def build(yh=None, yo=None):
    hc, _, _, _ = table(hcf, yh)
    oc, _, _, _ = table(ocf, yo)
    first = hc.sort("season").group_by("unit").agg(c("season").first().alias("hs"), c("team").first().alias("ht"), c("s").first().alias("hsur"))
    prevteam = hc.select(ht="team", hs=c("season") + 1, tprev="s")
    a = oc.join(first, on="unit").filter((c("season") < c("hs")) & (c("hs") - c("season") <= 3) & (c("team") != c("ht")))
    a = a.sort("season").group_by("unit").agg(c("s").last().alias("osur"), c("hs").first(), c("ht").first(), c("hsur").first()).join(prevteam, on=["ht", "hs"], how="left")
    hh = hc.sort("season")
    hh = hh.with_columns(job=(c("team") != c("team").shift(1).over("unit")).cum_sum().over("unit"))
    jobs = hh.group_by("unit", "job").agg(c("team").first(), c("season").first().alias("s0"), c("season").last().alias("s1"), c("s").first().alias("first_s"), c("s").last().alias("last_s")).sort("unit", "job")
    re_ = jobs.with_columns(prev_last=c("last_s").shift(1).over("unit"), gap=c("s0") - c("s1").shift(1).over("unit")).filter(c("prev_last").is_not_null() & (c("gap") <= 4) & (c("job") > 0))
    re_ = re_.join(prevteam.rename({"ht": "team", "hs": "s0"}), on=["team", "s0"], how="left")
    return a, re_


def z(x):
    return (x - np.nanmean(x)) / np.nanstd(x)


def read(label, x, y, tprev):
    r = float(np.corrcoef(x, y)[0, 1])
    ok = ~np.isnan(tprev)
    X = np.column_stack([np.ones(ok.sum()), z(x[ok]), z(tprev[ok])])
    b = np.linalg.lstsq(X, z(y[ok]), rcond=None)[0]
    bs = []
    for _ in range(2000):
        k = rng.integers(0, ok.sum(), ok.sum())
        bs.append(np.linalg.lstsq(X[k], z(y[ok])[k], rcond=None)[0][1])
    rb = [np.corrcoef(x[k], y[k])[0, 1] for k in rng.integers(0, len(x), (2000, len(x)))]
    print(f"{label}: n {len(x)}; r {r:+.2f} (90% {np.percentile(rb, 5):+.2f} to {np.percentile(rb, 95):+.2f}); with the new team's past held ({ok.sum()} with a past): newcomer {b[1]:+.2f} (90% {np.percentile(bs, 5):+.2f} to {np.percentile(bs, 95):+.2f}), team's past {b[2]:+.2f}")
    return r, b[1]


a, re_ = build()
r1, b1 = read("(1)-(2) coordinator to head coach on another team", a["osur"].to_numpy(), a["hsur"].to_numpy(), a["tprev"].fill_null(np.nan).to_numpy())
r3, b3 = read("(3) re-hired head coaches", re_["prev_last"].to_numpy(), re_["first_s"].to_numpy(), re_["tprev"].fill_null(np.nan).to_numpy())

# signal-free copies: calls drawn from the model with each unit-season-team's own average
_, zh, gh, ah = table(hcf)
_, zo, go, ao = table(ocf)
qh, qo = 1 / (1 + np.exp(-(zh + ah[gh]))), 1 / (1 + np.exp(-(zo + ao[go])))
cr, cb, cr3, cb3 = [], [], [], []
for _ in range(19):
    ac, rc = build((rng.random(len(qh)) < qh).astype(float), (rng.random(len(qo)) < qo).astype(float))
    for (frame, xs, ys, out_r, out_b) in ((ac, "osur", "hsur", cr, cb), (rc, "prev_last", "first_s", cr3, cb3)):
        x, y, tp = frame[xs].to_numpy(), frame[ys].to_numpy(), frame["tprev"].fill_null(np.nan).to_numpy()
        out_r.append(np.corrcoef(x, y)[0, 1])
        ok = ~np.isnan(tp)
        X = np.column_stack([np.ones(ok.sum()), z(x[ok]), z(tp[ok])])
        out_b.append(np.linalg.lstsq(X, z(y[ok]), rcond=None)[0][1])
print(f"signal-free copies' best: coordinator path r {max(cr):+.2f}, newcomer weight {max(cb):+.2f}; re-hired r {max(cr3):+.2f}, weight {max(cb3):+.2f}")
