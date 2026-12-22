# ruff: noqa: E501, I001, B905
"""D13 Sonnet part B, I948: does a weak kicker push a team to go for it in the 40-55 yard zone? (rules: D13_sonnet_b_bets.md)."""

from __future__ import annotations

import warnings

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from d11_common import table
from n17_common import Out, c

warnings.filterwarnings("ignore")
SEED, COPIES, DRAWS, K = 20261218, 19, 2000, 20
out = Out("d13_sonnet_b_i948")


def read() -> tuple[pl.DataFrame, pl.DataFrame]:
    fg, dec = [], []
    for s in range(2006, 2025):
        p = table("play", [s], {"play": ("pbp",)}).filter(c("season_type") == "REG")
        fg.append(
            p.filter((c("field_goal_attempt") == 1) & c("kicker_player_id").is_not_null() & c("kick_distance").is_not_null())
            .select("season", "week", "game_id", "posteam", "kicker_player_id", dist=c("kick_distance"), made=(c("field_goal_result") == "made").cast(pl.Int8))
        )
        q = p.filter(
            (c("down") == 4) & (c("yardline_100").is_between(33, 45)) & (c("score_differential").abs() <= 21) & (c("half_seconds_remaining") > 120)
            & (((c("play_type").is_in(["pass", "run"])) & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0)) | (c("field_goal_attempt") == 1) | (c("punt_attempt") == 1))
        ).select(
            "season", "week", "game_id", "posteam", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "qtr", "posteam_timeouts_remaining", "wp",
            go=c("play_type").is_in(["pass", "run"]).cast(pl.Int8),
        )
        dec.append(q)
    return pl.concat(fg), pl.concat(dec)


def logit_curve(d, m):
    """Make probability by kick distance: a logistic of distance, from the given earlier attempts (40+ yards)."""
    lr = LogisticRegression(C=1e6).fit(d.reshape(-1, 1) / 10, m)
    return lambda x: lr.predict_proba(np.asarray(x).reshape(-1, 1) / 10)[:, 1]


def ratings(fg: pl.DataFrame, dec: pl.DataFrame, k: int = K) -> pl.DataFrame:
    """Per decision play: the team's latest earlier kicker's makes over the league curve on his earlier 40+ yard attempts, pulled with k pseudo-attempts (strictly earlier games)."""
    fg = fg.with_columns(key=c("season") * 100 + c("week")).filter(c("dist") >= 40)
    # league curve by season from earlier seasons only
    pe = np.full(fg.height, np.nan)
    ss = fg["season"].to_numpy()
    d, m = fg["dist"].to_numpy(), fg["made"].to_numpy()
    for s in np.unique(ss):
        tr = ss < s
        if tr.sum() < 200:
            tr = ss <= s  # the first seasons: the curve reads the same season (league level only)
        pe[ss == s] = logit_curve(d[tr], m[tr])(d[ss == s])
    fg = fg.with_columns(pe=pl.Series(pe)).with_columns(ex=c("made") - c("pe")).sort("kicker_player_id", "key")
    # cumulative over-expected for the kicker, including this game (a kicker's several kicks in one game share a key)
    g = fg.group_by("kicker_player_id", "key", "posteam").agg(ex=c("ex").sum(), n=pl.len()).sort("kicker_player_id", "key")
    g = g.with_columns(cex=c("ex").cum_sum().over("kicker_player_id"), cn=c("n").cum_sum().over("kicker_player_id"))
    g = g.with_columns(dev=c("cex") / (c("cn") + k)).select("posteam", "key", "kicker_player_id", "dev", "cn").sort("posteam", "key")
    dec = dec.with_columns(key=c("season") * 100 + c("week")).sort("posteam", "key")
    out_ = dec.join_asof(g, on="key", by="posteam", strategy="backward", allow_exact_matches=False)
    return out_.with_columns(dev=c("dev").fill_null(0.0), cn=c("cn").fill_null(0))


