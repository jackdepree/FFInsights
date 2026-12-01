# ruff: noqa: E501
"""game-replay, the second look (2026-12-01): the replay (method 3, exploratory; H158). Each game is replayed 1,000
times, drive by drive, from each team's own plays in that game. Regular seasons 2006-2024.

The replay (its assumptions, written before it ran):
  - every drive starts where it really started (the opponent's kicks and turnovers set field position as they were);
  - drives that ended at the half or the game's end keep their real points (the clock isn't simulated);
  - each snap is drawn from the team's own snaps in that game in the same bucket (early downs or third and fourth;
    3 yards to go or fewer, or more; outside or inside the red zone), with accepted penalties' yards and automatic
    first downs, mixed with the league's plays of that season in the bucket at n/(n+5),
    so a bucket with few plays leans on the league;
  - a drawn play brings its yards (in the red zone, a share of the distance to the goal; a penalty with no snap
    replays the down), its interception and its fumble; a fumble is lost at the league's rate (luck),
    an interception is kept (partly skill); kneels, spikes, penalties-only plays and kicks are not drawn;
  - on fourth down the league's policy for the distance and field position (go, kick or punt, its frequencies);
    a field goal is made at the league's rate for its distance; a touchdown is worth 7;
  - plays are independent given the bucket (no momentum: H160 is tested apart).
The replayed margin = the mean over replays of (the team's replayed points - the opponent's), with its sd (the cone).
Return touchdowns, safeties and kick-return points are left out of both sides (league-rate items, they cancel).

Then H158 again: next game's home margin from each team's previous 8 replayed margins against the real margin's,
leave-one-season-out, beside Elo and the closing spread, as in the first look.

Run from pcf/:  python projects/game-replay/explore/second_look.py > projects/game-replay/explore/second_look.txt
The sensitivity (little league mixing):  python projects/game-replay/explore/second_look.py 0.5 > projects/game-replay/explore/second_look_k0.5.txt
"""

from __future__ import annotations

import sys
import time

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
FIRST, LAST = 2006, 2024
S = 1000
KMIX = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0  # the sensitivity run passes 0.5 (the team's own plays, little league)
TAG = "" if KMIX == 5.0 else f"_k{KMIX:g}"
NB = 8  # buckets: early downs or third and fourth, x 3 yards to go or fewer, x the red zone
B = 2000
CFG = get_config()
SEED = CFG.seed
OUT = CFG.zone("interim") / "game-replay"
src = Gateway().source
t0 = time.time()

pb = src.part("play", "pbp").filter((c("season_type") == "REG") & c("season").is_between(FIRST, LAST)).select(
    "game_id", "play_id", "season", "week", "posteam", "defteam", "home_team", "away_team", "play_type", "down", "ydstogo", "yardline_100",
    "yards_gained", "interception", "fumble", "fumble_lost", "qb_kneel", "qb_spike", "fixed_drive", "fixed_drive_result", "kick_distance",
    "field_goal_result", "penalty", "penalty_yards", "penalty_team", "first_down_penalty").sort("game_id", "play_id")

# ---------------------------------------------------------------- drives
SNAP = (c("play_type").is_in(["run", "pass"]) | ((c("play_type") == "no_play") & (c("penalty") == 1))) & c("down").is_not_null()
dr = pb.filter(c("posteam").is_not_null() & c("fixed_drive").is_not_null()).group_by("game_id", "posteam", "fixed_drive", maintain_order=True).agg(
    c("season").first(), res=c("fixed_drive_result").first(),
    start=c("yardline_100").filter(SNAP).first(),
    start_down=c("down").filter(SNAP).first(),
    start_togo=c("ydstogo").filter(SNAP).first())
dr = dr.with_columns(real=pl.when(c("res") == "Touchdown").then(7.0).when(c("res") == "Field goal").then(3.0).otherwise(0.0),
                     keep=c("res").is_in(["End of half"]) | c("start").is_null())
print(f"drives {dr.height:,}; kept at their real points (ended at the half or no snap) {dr['keep'].mean():.1%}")

