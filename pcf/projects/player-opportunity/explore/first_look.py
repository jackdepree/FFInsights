# ruff: noqa: E501
"""player-opportunity, the first look (2026-11-30): the noise ceiling, then H141 (designed opportunities repeat),
H142 (ability confounds undesigned opportunity) and H146 (schemes design the spread). Discovery only, 2016-2024
(the 2025 vault untouched). Pass rules: BRIEF.md, "Pass rules", written before this ran.

Rows:
  - player-games, regular season, running backs (FB included), wide receivers and tight ends (the game's roster
    position), who played (offense snaps > 0). Targets: pass attempts with a receiver; carries: rush attempts with a
    rusher; two-point tries left out.
  - FTN's read (`read_thrown`, 2022-2024): designed = the first read ('1') or a designed throw ('DES'); undesigned =
    the second read ('2'), a checkdown ('CHK') or the scramble drill ('SD'); other = no read label.
  - snap share = the player's offense snaps / the team's most offense snaps by any player that game.
  - history: a player's last 8 games played (any team, from 2016; for the read types, from 2022).
The player-game frame is saved to data/interim/player-opportunity/ for the later looks.

Run from pcf/:  python projects/player-opportunity/explore/first_look.py > projects/player-opportunity/explore/first_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
FIRST, LAST, FTN0 = 2016, 2024, 2022
POS = {"RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE"}
rng = np.random.default_rng(get_config().seed)
OUT = get_config().zone("interim") / "player-opportunity"
OUT.mkdir(parents=True, exist_ok=True)
src = Gateway().source


def pct(x):
    return f"{100 * x:+.2f}%"


# ---------------------------------------------------------------- the player-game frame
pb = src.part("play", "pbp").filter((c("season_type") == "REG") & c("season").is_between(FIRST, LAST) & (c("two_point_attempt").fill_null(0) == 0))
pb = pb.select("game_id", "play_id", "season", "week", "posteam", "pass_attempt", "rush_attempt", "receiver_player_id", "rusher_player_id")
ftn = src.part("play", "ftn").select("game_id", "play_id", read=c("read_thrown").str.strip_chars())
pb = pb.join(ftn, on=["game_id", "play_id"], how="left").with_columns(
    kind=pl.when(c("read").is_in(["1", "DES"])).then(pl.lit("des")).when(c("read").is_in(["2", "CHK", "SD"])).then(pl.lit("und")).otherwise(pl.lit("oth"))
)
tg = pb.filter((c("pass_attempt") == 1) & c("receiver_player_id").is_not_null())
tgt = tg.group_by("game_id", gsis_id="receiver_player_id").agg(
    targets=pl.len(), des=(c("kind") == "des").sum(), und=(c("kind") == "und").sum(), oth=(c("kind") == "oth").sum()
)
car = pb.filter((c("rush_attempt") == 1) & c("rusher_player_id").is_not_null()).group_by("game_id", gsis_id="rusher_player_id").agg(carries=pl.len())
team_plays = pb.group_by("game_id", team="posteam").agg(
    team_targets=((c("pass_attempt") == 1) & c("receiver_player_id").is_not_null()).sum(),
    team_carries=((c("rush_attempt") == 1) & c("rusher_player_id").is_not_null()).sum(),
    team_des=((c("pass_attempt") == 1) & c("receiver_player_id").is_not_null() & (c("kind") == "des")).sum(),
    team_und=((c("pass_attempt") == 1) & c("receiver_player_id").is_not_null() & (c("kind") == "und")).sum(),
)
ro = src.part("player_game", "roster").filter(c("season").is_between(FIRST, LAST) & c("position").is_in(list(POS))).select("gsis_id", "game_id", "season", "week", "team", "position")
ro = ro.with_columns(pos=c("position").replace_strict(POS)).unique(["gsis_id", "game_id"], keep="first", maintain_order=True)
sn = src.part("player_game", "snaps").select("gsis_id", "game_id", "offense_snaps")
team_snaps = src.part("player_game", "snaps").join(src.part("player_game", "roster").select("gsis_id", "game_id", "team"), on=["gsis_id", "game_id"]).group_by("game_id", "team").agg(team_snaps=c("offense_snaps").max())
sched = src.part("game", "schedule").filter((c("game_type") == "REG") & c("season").is_between(FIRST, LAST)).select("game_id")
pg = (
    ro.join(sched, on="game_id").join(sn, on=["gsis_id", "game_id"], how="left").filter(c("offense_snaps") > 0)
    .join(team_snaps, on=["game_id", "team"], how="left").join(team_plays, on=["game_id", "team"], how="left")
    .join(tgt, on=["game_id", "gsis_id"], how="left").join(car, on=["game_id", "gsis_id"], how="left")
    .with_columns(pl.col("targets", "des", "und", "oth", "carries").fill_null(0), snap_share=c("offense_snaps") / c("team_snaps"))
    .with_columns(opps=c("targets") + c("carries"))
    .sort("gsis_id", "season", "week")
)
pg = pg.with_columns(k=pl.int_range(pl.len()).over("gsis_id"), team_season=c("team") + c("season").cast(pl.String))
pg.write_parquet(OUT / "player_games.parquet")
print(f"player-games {pg.height:,} ({pg['season'].min()}-{pg['season'].max()}); by position {dict(pg.group_by('pos').len().sort('pos').iter_rows())}")
chk = src.part("player_game", "opportunity").select("gsis_id", "game_id", "oq_targets", "oq_carries").join(pg.select("gsis_id", "game_id", "targets", "carries"), on=["gsis_id", "game_id"])
print(f"check against opportunity-quality's counts: targets match {((chk['oq_targets'] == chk['targets']).mean()):.3f}, carries {((chk['oq_carries'] == chk['carries']).mean()):.3f} of {chk.height:,} rows")
f = pg.filter(c("season") >= FTN0)
print(f"2022-2024 targets by read: designed {f['des'].sum():,} ({f['des'].sum() / f['targets'].sum():.2f}), undesigned {f['und'].sum():,} ({f['und'].sum() / f['targets'].sum():.2f}), no label {f['oth'].sum():,}")
print(f.group_by("pos").agg(des=c("des").sum() / c("targets").sum(), und=c("und").sum() / c("targets").sum(), tpg=c("targets").mean()).sort("pos"))


def roll(df, cols, n=8, by="gsis_id"):
    """Each column's mean over the player's previous n rows (this one excluded), with the count of rows."""
    df = df.sort(by, "season", "week")
    return df.with_columns(
        *[c(x).shift(1).rolling_mean(n, min_samples=1).over(by).alias(f"{x}_r") for x in cols],
        hist=pl.int_range(pl.len()).over(by).clip(0, n),
    )


def walk(df, y, feats, seasons):
    out = []
    for s in seasons:
        tr, te = df.filter(c("season") < s), df.filter(c("season") == s)
        X = np.column_stack([np.ones(tr.height), *[tr[x].to_numpy() for x in feats]])
        b = np.linalg.lstsq(X, tr[y].to_numpy(), rcond=None)[0]
        Xe = np.column_stack([np.ones(te.height), *[te[x].to_numpy() for x in feats]])
        out.append(te.select("gsis_id", "game_id", "team_season", y).with_columns(pred=pl.Series(Xe @ b)))
    return pl.concat(out), b


def gain(a, b, y, draws=1000):
    j = a.join(b.select("gsis_id", "game_id", pred_b="pred"), on=["gsis_id", "game_id"])
    ea, eb = ((j[y] - j["pred"]) ** 2).to_numpy(), ((j[y] - j["pred_b"]) ** 2).to_numpy()
    u, inv = np.unique(j["team_season"].to_numpy(), return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    bs = [1 - sa[p].sum() / sb[p].sum() for p in (rng.integers(0, len(u), len(u)) for _ in range(draws))]
    lo, hi = np.quantile(bs, [0.05, 0.95])
    return 1 - sa.sum() / sb.sum(), lo, hi


def show(label, g):
    print(f"  {label:66s}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])})  {'counts' if g[1] > 0 else 'tie' if g[2] > 0 else 'worse'}")


def corr_boot(df, a, b, cluster, draws=1000):
    x, y = df[a].to_numpy().astype(float), df[b].to_numpy().astype(float)
    u, inv = np.unique(df[cluster].to_numpy(), return_inverse=True)
    groups = [np.flatnonzero(inv == i) for i in range(len(u))]
    r0 = np.corrcoef(x, y)[0, 1]
    bs = []
    for _ in range(draws):
        idx = np.concatenate([groups[i] for i in rng.integers(0, len(u), len(u))])
        bs.append(np.corrcoef(x[idx], y[idx])[0, 1])
    return r0, *np.quantile(bs, [0.05, 0.95])


# ---------------------------------------------------------------- the noise ceiling (next game's targets and opportunities)
print("\n== The noise ceiling: next game's targets and opportunities (targets + carries), 2019-2024 player-games played")
nc = roll(pg, ["targets", "opps"]).filter((c("season") >= 2019) & (c("hist") >= 3))
for y in ("targets", "opps"):
    nc = nc.with_columns(
        base=c(y).mean().over("pos", "season"),
        oracle=((c(y).sum() - c(y)) / (pl.len() - 1)).over("gsis_id", "season", "team"),
        n_season=pl.len().over("gsis_id", "season", "team"),
    )
    z = nc.filter(c("n_season") >= 4)
    e_base = ((z[y] - z["base"]) ** 2).mean()
    e_or = ((z[y] - z["oracle"]) ** 2).mean()
    e_r8 = ((z[y] - z[f"{y}_r"]) ** 2).mean()
    print(f"  {y}: league (position) average's squared error {e_base:.2f}; the hindsight oracle (his same-season mean, this game left out) removes {pct(1 - e_or / e_base)}; his last-8 mean removes {pct(1 - e_r8 / e_base)}")
    ps = pg.filter(c("season") >= 2019).with_columns(half=pl.int_range(pl.len()).over("gsis_id", "season", "team") % 2)
    h = ps.group_by("gsis_id", "season", "team", "half").agg(m=c(y).mean(), n=pl.len()).filter(c("n") >= 4)
    h = h.pivot(on="half", index=["gsis_id", "season", "team"], values="m").drop_nulls()
    print(f"    split-half (odd and even games in a season, 4+ each): r {np.corrcoef(h['0'].to_numpy(), h['1'].to_numpy())[0, 1]:.3f} over {h.height:,} player-seasons")
print("  The fits here are least squares (no seeds); their only noise is the bootstrap, 1,000 team-season draws.")

# ---------------------------------------------------------------- H141: designed opportunities repeat, undesigned don't
print("\n== H141: designed targets repeat, undesigned ones are noise (2022-2024)")
f = pg.filter(c("season") >= FTN0).sort("gsis_id", "season", "week")
pairs = f.with_columns(
    nx_des=c("des").shift(-1).over("gsis_id", "season", "team"), nx_und=c("und").shift(-1).over("gsis_id", "season", "team"),
    nx_tg=c("targets").shift(-1).over("gsis_id", "season", "team"),
).drop_nulls("nx_des")
print(f"  next-game pairs (same player, team and season): {pairs.height:,}")
for grp in (["WR", "TE"], ["RB"], ["WR"], ["TE"]):
    z = pairs.filter(c("pos").is_in(grp))
    rd = corr_boot(z, "des", "nx_des", "team_season")
    ru = corr_boot(z, "und", "nx_und", "team_season")
    x = z.select("team_season", "des", "nx_des", "und", "nx_und")
    u, inv = np.unique(x["team_season"].to_numpy(), return_inverse=True)
    groups = [np.flatnonzero(inv == i) for i in range(len(u))]
    a = x.to_numpy()[:, 1:].astype(float)
    bs = []
    for _ in range(1000):
        idx = np.concatenate([groups[i] for i in rng.integers(0, len(u), len(u))])
        bs.append(np.corrcoef(a[idx, 0], a[idx, 1])[0, 1] - np.corrcoef(a[idx, 2], a[idx, 3])[0, 1])
    lo, hi = np.quantile(bs, [0.05, 0.95])
    print(f"  {'+'.join(grp):6s} game-to-game r: designed {rd[0]:.3f}, undesigned {ru[0]:.3f}; difference {rd[0] - ru[0]:+.3f} (90% {lo:+.3f} to {hi:+.3f}); per game: designed {z['des'].mean():.2f}, undesigned {z['und'].mean():.2f}")

print("  Per target (so volume doesn't decide it): split-half r of each type per game, and k = the targets at which a player's rate is half signal")
hs = f.with_columns(half=pl.int_range(pl.len()).over("gsis_id", "season", "team") % 2)
for grp in (["WR", "TE"], ["RB"]):
    h = hs.filter(c("pos").is_in(grp)).group_by("gsis_id", "season", "team", "half").agg(des=c("des").mean(), und=c("und").mean(), n=pl.len())
    h = h.filter(c("n") >= 4)
    for kind in ("des", "und"):
        p = h.pivot(on="half", index=["gsis_id", "season", "team"], values=kind).drop_nulls()
        r = np.corrcoef(p["0"].to_numpy(), p["1"].to_numpy())[0, 1]
        n_half = float(h[kind].mean() * h["n"].mean())
        print(f"    {'+'.join(grp):6s} {kind}: split-half r {r:.3f} ({p.height} player-seasons), {n_half:.1f} {kind} targets a half: k = {n_half * (1 - r) / r:.1f} targets")

print("  Pays? next game's targets, walk-forward (2023 fit on 2022, 2024 on 2022-2023), rows with 3+ games since 2022")
fr = roll(f, ["targets", "des", "und", "oth", "snap_share"]).filter(c("hist") >= 3)
for grp in (["WR", "TE"], ["RB"], ["RB", "WR", "TE"]):
    z = fr.filter(c("pos").is_in(grp))
    base, _ = walk(z, "targets", ["targets_r"], [2023, 2024])
    split, b = walk(z, "targets", ["des_r", "und_r", "oth_r"], [2023, 2024])
    show(f"{'+'.join(grp)}: designed and undesigned apart, against plain targets", gain(split, base, "targets"))
    print(f"      the 2024 fit's weights a target: designed {b[1]:.3f}, undesigned {b[2]:.3f} (undesigned counts {b[2] / b[1]:.2f} of a designed one)")
    base2, _ = walk(z, "targets", ["targets_r", "snap_share_r"], [2023, 2024])
    split2, _ = walk(z, "targets", ["des_r", "und_r", "oth_r", "snap_share_r"], [2023, 2024])
    show(f"{'+'.join(grp)}: the same, both beside his snap share", gain(split2, base2, "targets"))

# ---------------------------------------------------------------- H142: ability confounds undesigned opportunity
print("\n== H142: undesigned share follows a player's efficiency more than designed share does (2022-2024)")
oq = src.part("player_game", "opportunity").join(src.part("game", "schedule").filter(c("game_type") == "REG").select("game_id"), on="game_id")
eff = oq.group_by("gsis_id", "season").agg(
    t=c("oq_targets").sum(), yoe=(c("oq_rec_yards") - c("oq_rec_yards_exp")).sum(), coe=(c("oq_catches") - c("oq_catch_exp")).sum()
).with_columns(yoe_t=c("yoe") / (c("t") + 40), coe_t=c("coe") / (c("t") + 40), season=c("season") + 1)  # last season's, pulled toward 0 by 40 targets
ps = f.group_by("gsis_id", "season", "team", "pos").agg(
    des=c("des").sum(), und=c("und").sum(), g=pl.len(), snap=c("snap_share").mean(), team_des=c("team_des").sum(), team_und=c("team_und").sum()
).with_columns(des_sh=c("des") / c("team_des"), und_sh=c("und") / c("team_und"))
ps = ps.join(eff.select("gsis_id", "season", "t", "yoe_t", "coe_t"), on=["gsis_id", "season"]).filter((c("t") >= 20) & (c("g") >= 6))
for grp in (["WR", "TE"], ["RB"]):
    z = ps.filter(c("pos").is_in(grp)).sort("gsis_id", "season", "team")
    # snap share partialled out of each share, so the role's playing time doesn't carry it
    S = np.column_stack([np.ones(z.height), z["snap"].to_numpy()])
    res = {k: z[k].to_numpy() - S @ np.linalg.lstsq(S, z[k].to_numpy(), rcond=None)[0] for k in ("des_sh", "und_sh")}
    z = z.with_columns(des_res=pl.Series(res["des_sh"]), und_res=pl.Series(res["und_sh"]))
    for e in ("yoe_t", "coe_t"):
        for a, b in (("des_sh", "und_sh"), ("des_res", "und_res")):
            x = z.select(e, a, b).to_numpy().astype(float)
            r_a, r_b = np.corrcoef(x[:, 0], x[:, 1])[0, 1], np.corrcoef(x[:, 0], x[:, 2])[0, 1]
            bs = []
            for _ in range(1000):
                i = rng.integers(0, z.height, z.height)
                bs.append(np.corrcoef(x[i, 0], x[i, 2])[0, 1] - np.corrcoef(x[i, 0], x[i, 1])[0, 1])
            lo, hi = np.quantile(bs, [0.05, 0.95])
            lab = "shares" if a == "des_sh" else "shares, snap share partialled out"
            print(f"  {'+'.join(grp):6s} last season's {'yards' if e == 'yoe_t' else 'catches'} over expected a target, against {lab:34s}: designed r {r_a:+.3f}, undesigned {r_b:+.3f}; undesigned minus designed {r_b - r_a:+.3f} (90% {lo:+.3f} to {hi:+.3f}); {z.height} player-seasons")
print("  Pays? next game's undesigned targets, walk-forward, beside his recent designed and undesigned targets and snap share")
fe = fr.join(eff.select("gsis_id", "season", "t", "yoe_t", "coe_t"), on=["gsis_id", "season"], how="left").with_columns(
    yoe_t=c("yoe_t").fill_null(0.0), coe_t=c("coe_t").fill_null(0.0)
)
for grp in (["WR", "TE"], ["RB"]):
    z = fe.filter(c("pos").is_in(grp))
    base, _ = walk(z, "und", ["des_r", "und_r", "snap_share_r"], [2023, 2024])
    new, _ = walk(z, "und", ["des_r", "und_r", "snap_share_r", "yoe_t", "coe_t"], [2023, 2024])
    show(f"{'+'.join(grp)}: + last season's efficiency, on next game's undesigned targets", gain(new, base, "und"))
    base, _ = walk(z, "des", ["des_r", "und_r", "snap_share_r"], [2023, 2024])
    new, _ = walk(z, "des", ["des_r", "und_r", "snap_share_r", "yoe_t", "coe_t"], [2023, 2024])
    show(f"{'+'.join(grp)}: + the same, on next game's designed targets (the comparison)", gain(new, base, "des"))

# ---------------------------------------------------------------- H146: schemes design the spread, not random opportunity
print("\n== H146: a team's designed spread repeats; its undesigned spread is chance (2022-2024)")
tm = f.group_by("team", "season", "gsis_id").agg(des=c("des").sum(), und=c("und").sum())
tm = tm.with_columns(ds=c("des") / c("des").sum().over("team", "season"), us=c("und") / c("und").sum().over("team", "season"))
hhi = tm.group_by("team", "season").agg(hhi_des=(c("ds") ** 2).sum(), hhi_und=(c("us") ** 2).sum(), n_des=c("des").sum(), n_und=c("und").sum()).sort("team", "season")
print(f"  team-seasons {hhi.height}; concentration (sum of squared shares): designed mean {hhi['hhi_des'].mean():.3f} (sd {hhi['hhi_des'].std():.3f}), undesigned {hhi['hhi_und'].mean():.3f} (sd {hhi['hhi_und'].std():.3f})")
# split halves within a season: odd and even games
hg = f.with_columns(half=(c("week").rank("dense").over("team", "season") % 2))
hh = hg.group_by("team", "season", "half", "gsis_id").agg(des=c("des").sum(), und=c("und").sum())
hh = hh.with_columns(ds=c("des") / c("des").sum().over("team", "season", "half"), us=c("und") / c("und").sum().over("team", "season", "half"))
hh = hh.group_by("team", "season", "half").agg(hd=(c("ds") ** 2).sum(), hu=(c("us") ** 2).sum()).sort("team", "season", "half")
for kind in ("hd", "hu"):
    p = hh.pivot(on="half", index=["team", "season"], values=kind).drop_nulls().sort("team", "season")
    a, b = p["0"].to_numpy(), p["1"].to_numpy()
    r = np.corrcoef(a, b)[0, 1]
    copies = []
    for _ in range(19):
        sh = b.copy()
        for s in sorted(set(p["season"].to_list())):
            m = np.flatnonzero(p["season"].to_numpy() == s)
            sh[m] = b[rng.permutation(m)]
        copies.append(np.corrcoef(a, sh)[0, 1])
    print(f"  split-half r ({'designed' if kind == 'hd' else 'undesigned'} concentration, odd and even weeks): {r:+.3f} over {p.height} team-seasons; 19 copies (halves shuffled among teams in a season): max {max(copies):+.3f}, mean {np.mean(copies):+.3f}")
nx = hhi.with_columns(nx_des=c("hhi_des").shift(-1).over("team"), nx_und=c("hhi_und").shift(-1).over("team"), nx_season=c("season").shift(-1).over("team"))
nx = nx.filter(c("nx_season") == c("season") + 1)
coach = src.part("team_game", "pregame").filter(c("season").is_between(FTN0, LAST)).group_by("team", "season").agg(coach=c("coach").mode().sort().first())
nx = nx.join(coach, on=["team", "season"]).join(coach.rename({"coach": "nx_coach", "season": "nx_season"}), on=["team", "nx_season"])
nx = nx.with_columns(same=c("coach") == c("nx_coach"), ts=c("team"))
for kind, a, b in (("designed", "hhi_des", "nx_des"), ("undesigned", "hhi_und", "nx_und")):
    r = corr_boot(nx, a, b, "ts")
    same = nx.filter(c("same"))
    diff = nx.filter(~c("same"))
    print(f"  season to season ({kind}): r {r[0]:+.3f} (90% {r[1]:+.3f} to {r[2]:+.3f}) over {nx.height} team pairs; same coach r {np.corrcoef(same[a].to_numpy(), same[b].to_numpy())[0, 1]:+.3f} ({same.height}), new coach {np.corrcoef(diff[a].to_numpy(), diff[b].to_numpy())[0, 1]:+.3f} ({diff.height})")
print("  The spread follows the players a team has, so a team's repeat is partly its roster; few coach moves in three seasons.")

# ---------------------------------------------------------------- added after the fourth look: is opportunities per snap consistent?
print("\n== (added after the fourth look) Opportunities per snap: his share of the team's targets (carries) over his snap share, 2016-2024")
ps2 = pg.filter(c("snap_share") >= 0.1).with_columns(
    tps=c("targets") / c("team_targets") / c("snap_share"), cps=c("carries") / c("team_carries") / c("snap_share")
).sort("gsis_id", "season", "week")
for grp, m in ((["WR", "TE"], "tps"), (["RB"], "tps"), (["RB"], "cps")):
    z = ps2.filter(c("pos").is_in(grp)).with_columns(nx=c(m).shift(-1).over("gsis_id", "season", "team")).drop_nulls("nx").drop_nans([m, "nx"])
    h = ps2.filter(c("pos").is_in(grp)).with_columns(half=pl.int_range(pl.len()).over("gsis_id", "season", "team") % 2)
    h = h.group_by("gsis_id", "season", "team", "half").agg(v=c(m).mean(), n=pl.len()).filter(c("n") >= 4)
    h = h.pivot(on="half", index=["gsis_id", "season", "team"], values="v").drop_nulls().drop_nans()
    s = ps2.filter(c("pos").is_in(grp)).group_by("gsis_id", "season").agg(v=c(m).mean(), n=pl.len()).filter(c("n") >= 6).sort("gsis_id", "season")
    s = s.with_columns(nv=c("v").shift(-1).over("gsis_id"), ns=c("season").shift(-1).over("gsis_id")).filter(c("ns") == c("season") + 1).drop_nans()
    print(f"  {'+'.join(grp):6s} {'targets' if m == 'tps' else 'carries'} per snap: game to game r {np.corrcoef(z[m], z['nx'])[0, 1]:.3f} ({z.height:,} pairs); split-half r {np.corrcoef(h['0'], h['1'])[0, 1]:.3f} ({h.height:,} player-seasons); season to season r {np.corrcoef(s['v'], s['nv'])[0, 1]:.3f} ({s.height:,})")
