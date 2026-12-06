# ruff: noqa: E501
"""N8 / I92: expected yards after contact and broken tackles per game (no free source has contact at play level:
PFR's is per player-game). Per back-game: what a league-average back gets after contact, and how many tackles he
breaks, from the situations of that game's carries (down, distance, field, score, shotgun, the box count from
participation 2018+) and, in a second form, the team's blocking (the team's yards before contact on its OTHER backs'
carries that game; the CEO's addition 2026-11-26). Leave-one-season-out fits, 2018-2024 (PFR's seasons)."""

from __future__ import annotations

import glob

import numpy as np
import polars as pl

from pcf.data.gateway import Gateway

c = pl.col
rng = np.random.default_rng(8)
SRC = Gateway().source
RAW = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/participation/"

pb = SRC.part("play", "pbp").filter(c("season").is_between(2018, 2024) & (c("rush_attempt") == 1) & (c("qb_scramble") == 0) & c("rusher_player_id").is_not_null()).select(
    "game_id", "play_id", "season", "posteam", "rusher_player_id", "down", "ydstogo", "yardline_100", "score_differential", "shotgun", "yards_gained")
box = pl.concat([pl.scan_parquet(f).select("nflverse_game_id", c("play_id").cast(pl.Int64), c("defenders_in_box").cast(pl.Float64)).collect() for f in sorted(glob.glob(RAW + "season=*/*.parquet")) if 2018 <= int(f.split("season=")[1][:4]) <= 2024]).rename({"nflverse_game_id": "game_id"})
pb = pb.with_columns(c("play_id").cast(pl.Int64)).join(box, on=["game_id", "play_id"], how="left")
g = pb.group_by("game_id", "season", "posteam", pid="rusher_player_id").agg(
    n=pl.len(), ytg=c("ydstogo").mean(), yl=c("yardline_100").mean(), sd=c("score_differential").mean(), sg=c("shotgun").mean(),
    d1=(c("down") == 1).mean(), d3=(c("down") >= 3).mean(), box=c("defenders_in_box").mean(), box_miss=c("defenders_in_box").is_null().mean(), ypc_all=c("yards_gained").mean())
pf = SRC.part("player_game", "pfr").filter(c("season").is_between(2018, 2024)).select(
    pid="gsis_id", game_id="game_id", car="pfr_rush_carries", ybc="pfr_rush_rushing_yards_before_contact", yac="pfr_rush_rushing_yards_after_contact", bt="pfr_rush_rushing_broken_tackles").drop_nulls("car")
g = g.join(pf, on=["pid", "game_id"]).filter(c("car") >= 3)
tm = g.group_by("game_id", "posteam").agg(T_ybc=c("ybc").sum(), T_car=c("car").sum())
g = g.join(tm, on=["game_id", "posteam"]).with_columns(
    oth=pl.when((c("T_car") - c("car")) >= 4).then((c("T_ybc") - c("ybc")) / (c("T_car") - c("car"))).otherwise(None))
g = g.with_columns(c("oth").fill_null(c("oth").mean()), c("box").fill_null(c("box").mean()), yac_pc=c("yac") / c("car"), bt_pc=c("bt") / c("car"))
g = g.drop_nulls(["yac", "bt", "ybc"]).with_columns(*[c(k).fill_nan(None).fill_null(c(k).mean()) for k in ["ytg", "yl", "sd", "sg", "d1", "d3", "box", "oth"]])
print(f"back-games {g.height}; backs {g['pid'].n_unique()}; box null share {g['box_miss'].mean():.2f}")
SIT = ["ytg", "yl", "sd", "sg", "d1", "d3", "box", "box_miss"]
TEAM = SIT + ["oth"]


def loso(df, cols, y):
    pred = np.zeros(df.height); s = df["season"].to_numpy(); w = df["car"].to_numpy().astype(float)
    X = np.column_stack([np.ones(df.height)] + [df[k].to_numpy().astype(float) for k in cols]); Y = df[y].to_numpy().astype(float)
    for t in np.unique(s):
        m = s != t
        b = np.linalg.lstsq(X[m] * np.sqrt(w[m])[:, None], Y[m] * np.sqrt(w[m]), rcond=None)[0]
        pred[s == t] = X[s == t] @ b
    return pred


def r2(df, pred, y):
    w = df["car"].to_numpy().astype(float); Y = df[y].to_numpy()
    mu = np.average(Y, weights=w)
    return 1 - np.sum(w * (Y - pred) ** 2) / np.sum(w * (Y - mu) ** 2)


res = {}
for y in ("yac_pc", "bt_pc"):
    for lab, cols in (("situation + box", SIT), ("+ team's blocking", TEAM)):
        p = loso(g, cols, y); res[(y, lab)] = p
        print(f"{y:7s} {lab:20s}: share of game-level variance removed (out of season) {100*r2(g, p, y):.2f}%")
        g = g.with_columns(pl.Series(f"e_{y}_{'t' if 'team' in lab else 's'}", p))

