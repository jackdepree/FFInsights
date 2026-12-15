# ruff: noqa: E501, E702, E731, I001, E402
"""known-truths' next look (2026-12-15): I847, the teacher's read on real plays.
Pass rule committed before this ran (IDEAS.md, 38bc3c8): the carry r of players' credit (season s against s+1, 500+ snaps in both)
is higher from the teacher's read than from raw EPA, the difference's 90% interval above zero, movers reported apart.
Run from pcf/:  python -u projects/known-truths/explore/realplays.py > projects/known-truths/explore/realplays.txt
"""

from pcf.core.seal import seal

seal()

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
import scipy.sparse as sp
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge

from common import c, fr, out, pbp, season_glob

TOC = (c("interception") == 1) | (c("fumble_lost") == 1)
P = pbp(["game_id", "play_id", "season", "posteam", "defteam", "play_type", "down", "ydstogo", "yardline_100", "epa", "yards_gained", "interception", "fumble_lost"], seasons=range(2012, 2025))
P = P.filter(c("play_type").is_in(["pass", "run"]) & c("epa").is_not_null() & c("down").is_not_null() & c("yards_gained").is_not_null()).with_columns(
    c("season").cast(pl.Int64), c("play_id").cast(pl.Float64), team=fr("posteam"), opp=fr("defteam"), to=TOC)
# the teacher: EPA from yards and situation on plays with no turnover, fit on earlier seasons (2012-2015) only
gtr = P.filter(c("season").is_between(2012, 2015) & ~c("to"))
FEAT = ["yards_gained", "down", "ydstogo", "yardline_100"]
g = HistGradientBoostingRegressor(max_iter=200, random_state=0).fit(gtr.select(FEAT).to_numpy(), gtr["epa"].to_numpy())
part = season_glob("participation", range(2016, 2025)).select(game_id="nflverse_game_id", play_id=c("play_id").cast(pl.Float64), offp="offense_players", defp="defense_players")
D = P.filter(c("season") >= 2016).join(part, on=["game_id", "play_id"], how="inner")
D = D.with_columns(o=c("offp").str.split(";"), d=c("defp").str.split(";")).filter((c("o").list.len() == 11) & (c("d").list.len() == 11))
D = D.with_columns(teach=pl.Series(g.predict(D.select(FEAT).to_numpy())))
out(f"real lineup plays 2016-2024: {D.height:,}; turnovers {D['to'].mean():.1%}; EPA sd {D['epa'].std():.2f}, teacher's read sd {D['teach'].std():.2f}, r(EPA, read) {np.corrcoef(D['epa'], D['teach'])[0, 1]:+.2f}")


def ridge_cv(X, y):
    cut = int(X.shape[0] * 0.8); best = []
    for a in (100, 300, 1000, 3000, 10000, 30000, 100000):
        m = Ridge(alpha=a).fit(X[:cut], y[:cut])
        best.append((((m.predict(X[cut:]) - y[cut:]) ** 2).mean(), a))
    a = min(best)[1]
    return Ridge(alpha=a).fit(X, y), a


rows = []
for s in range(2016, 2025):
    S = D.filter(c("season") == s).sample(fraction=1.0, shuffle=True, seed=s)  # shuffled so the CV holdout isn't the season's last weeks
    o_ids, d_ids = S["o"].to_list(), S["d"].to_list()
    pl_o = sorted({p for l in o_ids for p in l}); pl_d = sorted({p for l in d_ids for p in l})
    io = {p: i for i, p in enumerate(pl_o)}; idd = {p: i for i, p in enumerate(pl_d)}
    n = S.height; r_ = np.repeat(np.arange(n), 11)
    Xo = sp.csr_matrix((np.ones(n * 11), (r_, [io[p] for l in o_ids for p in l])), shape=(n, len(pl_o)))
    Xd = sp.csr_matrix((np.ones(n * 11), (r_, [idd[p] for l in d_ids for p in l])), shape=(n, len(pl_d)))
    X = sp.hstack([Xo, -Xd]).tocsr()
    snaps_o, snaps_d = np.asarray(Xo.sum(0)).ravel(), np.asarray(Xd.sum(0)).ravel()
    # each player's main team that season
    team_o = pl.DataFrame({"p": [p for l in o_ids for p in l], "t": np.repeat(S["team"].to_numpy(), 11)}).group_by("p").agg(t=c("t").mode().first())
    team_d = pl.DataFrame({"p": [p for l in d_ids for p in l], "t": np.repeat(S["opp"].to_numpy(), 11)}).group_by("p").agg(t=c("t").mode().first())
    tmo, tmd = dict(team_o.iter_rows()), dict(team_d.iter_rows())
    est = {}
    for lab, y in (("raw", S["epa"].to_numpy()), ("teach", S["teach"].to_numpy())):
        m, a = ridge_cv(X, y)
        est[lab] = m.coef_; est[lab + "_a"] = a
    out(f"  {s}: {n:,} plays, alpha raw {est['raw_a']}, teacher {est['teach_a']}")
    for side, ids, sn, off, tm in (("off", pl_o, snaps_o, 0, tmo), ("def", pl_d, snaps_d, len(pl_o), tmd)):
        for i, p in enumerate(ids):
            sign = 1 if side == "off" else -1  # credit as the effect on the offense's EPA (a good defender is negative)
            rows.append((p, side, s, sn[i], tm[p], sign * est["raw"][off + i], sign * est["teach"][off + i]))
