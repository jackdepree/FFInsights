"""N24 group 3, I550: a QB's rest-of-season thrown touchdowns from a distribution of games started times a
count per start, against td-expert's shipped negative binomial (same mean). Odds and pass rules:
N24_g3_bets.md (committed first). Seasons stop at 2024 (seal, decision 0079).

Run from pcf/ with PCF_DATA_DIR set: <venv python> projects/retro/batches/n24_g3_i550.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.optimize import minimize, minimize_scalar
from scipy.special import expit
from scipy.stats import betabinom

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
from n17_common import LAST, Out, data_dir, seasons_txt  # noqa: E402

from pcf.experts.td_expert.model import fit_spreads, spread_cells  # noqa: E402
from pcf.validation import calibration  # noqa: E402
from pcf.validation.scores import fit_spread, negbin_at_least, negbin_log_loss  # noqa: E402

c = pl.col
out = Out("n24_g3_i550")
D = data_dir() / "interim" / "td_expert"
START_THROWS = 10
PRIOR_GAMES = 4.0
EPS = 1e-6
FIRST_TEST = 2018

walk = pl.read_parquet(D / "walk_thrown_rest_volume.parquet").filter(c("season") <= LAST)
feats = pl.read_parquet(D / "saved_thrown_rest" / "features.parquet").select("gsis_id", "game_id", "depth", "games_left", "games_played")
df = walk.join(feats, on=["gsis_id", "game_id"], how="inner").filter(c("mean").is_not_null() & c("y").is_not_null() & c("games_left").is_not_null())
df = df.with_columns(week=c("game_id").str.slice(5, 2).cast(pl.Int32), depth=c("depth").fill_null(3.0))

# his games (a QB's own player-games with a throw): started = 10+ throws
td = pl.scan_parquet(data_dir() / "tables" / "player_game" / "touchdowns" / "season=*" / "data.parquet").filter(c("season") <= LAST).select("gsis_id", "game_id", "season", throws="tdx_throws", ttd="tdx_thrown_td").collect()
td = td.filter(c("throws") > 0).with_columns(week=c("game_id").str.slice(5, 2).cast(pl.Int32), start=(c("throws") >= START_THROWS))
td = td.with_columns(maxw=pl.when(c("season") >= 2021).then(18).otherwise(17)).filter(c("week") <= c("maxw"))
T = lambda s: np.where(np.asarray(s) >= 2021, 17.0, 16.0)  # noqa: E731

gsis, ssn, wk = df["gsis_id"].to_numpy(), df["season"].to_numpy(), df["week"].to_numpy()
byp = {k: v for k, v in td.group_by("gsis_id")}
Sx, Ytd, k_this, k_prev, started, tg_before = [], [], [], [], [], []
for g, s, w, left in zip(gsis, ssn, wk, df["games_left"].to_numpy(), strict=True):
    t = byp.get((g,))
    if t is None:
        Sx.append(0.0); Ytd.append(0.0); k_this.append(0.0); k_prev.append(0.0); started.append(0.0); tg_before.append(max(T([s])[0] - left, 0.0)); continue
    ss, ww = t["season"].to_numpy(), t["week"].to_numpy()
    st, tdd = t["start"].to_numpy(), t["ttd"].to_numpy()
    rest = (ss == s) & (ww >= w)
    Sx.append(float(min((st & rest).sum(), left))); Ytd.append(float(tdd[rest].sum()))
    before = T([s])[0] - left
    k_this.append(float((st & (ss == s) & (ww < w)).sum()))
    k_prev.append(float((st & (ss == s - 1)).sum() / T([s - 1])[0]))
    started.append(float((st & (ss == s) & (ww < w)).sum()))
    tg_before.append(max(before, 0.0))
df = df.with_columns(S=pl.Series(Sx), ytd=pl.Series(Ytd), st_this=pl.Series(k_this), kprev=pl.Series(k_prev), tgb=pl.Series(tg_before))
agree = float((df["ytd"] == df["y"]).mean())
out(f"rows {df.height:,} (2016-{LAST}); the rebuilt rest-of-season thrown TDs equal the walk's y in {100 * agree:.1f}% of rows")
df = df.filter(c("games_left") > 0)
L = df["games_left"].to_numpy().astype(float)
m = np.maximum(df["mean"].to_numpy().astype(float), 1e-6)
y = df["y"].to_numpy().astype(float)
S = df["S"].to_numpy().astype(float)
season = df["season"].to_numpy()
block = (df["gsis_id"] + "|" + df["season"].cast(pl.String)).to_numpy()
tgb = df["tgb"].to_numpy().astype(float)
stt = df["st_this"].to_numpy().astype(float)
kprev = df["kprev"].to_numpy().astype(float)
k_shr = (stt + PRIOR_GAMES * kprev) / (tgb + PRIOR_GAMES)
X = np.column_stack([np.ones(len(df)), k_shr, kprev, ((stt == 0) & (tgb > 0)).astype(float), (df["depth"].to_numpy() == 1).astype(float)])
cells = spread_cells(df.with_columns(position=pl.lit("QB")))
out(f"mean games started (10+ throws) over the rest of the season {S.mean():.2f} of {L.mean():.2f} left; mean y {y.mean():.3f}; share of rows with S=0 {(S == 0).mean():.3f}")


def bb_params(beta, lphi, X, L):
    q = np.clip(expit(X @ beta), 1e-4, 1 - 1e-4)
    kap = np.exp(lphi)
    return q, q * kap, (1 - q) * kap


def fit_starts(idx):
    Xi, Li, Si = X[idx], L[idx], S[idx]

    def nll(th):
        q, a, b = bb_params(th[:-1], th[-1], Xi, Li)
        return -betabinom.logpmf(Si, Li, a, b).mean()

    th0 = np.r_[np.zeros(X.shape[1]), np.log(3.0)]
    r = minimize(nll, th0, method="L-BFGS-B", bounds=[(-8, 8)] * X.shape[1] + [(-3, 6)])
    return r.x


def p0_two_part(th, alpha, idx):
    """P(no thrown TD) = sum_s P(S=s) (1 + alpha r)^(-s/alpha), r = m / E[S]; or exp(-r s) when alpha is 0."""
    beta, lphi = th[:-1], th[-1]
    Li = L[idx]
    q, a, b = bb_params(beta, lphi, X[idx], Li)
    r = m[idx] / np.maximum(Li * q, 1e-9)
    p0 = np.zeros(len(idx))
    for s in range(int(Li.max()) + 1):
        w = betabinom.pmf(s, Li, a, b) * (s <= Li)
        z = np.exp(-r * s) if alpha < 1e-9 else (1 + alpha * r) ** (-s / alpha)
        p0 += w * z
    return p0, r


def fit_alpha(th, idx):
    """The per-start dispersion: y | S=s ~ NB(mean r s, alpha / s), on rows with S>0."""
    _, r = p0_two_part(th, 0.0, idx)
    ok = S[idx] > 0
    yy, mu, ss = y[idx][ok], (r * S[idx])[ok], S[idx][ok]
    res = minimize_scalar(lambda la: negbin_log_loss(yy, mu, np.exp(la) / ss, 2.0).mean(), bounds=(-8, 2), method="bounded")
    return float(np.exp(res.x))


def walk_fit(yv, Sv, seasons_=None, tag=""):
    """Walk-forward: for each test season, fit on earlier seasons only. Returns per-row (p1_ship, p1_new, p1_poisson_new) and the mask."""
    global y, S
    y0, S0 = y.copy(), S.copy()
    y, S = yv, Sv
    p1s, p1n, p1p = (np.full(len(y), np.nan) for _ in range(3))
    info = {}
    try:
        for t in range(FIRST_TEST, LAST + 1):
            tr, te = np.flatnonzero(season < t), np.flatnonzero(season == t)
            sp = fit_spreads(m[tr], y[tr], cells[tr])
            a_, pw_ = np.array([sp[str(k)][0] for k in cells[te]]), np.array([sp[str(k)][1] for k in cells[te]])
            p1s[te] = negbin_at_least(m[te], a_, 1, pw_)
            th = fit_starts(tr)
            al = fit_alpha(th, tr)
            p1n[te] = 1 - p0_two_part(th, al, te)[0]
            p1p[te] = 1 - p0_two_part(th, 0.0, te)[0]
            info[t] = (th, al)
    finally:
        y, S = y0, S0
    return p1s, p1n, p1p, info


def ll(p, e):
    p = np.clip(p, EPS, 1 - EPS)
    return -(e * np.log(p) + (1 - e) * np.log(1 - p))


def compare(label, pa, pb, yv, tag, draws=1000, seed=0):
    """Log loss of a over b (positive = a better) as % of b's mean loss, QB-seasons resampled."""
    m_ = np.isfinite(pa) & np.isfinite(pb)
    e = (yv >= 1).astype(float)
    la, lb = ll(pa, e)[m_], ll(pb, e)[m_]
    bl = block[m_]
    ub, inv = np.unique(bl, return_inverse=True)
    sa, sb = np.bincount(inv, la), np.bincount(inv, lb)
    rng = np.random.default_rng(seed)
    g = []
    for _ in range(draws):
        pick = rng.integers(0, len(ub), len(ub))
        g.append(1 - sa[pick].sum() / sb[pick].sum())
    lo, hi = np.percentile(g, [5, 95])
    pt = 1 - la.sum() / lb.sum()
    by = {int(t): 100 * (1 - la[season[m_] == t].sum() / lb[season[m_] == t].sum()) for t in np.unique(season[m_])}
    out(f"  {label}: {100 * pt:+.2f}% of log loss (90% {100 * lo:+.2f} to {100 * hi:+.2f}); a's loss {la.mean():.4f}, b's {lb.mean():.4f}; n {m_.sum():,}")
    out(f"      per season (%): {seasons_txt({k: round(v, 2) for k, v in by.items()})}")
    out.season(tag, by)
    return pt, lo, hi, by


