"""N17, VOE's revisions: I486 (roles as the credit group), I460 (age-adjusted values), I484 (the unit
term, windows pooled), I487 (coverage of the 80% ranges), I510a (the lineman-absence column).
Odds and pass rules: N17_bets.md. Against the shipped sums (decision 0076); nothing is re-pinned.

Run from pcf/: <venv python> projects/retro/batches/n17_voe.py
"""

# ruff: noqa: E501

from __future__ import annotations

import sys
import time
import warnings
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import n8b_lib as NL  # noqa: E402
from n17_common import (  # noqa: E402
    LAST,
    Out,
    by_season_diff,
    data_dir,
    harness,
    read_to_last,
    seasons_txt,
    versus_txt,
)

from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import ladder as L  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402
from pcf.experts.voe.run import FLOOR, fmt, main_team  # noqa: E402
from pcf.validation import owners  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
VOE_RUN = "1ac8bb36ae324e7fb24a2ab84b54a9e6"
ROLE_RUN = "696a3f0b827f48549dfc9e3393655df1"
OFF, DEF = ["qb", "back", "receiver"], ["rush", "run_d"]
COLS = {"offense": OFF, "defense": DEF}
out = Out("n17_voe")
t0 = time.time()

d = D.load()
p = read_to_last(D.cache_dir() / "outcomes.parquet")
inp = L.Inputs(p, d["on_field"])
ship = L.ship_vals(inp)
SHIP_V = {k: ship[k] for k in OFF + DEF}


def sums(vals: dict) -> pl.DataFrame:
    return rct.sums_of(inp.on, vals)


S = sums(SHIP_V)


def gains(s: pl.DataFrame, cols: dict, sides=("offense", "defense")):
    test = {k: rct.gain(inp.tr, s, k, cols[k]) for k in sides}
    early = {k: rct.gain(inp.tr, s, k, cols[k], seasons=rct.EARLIER, others=True) for k in sides}
    return test, early


base, base_e = gains(S, COLS)
out("== the shipped sums (reproduced)")
for k in base:
    out(f"  {k}: {fmt(base[k])}; earlier seasons {fmt(base_e[k])}")


def report(name: str, new: dict, new_e: dict, sides):
    res = {}
    for k in sides:
        txt, dd, lo, hi = versus_txt(rct, new[k], base[k])
        etxt, _, _, ehi = versus_txt(rct, new_e[k], base_e[k])
        by = by_season_diff(new[k], base[k])
        out(f"  {name}, {k}: {fmt(new[k])}; over shipped {txt}; harness no_noise: {harness(new[k], base[k])}; earlier seasons over shipped {etxt}{' REVERSES' if ehi < 0 else ''}")
        out(f"      per season, points over shipped: {seasons_txt(by)}")
        out.season(f"{name}|{k}", by)
        res[k] = (dd, lo, hi, ehi < 0)
    return res


# ================================================================ I486
out("\n== I486: defense's jobs over the player's role's rate")
roles = read_to_last(data_dir() / "outputs" / "roles-archetypes" / ROLE_RUN / "history.parquet")
roles = roles.filter(c("side") == "defense").sort("snaps", descending=True).unique(["gsis_id", "season"], keep="first")
for level in ("role", "coarse"):
    info = inp.info.join(roles.select("gsis_id", "season", r=c(level)), on=["gsis_id", "season"], how="left")
    dsnaps = info.filter(c("side") == "defense")
    share = 1 - dsnaps.filter(c("r").is_null())["n"].sum() / dsnaps["n"].sum()
    info = info.with_columns(group=pl.coalesce("r", "group")).drop("r")
    tabs = V.job_tables(p, inp.on, info, near=False, by_group=True)
    vals = {j: V.value(tabs[j], V.K[j], False).select("gsis_id", "season", "v") for j in DEF}
    new, new_e = gains(sums({**SHIP_V, **vals}), COLS, ("defense",))
    out(f" [{level}] role row for {share:.1%} of defensive snaps")
    r = report(f"I486 {level}", new, new_e, ("defense",))
    if level == "role":
        dd, lo, hi, rev = r["defense"]
        out(f"  VERDICT I486: {'passes' if dd >= 0.01 and lo > 0 and not rev else 'does not pass'}")
    team = main_team(inp.on)
    for j in DEF:
        for lab, tb in (("position group", inp.raw[(False, True)][j]), (level, tabs[j])):
            x = tb.filter(c("n") >= FLOOR[j]).with_columns(rate=c("x") / c("n")).join(team, on=["gsis_id", "season"])
            nx = x.select("gsis_id", season=c("season") - 1, rate_n="rate", team_n="team")
            pr = x.join(nx, on=["gsis_id", "season"]).select(pid="gsis_id", season="season", rate="rate", rate_n="rate_n", moved=c("team") != c("team_n"))
            k = owners.kept(pr, "rate", seed=0, draws=300)
            out(f"      {j} over {lab}: repeat {k['repeat']:.2f}, movers keep {100 * k['share_kept']:.0f}% ({k['movers']} movers)")

