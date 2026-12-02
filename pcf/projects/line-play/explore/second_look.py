# ruff: noqa: E501
"""line-play, the second look (2026-11-28): H137 (plus-minus finds the weakest link), method 3 (the line's production
function) and H140 (the QB's sacks per pressure and the line's pressure as two features). Discovery only, 2016-2024.
Reads the first look's tables (data/interim/line-play/). Pass rules: BRIEF.md, written before either look ran.

H137, seat racing:
  - each season, a ridge on every dropback's pressure over expected (the defense's habit already out): the five-ish
    linemen on the field (+1 each) and the passer (+1), no intercept. The ridge's strength is picked by held-out games
    (5 folds of games, one strength for every season). A lineman's value = minus his coefficient (higher = less
    pressure), in points of pressure rate.
  - starters: 60%+ of their team's offensive snaps that season (the main team); backups: 50+ dropbacks on the field and
    under 40%. The gap is starters minus backups, resampling players; "almost always negative" = backups below 0.
  - the weakest link: each team-game's starting five, valued from the season before (0 when he has no value), as the
    five's mean and their minimum, beside the line's previous-8 rate, walk-forward by season (2019-2024 scored).
Method 3: the bend between mean and minimum is a soft minimum, -tau x log(mean(exp(-v / tau))): a large tau is the mean,
  a tau near 0 the minimum. It is the CES family written for values that can be below 0 (CES on exp(-v / tau)), so a
  technical call, not a new method. tau is picked on the training seasons at each step.
H140: per team-game, known before it:
  - the plain QB sack rate: the passer's sacks per dropback over his earlier dropbacks since 2016, pulled to the league by
    200 dropbacks;
  - the two parts: his sacks per pressure (pulled by 60 pressures) and the line's previous-8 pressure over expected.
  - targets: the team-game's sacks per dropback (walk-forward, 2019-2024); the yardstick's QB passing-yards board, next
    game (the crude forecast plus the plain sack rate, against that plus the two parts; and each against crude).
  The passer is the game's main passer (known at kickoff for a named starter; a stand-in for the probable starter).

Run from pcf/:  python projects/line-play/explore/second_look.py > projects/line-play/explore/second_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import Ridge

from pcf.baselines.crude import yardstick as Y
from pcf.config import get_config

c = pl.col
LAST = 2024
IN = get_config().zone("interim") / "line-play"
rng = np.random.default_rng(get_config().seed + 1)
tg = pl.read_parquet(IN / "team_game.parquet")
db = pl.read_parquet(IN / "dropbacks.parquet")
pl_ = pl.read_parquet(IN / "play_lines.parquet")


def pct(x):
    return f"{100 * x:+.2f}%"


# ---------------------------------------------------------------- the ridge plus-minus, by season
rows = db.join(pl_.rename({"team": "posteam"}), on=["game_id", "play_id", "posteam"], how="inner").filter(c("passer_player_id").is_not_null())
print(f"dropbacks with linemen and a passer: {rows.height:,}")


def design(r):
    ids = r["ids"].to_list()
    qb = r["passer_player_id"].to_list()
    names = sorted({p for row in ids for p in row} | {f"QB:{q}" for q in qb})
    ix = {n: i for i, n in enumerate(names)}
    ri, ci = [], []
    for k, (row, q) in enumerate(zip(ids, qb, strict=True)):
        for p in row:
            ri.append(k)
            ci.append(ix[p])
        ri.append(k)
        ci.append(ix[f"QB:{q}"])
    X = sp.csr_matrix((np.ones(len(ri)), (ri, ci)), shape=(len(ids), len(names)))
    return X, names


ALPHAS = [30, 100, 300, 1000, 3000]
cv = {a: [0.0, 0.0] for a in ALPHAS}
fits = {}
for s in range(2016, LAST + 1):
    r = rows.filter(c("season") == s)
    X, names = design(r)
    y = r["poe"].to_numpy()
    games = r["game_id"].to_numpy()
    ug = np.unique(games)
    fold = dict(zip(ug, rng.integers(0, 5, len(ug)), strict=True))
    f = np.array([fold[g] for g in games])
    for a in ALPHAS:
        for k in range(5):
            m = Ridge(alpha=a, fit_intercept=False).fit(X[f != k], y[f != k])
            e = y[f == k] - m.predict(X[f == k])
            cv[a][0] += float(np.sum(e**2))
        cv[a][1] += float(np.sum(y**2))
    fits[s] = (X, y, names)
best = min(ALPHAS, key=lambda a: cv[a][0])
print("held-out games' squared error by ridge strength (share of the zero forecast's): " + ", ".join(f"{a}: {pct(1 - cv[a][0] / cv[a][1])}" for a in ALPHAS))
print(f"strength used: {best}")
vals = []
for s, (X, y, names) in fits.items():
    m = Ridge(alpha=best, fit_intercept=False).fit(X, y)
    vals.append(pl.DataFrame({"pid": names, "coef": m.coef_, "season": [s] * len(names)}))
vals = pl.concat(vals).with_columns(value=-100 * c("coef"))  # points of pressure rate prevented a dropback, x100
ol_vals = vals.filter(~c("pid").str.starts_with("QB:"))
qb_vals = vals.filter(c("pid").str.starts_with("QB:"))

# snap shares, by player-season on his main team
plays_team = pl_.join(tg.select("game_id", "team", "season").unique(), on=["game_id", "team"]).group_by("team", "season").agg(tp=pl.len())
ex = pl_.join(tg.select("game_id", "season").unique(), on="game_id").explode("ids").rename({"ids": "pid"})
share = ex.group_by("pid", "team", "season").agg(sn=pl.len()).join(plays_team, on=["team", "season"]).with_columns(sh=c("sn") / c("tp"))
share = share.sort("sn", descending=True).group_by("pid", "season", maintain_order=True).first()
odb = rows.select("season", "ids").explode("ids").group_by("ids", "season").agg(dbn=pl.len()).rename({"ids": "pid"})
pv = ol_vals.join(share, on=["pid", "season"]).join(odb, on=["pid", "season"], how="left")
pv = pv.sort("pid", "season").with_columns(role=pl.when(c("sh") >= 0.6).then(pl.lit("starter")).when((c("sh") < 0.4) & (c("dbn") >= 50)).then(pl.lit("backup")).otherwise(pl.lit("between")))

print("\n== THE PLUS-MINUS ITSELF: does a lineman's value repeat? (points of pressure rate he prevents a dropback)")
nx = pv.select("pid", "season", "value", "team").join(pv.select("pid", v1="value", team1="team", season=c("season") - 1), on=["pid", "season"])
for lab, f_ in (("all linemen, both seasons", nx), ("stayers", nx.filter(c("team") == c("team1"))), ("movers", nx.filter(c("team") != c("team1")))):
    print(f"  season to season, {lab:26s}: r {np.corrcoef(f_['value'], f_['v1'])[0, 1]:+.2f} ({f_.height} pairs)")
qn = qb_vals.select("pid", "season", "value").join(qb_vals.select("pid", v1="value", season=c("season") - 1), on=["pid", "season"])
print(f"  (QBs' part of the pressure, season to season: r {np.corrcoef(qn['value'], qn['v1'])[0, 1]:+.2f}, {qn.height} pairs)")

print("\n== H137: BACKUPS AGAINST STARTERS (as the CEO set it: backups should almost always be negative)")
st = pv.filter(c("role") == "starter")["value"].to_numpy()
bu = pv.filter(c("role") == "backup")["value"].to_numpy()
gapb = []
for _ in range(2000):
    gapb.append(rng.choice(st, len(st)).mean() - rng.choice(bu, len(bu)).mean())
lo, hi = np.quantile(gapb, [0.05, 0.95])
print(f"  starters {len(st)} seasons: mean value {st.mean():+.3f} points; backups {len(bu)}: {bu.mean():+.3f}")
print(f"  starters minus backups {st.mean() - bu.mean():+.3f} points (90% {lo:+.3f} to {hi:+.3f})  {'part 1 HELD (backups clearly below)' if lo > 0 else 'part 1 not clear'}")
print(f"  backups below 0: {np.mean(bu < 0):.0%} (starters below 0: {np.mean(st < 0):.0%})")
pb_ = pv.filter(c("role") == "backup").with_columns(fewer=c("dbn") < 200)
for lab, f_ in (("backups with 50-199 dropbacks", pb_.filter(c("fewer"))), ("backups with 200+", pb_.filter(~c("fewer")))):
    print(f"    {lab}: {f_.height}, mean {f_['value'].mean():+.3f}, below 0 {np.mean(f_['value'].to_numpy() < 0):.0%}")

# ---------------------------------------------------------------- the weakest link, and the bend (method 3)
print("\n== H137 part 2 and METHOD 3: THE LINE'S WEAKEST LINK, NEXT GAME (values from the season before)")
prev = ol_vals.select("pid", "value", season=c("season") + 1)
five = tg.select("game_id", "team", "season", "week", "n", "rate", "p8", "key").with_columns(pid=c("key").str.split("|")).explode("pid")
five = five.join(prev, on=["pid", "season"], how="left").with_columns(known=c("value").is_not_null(), value=c("value").fill_null(0.0))
TAUS = [0.05, 0.1, 0.2, 0.4, 0.8, 1.6, 100.0]
agg = five.group_by("game_id", "team", "season", "week", "n", "rate", "p8").agg(
    mean5=c("value").mean(), min5=c("value").min(), unknown=(~c("known")).sum(), vv=c("value")
)
for t in TAUS:
    agg = agg.with_columns(c("vv").map_elements(lambda v, t=t: float(-t * np.log(np.mean(np.exp(-np.asarray(v) / t)))), return_dtype=pl.Float64).alias(f"soft_{t}"))
agg = agg.filter(c("season") >= 2017).with_columns(c("p8").fill_null(0)).sort("game_id", "team")
print(f"team-games {agg.height}; starters with no value from the season before: {agg['unknown'].mean():.2f} a game")


def walk(df, feats, start=2019):
    out = []
    for s in range(start, LAST + 1):
        tr, te = df.filter(c("season") < s), df.filter(c("season") == s)
        X = np.column_stack([np.ones(tr.height), *[tr[f].to_numpy() for f in feats]])
        w = tr["n"].to_numpy().astype(float)
        b = np.linalg.lstsq(X * np.sqrt(w)[:, None], tr["rate"].to_numpy() * np.sqrt(w), rcond=None)[0]
        Xe = np.column_stack([np.ones(te.height), *[te[f].to_numpy() for f in feats]])
        out.append(te.select("game_id", "team", "season", "n", "rate").with_columns(pred=pl.Series(Xe @ b)))
    return pl.concat(out)


def gain(a, b, draws=1000):
    j = a.join(b.select("game_id", "team", pred_b="pred"), on=["game_id", "team"])
    ea = (j["n"] * (j["rate"] - j["pred"]) ** 2).to_numpy()
    eb = (j["n"] * (j["rate"] - j["pred_b"]) ** 2).to_numpy()
    u, inv = np.unique((j["team"] + j["season"].cast(pl.String)).to_numpy(), return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    bs = [1 - sa[p].sum() / sb[p].sum() for p in (rng.integers(0, len(u), len(u)) for _ in range(draws))]
    lo, hi = np.quantile(bs, [0.05, 0.95])
    return 1 - sa.sum() / sb.sum(), lo, hi


def show(label, g):
    print(f"  {label:58s}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])})  {'counts' if g[1] > 0 else 'tie' if g[2] > 0 else 'worse'}")


zero = agg.filter(c("season") >= 2019).select("game_id", "team", "season", "n", "rate").with_columns(pred=pl.lit(0.0))
b8 = walk(agg, ["p8"])
show("the five's mean value alone, against the league average", gain(walk(agg, ["mean5"]), zero))
show("previous 8 alone, against the league average", gain(b8, zero))
bm = walk(agg, ["p8", "mean5"])
show("+ the five's mean, beside the previous 8", gain(bm, b8))
show("+ the five's minimum, beside the previous 8 and the mean (H137)", gain(walk(agg, ["p8", "mean5", "min5"]), bm))
show("the minimum in place of the mean, beside the previous 8", gain(walk(agg, ["p8", "min5"]), bm))


def walk_tau(df, start=2019):
    out, picked = [], []
    for s in range(start, LAST + 1):
        tr = df.filter(c("season") < s)
        errs = {}
        for t in TAUS:
            X = np.column_stack([np.ones(tr.height), tr["p8"].to_numpy(), tr[f"soft_{t}"].to_numpy()])
            w = tr["n"].to_numpy().astype(float)
            b, *_ = np.linalg.lstsq(X * np.sqrt(w)[:, None], tr["rate"].to_numpy() * np.sqrt(w), rcond=None)
            errs[t] = float(np.sum(w * (tr["rate"].to_numpy() - X @ b) ** 2))
        t = min(errs, key=errs.get)
        picked.append((s, t))
        out.append(walk(df.filter(c("season") <= s), ["p8", f"soft_{t}"], start=s))
    return pl.concat(out), picked


bt, picked = walk_tau(agg)
show("METHOD 3: the soft minimum (tau picked each step), beside the previous 8", gain(bt, bm))
print("  against the mean (the tie goes to the mean). tau picked by season: " + ", ".join(f"{s} {t}" for s, t in picked) + "  (100 = the mean; 0.05 = near the minimum; values' sd " + f"{agg['mean5'].std():.2f})")

# ---------------------------------------------------------------- H140: the split
print("\n== H140: THE QB'S SACKS PER PRESSURE AND THE LINE'S PRESSURE, AS TWO FEATURES")
qbg = db.filter(c("passer_player_id").is_not_null()).group_by("passer_player_id", "game_id").agg(qn=pl.len(), qs=c("sack").sum(), qp=c("pres").sum())
order = tg.select("game_id", "season", "week").unique().sort("season", "week").with_row_index("t")
qbg = qbg.join(order, on="game_id").sort("t")
qbg = qbg.with_columns(
    cn=c("qn").cum_sum().over("passer_player_id") - c("qn"),
    cs=c("qs").cum_sum().over("passer_player_id") - c("qs"),
    cp=c("qp").cum_sum().over("passer_player_id") - c("qp"),
)
L_SACK = float(db["sack"].mean())
L_SPP = float(db["sack"].sum() / db["pres"].sum())
qbg = qbg.with_columns(
    qb_sack=(c("cs") + 200 * L_SACK) / (c("cn") + 200),
    qb_spp=(c("cs") + 60 * L_SPP) / (c("cp") + 60),
)
h = tg.join(qbg.select(passer="passer_player_id", game_id="game_id", qb_sack="qb_sack", qb_spp="qb_spp"), on=["passer", "game_id"], how="left")
h = h.with_columns(c("qb_sack").fill_null(L_SACK), c("qb_spp").fill_null(L_SPP), c("p8").fill_null(0), srate=c("sacks") / c("n"))
h = h.filter(c("season") >= 2017).with_columns(rate=c("srate")).sort("game_id", "team")
print(f"league: sacks {L_SACK:.3f} a dropback; sacks per pressure {L_SPP:.3f}. Team-games {h.height}")
print(f"  repeat checks: QB sacks per pressure, r with the game's own {np.corrcoef(h['qb_spp'], h['sacks'] / h['pres'].clip(1))[0, 1]:+.2f}; the line's previous 8 against the game's pressure over expected {np.corrcoef(h['p8'], h['poe'] / h['n'])[0, 1]:+.2f}")
z = h.filter(c("season") >= 2019).select("game_id", "team", "season", "n", "rate").with_columns(pred=pl.lit(L_SACK))
bq = walk(h, ["qb_sack"])
show("next game's sacks a dropback: the plain QB sack rate, against the league", gain(bq, z))
show("  the two parts alone (QB sacks per pressure, line's pressure)", gain(walk(h, ["qb_spp", "p8"]), z))
show("  the two parts beside the plain sack rate (H140)", gain(walk(h, ["qb_sack", "qb_spp", "p8"]), bq))
show("  the line's pressure alone beside the plain sack rate", gain(walk(h, ["qb_sack", "p8"]), bq))
show("  the product (expected pressure x his sacks per pressure) beside the plain rate", gain(walk(h.with_columns(prod=(L_SACK / L_SPP + c("p8")) * c("qb_spp")), ["qb_sack", "prod"]), bq))

print("\n  the yardstick's passing-yards board, next game (QB-games; crude forecast and the board's own interval)")
board = Y.load_board("passing", "next")
keys = board.keys
fr = board.features.select(*keys, "team").join(h.select("game_id", "team", "qb_sack", "qb_spp", "p8"), on=["game_id", "team"], how="left").drop("team")
med = {k: fr[k].median() for k in ("qb_sack", "qb_spp", "p8")}
fr = fr.with_columns(c(k).fill_null(v) for k, v in med.items())
feats = board.features.join(fr, on=keys, how="left").with_columns(c(k).fill_null(v) for k, v in med.items())
crude = board.forecast(())
plain = board.forecast((), extra=["qb_sack"], feats=feats)
split = board.forecast((), extra=["qb_sack", "qb_spp", "p8"], feats=feats)
for lab, new, base in (("the plain sack rate, against crude", plain, crude), ("the two parts plus the plain rate, against crude", split, crude), ("the two parts beside the plain rate (H140)", split, plain)):
    g = Y.gain(new, base, keys)
    print(f"  {lab:58s}: {pct(g.share)} (90% {pct(g.lo)} to {pct(g.hi)})  {g.verdict}")
r = Y.score_input(board, fr.select(*keys, "qb_spp", "p8"), "two parts", copies=19)
print(f"  score_input, the two parts against crude with 19 shuffled copies: {pct(r['alone'])} ({pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies max {pct(r['copies_max'])}; counts {'yes' if r['counts'] else 'no'}")

# ---------------------------------------------------------------- a reading after the run (not pre-registered)
# method 3 only searched from the mean toward the minimum; the other side of the bend is the strongest link
print("\n== (reading after the run) THE OTHER SIDE OF THE BEND: THE STRONGEST LINK")
a2 = agg.with_columns(
    max5=c("vv").list.max(),
    **{f"softmax_{t}": c("vv").map_elements(lambda v, t=t: float(t * np.log(np.mean(np.exp(np.asarray(v) / t)))), return_dtype=pl.Float64) for t in (0.1, 0.2, 0.4)},
)
show("+ the five's best value, beside the previous 8 and the mean", gain(walk(a2, ["p8", "mean5", "max5"]), bm))
for t in (0.1, 0.2, 0.4):
    show(f"the soft maximum (tau {t}) in place of the mean, beside the previous 8", gain(walk(a2, ["p8", f"softmax_{t}"]), bm))
