"""market, first look (2026-12-08): H199 (popular teams), H200 and I679 (recency), H201 (turnovers),
H202 (VOE's lineup news), and the exploratory event study on ESPN BET's open and close (2023-2024).

Pass rules and odds: projects/market/BRIEF.md ("CEO hunches", "Methods"), commit 6e368dc, before the run.
Every target is the margin beyond the closing spread; the second outcome is the margin beyond Elo.
Reuses D9's frames (d9_common: games, job_sums, slope) and team-strength's harness (common: hist).

Run from pcf/:  python projects/market/explore/first_look.py
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import gzip  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "retro" / "batches"))
from d9_common import OFFJ, DEFJ, SHIP, games, hist, job_sums, slope  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
RAWZ = get_config().zone("raw")
RAW = RAWZ / "nflverse"
LAST = 2024
DRAWS = 2000
RNG = np.random.default_rng(20261208)
LINES: list[str] = []


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def f(t, d=2):
    return f"{t[0]:+.{d}f} ({t[1]:+.{d}f} to {t[2]:+.{d}f})"


def ols(y, X, clusters, names):
    """OLS with an intercept; each coefficient with a 90% interval from resampled clusters."""
    X1 = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.lstsq(X1, y, rcond=None)[0]
    u, inv = np.unique(clusters, return_inverse=True)
    groups = [np.flatnonzero(inv == k) for k in range(len(u))]
    bs = []
    for _ in range(DRAWS // 2):
        idx = np.concatenate([groups[k] for k in RNG.integers(0, len(u), len(u))])
        bs.append(np.linalg.lstsq(X1[idx], y[idx], rcond=None)[0])
    bs = np.array(bs)
    return {n: (float(b[i + 1]), *np.quantile(bs[:, i + 1], [0.05, 0.95]).tolist()) for i, n in enumerate(names)}


def mean_ci(x, clusters):
    u, inv = np.unique(clusters, return_inverse=True)
    groups = [np.flatnonzero(inv == k) for k in range(len(u))]
    bs = [x[np.concatenate([groups[k] for k in RNG.integers(0, len(u), len(u))])].mean() for _ in range(DRAWS // 2)]
    return float(x.mean()), *np.quantile(bs, [0.05, 0.95]).tolist()


# ---------------------------------------------------------------- frames
g = games(1999, LAST).filter(c("location") != "Neutral").drop_nulls("spread_line")
elo = hist("elo").filter((c("quantity") == "home_margin") & (c("game_id").str.slice(0, 4).cast(pl.Int32) <= LAST)).select("game_id", elo=c("mean"))
g = g.join(elo, on="game_id", how="left")
sch = pl.scan_parquet(sorted((RAW / "schedules").rglob("*.parquet"))[0]).filter(c("season") <= LAST).select("game_id", "weekday", "gametime").collect()
g = g.join(sch, on="game_id", how="left")
fs = [str(p) for y in range(1999, LAST + 1) for p in sorted((RAW / "pbp" / f"season={y}").glob("*.parquet"))]
pbp = pl.concat([pl.scan_parquet(p).select("game_id", "season", "season_type", "posteam", "interception", "fumble_lost") for p in fs], how="diagonal_relaxed")
to = pbp.filter((c("season") <= LAST) & (c("season_type") == "REG") & c("posteam").is_not_null()).group_by("game_id", team="posteam").agg(
    give=(c("interception").fill_null(0) + c("fumble_lost").fill_null(0)).sum()).collect()

rows = []
for me, opp, sign in (("home", "away", 1.0), ("away", "home", -1.0)):
    rows.append(g.select("game_id", "season", "week", "sw", team=c(f"{me}_team"), opponent=c(f"{opp}_team"),
                         margin=sign * c("margin"), spread=sign * c("spread_line"), elo=sign * c("elo"), weekday="weekday", gametime="gametime"))
t = pl.concat(rows).with_columns(res=c("margin") - c("spread"), res_elo=c("margin") - c("elo"))
t = t.join(to.select("game_id", "team", give="give"), on=["game_id", "team"], how="left").join(to.select("game_id", opponent="team", take="give"), on=["game_id", "opponent"], how="left")
t = t.with_columns(tom=(c("take") - c("give")).cast(pl.Float64)).sort("team", "season", "week")
t = t.with_columns(
    last_res=c("res").shift(1).over("team", "season"), last_tom=c("tom").shift(1).over("team", "season"),
    last_margin=c("margin").shift(1).over("team", "season"))  # fmt: skip
out(f"team-games 1999-2024 with a closing spread: {t.height:,} ({g.height:,} games, neutral sites out); with Elo: {t['elo'].is_not_null().sum():,}")

# ---------------------------------------------------------------- the noise ceiling
out("\n== the noise ceiling: the margin beyond the closing spread")
out(f"sd {t['res'].std():.2f} points; mean {t['res'].mean():+.3f}; home side covers {(g['margin'] > g['spread_line']).mean():.3f} (pushes {(g['margin'] == g['spread_line']).mean():.3f})")
sh = t.with_columns(half=c("week") % 2).group_by("team", "season", "half").agg(r=c("res").mean()).pivot(on="half", index=["team", "season"], values="r").drop_nulls()
out(f"a team's split-half repeat within a season (odd weeks against even): r {np.corrcoef(sh['0'], sh['1'])[0, 1]:+.3f} ({sh.height} team-seasons)")
ce = t.drop_nulls("elo")
out(f"Elo's seasons: {ce['season'].min()}-{ce['season'].max()}. Elo against the close: the margin's squared error, Elo {np.mean(ce['res_elo'].to_numpy() ** 2):.1f} against the close {np.mean(ce['res'].to_numpy() ** 2):.1f}; r(spread, Elo) {np.corrcoef(ce['spread'], ce['elo'])[0, 1]:+.3f}")

# ---------------------------------------------------------------- H199: popular teams
out("\n== H199: popular teams (top 8 by national prime-time games the season before)")
pt = t.filter(c("weekday").is_in(["Monday", "Thursday"]) | ((c("weekday") == "Sunday") & (c("gametime") >= "20:00")))
cnt = pt.group_by("team", "season").agg(n=pl.len())
cnt = cnt.with_columns(rank=c("n").rank("ordinal", descending=True).over("season")).with_columns(pop=(c("rank") <= 8).cast(pl.Float64))
nxt = cnt.select("team", season=c("season") + 1, pop="pop")
h = t.join(nxt, on=["team", "season"], how="left").join(nxt.select(opponent="team", season="season", pop_o="pop"), on=["opponent", "season"], how="left")
h = h.with_columns(c("pop", "pop_o").fill_null(0.0)).filter(c("season") >= 2000).with_columns(pd=c("pop") - c("pop_o"), edge=c("elo") - c("spread"))
top = cnt.filter(c("pop") == 1).group_by("team").agg(seasons=pl.len()).sort("seasons", descending=True)
out("most often popular (seasons in the top 8, as a stand-in): " + ", ".join(f"{a} {b}" for a, b in top.head(12).rows()))
mix = h.filter(c("pd") == 1)
out(f"games popular against unpopular: {mix.height}; the popular side's margin beyond the spread {f(mean_ci(mix['res'].to_numpy(), mix['game_id'].to_numpy()))}; covers {(mix.filter(c('res') != 0)['res'] > 0).mean():.3f}")
hh = h.drop_nulls("elo")
b = ols(hh["res"].to_numpy(), np.column_stack([hh["pd"].to_numpy(), hh["edge"].to_numpy()]), hh["game_id"].to_numpy(), ["popular", "elo_edge"])
out(f"with Elo's edge on the spread held fixed: popular {f(b['popular'])} points (PASS RULE: below 0, interval below 0; Claude 25%, about -0.4)")
b2 = ols(hh["res_elo"].to_numpy(), hh["pd"].to_numpy()[:, None], hh["game_id"].to_numpy(), ["popular"])
out(f"second outcome, the margin beyond Elo: popular {f(b2['popular'])}")
for lo, hi in ((2016, 2019), (2020, 2024)):
    s_ = hh.filter(c("season").is_between(lo, hi))
    bb = ols(s_["res"].to_numpy(), np.column_stack([s_["pd"].to_numpy(), s_["edge"].to_numpy()]), s_["game_id"].to_numpy(), ["popular", "e"])
    out(f"  {lo}-{hi}: popular {f(bb['popular'])}")

# ---------------------------------------------------------------- H200 and I679: recency
out("\n== H200 and I679: the last game's margin beyond the spread, and the next")
r = t.drop_nulls("last_res")
a = ols(r["res"].to_numpy(), r["last_res"].to_numpy()[:, None], r["game_id"].to_numpy(), ["last"])
out(f"I679 (every game, {r.height:,} team-games): next margin beyond the spread per point of the last {f(a['last'], 4)} (Claude 25% below 0; about -0.03)")
big = r.filter(c("last_res").abs() >= 14)
a = ols(big["res"].to_numpy(), big["last_res"].to_numpy()[:, None], big["game_id"].to_numpy(), ["last"])
side = big.with_columns(s=pl.when(c("last_res") > 0).then(-c("res")).otherwise(c("res")))  # positive = swings back
out(f"H200 (after a 14+ point miss either way, {big.height:,} team-games): slope {f(a['last'], 4)}; the swing back, in points {f(mean_ci(side['s'].to_numpy(), side['game_id'].to_numpy()))} (PASS RULE: slope below 0, interval below 0; Claude 25%, about 0.5)")
for lab, s_ in (("after a big cover", big.filter(c("last_res") >= 14)), ("after a big miss", big.filter(c("last_res") <= -14))):
    out(f"  {lab} ({s_.height}): next margin beyond the spread {f(mean_ci(s_['res'].to_numpy(), s_['game_id'].to_numpy()))}; covers {(s_.filter(c('res') != 0)['res'] > 0).mean():.3f}")
be = big.drop_nulls("res_elo")
a = ols(be["res_elo"].to_numpy(), be["last_res"].to_numpy()[:, None], be["game_id"].to_numpy(), ["last"])
out(f"second outcome, the margin beyond Elo after a 14+ point miss: slope {f(a['last'], 4)}")
out("the Elo part: after a big cover, next margin beyond Elo, split by the big game's turnover margin")
for lab, s_ in (("won the turnovers by 2+", be.filter((c("last_res") >= 14) & (c("last_tom") >= 2))), ("didn't", be.filter((c("last_res") >= 14) & (c("last_tom") < 2)))):
    out(f"  {lab} ({s_.height}): margin beyond Elo {f(mean_ci(s_['res_elo'].to_numpy(), s_['game_id'].to_numpy()))}; beyond the spread {f(mean_ci(s_['res'].to_numpy(), s_['game_id'].to_numpy()))}")

# ---------------------------------------------------------------- H201: turnovers
out("\n== H201: the last game's turnover margin (takeaways less giveaways) and the next margin beyond the spread")
r = t.drop_nulls(["last_res", "last_tom"])
a = ols(r["res"].to_numpy(), np.column_stack([r["last_tom"].to_numpy(), r["last_res"].to_numpy()]), r["game_id"].to_numpy(), ["tom", "last_res"])
out(f"{r.height:,} team-games: per turnover of margin {f(a['tom'], 3)} points, with the last result held fixed (PASS RULE: below 0, interval below 0; Claude 35%)")
a0 = ols(r["res"].to_numpy(), r["last_tom"].to_numpy()[:, None], r["game_id"].to_numpy(), ["tom"])
out(f"  alone: {f(a0['tom'], 3)}")
p3 = r.filter(c("last_tom") >= 3)
m3 = r.filter(c("last_tom") <= -3)
out(f"teams +3 or better last game ({p3.height}): next margin beyond the spread {f(mean_ci(p3['res'].to_numpy(), p3['game_id'].to_numpy()))}, covers {(p3.filter(c('res') != 0)['res'] > 0).mean():.3f} (Claude about -0.5)")
out(f"teams -3 or worse ({m3.height}): {f(mean_ci(m3['res'].to_numpy(), m3['game_id'].to_numpy()))}, covers {(m3.filter(c('res') != 0)['res'] > 0).mean():.3f}")
re_ = r.drop_nulls("res_elo")
a = ols(re_["res_elo"].to_numpy(), np.column_stack([re_["last_tom"].to_numpy(), re_["last_res"].to_numpy()]), re_["game_id"].to_numpy(), ["tom", "last_res"])
out(f"second outcome, the margin beyond Elo: per turnover {f(a['tom'], 3)}")
# does the line move on turnovers at all? this week's spread against last week's, per turnover
mv = t.with_columns(last_spread=c("spread").shift(1).over("team", "season")).drop_nulls(["last_spread", "last_tom", "last_res"])
a = ols((mv["spread"] - mv["last_spread"]).to_numpy(), np.column_stack([mv["last_tom"].to_numpy(), mv["last_res"].to_numpy()]), mv["game_id"].to_numpy(), ["tom", "last_res"])
out(f"the line itself: the change in a team's spread from last game to this one, per turnover of last game's margin {f(a['tom'], 3)}, per point beyond last spread {f(a['last_res'], 3)} (opponents differ, so it's rough)")
for lo, hi in ((1999, 2011), (2012, 2024)):
    s_ = r.filter(c("season").is_between(lo, hi))
    bb = ols(s_["res"].to_numpy(), np.column_stack([s_["last_tom"].to_numpy(), s_["last_res"].to_numpy()]), s_["game_id"].to_numpy(), ["tom", "l"])
    out(f"  {lo}-{hi}: per turnover {f(bb['tom'], 3)}")

# ---------------------------------------------------------------- H202: VOE's lineup news
out("\n== H202: VOE's value of the players out (Out or Doubtful), 2016-2024; game level, home side")
m = job_sums(prefix="v_")
per = m.select("game_id", "team", miss=pl.sum_horizontal(f"v_miss_{j}" for j in SHIP), miss_qb=c("v_miss_qb"),
               miss_def=pl.sum_horizontal(f"v_miss_{j}" for j in DEFJ), miss_off=pl.sum_horizontal(f"v_miss_{j}" for j in OFFJ))  # fmt: skip
gg = g.filter(c("season") >= 2016).with_columns(res=c("margin") - c("spread_line"), res_elo=c("margin") - c("elo"))
for side_ in ("home", "away"):
    gg = gg.join(per.rename({k: f"{side_[0]}_{k}" for k in per.columns if k not in ("game_id", "team")}), left_on=["game_id", f"{side_}_team"], right_on=["game_id", "team"], how="left")
gg = gg.with_columns(*[c(k).fill_null(0.0) for k in gg.columns if k[:2] in ("h_", "a_") and "miss" in k])
gg = gg.with_columns(x=c("a_miss") - c("h_miss"), xq=c("a_miss_qb") - c("h_miss_qb"))  # home's lineup edge
sdx = float(gg.filter(c("season") <= 2018)["x"].std())
fit = gg.filter(c("season") <= 2018)
pts = float(np.polyfit(fit["x"], fit["margin"], 1)[0])  # points of margin per unit of lineup edge, fit on 2016-2018 only
out(f"games {gg.height}; lineup edge sd {sdx:.4f}; its worth in margin, fit on 2016-2018: {pts:+.1f} points a unit ({pts * sdx:+.2f} a sd)")
a = slope(gg["res"].to_numpy(), gg["x"].to_numpy() / sdx, gg["sw"].to_numpy())
out(f"margin beyond the spread per sd of the home lineup edge, 2016-2024: {f(a)} (PASS RULE: above 0, interval above 0; Claude 25%)")
for lo, hi in ((2016, 2018), (2019, 2024)):
    s_ = gg.filter(c("season").is_between(lo, hi))
    out(f"  {lo}-{hi}: {f(slope(s_['res'].to_numpy(), s_['x'].to_numpy() / sdx, s_['sw'].to_numpy()))}")
a = slope(gg.drop_nulls("res_elo")["res_elo"].to_numpy(), gg.drop_nulls("res_elo")["x"].to_numpy() / sdx, gg.drop_nulls("res_elo")["sw"].to_numpy())
out(f"second outcome, beyond Elo: {f(a)}")
bigx = gg.filter((c("x") * pts).abs() >= 1.5).with_columns(s=pl.when(c("x") > 0).then(c("res")).otherwise(-c("res")))
dec = bigx.filter(c("s") != 0)
out(f"games where the lineup edge is worth 1.5+ points ({bigx.height}): the side with the edge covers {(dec['s'] > 0).mean():.3f} of {dec.height}, by {f(mean_ci(bigx['s'].to_numpy(), bigx['sw'].to_numpy()))} points (Claude about 53%)")
q = gg.filter(c("xq") != 0)
out(f"side bet, QB changes ({q.height} games with a QB's value out): per sd of the QB edge {f(slope(q['res'].to_numpy(), q['xq'].to_numpy() / float(q['xq'].std()), q['sw'].to_numpy()))} (Claude 35%)")
tm = per.join(t.select("game_id", "team", "season", "week", "res"), on=["game_id", "team"]).sort("team", "season", "week")
tm = tm.with_columns(ret=c("miss_def").shift(1).over("team", "season") - c("miss_def")).drop_nulls("ret")
rr = tm.filter(c("ret") > 0)
out(f"side bet, defenders returning ({rr.height} team-games with defensive value back): margin beyond the spread per sd returned {f(slope(rr['res'].to_numpy(), rr['ret'].to_numpy() / float(rr['ret'].std()), rr['game_id'].to_numpy()))} (Claude 10%)")

# ---------------------------------------------------------------- exploratory: ESPN BET's open and close
out("\n== exploratory: ESPN BET's opening and closing lines, 2023-2024 (discovery only; also I150)")
AB = {"LAR": "LA", "WSH": "WAS", "JAC": "JAX"}


def num(x):
    try:
        return float(str(x).replace("o", "").replace("u", "").replace("+", ""))
    except Exception:
        return None


ev = []
for y in (2023, 2024):
    for p in sorted((RAWZ / "espn_odds" / f"season={y}").glob("*.json.gz")):
        with gzip.open(p) as fh:
            d = json.load(fh)
        e = d["event"]
        if e.get("seasontype") != 2:
            continue
        for it in d["odds"].get("items", []):
            if it.get("provider", {}).get("name") != "ESPN BET":
                continue
            ho = it.get("homeTeamOdds") or {}
            so = ((ho.get("open") or {}).get("pointSpread") or {}).get("american")
            sc = ((ho.get("close") or {}).get("pointSpread") or {}).get("american")
            to_ = ((it.get("open") or {}).get("total") or {}).get("american")
            tc = ((it.get("close") or {}).get("total") or {}).get("american")
            ev.append({"season": y, "week": e["week"], "home_team": AB.get(e["home"], e["home"]), "away_team": AB.get(e["away"], e["away"]),
                       "s_open": num(so), "s_close": num(sc), "t_open": num(to_), "t_close": num(tc)})  # fmt: skip
ev = pl.DataFrame(ev).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))
res_ = games(2023, LAST).select("game_id", tot=(c("home_score") + c("away_score")).cast(pl.Float64))
ex = ev.join(gg.select("game_id", "season", "week", "home_team", "away_team", "margin", "x", "sw"), on=["season", "week", "home_team", "away_team"], how="inner").join(res_, on="game_id")
ex = ex.drop_nulls(["s_open", "s_close"]).with_columns(move=-(c("s_close") - c("s_open")), close_m=-c("s_close"))  # in home-margin points: + = toward home
ex = ex.with_columns(res_c=c("margin") - c("close_m"))
out(f"games matched with an open and a close: {ex.height}; the spread moved in {(ex['move'] != 0).mean():.2f} of them, |move| mean {ex['move'].abs().mean():.2f} points")
out(f"  does the move follow the lineup news? r(move, home lineup edge) {np.corrcoef(ex['move'], ex['x'])[0, 1]:+.3f}")
out(f"  drift: margin beyond the close per point of the move {f(slope(ex['res_c'].to_numpy(), ex['move'].to_numpy(), ex['sw'].to_numpy()), 3)} (above 0 = the line moved too little)")
et = ex.drop_nulls(["t_open", "t_close"]).with_columns(tmove=c("t_close") - c("t_open"), tres=c("tot") - c("t_close"))
out(f"  totals: {et.height} games; drift per point of the total's move {f(slope(et['tres'].to_numpy(), et['tmove'].to_numpy(), et['sw'].to_numpy()), 3)}")

(HERE / "first_look.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
