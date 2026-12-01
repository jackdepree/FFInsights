# ruff: noqa: E501
"""line-play, the third look (2026-11-28): run blocking's room, which the hunches didn't cover. Discovery only, 2018-2024
(PFR's yards before contact start in 2018). Not pre-registered beyond the brief's method 1 (the line's own rates).

  - a team-game's yards before contact a carry (PFR, summed over its runners; QB scrambles count as PFR counts them);
  - its noise ceiling: split halves, season to season, the previous-8 forecast and the hindsight oracle;
  - beside pressure: does a line that allows less pressure also block the run better (team-season r)?
  - H138's continuity link on runs, as worded (nothing held fixed), and within the same five (H139's design).

Run from pcf/:  python projects/line-play/explore/third_look.py > projects/line-play/explore/third_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
rng = np.random.default_rng(get_config().seed + 2)
IN = get_config().zone("interim") / "line-play"
src = Gateway().source
tg = pl.read_parquet(IN / "team_game.parquet")
pf = src.part("player_game", "pfr").filter(c("season").is_between(2018, 2024)).select("gsis_id", "game_id", car=c("pfr_rush_carries"), ybc=c("pfr_rush_rushing_yards_before_contact"))
ro = src.part("player_game", "roster").select("gsis_id", "game_id", "team").unique(["gsis_id", "game_id"])
r = pf.join(ro, on=["gsis_id", "game_id"]).group_by("game_id", "team").agg(car=c("car").fill_null(0).sum(), ybc=c("ybc").fill_null(0).sum())
r = r.filter(c("car") > 0)
t = tg.join(r, on=["game_id", "team"], how="inner").with_columns(yb=c("ybc") / c("car"))
lg = t.group_by("season").agg(m=c("ybc").sum() / c("car").sum())
t = t.join(lg, on="season").with_columns(yb=c("yb") - c("m"))  # over the season's league average
print(f"team-games with PFR carries: {t.height}; league yards before contact a carry by season: " + ", ".join(f"{s} {m:.2f}" for s, m in lg.sort("season").iter_rows()))

h = t.with_columns(half=c("week") % 2).group_by("team", "season", "half").agg(y=(c("yb") * c("car")).sum() / c("car").sum())
h = h.pivot(on="half", index=["team", "season"], values="y")
rh = np.corrcoef(h["0"], h["1"])[0, 1]
print(f"\nsplit halves, team-season: r {rh:.2f}; a full season {2 * rh / (1 + rh):.2f}")
s = t.group_by("team", "season").agg(y=(c("yb") * c("car")).sum() / c("car").sum(), p=c("poe").sum() / c("n").sum())
ss = s.join(s.select("team", y1="y", season=c("season") - 1), on=["team", "season"])
print(f"season to season, team: r {np.corrcoef(ss['y'], ss['y1'])[0, 1]:.2f} ({ss.height} pairs); spread sd {s['y'].std():.2f} yards a carry")
print(f"the same line's pressure over expected and yards before contact, team-season: r {np.corrcoef(s['p'], s['y'])[0, 1]:+.2f} (negative = a line that allows less pressure also blocks the run better)")
t = t.sort("season", "week").with_columns(
    p8=((c("yb") * c("car")).shift(1).rolling_sum(8, min_samples=1).over("team") / (c("car").shift(1).rolling_sum(8, min_samples=1).over("team") + 100)).fill_null(0),
    loo=((c("yb") * c("car")).sum().over("team", "season") - c("yb") * c("car")) / (c("car").sum().over("team", "season") - c("car")),
)
w, y = t["car"].to_numpy().astype(float), t["yb"].to_numpy()
base = np.sum(w * y**2)
for lab, p in (("previous 8 games, pulled by 100 carries", t["p8"].to_numpy()), ("hindsight: the rest of its season", t["loo"].fill_null(0).to_numpy())):
    print(f"  {lab:42s}: {100 * (1 - np.sum(w * (y - p) ** 2) / base):+.2f}% of a game's squared error against the league average")

t = t.with_columns(lpg=(c("pair_games") + 1).log(), l5=(c("five_snaps") + 1).log(), ts=c("team") + c("season").cast(pl.String))


def ws(df, x):
    X = np.column_stack([np.ones(df.height), df[x].to_numpy()])
    W = df["car"].to_numpy().astype(float)
    return np.linalg.lstsq(X * np.sqrt(W)[:, None], df["yb"].to_numpy() * np.sqrt(W), rcond=None)[0][1]


def boot(df, fn, cl, draws=1000):
    u, inv = np.unique(df[cl].to_numpy(), return_inverse=True)
    gr = [np.where(inv == i)[0] for i in range(len(u))]
    return np.quantile([fn(df[np.concatenate([gr[i] for i in rng.integers(0, len(u), len(u))])]) for _ in range(draws)], [0.05, 0.95])


print("\nH138 on runs (as worded, nothing held fixed):")
for x, lab in (("lpg", "pair games (log)"), ("l5", "snaps of the five (log)")):
    lo, hi = boot(t, lambda f, x=x: ws(f, x), "ts")
    print(f"  {lab:26s}: {ws(t, x):+.3f} yards a carry per log unit (90% {lo:+.3f} to {hi:+.3f})  {'clear, better' if lo > 0 else 'not clear'}")
hh = t.with_columns(ng=c("key").count().over("team", "key"), lk=c("team") + ":" + c("key")).filter(c("ng") >= 4)


def within(df):
    W = df["car"].to_numpy().astype(float)
    u, inv = np.unique(df["lk"].to_numpy(), return_inverse=True)
    wk = df["week"].to_numpy()
    cols = np.column_stack([df["l5"].to_numpy(), *[(wk == k).astype(float) for k in range(2, 19)], df["yb"].to_numpy()])
    sw = np.bincount(inv, W)
    dm = cols - np.column_stack([np.bincount(inv, W * cols[:, j]) / sw for j in range(cols.shape[1])])[inv]
    return np.linalg.lstsq(dm[:, :-1] * np.sqrt(W)[:, None], dm[:, -1] * np.sqrt(W), rcond=None)[0][0]


lo, hi = boot(hh, within, "lk", 500)
print(f"H139's design on runs (within the same five, week of season out): {within(hh):+.3f} yards a carry per log unit of snaps together (90% {lo:+.3f} to {hi:+.3f}); {hh.height} games, {hh['lk'].n_unique()} fives")
