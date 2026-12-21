# ruff: noqa: E501, I001, B905
"""D13 Sonnet part B, I946: F3 attacked. Is there a small clutch trait (a QB's slope on high-leverage dropbacks)? (rules: D13_sonnet_b_bets.md)."""

from __future__ import annotations

import numpy as np
import polars as pl

from d11_common import table
from n17_common import Out, c

SEED, COPIES, DRAWS = 20261218, 19, 1000
out = Out("d13_sonnet_b_i946")


def dropbacks() -> pl.DataFrame:
    parts = []
    for s in range(2016, 2025):
        p = table("play", [s], {"play": ("pbp", "leverage")})
        parts.append(
            p.filter(
                (c("season_type") == "REG") & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) == 0) & (c("qb_kneel").fill_null(0) == 0)
                & c("epa").is_not_null() & c("leverage").is_not_null() & c("passer_player_id").is_not_null() & c("down").is_not_null()
            ).select("game_id", "season", "passer_player_id", "epa", "leverage", "down", "ydstogo", "yardline_100", "shotgun")
        )
    d = pl.concat(parts)
    d = d.with_columns(
        hi=(c("leverage") >= c("leverage").quantile(0.75).over("season")).cast(pl.Int8),
        ytg=pl.when(c("ydstogo") <= 3).then(0).when(c("ydstogo") <= 7).then(1).otherwise(2),
        zone=pl.when(c("yardline_100") <= 20).then(0).when(c("yardline_100") <= 50).then(1).otherwise(2),
    )
    d = d.with_columns(cell=(c("down") * 100 + c("ytg") * 10 + c("zone") * 1 + c("shotgun").fill_null(0) * 1000).cast(pl.Int32))
    # situation controls: remove the mean EPA of each (season, cell) -- the QB's slope is then net of situation
    d = d.with_columns(res=c("epa") - c("epa").mean().over("season", "cell"))
    return d.with_columns(qb=c("passer_player_id").cast(pl.Categorical).to_physical().cast(pl.Int64))


def slopes(season, qb, hi, res):
    """QB-season slopes (high minus other mean residual EPA), eligible 150+ dropbacks and 40+ high; and the sampling variance."""
    key = (season.astype(np.int64) * 100000 + qb).astype(np.int64)
    u, inv = np.unique(key, return_inverse=True)
    n = np.bincount(inv)
    nh = np.bincount(inv, hi)
    no = n - nh
    sh, so = np.bincount(inv, hi * res), np.bincount(inv, (1 - hi) * res)
    sh2, so2 = np.bincount(inv, hi * res**2), np.bincount(inv, (1 - hi) * res**2)
    with np.errstate(all="ignore"):
        mh, mo = sh / nh, so / no
        vh, vo = (sh2 / nh - mh**2) * nh / (nh - 1), (so2 / no - mo**2) * no / (no - 1)
    slope = mh - mo
    var = vh / nh + vo / no
    ok = (n >= 150) & (nh >= 40)
    return u[ok] // 100000, u[ok] % 100000, slope[ok], var[ok], n[ok]


def trait_sd(seas, qb, sl):
    """Covariance of a QB's slopes across different seasons (season mean removed); returns it and the number of pairs."""
    sl = sl - np.array([sl[seas == s].mean() for s in seas])
    num, den = 0.0, 0
    order = np.argsort(qb)
    qb, seas, sl = qb[order], seas[order], sl[order]
    starts = np.r_[0, np.flatnonzero(qb[1:] != qb[:-1]) + 1, len(qb)]
    for s, e in zip(starts[:-1], starts[1:]):
        v = sl[s:e]
        m = len(v)
        if m > 1:
            num += (v.sum() ** 2 - (v**2).sum())
            den += m * (m - 1)
    return num / den, den // 2


def forecast_r(seas, qb, sl, var):
    """Slope pulled from earlier seasons (inverse-variance weighted) against the next eligible season's slope."""
    xs, ys, qs = [], [], []
    for q in np.unique(qb):
        i = np.flatnonzero(qb == q)
        i = i[np.argsort(seas[i])]
        for k in range(1, len(i)):
            w = 1 / var[i[:k]]
            xs.append((w * sl[i[:k]]).sum() / w.sum())
            ys.append(sl[i[k]])
            qs.append(q)
    xs, ys = np.array(xs), np.array(ys)
    return float(np.corrcoef(xs, ys)[0, 1]), xs, ys, np.array(qs)


