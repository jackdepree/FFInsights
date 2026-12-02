# ruff: noqa: E501
"""dline-play, the first look (2026-11-30): the noise ceiling, then H151 (the blitz split), H153 (who owns the sack),
H154 (sacks per pressure, per player), H155 (fast pressures dropped) and H156 (time-to-throw bins). Discovery only,
2016-2024 (the 2025 vault untouched). Pass rules: BRIEF.md, "Pass rules", written before this ran.

Rows:
  - dropbacks (regular season, no spikes) joined to participation. Pressure = the pressure flag, or a sack (before
    2023 the flag is empty on every sack: F34). Dropbacks with neither are left out.
  - a blitz = 5 or more pass rushers (participation's count); dropbacks without a count are left out of H151.
  - time to throw is blank on sacks, so H155 and H156 work on throws (non-sack dropbacks) and say so.
  - run defense: designed runs (no scrambles, no kneels); a stuff = no gain or a loss; yards before contact allowed =
    PFR's rushing, summed over the opponent's runners.
  - player pressures and sacks: PFR's weekly defense, 2018 on.
Intervals are 90% (5th to 95th percentile of 2000 resamples). "Above zero" = the low end above zero.
Season-level tests pair a team-season with the same team's next season (2016-2023 -> 2017-2024).

Run from pcf/:  python projects/dline-play/explore/first_look.py > projects/dline-play/explore/first_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
FIRST, LAST = 2016, 2024
B = 2000
SEED = get_config().seed
OUT = get_config().zone("interim") / "dline-play"
OUT.mkdir(parents=True, exist_ok=True)
src = Gateway().source


def rng():
    return np.random.default_rng(SEED)


def r(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(np.corrcoef(x, y)[0, 1])


def iv(v):
    v = np.asarray(v)
    return float(np.percentile(v, 5)), float(np.percentile(v, 95))


def fmt(m, v, p=3):
    lo, hi = iv(v)
    return f"{m:+.{p}f} (90% {lo:+.{p}f} to {hi:+.{p}f})"


def boot_r(x, y):
    g, n = rng(), len(x)
    return [r(x[i], y[i]) for i in (g.integers(0, n, n) for _ in range(B))]


def boot_rdiff(x1, y1, x2, y2):
    g, n = rng(), len(x1)
    out = []
    for _ in range(B):
        i = g.integers(0, n, n)
        out.append(r(x1[i], y1[i]) - r(x2[i], y2[i]))
    return out


def loso(df, y, feats):
    """Leave-one-season-out linear forecasts of y from feats (with an intercept)."""
    pred = np.full(df.height, np.nan)
    s = df["season"].to_numpy()
    X = np.column_stack([np.ones(df.height)] + [df[f].to_numpy().astype(float) for f in feats])
    Y = df[y].to_numpy().astype(float)
    for t in np.unique(s):
        tr, te = s != t, s == t
        b, *_ = np.linalg.lstsq(X[tr], Y[tr], rcond=None)
        pred[te] = X[te] @ b
    return Y, pred


def gain(df, y, new, base):
    """Percent of the base forecast's squared error removed by the new one, with a resampled interval."""
    Y, pn = loso(df, y, new)
    _, pb = loso(df, y, base)
    en, eb = (Y - pn) ** 2, (Y - pb) ** 2
    g = 1 - en.sum() / eb.sum()
    gg, n = rng(), len(Y)
    bs = []
    for _ in range(B):
        i = gg.integers(0, n, n)
        bs.append(1 - en[i].sum() / eb[i].sum())
    lo, hi = iv(bs)
    return f"{100 * g:+.2f}% (90% {100 * lo:+.2f}% to {100 * hi:+.2f}%)"


