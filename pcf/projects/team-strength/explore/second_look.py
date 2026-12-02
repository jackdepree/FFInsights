# ruff: noqa: E501
"""team-strength, the second look (2026-12-02; grids widened after the first run hit their edges: plain at R 200, drift 1.0, pull 0.5; H169 b at 0): method 3, a state-space rating (a Kalman filter), and H169, H171 and
I432 inside it. Pass rules: BRIEF.md (committed 58ff60a before this ran). Discovery only; the 2025 vault untouched.

The model: each team has a hidden rating in points (plus one home-field level); next game's home margin =
home-field + home rating - away rating + noise. Each week every rating drifts (variance Q); each offseason every
rating is pulled toward 0 by rho and gains variance Q_off. Each game updates the two teams' ratings by the Kalman
gain, which depends on the game's observation noise R.
  - plain:      one R for every game.
  - H169:       R per game from the game's own plays: R = a + b * (the variance of the EPA margin if its plays were
                resampled, n_home * var_home + n_away * var_away). A noisy game moves the ratings less.
  - I432:       a second reading each game, its EPA margin (scaled), with its own noise.
  - H171:       R small (a big update) only when the EPA margin and the score margin agree in sign and are both
                large (|both| >= T); R large otherwise.
Settings are tuned on 2010-2015 (2006-2009 warm the ratings up), then frozen and scored on 2016-2024 against Elo's
walk-forward history and the closing spread. Team codes are joined across moves (OAK->LV, SD->LAC, STL->LA).

Run from pcf/ (PCF_DATA_DIR set):  python projects/team-strength/explore/second_look.py > projects/team-strength/explore/second_look.txt
"""

from __future__ import annotations

import itertools
import sys

import numpy as np
import polars as pl

sys.path.insert(0, "projects/team-strength/explore")
from common import beside_market, c, fmt, gain, games, hist, lazy, src  # noqa: E402

MOVE = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
g = games(2006, 2024).with_columns(c("home_team").replace(MOVE), c("away_team").replace(MOVE))
pb = lazy(src.part("play", "pbp")).filter((c("season_type") == "REG") & c("season").is_between(2006, 2024) & c("play_type").is_in(["run", "pass"]) & c("epa").is_not_null())
pb = pb.select("game_id", "posteam", "home_team", "epa").with_columns(home=(c("posteam") == c("home_team")))
st = pb.group_by("game_id", "home").agg(s=c("epa").sum(), n=pl.len(), v=c("epa").var())
h = st.filter(c("home")).select("game_id", hs=c("s"), hv=c("n") * c("v"))
a = st.filter(~c("home")).select("game_id", as_=c("s"), av=c("n") * c("v"))
g = g.join(h, on="game_id").join(a, on="game_id").with_columns(epa_m=c("hs") - c("as_"), evar=c("hv") + c("av")).sort("season", "week", "game_id")
print(f"Regular-season games 2006-2024 with plays: {g.height:,}")
k = np.polyfit(g["epa_m"].to_numpy(), g["margin"].to_numpy(), 1)
print(f"EPA margin to points: margin = {k[1]:+.2f} + {k[0]:.2f} x EPA margin (all seasons; used only to scale the second reading)")
print(f"The resampled-plays variance of the EPA margin: median {g['evar'].median():.0f} (sd {np.sqrt(g['evar'].median()):.1f} points of EPA)")

teams = sorted(set(g["home_team"].to_list()) | set(g["away_team"].to_list()))
ix = {t: i for i, t in enumerate(teams)}
N = len(teams) + 1  # + home field
G = {col: g[col].to_numpy() for col in ["season", "week", "margin", "epa_m", "evar", "spread_line"]}
hi = np.array([ix[t] for t in g["home_team"].to_list()])
ai = np.array([ix[t] for t in g["away_team"].to_list()])
neutral = (g["location"] == "Neutral").to_numpy()


def run(R0, Q, rho, Qoff, mode="plain", b=0.0, Re=None, T=10.0, Rbig=None):
    x = np.zeros(N)
    x[-1] = 2.5
    P = np.eye(N) * 36.0
    P[-1, -1] = 1.0
    pred = np.full(len(G["margin"]), np.nan)
    keys = list(zip(G["season"], G["week"]))
    i = 0
    last_season = None
    while i < len(keys):
        s, w = keys[i]
        j = i
        while j < len(keys) and keys[j] == (s, w):
            j += 1
        if s != last_season:
            if last_season is not None:
                x[:-1] *= rho
                P[:-1, :-1] = rho * rho * P[:-1, :-1] + np.eye(N - 1) * Qoff
            last_season = s
        P[:-1, :-1] += np.eye(N - 1) * Q
        P[-1, -1] += 0.01
        rows = range(i, j)
        Hs = []
        for r in rows:
            H = np.zeros(N)
            H[hi[r]], H[ai[r]] = 1.0, -1.0
            H[-1] = 0.0 if neutral[r] else 1.0
            Hs.append(H)
            pred[r] = H @ x
        for r, H in zip(rows, Hs):
            obs = [(G["margin"][r], R0)]
            if mode == "h169":
                obs = [(G["margin"][r], R0 + b * G["evar"][r])]
            elif mode == "h171":
                agree = (np.sign(G["epa_m"][r]) == np.sign(G["margin"][r])) and abs(G["margin"][r]) >= T and abs(k[0] * G["epa_m"][r]) >= T
                obs = [(G["margin"][r], R0 if agree else Rbig)]
            elif mode == "i432":
                obs = [(G["margin"][r], R0), (k[1] + k[0] * G["epa_m"][r], Re)]
            for y, R in obs:
                S = H @ P @ H + R
                K = P @ H / S
                x = x + K * (y - H @ x)
                P = P - np.outer(K, H @ P)
        i = j
    return pred