# ---------------------------------------------------------------- plays and buckets
pen = pl.when((c("penalty") == 1) & c("penalty_yards").is_not_null()).then(pl.when(c("penalty_team") == c("defteam")).then(c("penalty_yards")).otherwise(-c("penalty_yards"))).otherwise(0)
sn = pb.filter(SNAP & (c("qb_kneel").fill_null(0) == 0) & (c("qb_spike").fill_null(0) == 0)).with_columns(
    b=((c("down") >= 3).cast(pl.Int32) * 4 + (c("ydstogo") <= 3).cast(pl.Int32) * 2 + (c("yardline_100") <= 20).cast(pl.Int32)),
    y=(c("yards_gained").fill_null(0) + pen).cast(pl.Int32), it=c("interception").fill_null(0).cast(pl.Int8),
    fu=(c("fumble").fill_null(0) + 2 * c("first_down_penalty").fill_null(0) + 4 * (c("play_type") == "no_play").cast(pl.Int32)).cast(pl.Int8),
    y0=c("yardline_100").cast(pl.Int32))  # fu bit 1: a fumble; bit 2: a first down by penalty; bit 4: no snap counted (a penalty, the down is replayed)
P_LOST = float(sn.filter((c("fu") % 2) == 1)["fumble_lost"].mean())