def bar(p, yv, label):
    m_ = np.isfinite(p)
    e = (yv[m_] >= 1).astype(float)
    pp = np.clip(p[m_], 1e-6, 1 - 1e-6)
    sl = float(calibration.calibration_slope(pl.DataFrame({"mean": pp, "y": e}), p="mean", y="y"))
    er = float(calibration.calibration_error(calibration.probability_table(pl.DataFrame({"mean": pp, "y": e}))))
    out(f"  {label}: 1+ calibration slope {sl:.3f}, error {er:.2f} points; mean chance {pp.mean():.3f} against rate {e.mean():.3f}")
    return sl, er


out(f"\n== I550: two-part against the shipped negative binomial, rest of season, test {FIRST_TEST}-{LAST} (every season has 2+ earlier walk seasons)")
p1s, p1n, p1p, info = walk_fit(y, S)
for t, (th, al) in info.items():
    out(f"  {t}: start share = logistic(intercept {th[0]:+.2f}, shrunk share {th[1]:+.2f}, last season {th[2]:+.2f}, no start yet {th[3]:+.2f}, QB1 {th[4]:+.2f}); beta-binomial concentration {np.exp(th[-1]):.2f}; per-start NB alpha {al:.3f}")
pt, lo, hi, by = compare("two-part (NB per start) over shipped", p1n, p1s, y, "I550|two-part vs shipped")
neg = sum(v < 0 for v in by.values())
ok = lo > 0 and neg <= 2
out(f"  VERDICT I550: {'passes' if ok else 'does not pass'} ({100 * pt:+.2f}%, {100 * lo:+.2f} to {100 * hi:+.2f}; {neg} of {len(by)} seasons negative)")
compare("reading: two-part with Poisson per start over shipped", p1p, p1s, y, "I550|poisson two-part vs shipped")
compare("reading: two-part (NB) over two-part (Poisson)", p1n, p1p, y, "I550|nb vs poisson per start")
sl_s, er_s = bar(p1s, y, "shipped negative binomial")
sl_n, er_n = bar(p1n, y, "two-part")
out(f"  I120's bar (slope 0.9-1.1, error under 3 points): two-part {'meets' if 0.9 <= sl_n <= 1.1 and er_n < 3 else 'does not meet'} it; shipped {'meets' if 0.9 <= sl_s <= 1.1 and er_s < 3 else 'does not meet'} it")
e1 = np.isfinite(p1n)
share = 100 * float((S[e1] == 0).mean())
out(f"  the start-count model on its own: mean predicted E[S] against the real S, by season: " + ", ".join(
    f"{t} {np.mean(L[season == t] * expit(X[season == t] @ info[t][0][:-1])):.2f}/{S[season == t].mean():.2f}" for t in info))

