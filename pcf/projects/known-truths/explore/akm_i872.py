# ruff: noqa: E501, E402, E731
"""known-truths' AKM look: I872, I861 point-in-time beside Elo and the line (2026-12-15). Odds and pass rule committed first (323b292).
Arrivals and departures from each team's week-1 active roster (weekly rosters, known before kickoff); players valued by the two-way model
fit on lineup plays through the season before, weighted by their snap share that season."""
import glob
import os
import sys
import types
from pathlib import Path

p = Path(__file__).with_name("akm.py")
src = p.read_text(encoding="utf-8").split('out(f"\\n== I854')[0]
sys.path.insert(0, str(p.parent))
mod = types.ModuleType("akm"); mod.__file__ = str(p); exec(compile(src, str(p), "exec"), mod.__dict__)
import numpy as np
import polars as pl

c, D, P, out, fr, boot = pl.col, mod.D, mod.P, mod.out, mod.fr, mod.boot
ELO_DIR = os.environ["PCF_DATA_DIR"] + "/outputs/elo/margin"
elo = pl.read_parquet(max(glob.glob(ELO_DIR + "/*/history.parquet"), key=os.path.getmtime)).select("game_id", "as_of", elo="mean", hr="home_rating", ar="away_rating", ho="home_offense", hd="home_defense", ao="away_offense", ad="away_defense")
gm = mod.games().filter(c("season").is_between(2018, 2024) & (c("game_type") == "REG")).select("game_id", "season", "week", "gameday", home=fr("home_team"), away=fr("away_team"), m=c("home_score") - c("away_score"), spread="spread_line", total="total_line").join(elo, on="game_id", how="left")
out(f"Elo rows joined {gm['elo'].is_not_null().sum()} of {gm.height}; Elo made before kickoff: {(gm['as_of'].cast(pl.Utf8) <= gm['gameday'].cast(pl.Utf8)).mean():.0%}")
wr = mod.season_glob("weekly_rosters", range(2018, 2025)).filter((c("game_type") == "REG") & (c("status") == "ACT")).select("season", "week", "gsis_id", team=fr("team"))
wr = wr.filter(c("week") == c("week").min().over("season"))
nets = []
for s in range(2017, 2024):
    W = D.filter(c("season") <= s); Xw, mw = mod.build(W); Rw = mod.fit(Xw, W["epa"].to_numpy(), mw, alpha=10000)
    S = D.filter(c("season") == s); ros = wr.filter(c("season") == s + 1)
    on_next = {(g_, t) for g_, t in ros.select("gsis_id", "team").iter_rows()}
    for side, pl_, tm_, sign in (("off", "o", "team", 1), ("def", "d", "opp", -1)):
        tp = dict(S.group_by(tm_).len().iter_rows())
        E = S.select(pl_, tm_).explode(pl_).group_by(pl_, tm_).agg(n=pl.len()).sort("n", descending=True).group_by(pl_).first()
        val = {q: sign * Rw[side].get(q, 0.0) * n / tp[t] for q, t, n in E.iter_rows()}
        main = {q: t for q, t, n in E.iter_rows()}
        for t in ros["team"].unique().to_list():
            arr = sum(val[q] for (q, tt) in on_next if tt == t and q in main and main[q] != t)
            dep = sum(val[q] for q, mt in main.items() if mt == t and (q, t) not in on_next)
            nets.append((t, s + 1, side, arr - dep))
    out(f"  fit through {s}, rosters of week 1, {s + 1}  {mod.tick()}")
N = pl.DataFrame(nets, schema=["team", "season", "side", "net"], orient="row").pivot(on="side", index=["team", "season"], values="net").with_columns(tot=c("off") + c("def"))
nd = {(t, s): (o, d_) for t, s, o, d_, _ in N.iter_rows()}
G = gm.with_columns(x=pl.struct("home", "away", "season").map_elements(lambda r: sum(nd.get((r["home"], r["season"]), (0, 0))) - sum(nd.get((r["away"], r["season"]), (0, 0))), return_dtype=pl.Float64)).drop_nulls(["m", "spread", "elo", "x"])


def coef(y, X, k):
    Z = np.c_[np.ones(len(y)), X]; b = np.linalg.lstsq(Z, y, rcond=None)[0]
    oth = np.delete(Z, k + 1, axis=1)
    ry = y - oth @ np.linalg.lstsq(oth, y, rcond=None)[0]; rx = Z[:, k + 1] - oth @ np.linalg.lstsq(oth, Z[:, k + 1], rcond=None)[0]
    return b[k + 1], np.corrcoef(ry, rx)[0, 1]