# ---------------------------------------------------------------- dropbacks
pb = src.part("play", "pbp").filter(
    (c("season_type") == "REG") & c("season").is_between(FIRST, LAST) & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) == 0)
).select("game_id", "play_id", "season", "week", "posteam", "defteam", "down", "ydstogo", "shotgun", "sack")
pa = src.part("play", "participation").select("game_id", "play_id", "was_pressure", "number_of_pass_rushers", "time_to_throw")
d = pb.join(pa, on=["game_id", "play_id"], how="inner")
d = d.with_columns(pres=pl.when(c("sack") == 1).then(1.0).otherwise(c("was_pressure").cast(pl.Float64))).filter(c("pres").is_not_null())
d = d.with_columns(
    sack=c("sack").cast(pl.Float64),
    blitz=pl.when(c("number_of_pass_rushers").is_null()).then(None).otherwise((c("number_of_pass_rushers") >= 5).cast(pl.Float64)),
    dist=pl.when(c("ydstogo") <= 3).then(0).when(c("ydstogo") <= 7).then(1).otherwise(2),
    down=c("down").fill_null(0),
    shotgun=c("shotgun").fill_null(0),
)
print(f"Dropbacks with a pressure read, {FIRST}-{LAST}: {d.height:,}; pressure rate {d['pres'].mean():.3f}, sack rate {d['sack'].mean():.3f}, "
      f"blitz share {d['blitz'].mean():.3f} (rusher count on {d['blitz'].is_not_null().mean():.1%})")

# ---------------------------------------------------------------- run defense
runs = src.part("play", "pbp").filter(
    (c("season_type") == "REG") & c("season").is_between(FIRST, LAST) & (c("rush_attempt") == 1)
    & (c("qb_scramble").fill_null(0) == 0) & (c("qb_kneel").fill_null(0) == 0)
).select("game_id", "season", "week", "defteam", stuff=(c("yards_gained") <= 0).cast(pl.Float64))
rg = runs.group_by("defteam", "season", "week", "game_id").agg(stuff=c("stuff").mean(), n_run=pl.len())
ro = src.part("player_game", "roster").select("gsis_id", "game_id", "opponent")
pfr = src.part("player_game", "pfr").filter(c("season").is_between(FIRST, LAST))
ybc = (pfr.select("gsis_id", "game_id", car=c("pfr_rush_carries"), y=c("pfr_rush_rushing_yards_before_contact"))
       .drop_nulls().filter(c("car") > 0).join(ro, on=["gsis_id", "game_id"])
       .group_by("opponent", "game_id").agg(c("car").sum(), c("y").sum()).rename({"opponent": "defteam"}))
rg = rg.join(ybc, on=["defteam", "game_id"], how="left").with_columns(ybc=c("y") / c("car"))
print(f"Designed runs: {runs.height:,}; stuff rate {runs['stuff'].mean():.3f}; team-games with PFR's yards before contact: {rg['ybc'].is_not_null().sum():,} (from 2018)")

# ---------------------------------------------------------------- team-game table
tg = d.group_by("defteam", "season", "week", "game_id").agg(
    n=pl.len(), pres_s=c("pres").sum(), sack_s=c("sack").sum()
).join(rg.select("defteam", "game_id", "stuff", "n_run", "ybc", "car"), on=["defteam", "game_id"], how="left").sort("defteam", "season", "week")
tg.write_parquet(OUT / "team_games.parquet")

print("\n== The noise ceiling (team-game rates; how much of a game's squared error each forecast removes against the league's season mean) ==")
print("   weighted by the game's dropbacks or carries; room = the covariance of a game with its team-season's other games (the most a perfectly known defense-season removes; the raw hindsight rate is noisy and is shown too); last 8 = the previous 8 games (across seasons), pulled to the league by 400 dropbacks or 200 carries")


def ceiling(name, s, n, K):
    """Squared errors weighted by the game's dropbacks (or carries), as line-play's; last 8 pulled to the league by K."""
    x = tg.select("defteam", "season", "week", s, n).drop_nulls().filter(c(n) > 0).sort("defteam", "season", "week")
    x = x.with_columns(rate=c(s) / c(n))
    x = x.with_columns(
        lg=c(s).sum().over("season") / c(n).sum().over("season"),
        orc=(c(s).sum().over("defteam", "season") - c(s)) / (c(n).sum().over("defteam", "season") - c(n)),
        s8=c(s).shift(1).rolling_sum(8, min_samples=1).over("defteam"),
        n8=c(n).shift(1).rolling_sum(8, min_samples=1).over("defteam"),
    ).drop_nulls()
    x = x.with_columns(l8=(c("s8") + K * c("lg")) / (c("n8") + K))
    w = x[n].to_numpy().astype(float)
    g_dev, o_dev = (x["rate"] - x["lg"]).to_numpy(), (x["orc"] - x["lg"]).to_numpy()
    e0 = (w * g_dev ** 2).sum()
    eo = (w * (g_dev - o_dev) ** 2).sum()
    e8 = (w * (x["rate"] - x["l8"]) ** 2).sum()
    room = (w * g_dev * o_dev).sum() / e0  # the defense-season's true spread, as a share of a game's squared error
    h = x.group_by("defteam", "season", odd=c("week") % 2 == 1).agg(v=c(s).sum() / c(n).sum())
    j = h.filter(c("odd")).join(h.filter(~c("odd")), on=["defteam", "season"], suffix="_e")
    print(f"   {name:<28} room (the defense-season's true spread) {100 * room:4.1f}%; the raw hindsight rate removes {100 * (1 - eo / e0):5.1f}%; "
          f"last 8 removes {100 * (1 - e8 / e0):5.1f}% ({100 * (1 - e8 / e0) / room:.0f}% of the room); split-half r {r(j['v'], j['v_e']):.2f} ({j.height} team-seasons)")