FEATS = ["ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "posteam_timeouts_remaining", "wp", "q4", "q2", "q3"]


def design(d: pl.DataFrame, extra: bool, dev=None):
    d = d.with_columns(q4=(c("qtr") >= 4).cast(pl.Int8), q2=(c("qtr") == 2).cast(pl.Int8), q3=(c("qtr") == 3).cast(pl.Int8), game_seconds_remaining=c("game_seconds_remaining") / 600, score_differential=c("score_differential") / 7, yardline_100=c("yardline_100") / 10)
    X = d.select(FEATS).fill_null(0.0).to_numpy().astype(float)
    X = np.c_[X, np.log(d["ydstogo"].to_numpy())]
    if extra:
        X = np.c_[X, (d["dev"].to_numpy() if dev is None else dev) * 10]
    return X


def walk(d: pl.DataFrame, years, dev=None, y=None):
    """Walk-forward log losses (base, with rating) per test row; returns arrays and the rows' index."""
    seas = d["season"].to_numpy()
    yv = d["go"].to_numpy() if y is None else y
    Xb, Xr = design(d, False), design(d, True, dev)
    lb, lr_, idx, pb = [], [], [], []
    for s in years:
        tr, te = seas < s, seas == s
        mb = LogisticRegression(C=1.0, max_iter=500).fit(Xb[tr], yv[tr])
        mr = LogisticRegression(C=1.0, max_iter=500).fit(Xr[tr], yv[tr])
        p0, p1 = mb.predict_proba(Xb[te])[:, 1], mr.predict_proba(Xr[te])[:, 1]
        yy = yv[te]
        lb.append(-(yy * np.log(p0) + (1 - yy) * np.log(1 - p0)))
        lr_.append(-(yy * np.log(p1) + (1 - yy) * np.log(1 - p1)))
        idx.append(np.flatnonzero(te))
        pb.append(p0)
    return np.concatenate(lb), np.concatenate(lr_), np.concatenate(idx), np.concatenate(pb), [(s, b, r) for s, b, r in zip(years, lb, lr_)]


def gain(lb, lr_):
    return 100 * (1 - lr_.sum() / lb.sum())


def boot(lb, lr_, games):
    _, inv = np.unique(games, return_inverse=True)
    sb, sr = np.bincount(inv, lb), np.bincount(inv, lr_)
    n = len(sb)
    w = np.random.default_rng(SEED).multinomial(n, np.full(n, 1 / n), size=DRAWS)
    return np.quantile(100 * (1 - (w @ sr) / (w @ sb)), [0.05, 0.95])


fg, dec = read()
d = ratings(fg, dec).sort("season", "week", "game_id")
out(f"# I948: {d.height} fourth-down decisions on the opponent's 33-45 (a 50-62 yard kick), 2006-2024; go share {d['go'].mean():.3f}; with a kicker record before {int((d['cn'] > 0).sum())}")
out(f"kicker rating (makes over the league curve per attempt, pulled with {K}): mean {d['dev'].mean():+.4f}, sd {d['dev'].std():.4f}")
game = d["game_id"].to_numpy()
res = {}
for era, yrs in (("2019-2024", range(2019, 2025)), ("2010-2018", range(2010, 2019))):
    lb, lr_, idx, pb, per = walk(d, list(yrs))
    ci = boot(lb, lr_, game[idx])
    res[era] = (gain(lb, lr_), ci, per)
    out(f"{era}: n {len(lb)}, log loss gain {gain(lb, lr_):+.3f}% (90% {ci[0]:+.3f} to {ci[1]:+.3f}); by season " + ", ".join(f"{s}:{gain(b, r):+.2f}" for s, b, r in per))
    out.season(era, {s: gain(b, r) for s, b, r in per})
# sign: the coefficient on the rating, fit on all seasons
Xr = design(d, True)
m = LogisticRegression(C=1.0, max_iter=500).fit(Xr, d["go"].to_numpy())
coef = m.coef_[0][-1]
for era, lo_, hi_ in (("2006-2018", 2006, 2018), ("2019-2024", 2019, 2024)):
    sel = ((d["season"] >= lo_) & (d["season"] <= hi_)).to_numpy()
    mm = LogisticRegression(C=1.0, max_iter=500).fit(Xr[sel], d["go"].to_numpy()[sel])
    out(f"coefficient on the rating {era}: {mm.coef_[0][-1]:+.3f} per +0.10 of make rate over the league (negative = a better kicker goes less) ")
# copies: ratings shuffled among plays within the season
copies = []
seas = d["season"].to_numpy()
for k in range(COPIES):
    rng = np.random.default_rng(SEED + k)
    dv = d["dev"].to_numpy().copy()
    for s in np.unique(seas):
        i = np.flatnonzero(seas == s)
        dv[i] = dv[i][rng.permutation(len(i))]
    lb, lr_, *_ = walk(d, list(range(2019, 2025)), dev=dv)
    copies.append(gain(lb, lr_))
out(f"19 copies (ratings shuffled within season), 2019-2024: mean {np.mean(copies):+.3f}%, max {max(copies):+.3f}%")
# k checks
for k in (10, 40):
    dk = ratings(fg, dec, k).sort("season", "week", "game_id")
    lb, lr_, *_ = walk(dk, list(range(2019, 2025)))
    out(f"pseudo-attempts {k}: 2019-2024 gain {gain(lb, lr_):+.3f}%")
# planted
lb, lr_, idx, pb, _ = walk(d, list(range(2010, 2025)))
dv = d["dev"].to_numpy()
rng = np.random.default_rng(SEED + 99)
for label, slope in (("planted +5 points of go per -10 of make", -0.5), ("nothing planted", 0.0)):
    p_true = np.clip(pb + slope * dv[idx], 0.01, 0.99)
    ysim = np.zeros(d.height, dtype=int)
    ysim[idx] = (rng.random(len(idx)) < p_true).astype(int)
    # fill the early seasons' labels with their real ones so training has data
    early = np.setdiff1d(np.arange(d.height), idx)
    ysim[early] = d["go"].to_numpy()[early]
    lb2, lr2, idx2, pb2, _ = walk(d, list(range(2010, 2025)), y=ysim)
    ys = ysim[idx2]
    slope_hat = np.polyfit(dv[idx2], ys - pb2, 1)[0]
    out(f"W37 {label}: linear slope of (label - base prob) on rating {slope_hat:+.3f} (planted {slope:+.1f}; per -10 points of make: {-slope_hat * 10:+.1f} points of go), log loss gain {gain(lb2, lr2):+.3f}%")
a, b_ = res["2019-2024"], res["2010-2018"]
ok = a[0] >= 0.3 and a[1][0] > 0 and a[0] > max(copies) and coef < 0 and b_[0] > 0
out(f"PASS RULE: 2019-2024 gain >= 0.3% with interval above zero and above all copies, sign right (negative coefficient, earlier era not reversed) -> {'PASS' if ok else 'FAIL'}")
out.save()
