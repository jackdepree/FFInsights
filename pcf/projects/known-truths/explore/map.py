# ruff: noqa: E501, E702, E731, I001, E402
"""known-truths, the completeness map (I841) and our kills re-read (I842), 2026-12-15.
Kepler's injection-recovery: effects of known size planted in real data, run through four of our designs, counted when found.
Pass rules committed before this ran (IDEAS.md 6b6285f).
Run from pcf/:  python -u projects/known-truths/explore/map.py > projects/known-truths/explore/map.txt
"""

from pcf.core.seal import seal

seal()

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl
from scipy.stats import norm

from common import LAST, c, fr, games, out, pbp

rng = np.random.default_rng(20261218)
S = list(range(1999, LAST + 1))
REPS = 100
P = pbp(["game_id", "season", "posteam", "defteam", "play_type", "epa", "passer_player_id", "receiver_player_id", "rusher_player_id"])
P = P.filter(c("play_type").is_in(["pass", "run"])).with_columns(c("season").cast(pl.Int64), team=fr("posteam"), opp=fr("defteam"))

# real data each design runs on
tch = P.with_columns(pid=pl.coalesce("receiver_player_id", "rusher_player_id")).filter(c("pid").is_not_null())
ps = tch.group_by("pid", "season").agg(e=c("epa").mean(), n=pl.len()).filter(c("n") >= 50)
J = ps.join(ps.select("pid", season=c("season") - 1, e1="e"), on=["pid", "season"]).drop_nulls()
x_real = ((J["e"] - J["e"].mean()) / J["e"].std()).to_numpy(); y_real = ((J["e1"] - J["e1"].mean()) / J["e1"].std()).to_numpy()
seas_J = J["season"].to_numpy()
ts = P.group_by("team", "season").agg(oe=c("epa").mean()).join(P.group_by("opp", "season").agg(de=c("epa").mean()).rename({"opp": "team"}), on=["team", "season"])
TS = ts.join(ts.select("team", season=c("season") - 1, oe1="oe"), on=["team", "season"]).drop_nulls().sort("team", "season")


def r_rows(x, y):
    xm = x - x.mean(-1, keepdims=True); ym = y - y.mean(-1, keepdims=True)
    return (xm * ym).sum(-1) / np.sqrt((xm ** 2).sum(-1) * (ym ** 2).sum(-1))


def resid(y, B):
    B1 = np.c_[np.ones(len(y)), B]
    return y - B1 @ np.linalg.lstsq(B1, y, rcond=None)[0]


def first80(sizes, rates):
    for s, r in zip(sizes, rates):
        if r >= 0.8: return s
    return np.inf


maps = {}
# ---------------------------------------------------------------- D1: the season-to-season carry r
out("== I841, design 1: the carry r (a measure at s against s+1; found when its 90% interval, resampling pairs, sits above zero) ==")
SIZES1 = [0.02, 0.05, 0.08, 0.1, 0.15, 0.2, 0.3]
for n in (200, 500, 1000, len(x_real)):
    B = rng.integers(0, n, (300, n)); rates = []
    for rho in SIZES1:
        hit = 0
        for _ in range(REPS):
            i = rng.choice(len(x_real), n, replace=False)
            x = x_real[i]; z = rng.permutation(y_real)[:n]
            y = rho * x + np.sqrt(1 - rho ** 2) * z
            hit += np.percentile(r_rows(x[B], y[B]), 5) > 0
        rates.append(hit / REPS)
    s80 = first80(SIZES1, rates); fisher = np.tanh((1.645 + 0.842) / np.sqrt(n - 3))
    maps[("carry", n)] = s80
    out(f"  n {n:5d}: found " + "  ".join(f"r {s}: {r:.0%}" for s, r in zip(SIZES1, rates)) + f"   -> 80% at r {s80}; the textbook says r {fisher:.3f}")

# ---------------------------------------------------------------- D2: the gate's partial r, resampling teams (32 clusters)
out("\n== I841, design 2: the partial r beside a base, resampling teams (team-seasons 1999-2023; found when the 90% interval sits above zero) ==")
y2 = TS["oe1"].to_numpy(); base2 = TS[["oe", "de"]].to_numpy(); teams = TS["team"].to_numpy()
ry = resid(y2, base2); ry = ry / ry.std()
u, inv = np.unique(teams, return_inverse=True); cuts = [np.flatnonzero(inv == k) for k in range(len(u))]
SIZES2 = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4]
rates = []
for rho in SIZES2:
    hit = 0
    for _ in range(REPS):
        noise = resid(rng.permutation(y2), base2); noise = noise / noise.std()
        x = rho * ry + np.sqrt(1 - rho ** 2) * noise
        bs = []
        for _ in range(200):
            idx = np.concatenate([cuts[k] for k in rng.integers(0, len(u), len(u))])
            bs.append(np.corrcoef(resid(y2[idx], base2[idx]), resid(x[idx], base2[idx]))[0, 1])
        hit += np.percentile(bs, 5) > 0
    rates.append(hit / REPS)