tg = tg.with_columns(stuff_s=c("stuff") * c("n_run"), ybc_s=c("ybc") * c("car"))
ceiling("pressure rate", "pres_s", "n", 400)
ceiling("sack rate", "sack_s", "n", 400)
ceiling("stuff rate", "stuff_s", "n_run", 200)
ceiling("yards before contact (2018+)", "ybc_s", "car", 200)

# ---------------------------------------------------------------- team-season table and pairs


def season_pairs(ts, cols):
    nx = ts.select("defteam", c("season") - 1, *[c(k).alias(k + "_n") for k in cols])
    return ts.join(nx, on=["defteam", "season"]).sort("defteam", "season")


print("\n== H151: pressure on non-blitz dropbacks (under 5 rushers) against blitzes (5 or more) ==")
db = d.filter(c("blitz").is_not_null()).sort("game_id", "play_id")
ts = db.group_by("defteam", "season").agg(
    nb=c("pres").filter(c("blitz") == 0).mean(), bz=c("pres").filter(c("blitz") == 1).mean(),
    n_nb=(c("blitz") == 0).sum(), n_bz=(c("blitz") == 1).sum(), plain=c("pres").mean(), bshare=c("blitz").mean(),
)
print(f"   per team-season: {ts['n_nb'].mean():.0f} non-blitz and {ts['n_bz'].mean():.0f} blitz dropbacks on average; pressure {ts['nb'].mean():.3f} against {ts['bz'].mean():.3f}")
sp = season_pairs(ts, ["nb", "bz", "plain", "bshare"])
x = {k: sp[k].to_numpy() for k in sp.columns if k not in ("defteam",)}
print(f"   season to season ({sp.height} pairs): non-blitz r {r(x['nb'], x['nb_n']):.3f}, blitz r {r(x['bz'], x['bz_n']):.3f}, plain r {r(x['plain'], x['plain_n']):.3f}; blitz share r {r(x['bshare'], x['bshare_n']):.3f}")
print(f"   H151 as drawn, non-blitz r minus blitz r: {fmt(r(x['nb'], x['nb_n']) - r(x['bz'], x['bz_n']), boot_rdiff(x['nb'], x['nb_n'], x['bz'], x['bz_n']))}")

# equal samples: each team-season's non-blitz dropbacks cut to its blitz count, 20 draws
g = rng()
dbn = db.select("defteam", "season", "blitz", "pres").with_columns(u=pl.Series(g.random(db.height)))
draws = []
for k in range(20):
    dbn = dbn.with_columns(u=pl.Series(g.random(dbn.height)))
    sub = dbn.filter(c("blitz") == 0).with_columns(rk=c("u").rank().over("defteam", "season")).join(
        ts.select("defteam", "season", "n_bz"), on=["defteam", "season"]).filter(c("rk") <= c("n_bz"))
    e = sub.group_by("defteam", "season").agg(nbe=c("pres").mean())
    e = season_pairs(e, ["nbe"]).join(sp.select("defteam", "season", "bz", "bz_n"), on=["defteam", "season"])
    draws.append((r(e["nbe"], e["nbe_n"]), e))