# fourth-down policy (pooled over the seasons): go / kick / punt by distance band and 10-yard field bin
f4 = pb.filter((c("down") == 4) & c("play_type").is_in(["run", "pass", "punt", "field_goal"])).with_columns(
    tb=pl.when(c("ydstogo") <= 1).then(0).when(c("ydstogo") <= 3).then(1).when(c("ydstogo") <= 6).then(2).otherwise(3),
    fb=((c("yardline_100") - 1) // 10).clip(0, 9).cast(pl.Int32),
    act=pl.when(c("play_type") == "punt").then(2).when(c("play_type") == "field_goal").then(1).otherwise(0))
POL = np.zeros((4, 10, 3))
for row in f4.group_by("tb", "fb", "act").agg(n=pl.len()).iter_rows(named=True):
    POL[row["tb"], row["fb"], row["act"]] += row["n"]
POL = (POL + 0.5) / (POL + 0.5).sum(-1, keepdims=True)
POLC = POL.cumsum(-1)
fg = pb.filter(c("field_goal_result").is_not_null()).with_columns(m=(c("field_goal_result") == "made").cast(pl.Float64), d=(c("yardline_100") + 18).cast(pl.Float64))
x, yv = fg["d"].to_numpy(), fg["m"].to_numpy()
bb = np.zeros(2)
for _ in range(50):
    p = 1 / (1 + np.exp(-(bb[0] + bb[1] * (x - 40))))
    w = p * (1 - p)
    H = np.array([[w.sum(), (w * (x - 40)).sum()], [(w * (x - 40)).sum(), (w * (x - 40) ** 2).sum()]])
    bb = bb + np.linalg.solve(H, np.array([(yv - p).sum(), ((yv - p) * (x - 40)).sum()]))
print(f"league: a fumble is lost {P_LOST:.1%}; a field goal from 40 yards is made {1 / (1 + np.exp(-bb[0])):.1%}, from 50 {1 / (1 + np.exp(-(bb[0] + 10 * bb[1]))):.1%}")


def replay(season: int, rng: np.random.Generator):
    d = dr.filter(c("season") == season).with_columns(tg=pl.concat_str("game_id", "posteam"))
    s = sn.filter(c("season") == season).with_columns(tg=pl.concat_str("game_id", "posteam")).sort("tg", "b", "play_id")
    tgs = d["tg"].unique(maintain_order=True).to_list()
    ix = {t: i for i, t in enumerate(tgs)}
    T = len(tgs)
    # team pools: concatenated, offsets by (team-game, bucket)
    s = s.with_columns(ti=c("tg").replace_strict(ix, default=-1)).filter(c("ti") >= 0).sort("ti", "b", "play_id")
    cnt = np.zeros((T, NB), np.int64)
    for row in s.group_by("ti", "b").agg(n=pl.len()).iter_rows(named=True):
        cnt[row["ti"], row["b"]] = row["n"]
    off = np.concatenate([[0], cnt.ravel().cumsum()[:-1]]).reshape(T, NB)
    Y, I, F, Y0 = s["y"].to_numpy(), s["it"].to_numpy(), s["fu"].to_numpy(), s["y0"].to_numpy()
    lg = [s.filter(c("b") == k) for k in range(NB)]
    LY = [t["y"].to_numpy() for t in lg]
    LI = [t["it"].to_numpy() for t in lg]
    LF = [t["fu"].to_numpy() for t in lg]
    L0 = [t["y0"].to_numpy() for t in lg]
    sim = d.filter(~c("keep"))
    ti = np.repeat(sim["tg"].replace_strict(ix).to_numpy(), S)
    yl = np.repeat(sim["start"].to_numpy().astype(np.int64), S)
    dn = np.repeat(sim["start_down"].to_numpy().astype(np.int64), S)
    tg_ = np.repeat(sim["start_togo"].to_numpy().astype(np.int64), S)
    pts = np.zeros(len(ti))
    alive = np.ones(len(ti), bool)
    for _ in range(40):
        a = np.flatnonzero(alive)
        if a.size == 0:
            break
        # fourth down: the league's policy
        f = a[dn[a] == 4]
        if f.size:
            tb = np.select([tg_[f] <= 1, tg_[f] <= 3, tg_[f] <= 6], [0, 1, 2], 3)
            fb = np.clip((yl[f] - 1) // 10, 0, 9)
            u = rng.random(f.size)
            cum = POLC[tb, fb]
            act = (u > cum[:, 0]).astype(int) + (u > cum[:, 1]).astype(int)
            k = f[act == 1]
            pm = 1 / (1 + np.exp(-(bb[0] + bb[1] * (yl[k] + 18 - 40))))
            pts[k] += 3 * (rng.random(k.size) < pm)
            alive[f[act >= 1]] = False
            a = np.flatnonzero(alive)
        b = (dn[a] >= 3).astype(int) * 4 + (tg_[a] <= 3).astype(int) * 2 + (yl[a] <= 20).astype(int)
        n = cnt[ti[a], b]
        own = rng.random(a.size) < n / (n + KMIX)
        u = rng.random(a.size)
        y = np.empty(a.size, np.int64)
        it = np.empty(a.size, np.int8)
        fu = np.empty(a.size, np.int8)
        y0 = np.empty(a.size, np.int64)
        o = np.flatnonzero(own)
        j = off[ti[a[o]], b[o]] + (u[o] * n[o]).astype(np.int64)
        y[o], it[o], fu[o], y0[o] = Y[j], I[j], F[j], Y0[j]
        for k in range(NB):
            m = np.flatnonzero(~own & (b == k))
            j = (u[m] * len(LY[k])).astype(np.int64)
            y[m], it[m], fu[m], y0[m] = LY[k][j], LI[k][j], LF[k][j], L0[k][j]
        # in the red zone a gain is a share of the distance to the goal (a 3-yard score from the 3 is a score from
        # the 15); outside it, yards are kept (calibrated on 2019: replayed 21.9 drive points a team-game, real 22.0)
        sc = (yl[a] <= 20) & (y > 0)
        y = np.where(sc, np.ceil(y * yl[a] / np.maximum(y0, 1)).astype(np.int64), y)
        lost = ((fu % 2) == 1) & (rng.random(a.size) < P_LOST)
        end = (it == 1) | lost
        alive[a[end]] = False
        g = ~end
        aa, yy, fp, nd = a[g], y[g], (fu[g] & 2) > 0, (fu[g] & 4) > 0
        yl[aa] -= yy
        td = yl[aa] <= 0
        pts[aa[td]] += 7
        alive[aa[td]] = False
        alive[aa[yl[aa] >= 100]] = False  # a safety: no points for the offense here
        st = alive[aa]
        aa, yy, fp, nd = aa[st], yy[st], fp[st], nd[st]
        first = (yy >= tg_[aa]) | fp
        dn[aa] = np.where(first, 1, np.where(nd, dn[aa], dn[aa] + 1))
        tg_[aa] = np.where(first, np.minimum(10, yl[aa]), np.maximum(1, tg_[aa] - yy))
        over = dn[aa] > 4  # a turnover on downs after a failed fourth-down try
        alive[aa[over]] = False
    # sum over drives per team-game and replay
    key = ti * S + np.tile(np.arange(S), sim.height)
    tot = np.bincount(key, weights=pts, minlength=T * S).reshape(T, S)
    kept = d.filter(c("keep")).group_by("tg").agg(c("real").sum())
    kp = np.zeros(T)
    for t, v in kept.iter_rows():
        kp[ix[t]] = v
    tot += kp[:, None]
    real = d.group_by("tg").agg(c("real").sum())
    rl = np.zeros(T)
    for t, v in real.iter_rows():
        rl[ix[t]] = v
    return tgs, tot, rl


rows = []
rng = np.random.default_rng(SEED)
rng2 = np.random.default_rng(SEED + 1)
for s in range(FIRST, LAST + 1):
    tgs, tot, rl = replay(s, rng)
    gid = [t[:-len(t.split("_")[-1])] if False else t for t in tgs]
    # a second, independent set of replays for the seed noise (2010 and 2020 only, to save time)
    half = None
    if s in (2010, 2020):
        _, tot2, _ = replay(s, rng2)
        half = tot2.mean(1)
    rows.append(pl.DataFrame({"tg": tgs, "season": s, "rp_mean": tot.mean(1), "rp_sd": tot.std(1), "drive_pts": rl,
                              "rp2": half if half is not None else np.full(len(tgs), np.nan),
                              "rp_p10": np.percentile(tot, 10, axis=1), "rp_p90": np.percentile(tot, 90, axis=1)}))
    # the replayed points of both sides for the cone of the margin: keep per-replay totals by team-game
    np.save(OUT / f"replay_{s}{TAG}.npy", tot.astype(np.float32))
    pl.DataFrame({"tg": tgs}).write_parquet(OUT / f"replay_{s}{TAG}_keys.parquet")
print(f"replayed {FIRST}-{LAST} x {S:,} in {time.time() - t0:.0f} s")
rp = pl.concat(rows)

tg = pl.read_parquet(OUT / "team_games.parquet").with_columns(tgk=pl.concat_str("game_id", "team"))
tg = tg.join(rp.rename({"tg": "tgk"}).drop("season"), on="tgk", how="left")
o = tg.select("game_id", opp=c("team"), o_rp=c("rp_mean"), o_dp=c("drive_pts"), o_rp2=c("rp2"))
tg = tg.join(o, on=["game_id", "opp"]).with_columns(rmargin=c("rp_mean") - c("o_rp"), dmargin=c("drive_pts") - c("o_dp"), rmargin2=c("rp2") - c("o_rp2"))
print(f"\n== The replay's calibration (team-games {tg.height:,}) ==")
print(f"   mean drive points: real {tg['drive_pts'].mean():.2f}, replayed {tg['rp_mean'].mean():.2f} (sd across teams: real {tg['drive_pts'].std():.2f}, replayed {tg['rp_mean'].std():.2f})")
r_ = lambda a, b: float(np.corrcoef(np.asarray(a, float), np.asarray(b, float))[0, 1])
print(f"   r of the replayed margin with: the real margin {r_(tg['rmargin'], tg['margin']):.3f}, the earned margin {r_(tg['rmargin'], tg['earned']):.3f}, the EPA margin {r_(tg['rmargin'], tg['epa_m']):.3f}")
sd_m = tg.join(tg.select("game_id", opp=c("team"), o_sd=c("rp_sd")), on=["game_id", "opp"]).with_columns(msd=(c("rp_sd") ** 2 + c("o_sd") ** 2).sqrt())
print(f"   the cone: a team's replayed points have sd {tg['rp_sd'].mean():.1f}; the margin's (both sides, independent) about {sd_m['msd'].mean():.1f} points")
cover = tg.with_columns(inside=(c("drive_pts") >= c("rp_p10")) & (c("drive_pts") <= c("rp_p90")))
print(f"   the real drive points land inside the replay's 10th-90th percentile {cover['inside'].mean():.1%} of the time (80% if the replay is calibrated)")
sn2 = tg.with_columns(c("rmargin2").fill_nan(None)).drop_nulls("rmargin2")
print(f"   seed noise (2010 and 2020, two independent sets of 1,000): r of the replayed margins {r_(sn2['rmargin'], sn2['rmargin2']):.4f}; sd of the difference {float((sn2['rmargin'] - sn2['rmargin2']).std()):.2f} points")

print("\n== Consistency (team-seasons: odd against even weeks; season to season) ==")
tg = tg.with_columns(rluck=c("dmargin") - c("rmargin"))
for k in ("margin", "dmargin", "rmargin", "rluck"):
    h = tg.group_by("team", "season", odd=c("week") % 2 == 1).agg(v=c(k).mean())
    j = h.filter(c("odd")).join(h.filter(~c("odd")), on=["team", "season"], suffix="_e").sort("team", "season")
    s_ = tg.group_by("team", "season").agg(v=c(k).mean())
    s2 = s_.join(s_.select("team", c("season") - 1, v_n=c("v")), on=["team", "season"])
    print(f"   {k:<8} split-half r {r_(j['v'], j['v_e']):+.3f}   season to season r {r_(s2['v'], s2['v_n']):+.3f}")
print("   (dmargin: the drives' points only; rluck: the drives' real points minus the replay's, the sequencing and bounces)")

# ---------------------------------------------------------------- H158 with the replay
K = 4.0
tg = tg.sort("team", "season", "week")
F = ("margin", "rmargin", "dmargin", "epa_m", "earned")
for k in F:
    tg = tg.with_columns((c(k).shift(1).rolling_sum(8, min_samples=1).over("team") / (c(k).shift(1).is_not_null().cast(pl.Float64).rolling_sum(8, min_samples=1).over("team") + K)).fill_null(0.0).alias(f"{k}8"))
h_ = tg.filter(c("home") == 1).select("game_id", "season", "week", "margin", *[c(f"{k}8").alias(f"h_{k}") for k in F])
a_ = tg.filter(c("home") == 0).select("game_id", *[c(f"{k}8").alias(f"a_{k}") for k in F])
gm = h_.join(a_, on="game_id").with_columns(**{f"d_{k}": c(f"h_{k}") - c(f"a_{k}") for k in F}).filter(c("season") >= 2008).sort("game_id")
gm = gm.join(tg.filter(c("home") == 1).select("game_id", sl=c("game_id")).drop("sl"), on="game_id")
pre = src.part("game", "pregame").select("game_id", "spread_line")
gm = gm.join(pre, on="game_id", how="left")
elo = pl.read_parquet(CFG.zone("outputs") / "elo" / "margin" / "21082e26cec94ea1920081554197d201" / "history.parquet").filter(c("quantity") == "home_margin").select("game_id", elo=c("mean"))
gm = gm.join(elo, on="game_id", how="left")


def loso(df, feats):
    s = df["season"].to_numpy()
    X = np.column_stack([np.ones(df.height)] + [df[f].to_numpy().astype(float) for f in feats])
    Y = df["margin"].to_numpy().astype(float)
    p = np.full(df.height, np.nan)
    for t in np.unique(s):
        b, *_ = np.linalg.lstsq(X[s != t], Y[s != t], rcond=None)
        p[s == t] = X[s == t] @ b
    return (Y - p) ** 2


def gain(df, new, base):
    en, eb = loso(df, new), loso(df, base)
    k = df.select("season", "week").with_columns(i=pl.int_range(pl.len())).group_by("season", "week", maintain_order=True).agg("i")["i"].to_list()
    a = np.array([en[i].sum() for i in k])
    b = np.array([eb[i].sum() for i in k])
    g = np.random.default_rng(SEED)
    bs = [1 - a[j].sum() / b[j].sum() for j in (g.integers(0, len(k), len(k)) for _ in range(B))]
    lo, hi = np.percentile(bs, [5, 95])
    return f"{100 * (1 - en.sum() / eb.sum()):+.2f}% (90% {100 * lo:+.2f}% to {100 * hi:+.2f}%)"


print(f"\n== H158 with the replay: next game's home margin from each team's previous 8 (games {gm.height:,}, 2008-2024) ==")
for k in F:
    print(f"   {k:<8} last 8 removes {100 * (1 - loso(gm, [f'd_{k}']).sum() / loso(gm, []).sum()):.1f}%")
print(f"   H158 (the replay): the replayed margin against the real margin: {gain(gm, ['d_rmargin'], ['d_margin'])}")
print(f"   against the drives' real points (the same scope: no return or defensive scores): {gain(gm, ['d_rmargin'], ['d_dmargin'])}")
print(f"   against the EPA margin: {gain(gm, ['d_rmargin'], ['d_epa_m'])}; the replayed beside the real margin: {gain(gm, ['d_margin', 'd_rmargin'], ['d_margin'])}")
print(f"   the replayed beside the EPA margin: {gain(gm, ['d_epa_m', 'd_rmargin'], ['d_epa_m'])}")
for s0 in (2020,):
    sub = gm.filter(c("season") >= s0)
    print(f"   seasons {s0}-2024: the replayed against the real margin {gain(sub, ['d_rmargin'], ['d_margin'])}")
ge = gm.drop_nulls("elo")
print(f"   pays, beside Elo (2016-2024, {ge.height:,} games): the replayed margin {gain(ge, ['elo', 'd_rmargin'], ['elo'])}")
gs = gm.drop_nulls("spread_line")
print(f"   beside the closing spread ({gs.height:,} games): the replayed margin {gain(gs, ['spread_line', 'd_rmargin'], ['spread_line'])}")
tg.select("game_id", "team", "season", "week", "rp_mean", "rp_sd", "drive_pts", "rmargin", "dmargin").write_parquet(OUT / f"replay_team_games{TAG}.parquet")