def analyse(d, qb, hi, res, boot=False):
    seas, qb2, sl, var, n = slopes(d["season"].to_numpy(), qb, hi, res)
    cov, npairs = trait_sd(seas, qb2, sl)
    r, xs, ys, qs = forecast_r(seas, qb2, sl, var)
    sd = float(np.sqrt(max(cov, 0)))
    if not boot:
        return sd, cov, r, len(sl), npairs
    rng = np.random.default_rng(SEED)
    uq = np.unique(qb2)
    sds, rs = [], []
    for _ in range(DRAWS // 2):
        pick = rng.choice(uq, len(uq))
        cnt = np.bincount(np.searchsorted(uq, pick), minlength=len(uq))
        # weight by QB multiplicity: expand
        idx = np.concatenate([np.flatnonzero(qb2 == uq[j]) for j in range(len(uq)) for _ in range(cnt[j])])
        # relabel duplicates as distinct QBs
        lab = np.concatenate([np.full((qb2 == uq[j]).sum(), 1000 * j + t) for j in range(len(uq)) for t in range(cnt[j])]).astype(int)
        cv, _ = trait_sd(seas[idx], lab, sl[idx])
        sds.append(np.sqrt(max(cv, 0)))
        rr, *_ = forecast_r(seas[idx], lab, sl[idx], var[idx])
        rs.append(rr)
    return sd, cov, r, len(sl), npairs, np.quantile(sds, [0.05, 0.95]), np.quantile(rs, [0.05, 0.95])


d = dropbacks()
out(f"# I946: {d.height} QB dropbacks, 2016-2024; high leverage = the season's top quarter of dropback leverage (share {d['hi'].mean():.3f})")
qb, hi, res = d["qb"].to_numpy(), d["hi"].to_numpy().astype(float), d["res"].to_numpy()
sd, cov, r, nqs, npairs, sdci, rci = analyse(d, qb, hi, res, boot=True)
out(f"QB-seasons eligible {nqs}; same-QB season pairs {npairs}")
out(f"REAL: slope covariance across seasons {cov:+.5f} -> trait SD {sd:.4f} EPA/dropback (90% {sdci[0]:.4f} to {sdci[1]:.4f}); pulled slope vs next season's slope r {r:+.3f} (90% {rci[0]:+.3f} to {rci[1]:+.3f})")
seas, qb2, sl, var, n = slopes(d["season"].to_numpy(), qb, hi, res)
out(f"slope spread across QB-seasons: SD {sl.std():.3f}; mean sampling SD {np.sqrt(var.mean()):.3f} (the noise F3's test fights); mean slope {sl.mean():+.3f}")
# copies: leverage values shuffled among dropbacks within each game
gid = d["game_id"].to_numpy()
order = np.argsort(gid, kind="stable")
starts = np.r_[0, np.flatnonzero(gid[order][1:] != gid[order][:-1]) + 1, len(gid)]
copies = []
for k in range(COPIES):
    rng = np.random.default_rng(SEED + k)
    h2 = hi.copy()
    for s, e in zip(starts[:-1], starts[1:]):
        ii = order[s:e]
        h2[ii] = hi[ii][rng.permutation(e - s)]
    sdk, cvk, rk, *_ = analyse(d, qb, h2, res)
    copies.append((sdk, cvk, rk))
out(f"19 copies (high flag shuffled within game): SD max {max(c_[0] for c_ in copies):.4f}, covariance mean {np.mean([c_[1] for c_ in copies]):+.5f} max {max(c_[1] for c_ in copies):+.5f} (SD mean {np.mean([c_[0] for c_ in copies]):.4f}), forecast r mean {np.mean([c_[2] for c_ in copies]):+.3f} max {max(c_[2] for c_ in copies):+.3f}")
# planted check: a QB-level clutch slope with SD 0.05 on high-leverage dropbacks (same slope every season)
rng = np.random.default_rng(SEED + 77)
uq = np.unique(qb)
slope_q = dict(zip(uq, rng.normal(0, 0.05, len(uq))))
plant = np.array([slope_q[q] for q in qb]) * hi
for label, resp in (("planted SD 0.05", res + plant), ("nothing planted (real data, same as above)", res)):
    s_, c_, r_, *_ = analyse(d, qb, hi, resp)
    out(f"W37 {label}: trait SD {s_:.4f}, forecast r {r_:+.3f}")
# the same plant at leverage-shuffled flags: a planted slope on a flag that doesn't match the real one must not be found
h2 = hi.copy()
rng = np.random.default_rng(SEED + 5)
for s, e in zip(starts[:-1], starts[1:]):
    ii = order[s:e]
    h2[ii] = hi[ii][rng.permutation(e - s)]
s_, c_, r_, *_ = analyse(d, qb, h2, res + plant)
out(f"W37 plant on the real flag, read at a game-shuffled flag: trait SD {s_:.4f} (should be about 0)")
# added after the first run (and after a restart): the plant above sits on top of the real covariance, so it can't be read against
# 0.04-0.06 by itself. The same plant in worlds where the real link is broken (high flag shuffled within game), 10 of them.
got, none = [], []
for k in range(10):
    rng = np.random.default_rng(SEED + 200 + k)
    hk = hi.copy()
    for s, e in zip(starts[:-1], starts[1:]):
        ii = order[s:e]
        hk[ii] = hi[ii][rng.permutation(e - s)]
    sq = dict(zip(uq, rng.normal(0, 0.05, len(uq))))
    pk = np.array([sq[q] for q in qb]) * hk
    got.append(analyse(d, qb, hk, res + pk)[1])
    none.append(analyse(d, qb, hk, res)[1])
out(f"W37 (added) broken-link worlds: planted SD 0.05 -> mean covariance {np.mean(got):+.5f}, SD {np.sqrt(max(np.mean(got), 0)):.4f}; nothing planted -> covariance {np.mean(none):+.5f}, SD {np.sqrt(max(np.mean(none), 0)):.4f}")
# by era, for consistency
for lo_, hi_, nm in ((2016, 2019, "2016-2019"), (2020, 2024, "2020-2024")):
    m = (d["season"].to_numpy() >= lo_) & (d["season"].to_numpy() <= hi_)
    sub = d.filter(pl.Series(m))
    s_, c_, r_, nq, npr = analyse(sub, qb[m], hi[m], res[m])
    out(f"era {nm}: covariance {c_:+.5f}, SD {s_:.4f}, r {r_:+.3f}, QB-seasons {nq}, pairs {npr}")
passed = sd >= 0.02 and sdci[0] > 0 and sd > max(c_[0] for c_ in copies) and r > 0.1 and rci[0] > 0
out(f"PASS RULE: SD>=0.02: {sd >= 0.02}; interval above zero: {sdci[0] > 0}; above all copies: {sd > max(c_[0] for c_ in copies)}; r>0.1 with interval above zero: {r > 0.1 and rci[0] > 0} -> {'PASS' if passed else 'FAIL'}. Yards-board clause: not testable (yardstick floor ~0.5%).")
out.save()