# back-seasons: carries-weighted means; over expected = actual less expected
def season_table(y, ecol):
    d = g.with_columns(a=c(y) * c("car"), e=c(ecol) * c("car"))
    s = d.group_by("pid", "season").agg(car=c("car").sum(), a=c("a").sum(), e=c("e").sum(), team=c("posteam").mode().first(), oth=(c("oth") * c("car")).sum() / c("car").sum()).filter(c("car") >= 100)
    return s.with_columns(plain=c("a") / c("car"), oe=(c("a") - c("e")) / c("car"))


def pairs(s):
    nx = s.select("pid", (c("season") - 1).alias("season"), plain_n=c("plain"), oe_n=c("oe"), team_n=c("team"), car_n=c("car"))
    return s.join(nx, on=["pid", "season"]).with_columns(moved=c("team") != c("team_n"))


def r(a, b): return float(np.corrcoef(a, b)[0, 1])
def boot(df, f, n=1000):
    idx = np.arange(df.height); v = [f(df[rng.choice(idx, len(idx))]) for _ in range(n)]
    return np.percentile(v, [5, 95])

out = []
for y, nm in (("yac_pc", "yards after contact per carry"), ("bt_pc", "broken tackles per carry")):
    for lab, tag in (("situation + box", "s"), ("+ team's blocking", "t")):
        s = season_table(y, f"e_{y}_{tag}"); sp = pairs(s)
        sd_plain, sd_oe = s["plain"].std(), s["oe"].std()
        cut = 100 * (1 - sd_oe / sd_plain)
        mv, st = sp.filter(c("moved")), sp.filter(~c("moved"))
        rp, ro = r(sp["plain"], sp["plain_n"]), r(sp["oe"], sp["oe_n"])
        lo_p, hi_p = boot(sp, lambda d: r(d["plain"], d["plain_n"])); lo_o, hi_o = boot(sp, lambda d: r(d["oe"], d["oe_n"]))
        dlo, dhi = boot(sp, lambda d: r(d["oe"], d["oe_n"]) - r(d["plain"], d["plain_n"]))
        kp = r(mv["plain"], mv["plain_n"]) / r(st["plain"], st["plain_n"]); ko = r(mv["oe"], mv["oe_n"]) / r(st["oe"], st["oe_n"])
        print(f"\n{nm}, {lab}: {s.height} back-seasons (>=100 carries), {sp.height} pairs ({mv.height} movers)")
        print(f"  spread (sd) of the back-season rate: plain {sd_plain:.4f}, over expected {sd_oe:.4f}: {cut:+.1f}% removed")
        print(f"  season-to-season r: plain {rp:+.3f} ({lo_p:+.3f} to {hi_p:+.3f}); over expected {ro:+.3f} ({lo_o:+.3f} to {hi_o:+.3f}); gap {ro-rp:+.3f} ({dlo:+.3f} to {dhi:+.3f})")
        print(f"  share kept by movers (r movers / r stayers): plain {kp:.2f}; over expected {ko:.2f}")
        out.append({"measure": nm, "form": lab, "spread_removed_pct": cut, "r_plain": rp, "r_oe": ro, "r_gap": ro - rp, "gap_lo": dlo, "gap_hi": dhi, "kept_plain": kp, "kept_oe": ko})
        if y == "bt_pc" and tag == "t":
            # movers: follow the back (own prior over expected) or the new team's blocking (his next-season team's yards before contact on others' carries)?
            nt = g.group_by("posteam", "season").agg(tb=(c("oth") * c("car")).sum() / c("car").sum())
            m2 = mv.join(nt.rename({"posteam": "team_n"}).with_columns(season=c("season") - 1), on=["team_n", "season"], how="left").drop_nulls("tb")
            ob = pl.DataFrame({"x": m2["oe"], "t": m2["tb"], "y": m2["oe_n"]}).to_numpy()
            print(f"  movers' next-season rate over expected: with his own prior r {r(ob[:,0], ob[:,2]):+.3f}; with the new team's blocking r {r(ob[:,1], ob[:,2]):+.3f} ({m2.height} movers)")
            lo_, hi_ = boot(m2, lambda d: r(d["oe"], d["oe_n"]))
            print(f"  movers' own carry 90%: {lo_:+.3f} to {hi_:+.3f}")
            # position-average benchmark: does his rate beat predicting the league's mean (r above 0 with next season's)?
            print(f"  does the back's part carry at all (all pairs, over expected): r {ro:+.3f}; stayers {r(st['oe'], st['oe_n']):+.3f}")
        # per season (W13): the repeat gap by season
pl.DataFrame(out).write_csv("projects/retro/batches/n8_i92_contact_seasons.csv")