R = pl.DataFrame(rows, schema=["p", "side", "season", "snaps", "team", "raw", "teach"], orient="row")
A = R.join(R.with_columns(season=c("season") - 1), on=["p", "side", "season"], suffix="_n").filter((c("snaps") >= 500) & (c("snaps_n") >= 500))
A = A.with_columns(mover=c("team") != c("team_n"))
out(f"\nplayer-season pairs with 500+ snaps both seasons: {A.height:,} ({A['mover'].sum()} movers); offense {A.filter(c('side') == 'off').height}, defense {A.filter(c('side') == 'def').height}")


def carry(T, nb=2000, seed=1):
    a, b, a2, b2 = (T[x].to_numpy() for x in ("raw", "raw_n", "teach", "teach_n"))
    ids = T["p"].to_numpy(); u, inv = np.unique(ids, return_inverse=True)
    rr, rt = np.corrcoef(a, b)[0, 1], np.corrcoef(a2, b2)[0, 1]
    rng = np.random.default_rng(seed); d = []
    for _ in range(nb):  # resample players (a player's pairs stay together)
        k = rng.integers(0, len(u), len(u)); w = np.bincount(k, minlength=len(u))[inv].astype(float)
        if w.sum() < 10: continue
        cw = lambda x, y: np.cov(x, y, aweights=w)[0, 1] / np.sqrt(np.cov(x, x, aweights=w)[0, 1] * np.cov(y, y, aweights=w)[0, 1])
        d.append(cw(a2, b2) - cw(a, b))
    lo, hi = np.percentile(d, [5, 95])
    return rr, rt, rt - rr, lo, hi, spearmanr(a, b).correlation, spearmanr(a2, b2).correlation


out("carry r, season s credit against s+1 (Pearson; Spearman beside it):")
res = {}
for lab, T in (("all", A), ("stayers", A.filter(~c("mover"))), ("movers", A.filter(c("mover"))), ("offense", A.filter(c("side") == "off")), ("defense", A.filter(c("side") == "def"))):
    rr, rt, dd, lo, hi, sr, st = carry(T)
    res[lab] = (dd, lo)
    out(f"  {lab:8s} n {T.height:5d}: raw EPA {rr:+.3f}, teacher's read {rt:+.3f}; difference {dd:+.3f} (90% {lo:+.3f} to {hi:+.3f}); Spearman {sr:+.3f} → {st:+.3f}")
out("by season pair (all):")
for s in range(2016, 2024):
    T = A.filter(c("season") == s)
    out(f"  {s}→{s + 1}: n {T.height}, raw {np.corrcoef(T['raw'], T['raw_n'])[0, 1]:+.3f}, teacher {np.corrcoef(T['teach'], T['teach_n'])[0, 1]:+.3f}")
dd, lo = res["all"]
out(f"\nI847 pass rule (carry r higher from the teacher's read, interval above zero): difference {dd:+.3f}, lower end {lo:+.3f}: {'PASS' if dd > 0 and lo > 0 else 'FAIL'}")
out("caution: carry r on stayers can come from the team (scheme, teammates) as well as the player; the movers' line is the cleaner read")