# ---------------------------------------------------------------- reading: started = any throw
out("\n== reading: 'started' defined as 1+ throws (relief appearances count)")
Sr = np.zeros(len(df))
for i, (g, s_, w_, left) in enumerate(zip(df["gsis_id"].to_numpy(), season, df["week"].to_numpy(), L, strict=True)):
    t = byp.get((g,))
    if t is not None:
        ss, ww = t["season"].to_numpy(), t["week"].to_numpy()
        Sr[i] = min(((ss == s_) & (ww >= w_)).sum(), left)
p1s2, p1n2, _, _ = walk_fit(y, Sr)
compare("two-part (any throw counts as a start) over shipped", p1n2, p1s2, y, "I550|any throw")

# ---------------------------------------------------------------- planted structure (W37)
out("\n== planted-structure check (W37): outcomes drawn from the two-part process itself, same walk")
rng = np.random.default_rng(550)
th_all = fit_starts(np.arange(len(y)))
al_all = fit_alpha(th_all, np.arange(len(y)))
q_, a_, b_ = bb_params(th_all[:-1], th_all[-1], X, L)
r_ = m / np.maximum(L * q_, 1e-9)
S_syn = betabinom.rvs(L.astype(int), a_, b_, random_state=rng).astype(float)
mu_ = r_ * S_syn
shape = np.where(S_syn > 0, S_syn / al_all, 1.0)
y_syn = np.where(S_syn > 0, rng.poisson(rng.gamma(shape, np.where(S_syn > 0, mu_ / shape, 0.0))), 0).astype(float)
out(f"  the planted world: mean S {S_syn.mean():.2f}, mean y {y_syn.mean():.3f} (real {y.mean():.3f}); fit alpha {al_all:.3f}, concentration {np.exp(th_all[-1]):.2f}")
q1s, q1n, _, _ = walk_fit(y_syn, S_syn)
compare("planted: two-part over shipped negative binomial", q1n, q1s, y_syn, "I550|planted")
out.save()
