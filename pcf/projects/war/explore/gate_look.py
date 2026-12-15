# ruff: noqa: E501, E702, E731, I001, E402
"""WAR's gate (2026-12-14): does a per-group WAR (the bench's best reader per group) improve on VOE as an
input? Each unit's next-season value a play, on its own last value plus VOE's roster projection, with gate
WAR's roster projection added. Pass rule committed in 1988d85 (BRIEF.md).
Run from pcf/:  python -u projects/war/explore/gate_look.py > projects/war/explore/gate_look.txt
"""

from pcf.core.seal import seal

seal()

import glob
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import polars as pl

from common import RAW, c, ci, fit, load, out, team_seasons, voe_values, war_v0

rng = np.random.default_rng(20261221)
pbp, plays, on = load()
W0, _ = war_v0(plays, on)
X_ = pl.concat([pl.scan_parquet(x).select("game_id", c("play_id").cast(pl.Int64), "qb_dropback", "passer_player_id", "receiver_player_id", "rusher_player_id").collect()
                for s in range(2016, 2025) for x in glob.glob(RAW + f"pbp/season={s}/*.parquet")], how="vertical_relaxed")
P = plays.select("row", "game_id", "play_id", "season", "posteam", "defteam", "epa").join(X_, on=["game_id", "play_id"], how="left")
meta = on.group_by("pid", "season", "side").agg(n=pl.len(), grp=c("grp").first())

# ---------------------------------------------------------------- gate WAR: the reader per group
tq = P.filter(c("qb_dropback") == 1).select("season", pid="passer_player_id", epa="epa")
tr = P.filter(c("qb_dropback") != 1).select("season", pid="rusher_player_id", epa="epa")
tt = P.filter(c("qb_dropback") == 1).select("season", pid="receiver_player_id", epa="epa")
tch = []
for g, T in (("QB", tq), ("RB", tr), ("WR", tt), ("TE", tt)):
    x = T.drop_nulls("pid").group_by("pid", "season").agg(k=pl.len(), e=c("epa").mean()).join(meta.filter((c("side") == "o") & (c("grp") == g)), on=["pid", "season"])
    tch.append(x)
TC = pl.concat(tch)
rp = TC.filter(c("k") >= 50).group_by("season", "grp").agg(rp=c("e").quantile(0.25))
TC = TC.join(rp, on=["season", "grp"]).with_columns(pts=(c("e") - c("rp")) * c("k")).with_columns(rate=c("pts") / c("n")).select("pid", "season", "side", "rate")
pm = []
for s in range(2016, 2025):
    one = fit(plays, on, [s]).with_columns(season=pl.lit(s, pl.Int32))
    pool = fit(plays, on, [x for x in (s - 2, s - 1, s) if x >= 2016]).with_columns(season=pl.lit(s, pl.Int32))
    pm.append(one.join(meta.filter(c("grp").is_in(["OL", "DL"])), on=["pid", "season", "side"]).select("pid", "season", "side", rate="value"))
    pm.append(pool.drop("plays").join(meta.filter(c("grp").is_in(["LB", "DB"])), on=["pid", "season", "side"]).select("pid", "season", "side", rate="value"))
    out(f"  ridge fits for {s} done")