s80 = first80(SIZES2, rates); maps[("partial", len(y2))] = s80
out(f"  n {len(y2)} team-seasons, 32 teams: found " + "  ".join(f"r {s}: {r:.0%}" for s, r in zip(SIZES2, rates)) + f"   -> 80% at r {s80}; the textbook (rows independent) says r {np.tanh(2.487 / np.sqrt(len(y2) - 3)):.3f}")

# ---------------------------------------------------------------- D3: a gain that must beat all 19 shuffled copies (the yardstick's rule)
out("\n== I841, design 3: held-out error gain that beats all 19 shuffled copies (player board: next season's EPA a touch; fit to 2016, scored 2017-2023) ==")
trm, tem = seas_J <= 2016, seas_J >= 2017
ryJ_sd = resid(y_real, x_real[:, None]).std()  # the base leaves this much; the plant is sized against it


def gain(x, y):
    Xb = np.c_[np.ones(len(y)), x_real]; Xf = np.c_[Xb, x]
    bb = np.linalg.lstsq(Xb[trm], y[trm], rcond=None)[0]; bf = np.linalg.lstsq(Xf[trm], y[trm], rcond=None)[0]
    return 1 - ((y[tem] - Xf[tem] @ bf) ** 2).sum() / ((y[tem] - Xb[tem] @ bb) ** 2).sum()


SIZES3 = [0.02, 0.03, 0.05, 0.07, 0.1, 0.15]
rates, gains = [], []
for rho in SIZES3:
    hit, gs = 0, []
    for _ in range(REPS):
        # planted into the target (injection): a fresh real-shaped column x, and y gets b * x, so the partial r is rho in every season
        x = rng.permutation(x_real)
        yp = y_real + rho / np.sqrt(1 - rho ** 2) * ryJ_sd * x
        g0 = gain(x, yp); gs.append(g0)
        hit += g0 > max(gain(rng.permutation(x), yp) for _ in range(19))
    rates.append(hit / REPS); gains.append(np.mean(gs))
i80 = next((i for i, r in enumerate(rates) if r >= 0.8), None)
maps[("copies", tem.sum())] = gains[i80] if i80 is not None else np.inf
out(f"  board {tem.sum():,} test rows: found " + "  ".join(f"r {s} (gain {g:+.2%}): {r:.0%}" for s, g, r in zip(SIZES3, gains, rates)))
out(f"  -> 80% at a gain of {maps[('copies', tem.sum())]:+.2%} of the squared error")

# ---------------------------------------------------------------- D4: the matched absence (a planted cost on backup starts)
out("\n== I841, design 4: an absence cost (margin on backup starts, beside the spread; found when the 90% interval sits below zero) ==")
G = games().filter((c("game_type") == "REG") & c("spread_line").is_not_null() & c("result").is_not_null()).with_columns(c("season").cast(pl.Int64))
tg = pl.concat([G.select("game_id", "season", team=fr("home_team"), qb="home_qb_id", sp=c("spread_line"), m=c("result").cast(pl.Float64)),
                G.select("game_id", "season", team=fr("away_team"), qb="away_qb_id", sp=-c("spread_line"), m=-c("result").cast(pl.Float64))])
reg = tg.group_by("team", "season", "qb").agg(k=pl.len()).sort("k", descending=True).group_by("team", "season").agg(regqb=c("qb").first())
tg = tg.join(reg, on=["team", "season"]).with_columns(bk=(c("qb") != c("regqb")).cast(pl.Float64))
sp4, m4, bk4 = tg["sp"].to_numpy(), tg["m"].to_numpy(), tg["bk"].to_numpy()
res4 = m4 - sp4
SIZES4 = [0.5, 1.0, 1.5, 2.0, 3.0, 4.0]
for nb_ in (300, int(bk4.sum())):
    rates = []
    for beta in SIZES4:
        hit = 0
        for _ in range(REPS):
            ib = rng.choice(np.flatnonzero(bk4 == 1), nb_, replace=False); io = rng.choice(np.flatnonzero(bk4 == 0), 3 * nb_, replace=False)
            i = np.r_[ib, io]; b = bk4[i]; y = sp4[i] + rng.permutation(res4)[: len(i)] - beta * b
            X = np.c_[np.ones(len(i)), sp4[i], b]
            est = []
            for _ in range(200):
                k = rng.integers(0, len(i), len(i)); est.append(np.linalg.lstsq(X[k], y[k], rcond=None)[0][2])
            hit += np.percentile(est, 95) < 0
        rates.append(hit / REPS)
    s80 = first80(SIZES4, rates); maps[("absence", nb_)] = s80
    out(f"  {nb_} backup starts: found " + "  ".join(f"{s} points: {r:.0%}" for s, r in zip(SIZES4, rates)) + f"   -> 80% at {s80} points")