y = G["margin"]
tune = (G["season"] >= 2010) & (G["season"] <= 2015)
test = G["season"] >= 2016


def mse(p, m):
    return float(np.mean((y[m] - p[m]) ** 2))


print("\n== Tuning on 2010-2015 (plain)")
best = None
for R0, Q, rho, Qoff in itertools.product([170, 200, 250, 300], [0.5, 1.0, 1.5, 2.25], [0.35, 0.5, 0.65], [4, 9, 16]):
    v = mse(run(R0, Q, rho, Qoff), tune)
    if best is None or v < best[0]:
        best = (v, R0, Q, rho, Qoff)
_, R0, Q, rho, Qoff = best
print(f"  plain: R {R0} (sd {np.sqrt(R0):.1f}), weekly drift sd {np.sqrt(Q):.2f}, offseason pull {rho}, offseason sd {np.sqrt(Qoff):.1f}; tuning miss {np.sqrt(best[0]):.3f}")
variants = {"plain": run(R0, Q, rho, Qoff)}

bb = min(((mse(run(R0 * f, Q, rho, Qoff, "h169", b=b), tune), f, b) for f in [0.5, 0.75, 1.0] for b in [0.0, 0.05, 0.1, 0.2, 0.35, 0.5]))
print(f"  H169: R = {bb[1]} x plain + {bb[2]} x the plays' variance; tuning miss {np.sqrt(bb[0]):.3f}")
variants["h169"] = run(R0 * bb[1], Q, rho, Qoff, "h169", b=bb[2])

be = min(((mse(run(R0, Q, rho, Qoff, "i432", Re=Re), tune), Re) for Re in [400, 800, 1600, 3200, 6400]))
print(f"  I432: the EPA reading's noise {be[1]} (sd {np.sqrt(be[1]):.1f}); tuning miss {np.sqrt(be[0]):.3f}")
variants["i432"] = run(R0, Q, rho, Qoff, "i432", Re=be[1])

bc = min(((mse(run(Rs, Q, rho, Qoff, "h171", T=T, Rbig=Rb), tune), Rs, Rb, T) for Rs in [0.6 * R0, 0.8 * R0, R0] for Rb in [R0, 1.3 * R0, 1.8 * R0] for T in [7, 10, 14]))
print(f"  H171: R {bc[1]} when the two agree and both are {bc[3]}+ points, {bc[2]} otherwise; tuning miss {np.sqrt(bc[0]):.3f}")
variants["h171"] = run(bc[1], Q, rho, Qoff, "h171", T=bc[3], Rbig=bc[2])
agree_share = np.mean([(np.sign(e) == np.sign(m)) and abs(m) >= bc[3] and abs(k[0] * e) >= bc[3] for e, m in zip(G["epa_m"], y)])
print(f"  (H171's 'convincing' games: {agree_share:.0%} of all)")

print("\n== Scored on 2016-2024, frozen settings: next game's margin")
elo = hist("elo").filter(c("quantity") == "home_margin").select("game_id", elo=c("mean"))
df = g.select("game_id", "season", "week", "margin", "spread_line", "sw").with_columns([pl.Series(kk, v) for kk, v in variants.items()]).filter(c("season") >= 2016).join(elo, on="game_id", how="left")
print(f"  games: {df.height:,} (Elo's history: {df['elo'].is_not_null().sum():,})")
# Elo's history is a raw mean: put it on the margin's scale with the plain model's own LOSO calibration
from common import loso  # noqa: E402
dfe = df.drop_nulls("elo").sort("game_id")
dfe = dfe.with_columns(elo_c=pl.Series(loso(dfe, ["elo"], alpha=1e-6)))
yy, sw = dfe["margin"].to_numpy(), dfe["sw"].to_numpy()
se = {kk: (yy - dfe[kk].to_numpy()) ** 2 for kk in [*variants, "elo_c"]}
se["market"] = (yy - dfe["spread_line"].to_numpy()) ** 2
for kk in ["market", "elo_c", *variants]:
    print(f"  {kk:7}: misses by {np.sqrt(se[kk].mean()):.3f}; against the market {fmt(gain(se['market'], se[kk], sw))}; against Elo {fmt(gain(se['elo_c'], se[kk], sw))}")
print("\n  H169 (per-game noise) against plain: " + fmt(gain(se["plain"], se["h169"], sw)))
print("  I432 (the EPA reading too) against plain: " + fmt(gain(se["plain"], se["i432"], sw)))
print("  H171 (big updates only on convincing games) against plain: " + fmt(gain(se["plain"], se["h171"], sw)) + "; against I432: " + fmt(gain(se["i432"], se["h171"], sw)))
print("  The state-space model (plain) against Elo: " + fmt(gain(se["elo_c"], se["plain"], sw)))
print("\n== Beside the market (19 copies shuffled within season-week)")
for kk in ["plain", "i432", "h169", "h171"]:
    real, cop = beside_market(dfe, kk)
    print(f"  {kk:6}: {fmt(real)}; copies' best {max(cop):+.2f}%, beats {sum(real[0] > x for x in cop)} of 19")
print("\n== By season, against plain (H169, I432, H171)")
for s in range(2016, 2025):
    i = dfe["season"].to_numpy() == s
    print(f"  {s}: " + ", ".join(f"{100 * (1 - se[kk][i].sum() / se['plain'][i].sum()):+.2f}%" for kk in ["h169", "i432", "h171"]))
dfe.select("game_id", "season", "week", "margin", "spread_line", "elo_c", *variants).write_parquet(__import__("common").CFG.zone("interim") / "team_strength_second_look.parquet")