# ================================================================ I460
out(f"\n== I460: job values moved by age ({time.time() - t0:.0f}s)")
born = pl.scan_parquet(data_dir() / "raw" / "nflverse" / "players" / "*.parquet").select("gsis_id", "birth_date").collect()
born = born.drop_nulls().unique("gsis_id").with_columns(born=c("birth_date").cast(pl.String).str.to_date(strict=False)).select("gsis_id", "born")


def with_age(t: pl.DataFrame) -> pl.DataFrame:
    """age on 1 September of `season`."""
    return t.join(born, on="gsis_id", how="left").with_columns(
        age=(pl.date(c("season"), 9, 1) - c("born")).dt.total_days() / 365.25).drop("born")


aged = {}
for j in OFF + DEF:
    raw = inp.raw[(False, False) if j in OFF else (False, True)][j]
    v = SHIP_V[j]
    nxt = raw.filter(c("n") > 0).select("gsis_id", season=c("season") - 1, y=c("x") / c("n"), w=c("n"))
    pairs = with_age(v.join(nxt, on=["gsis_id", "season"]).with_columns(season=c("season") + 1)).drop_nulls("age")
    parts, notes = [], []
    for s in range(2016, LAST):  # a value of season s serves target t = s + 1
        t = s + 1
        row = with_age(v.filter(c("season") == s).with_columns(season=c("season") + 1))
        tr = pairs.filter(c("season") < t)  # target seasons already finished
        adj = np.zeros(row.height)
        if tr.height >= 100:
            z = (tr["age"].to_numpy() - 26) / 4
            X = np.column_stack([np.ones(tr.height), tr["v"].to_numpy(), z, z * z])
            w = np.sqrt(tr["w"].to_numpy())
            b = np.linalg.lstsq(X * w[:, None], tr["y"].to_numpy() * w, rcond=None)[0]
            centre = np.average(b[2] * z + b[3] * z * z, weights=tr["w"].to_numpy())
            za = (row["age"].fill_null(np.nan).to_numpy() - 26) / 4
            term = (b[2] * za + b[3] * za * za - centre) / max(b[1], 0.3)
            adj = np.nan_to_num(term)
            if t in (2019, 2024):
                peak = {a: (b[2] * (a - 26) / 4 + b[3] * ((a - 26) / 4) ** 2 - centre) for a in (23, 27, 32)}
                notes.append(f"{t}: slope {b[1]:.2f}; age term at 23/27/32: " + "/".join(f"{peak[a]:+.4f}" for a in (23, 27, 32)) + f" (value sd {row['v'].std():.4f})")
        parts.append(row.with_columns(v=c("v") + pl.Series(adj)).select("gsis_id", season=c("season") - 1, v="v"))
    aged[j] = pl.concat(parts)
    out(f"  {j}: " + "; ".join(notes))
