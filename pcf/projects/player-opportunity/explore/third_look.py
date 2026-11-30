# ruff: noqa: E501
"""player-opportunity, the third look (2026-11-30): H143 (opportunity chances, like participation's snaps) and
H145 (the closest role takes a missing starter's snaps). Discovery only, 2016-2024 (the 2025 vault untouched).

H143 (rule m: participation's on-field lists are known after the season only, so this is the retrospective form):
  - every regular-season target (a pass attempt with a receiver) and carry (a rush attempt with a rusher) whose
    player was on the field as a RB, FB, WR or TE; the play's other on-field RB/FB/WR/TE are the ones who didn't get it;
  - a logistic model, fit per season on the seasons before (2017 on: the role table needs a finished season), gives
    each on-field skill player his chance; chances are scaled to sum to 1 on each play;
  - inputs: his position; his role table from his previous season (roles-archetypes: snap share, targets a pass
    play, carries a run play, depth; missing for rookies: the position's median and a flag); the play's situation
    (down, distance, shotgun, red zone, score, the personnel: how many WR, TE, RB are on), each crossed with position;
  - a player-game's expected targets and carries = the sum of his chances; their variance = the sum of p(1-p).
H145: a starter (60%+ of the team's snaps over its previous 3 games, or the team's top back) who misses a game the
team plays, having played its previous game. Who takes his snaps among the teammates who play (RB, WR, TE with a
share in the previous 3 games): the next man up (the highest previous share at his position, starters aside), the
nearest role (roles' coordinates z0-z3, last season; z4 and z5 drift in meaning, registry), or everyone by share.

Run from pcf/:  python projects/player-opportunity/explore/third_look.py > projects/player-opportunity/explore/third_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl
from scipy.stats import poisson
from sklearn.linear_model import LogisticRegression

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
FIRST, LAST = 2016, 2024
SKILL = {"RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE"}
TEST = list(range(2019, 2025))
rng = np.random.default_rng(get_config().seed)
OUT = get_config().zone("interim") / "player-opportunity"
g = Gateway()
src = g.source


def pct(x):
    return f"{100 * x:+.2f}%"


def walk(df, y, feats, seasons=TEST, key=("gsis_id", "game_id")):
    out = []
    for s in seasons:
        tr, te = df.filter(c("season") < s), df.filter(c("season") == s)
        X = np.column_stack([np.ones(tr.height), *[tr[x].to_numpy() for x in feats]])
        b = np.linalg.lstsq(X, tr[y].to_numpy(), rcond=None)[0]
        Xe = np.column_stack([np.ones(te.height), *[te[x].to_numpy() for x in feats]])
        out.append(te.select(*key, "team_season", "season", y).with_columns(pred=pl.Series(Xe @ b)))
    return pl.concat(out)


def gain(a, b, y, key=("gsis_id", "game_id"), draws=1000):
    j = a.join(b.select(*key, pred_b="pred"), on=list(key))
    ea, eb = ((j[y] - j["pred"]) ** 2).to_numpy(), ((j[y] - j["pred_b"]) ** 2).to_numpy()
    u, inv = np.unique(j["team_season"].to_numpy(), return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    bs = [1 - sa[p].sum() / sb[p].sum() for p in (rng.integers(0, len(u), len(u)) for _ in range(draws))]
    lo, hi = np.quantile(bs, [0.05, 0.95])
    per = j.with_columns(ea=pl.Series(ea), eb=pl.Series(eb)).group_by("season").agg(g=1 - c("ea").sum() / c("eb").sum()).sort("season")
    return 1 - sa.sum() / sb.sum(), lo, hi, per


def show(label, gg):
    seasons = " ".join(f"{s % 100:02d}:{100 * v:+.1f}" for s, v in gg[3].iter_rows())
    print(f"  {label:70s}: {pct(gg[0])} (90% {pct(gg[1])} to {pct(gg[2])})  {'counts' if gg[1] > 0 else 'tie' if gg[2] > 0 else 'worse'}  [{seasons}]")


# ---------------------------------------------------------------- the role table, from each player's previous season
roles = g.output("roles-archetypes", 1).filter(c("side") == "offense")
roles = roles.sort("gsis_id", "season", "snaps", descending=[False, False, True]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
RT = ["t0_snap_share", "t1_tgt_per_pass", "t2_car_per_run", "t3_adot"]
ZC = ["z0", "z1", "z2", "z3"]
prev_role = roles.select("gsis_id", *RT, *ZC, season=c("season") + 1)

# ---------------------------------------------------------------- H143: the plays and who was on
print("== H143: opportunity chances (2017-2024 plays; tests 2019-2024)")
pb = src.part("play", "pbp").filter((c("season_type") == "REG") & c("season").is_between(2017, LAST) & (c("two_point_attempt").fill_null(0) == 0))
pb = pb.filter(((c("pass_attempt") == 1) & c("receiver_player_id").is_not_null()) | ((c("rush_attempt") == 1) & c("rusher_player_id").is_not_null() & (c("qb_dropback").fill_null(0) == 0)))
pb = pb.select(
    "game_id", "play_id", "season", "week", "posteam", "down", "ydstogo", "shotgun", "yardline_100", "score_differential",
    kind=pl.when(c("pass_attempt") == 1).then(pl.lit("t")).otherwise(pl.lit("c")),
    who=pl.when(c("pass_attempt") == 1).then(c("receiver_player_id")).otherwise(c("rusher_player_id")),
)
of = src.part("player_play", "on_field").filter((c("side") == "offense") & c("position").is_in(list(SKILL)) & c("season").is_between(2017, LAST))
of = of.select("game_id", "play_id", "gsis_id", pos=c("position").replace_strict(SKILL)).unique(["game_id", "play_id", "gsis_id"], keep="first", maintain_order=True)
pp = pb.join(of, on=["game_id", "play_id"], how="inner")
pp = pp.with_columns(got=(c("gsis_id") == c("who")).cast(pl.Int8))
ok = pp.group_by("game_id", "play_id").agg(hit=c("got").sum())
print(f"  plays with an on-field list: {ok.height:,}; the opportunity went to an on-field RB/WR/TE on {(ok['hit'] == 1).mean():.3f} of them (the rest dropped: QB carries kept out, mislabels)")
pp = pp.join(ok.filter(c("hit") == 1).select("game_id", "play_id"), on=["game_id", "play_id"])
pers = pp.group_by("game_id", "play_id").agg(n_wr=(c("pos") == "WR").sum(), n_te=(c("pos") == "TE").sum(), n_rb=(c("pos") == "RB").sum())
pp = pp.join(pers, on=["game_id", "play_id"]).join(prev_role, on=["gsis_id", "season"], how="left")
pp = pp.with_columns(rookie=c("t1_tgt_per_pass").is_null().cast(pl.Float64))
pp = pp.with_columns([c(x).fill_null(c(x).median().over("pos")) for x in RT])
pp = pp.with_columns(
    wr=(c("pos") == "WR").cast(pl.Float64), te=(c("pos") == "TE").cast(pl.Float64),
    d3=(c("down") >= 3).cast(pl.Float64), short=(c("ydstogo") <= 3).cast(pl.Float64), long=(c("ydstogo") >= 8).cast(pl.Float64),
    rz=(c("yardline_100") <= 20).cast(pl.Float64), sg=c("shotgun").fill_null(0).cast(pl.Float64),
    lead=(c("score_differential").fill_null(0).clip(-21, 21) / 7.0),
)
SIT = ["d3", "short", "long", "rz", "sg", "lead", "n_wr", "n_te", "n_rb"]
BASE = ["wr", "te", "rookie", *RT]
pp = pp.with_columns(*[(c(s) * c(p)).alias(f"{s}_{p}") for s in SIT for p in ("wr", "te")], *[(c(r) * c(s)).alias(f"{r}_{s}") for r in ("t1_tgt_per_pass", "t2_car_per_run") for s in ("d3", "rz", "sg", "lead")])
FE = BASE + SIT + [f"{s}_{p}" for s in SIT for p in ("wr", "te")] + [f"{r}_{s}" for r in ("t1_tgt_per_pass", "t2_car_per_run") for s in ("d3", "rz", "sg", "lead")]
pp = pp.sort("game_id", "play_id", "gsis_id")
preds = []
for s in range(2018, LAST + 1):
    for kind in ("t", "c"):
        tr = pp.filter((c("season") < s) & (c("kind") == kind))
        te = pp.filter((c("season") == s) & (c("kind") == kind))
        X = tr.select(FE).to_numpy().astype(float)
        mu, sd = X.mean(0), X.std(0) + 1e-9
        m = LogisticRegression(C=1.0, max_iter=2000).fit((X - mu) / sd, tr["got"].to_numpy())
        p = m.predict_proba((te.select(FE).to_numpy().astype(float) - mu) / sd)[:, 1]
        preds.append(te.select("game_id", "play_id", "gsis_id", "season", "kind", "got").with_columns(p=pl.Series(p)))
ch = pl.concat(preds).with_columns(p=c("p") / c("p").sum().over("game_id", "play_id"))
ll = ch.group_by("kind").agg(
    ll=(pl.when(c("got") == 1).then(c("p").log()).otherwise(0.0)).sum() / c("got").sum(),
    ll0=(pl.when(c("got") == 1).then((1 / pl.len().over("game_id", "play_id")).log()).otherwise(0.0)).sum() / c("got").sum(),
)
for k, l1, l0 in ll.sort("kind").iter_rows():
    print(f"  {'targets' if k == 't' else 'carries'}: log score a play {l1:.3f} against {l0:.3f} for an even split among the on-field players (2018-2024, each season fit on the ones before)")
xg = ch.group_by("gsis_id", "game_id").agg(
    x_t=pl.when(c("kind") == "t").then(c("p")).otherwise(0.0).sum(), x_c=pl.when(c("kind") == "c").then(c("p")).otherwise(0.0).sum(),
    v_t=pl.when(c("kind") == "t").then(c("p") * (1 - c("p"))).otherwise(0.0).sum(), v_c=pl.when(c("kind") == "c").then(c("p") * (1 - c("p"))).otherwise(0.0).sum(),
)
pg = pl.read_parquet(OUT / "player_games.parquet").filter(c("season") >= 2018).join(xg, on=["gsis_id", "game_id"], how="left")
pg = pg.with_columns(pl.col("x_t", "x_c", "v_t", "v_c").fill_null(0.0)).sort("gsis_id", "season", "week")
print(f"  player-games with chances: {pg.filter(c('x_t') + c('x_c') > 0).height:,}; expected against actual, r: targets {np.corrcoef(pg['x_t'], pg['targets'])[0, 1]:.3f}, carries {np.corrcoef(pg['x_c'], pg['carries'])[0, 1]:.3f}")
for x in ("targets", "carries", "x_t", "x_c", "v_t", "v_c", "snap_share"):
    pg = pg.with_columns(c(x).shift(1).rolling_mean(8, min_samples=1).over("gsis_id").alias(f"{x}_r"))
pg = pg.with_columns(
    snap_last=c("snap_share").shift(1).over("gsis_id"), hist=pl.int_range(pl.len()).over("gsis_id"),
    xt_var=c("x_t").shift(1).rolling_var(8, min_samples=2).over("gsis_id"),
)
rows = pg.filter(c("hist") >= 3).drop_nulls(["snap_last"]).with_columns(xt_var=c("xt_var").fill_null(0.0))
rows = rows.with_columns(opps=c("targets") + c("carries"))
snap = ["snap_last", "snap_share_r"]
print(f"  forecast rows (3+ earlier games since 2018): {rows.filter(c('season') >= 2019).height:,}")
for y, cnt, exp in (("targets", ["targets_r"], ["x_t_r"]), ("carries", ["carries_r"], ["x_c_r"]), ("opps", ["targets_r", "carries_r"], ["x_t_r", "x_c_r"])):
    base = walk(rows, y, cnt + snap)
    show(f"{y}: summed chances in place of the counts (both beside snaps)", gain(walk(rows, y, exp + snap), base, y))
    show(f"{y}: summed chances beside the counts", gain(walk(rows, y, cnt + exp + snap), base, y))
print("  80% ranges for next game's targets (2019-2024): Poisson on his last-8 targets, against the chances' own variance")
z = rows.filter(c("season") >= 2019)
lam = np.maximum(z["targets_r"].to_numpy(), 0.05)
yv = z["targets"].to_numpy()
lo_p, hi_p = poisson.ppf(0.1, lam), poisson.ppf(0.9, lam)
mu = z["x_t_r"].to_numpy()
sdv = np.sqrt(z["v_t_r"].to_numpy() + z["xt_var"].to_numpy())
lo_x, hi_x = np.floor(mu - 1.2816 * sdv + 0.5), np.ceil(mu + 1.2816 * sdv - 0.5)
for lab, lo, hi in (("Poisson on the counts", lo_p, hi_p), ("the chances' variance (+ their game-to-game spread)", np.maximum(lo_x, 0), hi_x)):
    print(f"    {lab:52s}: covers {np.mean((yv >= lo) & (yv <= hi)):.3f}; mean width {np.mean(hi - lo):.2f} targets")

# ---------------------------------------------------------------- H145: a missing starter's snaps
print("\n== H145: who takes a missing starter's snaps (2017-2024)")
pg2 = pl.read_parquet(OUT / "player_games.parquet").filter(c("season") >= 2017)
sched = src.part("team_game", "schedule").filter(c("game_type") == "REG").select("game_id", "team", "season", "week").sort("team", "season", "week")
sched = sched.with_columns(tg=pl.int_range(pl.len()).over("team", "season"))
grid = pg2.select("gsis_id", "game_id", "team", "season", "pos", "snap_share").join(sched.select("game_id", "team", "tg"), on=["game_id", "team"])
# each player's share in the team's previous 3 games (0 when he didn't play), at every team-game of the season
roster_ts = grid.select("gsis_id", "team", "season", "pos").unique(["gsis_id", "team", "season"], keep="first", maintain_order=True)
full = roster_ts.join(sched.select("game_id", "team", "season", "tg"), on=["team", "season"]).join(grid.select("gsis_id", "game_id", "snap_share"), on=["gsis_id", "game_id"], how="left")
full = full.with_columns(played=c("snap_share").is_not_null(), snap_share=c("snap_share").fill_null(0.0)).sort("gsis_id", "team", "season", "tg")
full = full.with_columns(
    prev3=c("snap_share").shift(1).rolling_mean(3, min_samples=3).over("gsis_id", "team", "season"),
    played_last=c("played").shift(1).over("gsis_id", "team", "season"),
    played_ever_after=c("played").reverse().cum_max().reverse().over("gsis_id", "team", "season"),
)
full = full.with_columns(rank_rb=pl.when(c("pos") == "RB").then(c("prev3").rank("ordinal", descending=True).over("game_id", "team", "pos")))
full = full.with_columns(starter=(c("prev3") >= 0.6) | ((c("pos") == "RB") & (c("rank_rb") == 1) & (c("prev3") >= 0.4)))
out = full.filter(c("starter") & ~c("played") & c("played_last").fill_null(False))
print(f"  starters missing a game they'd played the week before: {out.height:,} (by position {dict(out.group_by('pos').len().sort('pos').iter_rows())})")
cand = full.filter(c("played") & c("prev3").is_not_null() & ~c("starter"))
ev = out.select("game_id", "team", "season", out_id="gsis_id", out_pos="pos", out_prev3="prev3").join(cand, on=["game_id", "team", "season"])
ev = ev.with_columns(gain_snap=c("snap_share") - c("prev3"), same_pos=(c("pos") == c("out_pos")).cast(pl.Float64))
ev = ev.with_columns(nmu=((c("prev3") == c("prev3").filter(c("pos") == c("out_pos")).max().over("game_id", "team", "out_id")) & (c("pos") == c("out_pos"))).cast(pl.Float64))
zc = prev_role.select("gsis_id", "season", *ZC)
ev = ev.join(zc, on=["gsis_id", "season"], how="left").join(zc.rename({"gsis_id": "out_id", **{z: f"o_{z}" for z in ZC}}), on=["out_id", "season"], how="left")
ev = ev.with_columns(dist=sum((c(z) - c(f"o_{z}")) ** 2 for z in ZC).sqrt())
# the missing starter needs coordinates; a teammate without them (a rookie, or under last season's snaps) gets the
# farthest distance seen and a flag, so he can't be the nearest role
evd = ev.filter(c("o_z0").is_not_null() & c("dist").is_not_null().any().over("game_id", "team", "out_id"))
evd = evd.with_columns(no_role=c("dist").is_null().cast(pl.Float64), dist=c("dist").fill_null(c("dist").max()))
evd = evd.with_columns(closest=((c("dist") == c("dist").min().over("game_id", "team", "out_id")) & (c("no_role") == 0)).cast(pl.Float64), team_season=c("team") + c("season").cast(pl.String))
evd = evd.with_columns(top=(c("gain_snap") == c("gain_snap").max().over("game_id", "team", "out_id")).cast(pl.Float64))
n_ev = evd.select("game_id", "team", "out_id").unique().height
print(f"  absences where the missing starter has role coordinates from last season: {n_ev:,} ({evd.height:,} teammate rows; {evd['no_role'].mean():.2f} of teammates have none)")
ag = evd.group_by("game_id", "team", "out_id").agg(
    nmu_top=(c("nmu") * c("top")).max(), close_top=(c("closest") * c("top")).max(), same=(c("nmu") * c("closest")).max(),
)
print(f"  the biggest snap gainer was the next man up in {ag['nmu_top'].mean():.2f} of absences, the nearest role in {ag['close_top'].mean():.2f}; they were the same player in {ag['same'].mean():.2f}")
evd = evd.with_columns(neg_dist=-c("dist"))
for lab, a, b in (
    ("the nearest role, beside the next man up, his position and his share", ["nmu", "same_pos", "prev3", "no_role", "closest", "neg_dist"], ["nmu", "same_pos", "prev3", "no_role"]),
    ("the next man up, beside the nearest role, his position and his share", ["nmu", "same_pos", "prev3", "no_role", "closest", "neg_dist"], ["same_pos", "prev3", "no_role", "closest", "neg_dist"]),
):
    show(f"snap gain: {lab}", gain(walk(evd, "gain_snap", a, key=("game_id", "out_id", "gsis_id")), walk(evd, "gain_snap", b, key=("game_id", "out_id", "gsis_id")), "gain_snap", key=("game_id", "out_id", "gsis_id")))
X = evd.filter(c("season") < 2025).select("nmu", "same_pos", "prev3", "no_role", "closest", "neg_dist").to_numpy().astype(float)
bcoef = np.linalg.lstsq(np.column_stack([np.ones(len(X)), X]), evd["gain_snap"].to_numpy(), rcond=None)[0]
print(f"  all seasons' fit, points of snap share gained: next man up {100 * bcoef[1]:+.1f}, same position {100 * bcoef[2]:+.1f}, nearest role {100 * bcoef[5]:+.1f}, a unit closer {100 * bcoef[6]:+.1f}")

print("  The stand-in's targets (2022-2024): designed ones follow the starter's role, undesigned ones the stand-in's efficiency?")
oq = src.part("player_game", "opportunity").join(src.part("game", "schedule").filter(c("game_type") == "REG").select("game_id"), on="game_id")
eff = oq.group_by("gsis_id", "season").agg(t=c("oq_targets").sum(), yoe=(c("oq_rec_yards") - c("oq_rec_yards_exp")).sum()).with_columns(yoe_t=c("yoe") / (c("t") + 40), season=c("season") + 1)
pgf = pl.read_parquet(OUT / "player_games.parquet").filter(c("season") >= 2022).sort("gsis_id", "season", "week")
pgf = pgf.with_columns(des_r=c("des").shift(1).rolling_mean(3, min_samples=1).over("gsis_id", "team", "season"), und_r=c("und").shift(1).rolling_mean(3, min_samples=1).over("gsis_id", "team", "season"))
st = evd.filter((c("season") >= 2022) & ((c("nmu") == 1) | (c("closest") == 1))).select("game_id", "team", "season", "gsis_id", "out_id").unique()
st = st.join(pgf.select("gsis_id", "game_id", "des", "und", "des_r", "und_r"), on=["gsis_id", "game_id"])
od = pgf.select(out_id="gsis_id", season="season", team="team", week="week", o_des="des").group_by("out_id", "season", "team").agg(o_des_pg=c("o_des").mean())
st = st.join(od, on=["out_id", "season", "team"], how="left").join(eff.select("gsis_id", "season", "yoe_t"), on=["gsis_id", "season"], how="left")
st = st.drop_nulls(["des_r", "o_des_pg", "yoe_t"]).with_columns(d_des=c("des") - c("des_r"), d_und=c("und") - c("und_r")).sort("game_id", "gsis_id", "out_id")
if st.height > 20:
    print(f"    stand-ins with every input: {st.height}; r(designed gain, the starter's designed targets a game) {np.corrcoef(st['d_des'], st['o_des_pg'])[0, 1]:+.3f}; r(undesigned gain, the stand-in's efficiency) {np.corrcoef(st['d_und'], st['yoe_t'])[0, 1]:+.3f}; r(designed gain, efficiency) {np.corrcoef(st['d_des'], st['yoe_t'])[0, 1]:+.3f}")
    xs = st.select("d_des", "o_des_pg", "d_und", "yoe_t").to_numpy().astype(float)
    bs = []
    for _ in range(1000):
        i = rng.integers(0, len(xs), len(xs))
        bs.append((np.corrcoef(xs[i, 0], xs[i, 1])[0, 1], np.corrcoef(xs[i, 2], xs[i, 3])[0, 1]))
    bs = np.array(bs)
    print(f"    90% intervals: designed-role r {np.quantile(bs[:, 0], 0.05):+.3f} to {np.quantile(bs[:, 0], 0.95):+.3f}; undesigned-efficiency r {np.quantile(bs[:, 1], 0.05):+.3f} to {np.quantile(bs[:, 1], 0.95):+.3f}")