def read(T, ycol, xcols, k, lab, grp):
    y, X = T[ycol].to_numpy(), T.select(xcols).to_numpy()
    b, r = coef(y, X, k)
    ci = boot(len(y), lambda i: coef(y[i], X[i], k)[1], groups=grp)
    cb = boot(len(y), lambda i: coef(y[i], X[i], k)[0], groups=grp)
    out(f"  {lab} (n {len(y)}): partial r {r:+.3f} (90% {ci[0]:+.3f} to {ci[1]:+.3f}); coefficient {b:+.2f} (90% {cb[0]:+.2f} to {cb[1]:+.2f})")
    return ci


out(f"\n== Game margin, home minus away roster net beside the closing spread and Elo  {mod.tick()}")
out(f"  sd of the roster net {G['x'].std():.4f} EPA a play; corr with the spread {np.corrcoef(G['x'], G['spread'])[0, 1]:+.3f}, with Elo {np.corrcoef(G['x'], G['elo'])[0, 1]:+.3f}")
key = lambda T: (T["season"] * 100 + T["week"]).to_numpy()
E4 = G.filter(c("week") <= 4)
ci_main = read(E4, "m", ["spread", "elo", "x"], 2, "weeks 1-4, beside spread and Elo", key(E4))
read(E4, "m", ["elo", "x"], 1, "weeks 1-4, beside Elo only", key(E4))
read(G, "m", ["spread", "elo", "x"], 2, "all weeks, beside spread and Elo", key(G))
out(f"  I872 pass rule (weeks 1-4, beside spread and Elo, interval above zero): {'PASS' if ci_main[0] > 0 else 'FAIL'}")

out(f"\n== W32 second outcome: each offense's EPA a play, weeks 1-4  {mod.tick()}")
pe = P.filter(c("season").is_between(2018, 2024)).group_by("game_id", "team").agg(epa=c("epa").mean())
rows = []
for r in G.iter_rows(named=True):
    for own, opp, sgn, oo, od in ((r["home"], r["away"], 1, r["ho"], r["ad"]), (r["away"], r["home"], -1, r["ao"], r["hd"])):
        rows.append((r["game_id"], r["season"], r["week"], own, r["total"] / 2 + sgn * r["spread"] / 2, oo, od, nd.get((own, r["season"]), (0, 0))[0] - nd.get((opp, r["season"]), (0, 0))[1]))
O = pl.DataFrame(rows, schema=["game_id", "season", "week", "team", "imp", "eo", "ed", "x"], orient="row").join(pe, on=["game_id", "team"]).drop_nulls()
O4 = O.filter(c("week") <= 4)
read(O4, "epa", ["imp", "eo", "ed", "x"], 3, "weeks 1-4, own offense net minus the opponent's defense net, beside implied points and Elo's ratings", key(O4))
read(O4, "epa", ["imp", "x"], 1, "weeks 1-4, beside implied points only", key(O4))

out(f"\n== I861's season level redone point-in-time: margin a game next season beside this season's and Elo's week-1 rating  {mod.tick()}")
mg = mod.games().filter(c("season").is_between(2017, 2024) & (c("game_type") == "REG"))
mm = pl.concat([mg.select("season", team=fr("home_team"), mg_=c("home_score") - c("away_score")), mg.select("season", team=fr("away_team"), mg_=c("away_score") - c("home_score"))]).group_by("team", "season").agg(mg_=c("mg_").mean())
md = {(t, s): v for t, s, v in mm.iter_rows()}
w1 = pl.concat([G.filter(c("week") == c("week").min().over("season")).select("season", team="home", rating="hr"), G.filter(c("week") == c("week").min().over("season")).select("season", team="away", rating="ar")])
Sv = N.join(w1, on=["team", "season"], how="inner").with_columns(m1=pl.struct("team", "season").map_elements(lambda r: md.get((r["team"], r["season"])), return_dtype=pl.Float64), m0=pl.struct("team", "season").map_elements(lambda r: md.get((r["team"], r["season"] - 1)), return_dtype=pl.Float64)).drop_nulls()
read(Sv, "m1", ["m0", "tot"], 1, "beside this season's margin", Sv["team"].to_numpy())
read(Sv, "m1", ["m0", "rating", "tot"], 2, "beside this season's margin and Elo's week-1 rating", Sv["team"].to_numpy())
out(f"done {mod.tick()}")