new, new_e = gains(sums(aged), COLS)
r = report("I460", new, new_e, ("offense", "defense"))
m_new, m_base = rct.combined(new["offense"], new["defense"]), rct.combined(base["offense"], base["defense"])


def combined_diff(a: dict, b: dict, seed: int = 0, draws: int = 1000):
    """(a - b) of the two sides' mean gain, teams resampled jointly, in points."""
    rng = np.random.default_rng(seed)
    teams = np.unique(a["offense"].teams)
    idx = {k: {t: np.flatnonzero(a[k].teams == t) for t in teams} for k in a}
    vals = []
    for _ in range(draws):
        pick = teams[rng.integers(0, len(teams), len(teams))]
        tot = 0.0
        for k in a:
            q = np.concatenate([idx[k][t] for t in pick])
            tot += (b[k].se1[q].sum() - a[k].se1[q].sum()) / a[k].se0[q].sum()
        vals.append(tot / 2)
    point = sum((b[k].se1.sum() - a[k].se1.sum()) / a[k].se0.sum() for k in a) / 2
    lo, hi = np.percentile(vals, [5, 95])
    return float(point), float(lo), float(hi)


pt, lo, hi = combined_diff(new, base)
out(f"  both sides together over shipped: {100 * pt:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f})")
out(f"  VERDICT I460: {'passes' if pt >= 0.005 and lo > 0 and not (r['offense'][3] or r['defense'][3]) else 'does not pass'}")

# ================================================================ I484
out(f"\n== I484: the unit term on both windows pooled ({time.time() - t0:.0f}s)")
su = sums({**SHIP_V, "pm": inp.pm.select("gsis_id", "season", v="pm")})
POOL = tuple(range(2018, 2025))
g_u = rct.gain(inp.tr, su, "offense", [*OFF, "pm"], seasons=POOL)
g_0 = rct.gain(inp.tr, su, "offense", OFF, seasons=POOL)
txt, dd, lo, hi = versus_txt(rct, g_u, g_0)
out(f"  walk-forward 2018-2024: without {fmt(g_0)}; with {fmt(g_u)}; the term adds {txt}; harness: {harness(g_u, g_0)}")
by = by_season_diff(g_u, g_0)
out(f"      per season: {seasons_txt(by)}")
out.season("I484|walk 2018-2024", by)
out(f"  VERDICT I484: {'passes' if lo > 0 else 'does not pass'}")


def join_windows(a, b):
    return rct.summarize(*(np.concatenate([getattr(a, k), getattr(b, k)]) for k in ("se0", "se1", "teams", "seasons")))


ju = join_windows(rct.gain(inp.tr, su, "offense", [*OFF, "pm"]), rct.gain(inp.tr, su, "offense", [*OFF, "pm"], seasons=rct.EARLIER, others=True))
j0 = join_windows(rct.gain(inp.tr, su, "offense", OFF), rct.gain(inp.tr, su, "offense", OFF, seasons=rct.EARLIER, others=True))
out(f"  reading, the published windows joined (2017-2024): the term adds {versus_txt(rct, ju, j0)[0]}")

# ================================================================ I487
out(f"\n== I487: do the 80% ranges hold next season's own rate? ({time.time() - t0:.0f}s)")
hist = read_to_last(data_dir() / "outputs" / "voe" / VOE_RUN / "history.parquet")
ppu = V.points_per_unit(inp.p)
tot_in = tot_n = 0
for j in OFF + DEF:
    raw = inp.raw[(False, False) if j in OFF else (False, True)][j]
    nxt = raw.filter(c("n") >= FLOOR[j]).select("gsis_id", season=(c("season") - 1).cast(pl.Int32), rate=c("x") / c("n"), n1="n")
    h = hist.filter(c("job") == j).join(nxt, on=["gsis_id", "season"])
    if j in DEF:
        h = h.join(ppu[j].with_columns(c("season").cast(pl.Int32)), on="season").with_columns(rate=-c("pts") * c("rate"))
    inside = ((h["rate"] >= h["q10"]) & (h["rate"] <= h["q90"])).to_numpy()
    width = (h["q90"] - h["q10"]).mean()
    spread = np.quantile((h["rate"] - h["points"]).to_numpy(), [0.1, 0.9])
    tot_in, tot_n = tot_in + inside.sum(), tot_n + len(inside)
    by = {int(s): float(100 * inside[h["season"].to_numpy() == s].mean()) for s in sorted(h["season"].unique().to_list())}
    out(f"  {j}: {inside.mean():.1%} inside ({len(inside)} player-pairs); below {float((h['rate'] < h['q10']).mean()):.1%}, above {float((h['rate'] > h['q90']).mean()):.1%}; mean width {width:.4f} against the misses' own q10-q90 width {spread[1] - spread[0]:.4f}")
    out.season(f"I487 coverage|{j}", by)