G = pl.concat([TC, *pm], how="vertical_relaxed").join(meta, on=["pid", "season", "side"]).with_columns(g=c("rate") - c("rate").mean().over("season", "grp")).select("pid", "season", "side", "g")
V = voe_values(on).with_columns(v=c("own") / c("plays")).with_columns(v=c("v") - c("v").mean().over("season", "grp")).select("pid", "season", "side", "v")
Wr = W0.with_columns(w=c("rate") - c("rate").mean().over("season", "grp")).select("pid", "season", "side", "w")
R = meta.join(G, on=["pid", "season", "side"], how="left").join(V, on=["pid", "season", "side"], how="left").join(Wr, on=["pid", "season", "side"], how="left").with_columns([c(k).fill_null(0) for k in ("g", "v", "w")])
out("  gate WAR against VOE credited, same player-season (r, 200+ plays): " + "; ".join(f"{g} {np.corrcoef(q['g'], q['v'])[0, 1]:+.2f}" for g in ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"] if (q := R.filter((c("grp") == g) & (c("n") >= 200))).height > 20 and q["v"].std() > 0))

# ---------------------------------------------------------------- roster projections for each unit's next season
cell = on.group_by("pid", "season", "side", "team").agg(n=pl.len())
un = pl.concat([plays.group_by(team="posteam", season="season").agg(N=pl.len(), uv=c("epa").mean()).with_columns(side=pl.lit("o")),
                plays.group_by(team="defteam", season="season").agg(N=pl.len(), uv=-c("epa").mean()).with_columns(side=pl.lit("d"))])
cell = cell.join(un.select("team", "season", "side", "N"), on=["team", "season", "side"]).with_columns(sh=c("n") / c("N"))
prev = R.select("pid", "side", "g", "v", "w", season=c("season") + 1)
proj = cell.join(prev, on=["pid", "season", "side"], how="left").with_columns([c(k).fill_null(0) for k in ("g", "v", "w")])
proj = proj.group_by("team", "season", "side").agg(Pg=(c("g") * c("sh")).sum(), Pv=(c("v") * c("sh")).sum(), Pw=(c("w") * c("sh")).sum())
D = un.join(proj, on=["team", "season", "side"]).join(un.select("team", "side", "uv", season=c("season") + 1).rename({"uv": "uv0"}), on=["team", "season", "side"]).filter(c("season") >= 2017)
out(f"\n== the gate: each unit's next-season value a play ({D.height} unit-transitions, 2016-17 to 2023-24) ==")


def partial(D_, y, base, add, nb=2000):
    """Partial r of y with `add` given `base` (with an intercept and the side); 90% resampled by team."""
    def pr(d):
        Xb = np.column_stack([np.ones(d.height), (d["side"] == "o").to_numpy().astype(float)] + [d[b].to_numpy() for b in base])
        ry = d[y].to_numpy() - Xb @ np.linalg.lstsq(Xb, d[y].to_numpy(), rcond=None)[0]
        ra = d[add].to_numpy() - Xb @ np.linalg.lstsq(Xb, d[add].to_numpy(), rcond=None)[0]
        return np.corrcoef(ry, ra)[0, 1]
    teams = D_["team"].unique().to_list(); parts = {t: D_.filter(c("team") == t) for t in teams}
    bs = [pr(pl.concat([parts[t] for t in rng.choice(teams, len(teams))])) for _ in range(nb)]
    return pr(D_), ci(bs)


for lab, base, add in (("VOE credited's projection, given the unit's last value", ["uv0"], "Pv"),
                       ("VOE-WAR v0's projection, given the unit's last value", ["uv0"], "Pw"),
                       ("gate WAR's projection, given the unit's last value", ["uv0"], "Pg"),
                       ("gate WAR's projection, given the last value and VOE credited's (THE GATE)", ["uv0", "Pv"], "Pg"),
                       ("gate WAR's projection, given the last value and VOE-WAR v0's", ["uv0", "Pw"], "Pg")):
    r_, (lo, hi) = partial(D, "uv", base, add)
    out(f"  {lab}: partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f})")
    if "THE GATE" in lab:
        gate = (r_, lo, hi)
for sd in ("o", "d"):
    r_, (lo, hi) = partial(D.filter(c("side") == sd), "uv", ["uv0", "Pv"], "Pg", 1000)
    out(f"    {'offense' if sd == 'o' else 'defense'} alone: {r_:+.3f} ({lo:+.3f} to {hi:+.3f})")
out(f"  the gate (interval above zero) -> {'holds' if gate[1] > 0 else 'fails'}")

# leave-one-season-out: error of the next-season value with and without gate WAR
def loso(D_, cols):
    e = []
    for s in sorted(D_["season"].unique().to_list()):
        tr_, te = D_.filter(c("season") != s), D_.filter(c("season") == s)
        mk = lambda d: np.column_stack([np.ones(d.height), (d["side"] == "o").to_numpy().astype(float)] + [d[k].to_numpy() for k in cols])
        b = np.linalg.lstsq(mk(tr_), tr_["uv"].to_numpy(), rcond=None)[0]; e.append(te["uv"].to_numpy() - mk(te) @ b)
    return np.concatenate(e)
e0, e1 = loso(D, ["uv0", "Pv"]), loso(D, ["uv0", "Pv", "Pg"])
bs = [1 - (e1[k] ** 2).sum() / (e0[k] ** 2).sum() for k in rng.integers(0, len(e0), (2000, len(e0)))]
out(f"  held-out seasons: squared error {1 - (e1 ** 2).sum() / (e0 ** 2).sum():+.2%} lower with gate WAR added (90% {ci(bs)[0]:+.2%} to {ci(bs)[1]:+.2%})")

# W37
Dp = D.with_columns(uv=c("uv") + 0.3 * D["uv"].std() * (c("Pg") - c("Pg").mean()) / c("Pg").std())
Ds = D.with_columns(Pg=c("Pg").shuffle(seed=11))
out(f"  W37: planted +0.3 sd -> partial r {partial(Dp, 'uv', ['uv0', 'Pv'], 'Pg', 200)[0]:+.3f} (should rise clearly); projection shuffled -> {partial(Ds, 'uv', ['uv0', 'Pv'], 'Pg', 200)[0]:+.3f} (about 0)")

# ---------------------------------------------------------------- the outcome above it: next-season margin (W32)
ts, _ = team_seasons(plays)
pt = proj.pivot(on="side", index=["team", "season"], values=["Pg", "Pv", "Pw"])
M = ts.select("team", "season", "margin").join(pt, on=["team", "season"]).join(ts.select("team", m0="margin", season=c("season") + 1), on=["team", "season"]).filter(c("season") >= 2017)
M = M.with_columns(Pv=c("Pv_o") + c("Pv_d"), Pg=c("Pg_o") + c("Pg_d"), side=pl.lit("o")).rename({"margin": "uv", "m0": "uv0"})
r_, (lo, hi) = partial(M, "uv", ["uv0", "Pv"], "Pg")
out(f"\n== the outcome above it: next-season margin a game ({M.height} team-seasons) ==")
out(f"  VOE's projection given last margin: {partial(M, 'uv', ['uv0'], 'Pv', 500)[0]:+.3f}; gate WAR's added to both: partial r {r_:+.3f} (90% {lo:+.3f} to {hi:+.3f})")

# ---------------------------------------------------------------- appended after reading the run (no earlier number changes)
out("\n== appended: which groups carry it, and shares known before kickoff ==")
pg = cell.join(prev, on=["pid", "season", "side"], how="left").with_columns([c(k).fill_null(0) for k in ("g", "v", "w")]).join(meta.select("pid", "season", "side", "grp"), on=["pid", "season", "side"], how="left")
for g in ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]:
    x = pg.with_columns(gg=pl.when(c("grp") == g).then(c("g")).otherwise(c("v"))).group_by("team", "season", "side").agg(Px=(c("gg") * c("sh")).sum())
    Dx = D.join(x, on=["team", "season", "side"])
    r_, (lo, hi) = partial(Dx.filter(c("side") == ("o" if g in ("QB", "RB", "WR", "TE", "OL") else "d")), "uv", ["uv0", "Pv"], "Px", 500)
    out(f"  only {g}'s reader swapped in (others VOE), its side alone: partial r {r_:+.3f} ({lo:+.3f} to {hi:+.3f})")
# pre-kickoff weights: each player on the s+1 unit weighted by his share of his own unit's plays in season s (not his s+1 share)
mainS = cell.sort("n", descending=True).unique(["pid", "season", "side"], keep="first").select("pid", "side", sh0="sh", season=c("season") + 1)
pre = cell.select("pid", "season", "side", "team").join(mainS, on=["pid", "season", "side"], how="left").join(prev, on=["pid", "season", "side"], how="left").with_columns([c(k).fill_null(0) for k in ("sh0", "g", "v", "w")])
pre = pre.group_by("team", "season", "side").agg(Pg=(c("g") * c("sh0")).sum(), Pv=(c("v") * c("sh0")).sum())
Dpre = D.drop("Pg", "Pv").join(pre, on=["team", "season", "side"])
r_, (lo, hi) = partial(Dpre, "uv", ["uv0", "Pv"], "Pg")
out(f"  last season's shares as weights (who is on the roster still from s+1): gate given last value and VOE: partial r {r_:+.3f} ({lo:+.3f} to {hi:+.3f}); VOE given last value {partial(Dpre, 'uv', ['uv0'], 'Pv', 300)[0]:+.3f}")
