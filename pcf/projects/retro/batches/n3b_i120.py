"""N3b, I120: a QB's rest-of-season thrown touchdowns as a two-part mixture.

Same means as the negative binomial (td-expert's saved walk, rung B). Two things changed from the
external runner's test, which was unfair: (1) its "keeps the job" share was games played so far
over team games, so every QB counted as a non-starter before his first game (35% of rows); here
the chance is a logistic regression on the depth chart, injury report and past snaps known at the
forecast moment, fit on earlier seasons. (2) it compared with a Poisson; here the comparison is
the negative binomial, spread fit the same way on the same earlier rows.

Keeper: he plays half the offensive snaps or more in at least half of his team's remaining
regular-season games. Two parts: keeper (chance p, mean m1) and not (mean m0 = c0 x games left,
c0 fit on earlier non-keepers); m1 solves p*m1 + (1-p)*m0 = the walk's mean. One spread
(alpha, power) for both parts, fit by likelihood on the earlier rows.

Run from pcf/: python projects/retro/batches/n3b_i120.py > projects/retro/batches/n3b_i120.txt
"""

from pcf.core.seal import seal

seal()

import numpy as np
import polars as pl
from n3b_common import HERE, boot_gain, fmt
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from pcf.config import get_config
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.td_expert.model import window_of
from pcf.validation import calibration
from pcf.validation.scores import fit_spread, negbin_at_least, negbin_log_loss

c = pl.col
LAST = 2024
KEYS = ["gsis_id", "game_id"]
FEATS = ["depth1", "depth2", "unlisted", "depth_mean", "last_game", "last3", "last8",
         "season_avg", "active_last", "active3", "missed_streak", "games_played", "report",
         "games_left", "throws_l4", "throws_ls", "age", "exp", "rookie", "new_team", "mates_out"]
D = get_config().zone("interim") / "td_expert"
open_ = c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST

walk = pl.scan_parquet(D / "walk_thrown_rest_volume.parquet").filter(open_).collect()
feats = pl.scan_parquet(D / "saved_thrown_rest" / "features.parquet").filter(open_).collect()
df = walk.select(*KEYS, "season", "mean", "y").join(feats.select(*KEYS, "team", "step_week", *FEATS), on=KEYS, how="inner")

# the keeper label
gw = Gateway(TableSource(seasons=list(range(2016, LAST + 1))))
pg = gw.view(END_OF_TIME, "in_season", {"player_game": ("snaps",)}).table("player_game")
pg = pg.filter(c("game_id").str.slice(0, 4).cast(pl.Int32).is_between(2016, LAST)).select(
    "gsis_id", "game_id", "team", "week", "offense_pct", season=c("game_id").str.slice(0, 4).cast(pl.Int32))
pg = pg.filter(c("week") <= pl.when(c("season") >= 2021).then(18).otherwise(17))
sched = pg.select("season", "team", "week", g="game_id").unique(["team", "g"])
rest = df.select(*KEYS, "season", "team", "step_week").join(sched, on=["season", "team"]).filter(c("week") >= c("step_week"))
rest = rest.join(pg.select("gsis_id", g="game_id", pct="offense_pct"), on=["gsis_id", "g"], how="left")
keep = rest.group_by(KEYS).agg(share=(c("pct").fill_null(0.0) >= 0.5).mean())
df = df.join(keep, on=KEYS, how="inner").with_columns(keep=(c("share") >= 0.5).cast(pl.Int8))
df = df.with_columns([c(f).cast(pl.Float64).fill_nan(None).fill_null(0.0) for f in FEATS]).sort("season", "step_week", *KEYS)
print(f"rows {df.height:,}, 2016-{LAST}; keeper rate {df['keep'].mean():.3f}")


def mix_parts(m, gl, p, c0):
    m0 = np.minimum(c0 * gl, m)
    m1 = np.clip((m - (1 - p) * m0) / np.maximum(p, 1e-3), m0, 3.5 * gl)
    return m0, m1


def mix_loss(t, y, m0, m1, p):
    a, pw = np.exp(t[0]), 1 + 1.5 / (1 + np.exp(-t[1]))
    l0 = np.exp(-negbin_log_loss(y, m0, a, pw))
    l1 = np.exp(-negbin_log_loss(y, m1, a, pw))
    return -np.log(np.clip(p * l1 + (1 - p) * l0, 1e-300, None)).mean()


def log_loss(p, yt):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return -(yt * np.log(p) + (1 - yt) * np.log(1 - p))


def cells_of(frame, by_depth):
    w = window_of(frame["games_left"].to_numpy())
    d = frame["depth1"].to_numpy() if by_depth else np.zeros(frame.height)
    return np.array([f"{a}|{int(b)}" for a, b in zip(w, d, strict=True)])