cover = tot_in / tot_n
out(f"  pooled over the five shipped jobs: {cover:.1%}")
out(f"  VERDICT I487: {'holds (85%+)' if cover >= 0.85 else 'does not hold (under 85%)'}")

# ================================================================ I510a
out(f"\n== I510a: the lineman-absence term in offense's sums ({time.time() - t0:.0f}s)")
f, _, _ = NL.build("offense")
miss = f.group_by("team", "season").agg(a=c("xs").mean())
slopes = {}
for s in range(2017, LAST + 1):
    beta = NL.wfit(f.filter(c("season") < s), ["xs", "xb"], nboot=1)[0]
    slopes[s] = float(100 * beta[0])
out("  I81's slope fit on earlier seasons (points of pressure rate a missing starter): " + ", ".join(f"{s} {v:+.2f}" for s, v in slopes.items()))
walk_col = miss.filter(c("season") >= 2017).with_columns(abs=c("a") * c("season").replace_strict(slopes, default=0.0, return_dtype=pl.Float64))
fixed_col = miss.with_columns(abs=0.49 * c("a"))
for lab, col in (("slope from earlier seasons (primary)", walk_col), ("fixed 0.49", fixed_col)):
    ab = col.select("team", c("season").cast(pl.Int32), side=pl.lit("offense"), abs="abs")
    Sx = S.with_columns(c("season").cast(pl.Int32)).join(ab, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
    new, new_e = gains(Sx, {"offense": [*OFF, "abs"], "defense": DEF}, ("offense",))
    r = report(f"I510a {lab}", new, new_e, ("offense",))
    nulls = []
    for sd in range(20):
        sh = ab.with_columns(abs=c("abs").shuffle(seed=sd).over("season"))
        Sn = S.with_columns(c("season").cast(pl.Int32)).join(sh, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
        nulls.append(100 * rct.versus(rct.gain(inp.tr, Sn, "offense", [*OFF, "abs"]), base["offense"])[0])
    dd, lo, hi, rev = r["offense"]
    out(f"      20 shuffled copies: mean {np.mean(nulls):+.2f}, best {max(nulls):+.2f}")
    if "primary" in lab:
        out(f"  VERDICT I510a: {'passes' if lo > 0 and 100 * dd > max(nulls) and not rev else 'does not pass'}")

# ================================================================ readings added after the results
out("\n== ADDED AFTER THE RESULTS (readings, not verdicts)")
ab = miss.select("team", c("season").cast(pl.Int32), side=pl.lit("offense"), abs="a")
Sx = S.with_columns(c("season").cast(pl.Int32)).join(ab, on=["team", "season", "side"], how="left").with_columns(c("abs").fill_null(0.0))
new, new_e = gains(Sx, {"offense": [*OFF, "abs"], "defense": DEF}, ("offense",))
report("I510a plain count of missing starters (no slope)", new, new_e, ("offense",))
for j in OFF:
    new, new_e = gains(sums({**SHIP_V, j: aged[j]}), COLS, ("offense",))
    report(f"I460 only {j} age-adjusted", new, new_e, ("offense",))
out(f"\ndone ({time.time() - t0:.0f}s)")
out.save()