req = float(np.mean([a for a, _ in draws]))
e = draws[0][1]
print(f"   equal samples (non-blitz cut to the blitz count, mean of 20 draws): non-blitz r {req:.3f} (draws {min(a for a, _ in draws):.3f} to {max(a for a, _ in draws):.3f}); "
      f"difference from blitz r, first draw: {fmt(r(e['nbe'], e['nbe_n']) - r(e['bz'], e['bz_n']), boot_rdiff(e['nbe'].to_numpy(), e['nbe_n'].to_numpy(), e['bz'].to_numpy(), e['bz_n'].to_numpy()))}")
h = db.group_by("defteam", "season", odd=c("week") % 2 == 1).agg(nb=c("pres").filter(c("blitz") == 0).mean(), bz=c("pres").filter(c("blitz") == 1).mean())
j = h.filter(c("odd")).join(h.filter(~c("odd")), on=["defteam", "season"], suffix="_e").drop_nulls()
print(f"   split halves within a season (odd and even weeks): non-blitz r {r(j['nb'], j['nb_e']):.3f}, blitz r {r(j['bz'], j['bz_e']):.3f}")
print(f"   pays: the two rates apart against plain pressure rate, on next season's plain rate: {gain(sp, 'plain_n', ['nb', 'bz', 'bshare'], ['plain'])}")

print("\n== H153: who owns the sack (offense team-season = QB and line together, against the defense team-season) ==")
print("   per dropback, over the league's rate by season x down x distance x shotgun; an additive offense + defense fit on odd weeks and on even weeks;")
print("   each side's true spread = the covariance of its odd-week and even-week effects across team-seasons")
d = d.with_columns(
    pres_r=c("pres") - c("pres").mean().over("season", "down", "dist", "shotgun"),
    sack_r=c("sack") - c("sack").mean().over("season", "down", "dist", "shotgun"),
)


def additive(rows, y):
    o = rows.select("posteam", "season").unique().with_columns(O=pl.lit(0.0))
    dd = rows.select("defteam", "season").unique().with_columns(D=pl.lit(0.0))
    x = rows.select("posteam", "defteam", "season", y)
    for _ in range(25):
        x2 = x.join(dd, on=["defteam", "season"])
        o = x2.group_by("posteam", "season").agg(O=(c(y) - c("D")).mean())
        x2 = x.join(o, on=["posteam", "season"])
        dd = x2.group_by("defteam", "season").agg(D=(c(y) - c("O")).mean())
    return o.rename({"posteam": "team"}), dd.rename({"defteam": "team"})


def owners(y):
    odd = d.filter(c("week") % 2 == 1)
    ev = d.filter(c("week") % 2 == 0)
    o1, d1 = additive(odd, y)
    o2, d2 = additive(ev, y)
    t = o1.join(o2, on=["team", "season"], suffix="2").join(d1, on=["team", "season"]).join(d2, on=["team", "season"], suffix="2").sort("team", "season")
    O1, O2, D1, D2 = (t[k].to_numpy() for k in ("O", "O2", "D", "D2"))

    def share(i):
        co, cd = np.cov(O1[i], O2[i])[0, 1], np.cov(D1[i], D2[i])[0, 1]
        return co, cd, co / (co + cd)

    co, cd, sh = share(np.arange(len(O1)))
    g, n = rng(), len(O1)
    bs = [share(g.integers(0, n, n)) for _ in range(B)]
    diff = [a - b for a, b, _ in bs]
    sh_b = [s for _, _, s in bs]
    print(f"   {y[:-2]:<6} true spread (sd): offense {np.sqrt(max(co, 0)):.4f}, defense {np.sqrt(max(cd, 0)):.4f}; offense's share of the two {fmt(sh, sh_b, 2)}; "
          f"offense minus defense variance {fmt(co - cd, diff, 6)} ({len(O1)} team-seasons)")


owners("sack_r")
owners("pres_r")

print("\n== H154: sacks per pressure, per player (PFR's weekly defense, 2018 on; player-seasons with 20+ pressures) ==")
ps = pfr.filter(c("season") >= 2018).group_by("gsis_id", "season").agg(
    pr=c("pfr_def_def_pressures").sum(), sk=c("pfr_def_def_sacks").sum()
).filter(c("pr") >= 20).with_columns(ratio=c("sk") / c("pr"))
lg = float(ps["sk"].sum() / ps["pr"].sum())
pp = ps.join(ps.select("gsis_id", c("season") - 1, pr_n=c("pr"), sk_n=c("sk"), ratio_n=c("ratio")), on=["gsis_id", "season"]).sort("gsis_id", "season")
hi = pp.filter(c("ratio") > 0.20)
lo_ = pp.filter(c("ratio") <= 0.20)
print(f"   {ps.height} player-seasons; league sacks per pressure {lg:.3f}; {pp.height} pairs with 20+ both seasons, {hi.height} above 0.20 ({hi.height / pp.height:.0%})")


