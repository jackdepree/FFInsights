"""Spot-check: how WAR's board sizes linemen and defenders (the CEO's pick, 2026-12-14)."""
import time
import numpy as np
import polars as pl
from pcf.core.seal import seal
from pcf.experts.war import data as D, ratings as R, project as P, board as B
from pcf.experts.war.run import group_columns, ALL, BASE, WALK

seal()
c = pl.col
t0 = time.time()
say = lambda *a: print(*a, flush=True)
f = D.frames()
on = R.on_field(f); m = R.meta(on)
raw = R.gate_raw(f.plays, on, m, D.SEASONS)
G = R.centre(raw, "rate").select(*R.KEYS, g="rate")
V = R.voe(f.voe, m)
say(f"ratings {time.time()-t0:.0f}s")
all_units = P.unit_games(f.plays)
played = P.played_from_snaps(f); rows = P.lineup(f, all_units)
W = P.weigh(rows, played, all_units)
units = P.add(all_units, P.project(W, V, "v", "Pv"))
units = P.add(units, P.project(W, G, "g", "Pg"))
units = P.add(units, P.project(W, R.hits(f.plays, on, D.SEASONS), "x", "P820"))
units = units.filter(c("season").is_in(list(ALL)) & c("uv0").is_not_null())
pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
units, gn = group_columns(units, W, G, "g", pos, "g")

# weight per group per unit-game (what one unit of rating means)
wg = W.join(pos, on=["pid", "season"], how="left").group_by("team", "game_id", "side", "grp").agg(w=c("w").sum())
say("weight per unit-game by group (mean):", dict(wg.group_by("grp").agg(c("w").mean()).sort("grp").rows()))

def fit(df, cols, y="uvg"):
    X = np.column_stack([np.ones(df.height), (df["side"] == "o").to_numpy().astype(float)] + [df[x].to_numpy() for x in cols])
    return np.linalg.lstsq(X, df[y].to_numpy(), rcond=None)[0][2:]

def boot(df, cols, draws=300, rng=np.random.default_rng(1)):
    games = df["game_id"].unique().to_numpy(); out = []
    for _ in range(draws):
        pick = pl.DataFrame({"game_id": rng.choice(games, len(games))})
        out.append(fit(df.join(pick, on="game_id"), cols))
    return np.percentile(np.array(out), [5, 95], axis=0)

for label, cols in (("groups alone + hits", gn + ["P820"]), ("groups alone", gn), ("groups beside the base (last value, season to date, VOE)", BASE + gn)):
    for sd in ("o", "d"):
        use = [x for x in cols if x in BASE or (sd == "o") == (x != "P820" and x.split("_")[1] in ("QB", "RB", "WR", "TE", "OL"))]
        df = units.filter(c("side") == sd).drop_nulls(use)
        b = fit(df, use); lo, hi = boot(df, use)
        say(f"\n{label}, side {sd} (n {df.height}): multiplier on each group's rating (1 = the board's scale is right)")
        for name, v, l, h in zip(use, b, lo, hi):
            say(f"   {name:6} {v:+7.2f} ({l:+.2f} to {h:+.2f})")

# spread of the rating itself, and its year-to-year repeat
say("\nrating spread and repeat by group (g, EPA a play on the field):")
nxt = G.select("pid", "side", season=c("season") - 1, g1="g")
j = G.join(m.select(*R.KEYS, "grp", "n"), on=R.KEYS).filter(c("n") >= 300).join(nxt, on=["pid", "season", "side"])
for g, q in sorted(j.group_by("grp"), key=lambda kv: kv[0]):
    say(f"   {g[0]:3} sd {q['g'].std():.4f}, next-season r {np.corrcoef(q['g'], q['g1'])[0,1]:+.2f} (n {q.height})")
say(f"points per win {B.points_per_win(f.games, D.LAST):.2f}")
say(f"done {time.time()-t0:.0f}s")