# ---------------------------------------------------------------- I842: the kills re-read against the map
out("\n== I842: our kills re-read: could their tests see the size Claude wrote before the test? ==")
s = open(Path(__file__).parents[2] / "IDEAS.md", encoding="utf-8").read()
rows = [l for l in s[s.index("## Killed"):].split("\n") if re.match(r"\| I\d+ \|", l)]
pat = re.compile(r"Claude(?:'s)?[^|]{0,30}?(\d+)%[^|(]{0,60}?([+\-−]\d*\.?\d+)\s*(%|points|EPA|yards)?[^|(]{0,30}\(80% ")
parsed = []
for l in rows:
    m = pat.search(l)
    if m: parsed.append((l.split("|")[1].strip(), float(m.group(2).replace("−", "-")), m.group(3) or "", l))
out(f"  killed rows: {len(rows)}; with the expected middle written in the row: {len(parsed)} (the rule asked for 30)")


def power_r(rho, n, eff):
    """chance the 90% interval sits above zero at true r rho and n rows, the textbook's se widened by eff (from the map)."""
    return 1 - norm.cdf(1.645 - np.arctanh(abs(rho)) * np.sqrt(n - 3) / eff)


# the map's widening of the textbook se, by design: design 1 at its n, design 2 at its n
eff1 = np.arctanh(maps[("carry", 1000)]) / np.arctanh(np.tanh(2.487 / np.sqrt(997))) if np.isfinite(maps[("carry", 1000)]) else 1.0
eff2 = np.arctanh(maps[("partial", len(y2))]) / np.arctanh(np.tanh(2.487 / np.sqrt(len(y2) - 3))) if np.isfinite(maps[("partial", len(y2))]) else 1.0
blind = 0; scored = 0
for iid, mid, unit, l in parsed:
    nm = re.search(r"(\d[\d,]*) (?:pairs|player pairs|team-seasons|unit-seasons|changes|players)", l)
    if unit == "%":
        pw = "≥80%" if abs(mid) / 100 >= maps[("copies", tem.sum())] else "<50%"
        b_ = abs(mid) / 100 < maps[("copies", tem.sum())]; why = f"a {mid:+}% gain against the map's {maps[('copies', tem.sum())]:+.2%} (design 3, our board's size)"
    elif nm and unit == "" and abs(mid) < 1:
        n = int(nm.group(1).replace(",", "")); p_ = power_r(mid, n, max(eff1, eff2) if "partial" in l else eff1)
        pw = f"{p_:.0%}"; b_ = p_ < 0.5; why = f"r {mid:+} at n {n}"
    else:
        out(f"  {iid}: middle {mid:+} {unit}: no design or n to read it against; skipped"); continue
    scored += 1; blind += b_
    out(f"  {iid}: {why}: power {pw}{'  <- blind' if b_ else ''}")
out(f"  scored {scored}; blind (power under 50% at their own middle): {blind} ({blind / max(scored, 1):.0%})")
out(f"  I842 pass rule (of 30 sampled, 20%+ blind): {'UNCLEAR (fewer than 30 rows hold their size)' if scored < 30 else ('PASS' if blind / scored >= 0.2 else 'FAIL')}")
med = np.median([abs(m) for _, m, u, _ in parsed if u == "" and abs(m) < 1]) if parsed else np.nan
out(f"\n  I841's bet: the median r-type middle among parsed kills is {med:.3f}; design 1's 80% size at n 500 is r {maps[('carry', 500)]}, design 2's is r {maps[('partial', len(y2))]}")
out(f"  I841 pass rule (some design's 80% size bigger than the median expected size of the ideas it killed): {'PASS' if maps[('carry', 500)] > med or maps[('partial', len(y2))] > med else 'FAIL'}")