def slope(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(np.cov(x, y)[0, 1] / np.var(x, ddof=1))


def boot_slope(t):
    x, y = t["ratio"].to_numpy(), t["ratio_n"].to_numpy()
    g, n = rng(), len(x)
    return slope(x, y), [slope(x[i], y[i]) for i in (g.integers(0, n, n) for _ in range(B))]


s_all, b_all = boot_slope(pp)
s_hi, b_hi = boot_slope(hi)
s_lo, b_lo = boot_slope(lo_)
keep = float((hi["ratio_n"].mean() - lg) / (hi["ratio"].mean() - lg))
print(f"   season-to-season slope: all {fmt(s_all, b_all)}, above 0.20 {fmt(s_hi, b_hi)}, at or below 0.20 {fmt(s_lo, b_lo)}; r all {r(pp['ratio'], pp['ratio_n']):.3f}")
print(f"   above 0.20: mean {hi['ratio'].mean():.3f} -> next season {hi['ratio_n'].mean():.3f}; they keep {keep:.0%} of their excess over the league")
print(f"   above minus below slope: {fmt(s_hi - s_lo, [a - b for a, b in zip(b_hi, b_lo, strict=True)])}")
# outside the pass rule: 0.20 sits below PFR's league ratio, so the same split at the league ratio and at the top quarter
for cut, nm in ((lg, "the league ratio"), (float(ps["ratio"].quantile(0.75)), "the top quarter")):
    a_, b_ = pp.filter(c("ratio") > cut), pp.filter(c("ratio") <= cut)
    sa, ba = boot_slope(a_)
    sb2, bb = boot_slope(b_)
    print(f"   (outside the rule) split at {nm} ({cut:.3f}): slope above {fmt(sa, ba)} ({a_.height} pairs), at or below {fmt(sb2, bb)} ({b_.height})")
# pays: next season's sacks = next season's pressures x the forecast ratio
pp = pp.with_columns(plain=c("pr_n") * c("ratio"), capped=c("pr_n") * pl.min_horizontal(c("ratio"), pl.lit(0.20)), lg=c("pr_n") * lg)
Y, P, C, L = (pp[k].to_numpy() for k in ("sk_n", "plain", "capped", "lg"))
_, shr = loso(pp.with_columns(rx=c("ratio")), "ratio_n", ["rx"])
S = pp["pr_n"].to_numpy() * shr


def g2(a, b):
    ea, eb = (Y - a) ** 2, (Y - b) ** 2
    gg, n = rng(), len(Y)
    bs = [1 - ea[i].sum() / eb[i].sum() for i in (gg.integers(0, n, n) for _ in range(B))]
    lo, hi_ = iv(bs)
    return f"{100 * (1 - ea.sum() / eb.sum()):+.2f}% (90% {100 * lo:+.2f}% to {100 * hi_:+.2f}%)"


print(f"   pays (next season's sacks from his next-season pressures x the ratio): capped at 0.20 against the plain ratio {g2(C, P)}; "
      f"for reference, the league ratio against plain {g2(L, P)}, a fitted pull to the league (season left out) against plain {g2(S, P)}")

print("\n== H155: fast pressures counted as non-pressures (throws faster than the season's 10th percentile of time to throw) ==")
th = d.filter((c("sack") == 0) & c("time_to_throw").is_not_null())
th = th.with_columns(q10=c("time_to_throw").quantile(0.10).over("season"))
th = th.with_columns(fast=(c("time_to_throw") < c("q10")).cast(pl.Float64))
fp = th.filter(c("fast") == 1)
print(f"   10th percentile {th['q10'].mean():.2f} s; the fast throws' pressure rate {fp['pres'].mean():.3f} against {th.filter(c('fast') == 0)['pres'].mean():.3f} on the rest; "
      f"fast pressures are {fp['pres'].sum() / d['pres'].sum():.1%} of all pressures (sacks included)")
d = d.join(th.select("game_id", "play_id", "fast", "time_to_throw").rename({"time_to_throw": "ttt2"}), on=["game_id", "play_id"], how="left")
d = d.with_columns(pres_t=pl.when(c("fast") == 1).then(0.0).otherwise(c("pres")))
ts = d.group_by("defteam", "season").agg(plain=c("pres").mean(), trim=c("pres_t").mean(), sk=c("sack").mean(),
                                          thr=c("pres").filter(c("sack") == 0).mean())
sp = season_pairs(ts, ["plain", "trim", "sk", "thr"])
x = {k: sp[k].to_numpy() for k in ("plain", "plain_n", "trim", "trim_n")}
print(f"   season to season: trimmed r {r(x['trim'], x['trim_n']):.3f}, plain r {r(x['plain'], x['plain_n']):.3f}; trimmed minus plain {fmt(r(x['trim'], x['trim_n']) - r(x['plain'], x['plain_n']), boot_rdiff(x['trim'], x['trim_n'], x['plain'], x['plain_n']))}")
h = d.group_by("defteam", "season", odd=c("week") % 2 == 1).agg(plain=c("pres").mean(), trim=c("pres_t").mean())
j = h.filter(c("odd")).join(h.filter(~c("odd")), on=["defteam", "season"], suffix="_e")
print(f"   split halves: trimmed r {r(j['trim'], j['trim_e']):.3f}, plain r {r(j['plain'], j['plain_e']):.3f}")
print(f"   pays: the trimmed rate against the plain rate, on next season's plain rate: {gain(sp, 'plain_n', ['trim'], ['plain'])}")

print("\n== H156: pressure rate on throws, binned by time to throw (the season's quartiles) ==")
th = th.with_columns(bin=pl.when(c("time_to_throw") < c("time_to_throw").quantile(0.25).over("season")).then(0)
                     .when(c("time_to_throw") < c("time_to_throw").quantile(0.50).over("season")).then(1)
                     .when(c("time_to_throw") < c("time_to_throw").quantile(0.75).over("season")).then(2).otherwise(3))
print("   league pressure rate on throws by bin: " + ", ".join(f"bin {b} {v:.3f}" for b, v in th.group_by("bin").agg(c("pres").mean()).sort("bin").rows()))
tb = th.group_by("defteam", "season").agg(*[c("pres").filter(c("bin") == b).mean().alias(f"b{b}") for b in range(4)])
tb = tb.with_columns(adj=(c("b0") + c("b1") + c("b2") + c("b3")) / 4)
ts2 = ts.join(tb, on=["defteam", "season"])
cols = ["plain", "thr", "sk", "adj", "b0", "b1", "b2", "b3"]
sp = season_pairs(ts2, cols)
print("   season to season r: " + ", ".join(f"{k} {r(sp[k], sp[k + '_n']):.3f}" for k in cols)
      + "   (thr = plain pressure rate on throws; adj = the four bins averaged, i.e. the rate at the league's time mix)")
print(f"   binned (adj) minus plain-on-throws r: {fmt(r(sp['adj'], sp['adj_n']) - r(sp['thr'], sp['thr_n']), boot_rdiff(sp['adj'].to_numpy(), sp['adj_n'].to_numpy(), sp['thr'].to_numpy(), sp['thr_n'].to_numpy()))}")
print(f"   binned (adj) minus plain (all dropbacks) r: {fmt(r(sp['adj'], sp['adj_n']) - r(sp['plain'], sp['plain_n']), boot_rdiff(sp['adj'].to_numpy(), sp['adj_n'].to_numpy(), sp['plain'].to_numpy(), sp['plain_n'].to_numpy()))}")
print(f"   predictive, on next season's plain pressure rate: the four bins + sack rate against plain {gain(sp, 'plain_n', ['b0', 'b1', 'b2', 'b3', 'sk'], ['plain'])}; "
      f"adj + sack rate against plain {gain(sp, 'plain_n', ['adj', 'sk'], ['plain'])}; adj + sack rate against plain-on-throws + sack rate {gain(sp, 'plain_n', ['adj', 'sk'], ['thr', 'sk'])}")
print(f"   ({sp.height} team-season pairs)")