out = []
for s in range(2017, LAST + 1):
    tr, te = df.filter(c("season") < s), df.filter(c("season") == s)
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000))
    clf.fit(tr.select(FEATS).to_numpy(), tr["keep"].to_numpy())
    ptr = clf.predict_proba(tr.select(FEATS).to_numpy())[:, 1]
    p = clf.predict_proba(te.select(FEATS).to_numpy())[:, 1]
    y, m, gl = (tr[x].to_numpy().astype(float) for x in ("y", "mean", "games_left"))
    k = tr["keep"].to_numpy() == 0
    c0 = float(y[k].sum() / gl[k].sum())
    m0, m1 = mix_parts(m, gl, ptr, c0)
    t = minimize(mix_loss, [np.log(0.1), 0.0], args=(y, m0, m1, ptr), method="Nelder-Mead").x
    alpha, power = np.exp(t[0]), 1 + 1.5 / (1 + np.exp(-t[1]))
    mt = te["mean"].to_numpy().astype(float)
    q0, q1 = mix_parts(mt, te["games_left"].to_numpy().astype(float), p, c0)
    res = te.select(*KEYS, "season", "y", "depth1", "mean", "games_left", "keep").with_columns(p_keep=pl.Series(p))
    for kk in (1, 2):
        res = res.with_columns(pl.Series(f"mix{kk}", p * negbin_at_least(q1, alpha, kk, power) + (1 - p) * negbin_at_least(q0, alpha, kk, power)))
        for name, by_depth in (("nb", False), ("nbd", True)):
            ctr, cte = cells_of(tr, by_depth), cells_of(te, by_depth)
            fits = {x: fit_spread(y[ctr == x], m[ctr == x], power=None) for x in np.unique(ctr)}
            a = np.array([fits.get(x, (0.0, 2.0))[0] for x in cte])
            pw = np.array([fits.get(x, (0.0, 2.0))[1] for x in cte])
            res = res.with_columns(pl.Series(f"{name}{kk}", negbin_at_least(mt, a, kk, pw)))
    out.append(res)
    print(f"{s}: non-keeper TDs a game {c0:.3f}, spread alpha {alpha:.3f} power {power:.2f}", flush=True)
r = pl.concat(out)
kp, pk = r["keep"].to_numpy(), r["p_keep"].to_numpy()
print(f"\nkeeper chance, 2017-{LAST}: log loss {log_loss(pk, kp).mean():.3f}; slope {calibration.calibration_slope(r.select(mean='p_keep', y=c('keep').cast(pl.Float64)), p='mean', y='y'):.3f}")


def cal(p, yt):
    f = pl.DataFrame({"mean": np.clip(p, 1e-9, 1 - 1e-9), "y": yt})
    return (float(calibration.calibration_slope(f, p="mean", y="y")),
            float(calibration.calibration_error(calibration.probability_table(f))))


NAMES = {"mix": "mixture", "nb": "negative binomial", "nbd": "negative binomial, spread by depth 1"}
rows = []
for label, frame in (("all QB rows", r), ("depth-chart starters", r.filter(c("depth1") == 1)), ("others", r.filter(c("depth1") != 1))):
    y = frame["y"].to_numpy()
    for kk in (1, 2):
        yt = (y >= kk).astype(float)
        print(f"\n{label}, {kk}+ ({frame.height:,} rows, happened {yt.mean():.3f}):")
        for n, long in NAMES.items():
            p = frame[f"{n}{kk}"].to_numpy()
            sl, er = cal(p, yt)
            print(f"  {long}: slope {sl:.3f}, calibration error {er:.2f}, log loss {log_loss(p, yt).mean():.4f}, mean chance {p.mean():.3f}")
        games = frame["game_id"].to_numpy()
        for other in ("nb", "nbd"):
            g = boot_gain(log_loss(frame[f"mix{kk}"].to_numpy(), yt), log_loss(frame[f"{other}{kk}"].to_numpy(), yt), games)
            print(f"  mixture's log loss gain over {NAMES[other]}: {fmt(g)}")
for s in range(2017, LAST + 1):
    f = r.filter(c("season") == s)
    yt = (f["y"].to_numpy() >= 1).astype(float)
    row = {"season": s, "rows": f.height}
    for n in NAMES:
        row[f"{n}_slope_1plus"], _ = cal(f[f"{n}1"].to_numpy(), yt)
    for n in ("nb", "nbd"):
        row[f"mix_gain_over_{n}_pct"] = 100 * (1 - log_loss(f["mix1"].to_numpy(), yt).sum() / log_loss(f[f"{n}1"].to_numpy(), yt).sum())
    rows.append(row)
    print(f"{s}: 1+ slope mixture {row['mix_slope_1plus']:.3f}, NB {row['nb_slope_1plus']:.3f}; gain over NB {row['mix_gain_over_nb_pct']:+.2f}%, over NB by depth {row['mix_gain_over_nbd_pct']:+.2f}%")
pl.DataFrame(rows).write_csv(HERE / "n3b_i120_seasons.csv")
