# ruff: noqa: E501
"""player-opportunity, the second look (2026-11-30): H144 (team first) and H147 (the backcast, with a Kalman
smoother as its exploratory cousin and the latest share minus the rolling share as the control). Discovery only,
2016-2024 (the 2025 vault untouched); tests on 2019-2024, each season fit on the seasons before it.

Rows: first_look's player-games (running backs, wide receivers, tight ends who played), with 3+ earlier games.
Targets: next game's targets, carries, and opportunities (targets + carries). Every input is known before the game:
  - the player's last-8 means (targets, carries, shares of his team's, snap share) and his last game's snap share;
  - the team's last-8 targets and carries (offense) and the opponent's last-8 allowed (defense);
  - the betting line: the team's spread and the game's total (team_game.pregame, known before kickoff).
H144's chain: the team's targets and carries are forecast first (and, in a variant, the game's total plays first,
then the team's share of them); a player's forecast = the team's forecast x his recent share.
H147's backcast: at each week, a model is fit on that league week alone (the latest week) and run back over each
player's previous 8 games; its outputs are the backcast share (mean) and actual minus backcast (mean).

Run from pcf/:  python projects/player-opportunity/explore/second_look.py > projects/player-opportunity/explore/second_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.config import get_config
from pcf.data.gateway import Gateway

c = pl.col
TEST = list(range(2019, 2025))
rng = np.random.default_rng(get_config().seed)
OUT = get_config().zone("interim") / "player-opportunity"
src = Gateway().source


def pct(x):
    return f"{100 * x:+.2f}%"


def walk(df, y, feats, seasons=TEST):
    out = []
    for s in seasons:
        tr, te = df.filter(c("season") < s), df.filter(c("season") == s)
        X = np.column_stack([np.ones(tr.height), *[tr[x].to_numpy() for x in feats]])
        b = np.linalg.lstsq(X, tr[y].to_numpy(), rcond=None)[0]
        Xe = np.column_stack([np.ones(te.height), *[te[x].to_numpy() for x in feats]])
        out.append(te.select("gsis_id", "game_id", "team_season", "season", y).with_columns(pred=pl.Series(Xe @ b)))
    return pl.concat(out)


def gain(a, b, y, draws=1000):
    j = a.join(b.select("gsis_id", "game_id", pred_b="pred"), on=["gsis_id", "game_id"])
    ea, eb = ((j[y] - j["pred"]) ** 2).to_numpy(), ((j[y] - j["pred_b"]) ** 2).to_numpy()
    u, inv = np.unique(j["team_season"].to_numpy(), return_inverse=True)
    sa, sb = np.bincount(inv, ea), np.bincount(inv, eb)
    bs = [1 - sa[p].sum() / sb[p].sum() for p in (rng.integers(0, len(u), len(u)) for _ in range(draws))]
    lo, hi = np.quantile(bs, [0.05, 0.95])
    per = j.with_columns(ea=pl.Series(ea), eb=pl.Series(eb)).group_by("season").agg(g=1 - c("ea").sum() / c("eb").sum()).sort("season")
    return 1 - sa.sum() / sb.sum(), lo, hi, per


def show(label, g):
    seasons = " ".join(f"{s % 100:02d}:{100 * v:+.1f}" for s, v in g[3].iter_rows())
    print(f"  {label:70s}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])})  {'counts' if g[1] > 0 else 'tie' if g[2] > 0 else 'worse'}  [{seasons}]")


pg = pl.read_parquet(OUT / "player_games.parquet").sort("gsis_id", "season", "week")
# the global week order (week 1 of a season follows the last week of the one before)
weeks = pg.select("season", "week").unique().sort("season", "week").with_row_index("gw")
pg = pg.join(weeks, on=["season", "week"]).sort("gsis_id", "gw")
pg = pg.with_columns(
    gw=c("gw").cast(pl.Int64),
    t_sh=pl.when(c("team_targets") > 0).then(c("targets") / c("team_targets")).otherwise(0.0),
    c_sh=pl.when(c("team_carries") > 0).then(c("carries") / c("team_carries")).otherwise(0.0),
)

# ---------------------------------------------------------------- team volume, with the line
tv = pg.select("game_id", "team", "season", "week", "gw", "team_targets", "team_carries").unique(["game_id", "team"]).sort("team", "gw")
opp = src.part("team_game", "schedule").select("game_id", "team", "opponent")
line = src.part("team_game", "pregame").select("game_id", "team", "spread", "total_line")
tv = tv.join(opp, on=["game_id", "team"]).join(line, on=["game_id", "team"], how="left")
tv = tv.with_columns(spread=c("spread").fill_null(0.0), total_line=c("total_line").fill_null(c("total_line").mean()))
allowed = tv.select("game_id", team="opponent", a_targets="team_targets", a_carries="team_carries")
tv = tv.join(allowed, on=["game_id", "team"]).sort("team", "gw")
for x in ("team_targets", "team_carries", "a_targets", "a_carries"):
    tv = tv.with_columns(c(x).shift(1).rolling_mean(8, min_samples=1).over("team").alias(f"{x}_r"))
d_r = tv.select("game_id", opponent="team", o_a_targets_r="a_targets_r", o_a_carries_r="a_carries_r", o_targets_r="team_targets_r", o_carries_r="team_carries_r")
tv = tv.join(d_r, on=["game_id", "opponent"]).drop_nulls(["team_targets_r", "o_a_targets_r"])
tv = tv.with_columns(game_plays=c("team_targets") + c("team_carries") + c("a_targets") + c("a_carries"), team_plays=c("team_targets") + c("team_carries"))
tv = tv.with_columns(team_share=c("team_plays") / c("game_plays"), team_season=c("team") + c("season").cast(pl.String))


TEAM = list(range(2017, 2025))  # team forecasts from 2017 (each fit on the seasons before), so player fits from 2019 have earlier seasons


def team_walk(y, feats):
    out = []
    for s in TEAM:
        tr, te = tv.filter(c("season") < s), tv.filter(c("season") == s)
        X = np.column_stack([np.ones(tr.height), *[tr[x].to_numpy() for x in feats]])
        b = np.linalg.lstsq(X, tr[y].to_numpy(), rcond=None)[0]
        Xe = np.column_stack([np.ones(te.height), *[te[x].to_numpy() for x in feats]])
        out.append(te.select("game_id", "team").with_columns(pl.Series(f"{y}_hat", Xe @ b)))
    return pl.concat(out)


print("== H144, step 1: the team's volume (team-games 2017-2024, each season fit on the ones before)")
own = ["team_targets_r", "team_carries_r"]
mt = ["team_targets_r", "team_carries_r", "o_a_targets_r", "o_a_carries_r", "spread", "total_line"]
th = team_walk("team_targets", mt).join(team_walk("team_carries", mt), on=["game_id", "team"])
th_own = team_walk("team_targets", own).rename({"team_targets_hat": "tt_own"}).join(team_walk("team_carries", own).rename({"team_carries_hat": "tc_own"}), on=["game_id", "team"])
# the game's total first, then the team's share of it
tv = tv.with_columns(sum_r=c("team_targets_r") + c("team_carries_r") + c("o_targets_r") + c("o_carries_r"), diff_r=c("team_targets_r") + c("team_carries_r") - c("o_targets_r") - c("o_carries_r"))
gp = team_walk("game_plays", ["sum_r", "total_line"]).join(team_walk("team_share", ["diff_r", "spread"]), on=["game_id", "team"])
pr = team_walk("team_targets", mt).rename({"team_targets_hat": "x"})
tv_e = tv.filter(c("season").is_in(TEAM)).join(th, on=["game_id", "team"]).join(th_own, on=["game_id", "team"]).join(gp, on=["game_id", "team"])
tv_e = tv_e.with_columns(plays_hat=c("game_plays_hat") * c("team_share_hat"), plays_direct=c("team_targets_hat") + c("team_carries_hat"))
for y, a, b in (("team_targets", "team_targets_hat", "tt_own"), ("team_carries", "team_carries_hat", "tc_own")):
    e_a, e_b = ((tv_e[y] - tv_e[a]) ** 2).mean(), ((tv_e[y] - tv_e[b]) ** 2).mean()
    e0 = ((tv_e[y] - tv_e[y].mean()) ** 2).mean()
    print(f"  {y}: own last-8 removes {pct(1 - e_b / e0)} of the league average's error; + the opponent and the line removes {pct(1 - e_a / e0)}")
e_g, e_d = ((tv_e["team_plays"] - tv_e["plays_hat"]) ** 2).mean(), ((tv_e["team_plays"] - tv_e["plays_direct"]) ** 2).mean()
print(f"  the team's plays (targets + carries): the game's total first, then the split: squared error {e_g:.2f}; the offense's own forecast directly: {e_d:.2f} ({pct(1 - e_g / e_d)} for the game-total route)")

# ---------------------------------------------------------------- player rows
for x in ("targets", "carries", "opps", "t_sh", "c_sh", "snap_share"):
    pg = pg.with_columns(c(x).shift(1).rolling_mean(8, min_samples=1).over("gsis_id").alias(f"{x}_r"))
pg = pg.with_columns(
    snap_last=c("snap_share").shift(1).over("gsis_id"), t_sh_last=c("t_sh").shift(1).over("gsis_id"), c_sh_last=c("c_sh").shift(1).over("gsis_id"),
    hist=pl.int_range(pl.len()).over("gsis_id"),
)
pg = pg.with_columns(t_ctrl=c("t_sh_last") - c("t_sh_r"), c_ctrl=c("c_sh_last") - c("c_sh_r"))
rows = pg.filter(c("hist") >= 3).join(tv_e.select("game_id", "team", "team_targets_hat", "team_carries_hat", "tt_own", "tc_own", "plays_hat", "plays_direct"), on=["game_id", "team"], how="inner")
rows = rows.with_columns(
    td_t=c("team_targets_hat") * c("t_sh_r"), td_c=c("team_carries_hat") * c("c_sh_r"),
    to_t=c("tt_own") * c("t_sh_r"), to_c=c("tc_own") * c("c_sh_r"),
    # the game-total route: the team's plays from the game's total, split by its last-8 pass mix
    gt_t=c("plays_hat") * c("team_targets_hat") / (c("team_targets_hat") + c("team_carries_hat")) * c("t_sh_r"),
    gt_c=c("plays_hat") * c("team_carries_hat") / (c("team_targets_hat") + c("team_carries_hat")) * c("c_sh_r"),
)
rows = rows.with_columns(td_o=c("td_t") + c("td_c"), gt_o=c("gt_t") + c("gt_c"), to_o=c("to_t") + c("to_c"))
print(f"\n== H144, step 2: players (player-games 2017-2024 with 3+ earlier games: {rows.height:,}; tests 2019-2024)")
snap = ["snap_last", "snap_share_r"]
for y, bu, td, gt, to in (
    ("targets", ["targets_r"], ["td_t"], ["gt_t"], ["to_t"]),
    ("carries", ["carries_r"], ["td_c"], ["gt_c"], ["to_c"]),
    ("opps", ["targets_r", "carries_r"], ["td_t", "td_c"], ["gt_t", "gt_c"], ["to_t", "to_c"]),
):
    base = walk(rows, y, bu)
    show(f"{y}: the team-first chain (line, opponent) x his share, against his own counts", gain(walk(rows, y, td), base, y))
    show(f"{y}: the same, both beside his snap share (last game and last 8)", gain(walk(rows, y, td + snap), walk(rows, y, bu + snap), y))
    show(f"{y}: his own counts added beside the chain and snaps", gain(walk(rows, y, td + bu + snap), walk(rows, y, td + snap), y))
    show(f"{y}: the chain with the team's own last-8 only (no line, no opponent), against his counts", gain(walk(rows, y, to), base, y))
    show(f"{y}: the game's total first, then the split, against the team's direct forecast", gain(walk(rows, y, gt + snap), walk(rows, y, td + snap), y))

# ---------------------------------------------------------------- H147: the backcast
print("\n== H147: the backcast (a model fit on the latest league week, run back over each player's last 8 games)")
pg = pg.with_columns(
    pos_wr=(c("pos") == "WR").cast(pl.Float64), pos_te=(c("pos") == "TE").cast(pl.Float64),
    pass_rate=c("team_targets") / (c("team_targets") + c("team_carries")),
).with_columns(s_wr=c("snap_share") * c("pos_wr"), s_te=c("snap_share") * c("pos_te"))
XB = ["snap_share", "pos_wr", "pos_te", "s_wr", "s_te", "pass_rate", "team_targets"]
pg = pg.with_row_index("rid")
A = pg.select(XB).to_numpy().astype(float)
yt, yc = pg["t_sh"].to_numpy(), pg["c_sh"].to_numpy()
gw = pg["gw"].to_numpy()
pid_k = pg.select("gsis_id", "hist", "rid", "gw")
# each forecast row's previous 8 rows (same player)
pairs = pid_k.join(pid_k.rename({"hist": "h0", "rid": "r0", "gw": "gw0"}), on="gsis_id").filter((c("h0") < c("hist")) & (c("h0") >= c("hist") - 8))
pairs = pairs.with_columns(anchor=c("gw") - 1).select("rid", "r0", "anchor")
bc = {k: np.full(pairs.height, np.nan) for k in ("lt", "lc", "ht", "hc")}
anc = pairs["anchor"].to_numpy()
r0 = pairs["r0"].to_numpy()
for a in np.unique(anc):
    tr = np.flatnonzero(gw == a)
    if len(tr) < 50:
        continue
    m = np.flatnonzero(anc == a)
    X1 = np.column_stack([np.ones(len(tr)), A[tr]])
    Xp = np.column_stack([np.ones(len(m)), A[r0[m]]])
    bc["lt"][m] = Xp @ np.linalg.lstsq(X1, yt[tr], rcond=None)[0]
    bc["lc"][m] = Xp @ np.linalg.lstsq(X1, yc[tr], rcond=None)[0]
    tr4 = np.flatnonzero((gw <= a) & (gw > a - 4))  # the tree: the latest 4 weeks (one week is ~600 rows)
    for key, yy in (("ht", yt), ("hc", yc)):
        h = HistGradientBoostingRegressor(max_depth=3, max_iter=100, learning_rate=0.1, random_state=0).fit(A[tr4], yy[tr4])
        bc[key][m] = h.predict(A[r0[m]])
pairs = pairs.with_columns(**{k: pl.Series(v) for k, v in bc.items()}).with_columns(at=pl.Series(yt[r0]), ac=pl.Series(yc[r0]))
agg = pairs.drop_nulls().group_by("rid").agg(
    bc_lt=c("lt").mean(), gap_lt=(c("at") - c("lt")).mean(), bc_lc=c("lc").mean(), gap_lc=(c("ac") - c("lc")).mean(),
    bc_ht=c("ht").mean(), gap_ht=(c("at") - c("ht")).mean(), bc_hc=c("hc").mean(), gap_hc=(c("ac") - c("hc")).mean(),
)
print(f"  backcast fits: {len(np.unique(anc))} league weeks; forecast rows with a backcast: {agg.height:,}")

# ---------------------------------------------------------------- the Kalman smoother (local level), the exploratory cousin
print("  the smoother: a local-level model of each player's target and carry share (random walk + noise), ratio picked on 2016-2018")


def kalman(y, lam, m0, p0, breaks):
    """Filtered level before each row, and the smoothed gap (mean of actual minus smoothed over the 8 rows before it)."""
    n = len(y)
    xf, pf, xp, pp = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    x, p = m0, p0
    for i in range(n):
        q = lam * (4.0 if breaks[i] else 1.0)
        xp[i], pp[i] = x, p + q
        kg = pp[i] / (pp[i] + 1.0)
        x, p = xp[i] + kg * (y[i] - xp[i]), (1 - kg) * pp[i]
        xf[i], pf[i] = x, p
    pre = np.full(n, np.nan)
    gap = np.full(n, np.nan)
    for i in range(1, n):
        pre[i] = xf[i - 1]
        lo = max(0, i - 8)
        xs = xf[i - 1]
        g = [y[i - 1] - xs]
        for j in range(i - 2, lo - 1, -1):
            cgain = pf[j] / pp[j + 1]
            xs = xf[j] + cgain * (xs - xp[j + 1])
            g.append(y[j] - xs)
        gap[i] = np.mean(g)
    return pre, gap


ks = pg.select("rid", "gsis_id", "season", "pos", "t_sh", "c_sh").with_columns(brk=(c("season") != c("season").shift(1).over("gsis_id")).fill_null(True))
res = {}
for share in ("t_sh", "c_sh"):
    best = {}
    for pos in ("RB", "WR", "TE"):
        sub = ks.filter(c("pos") == pos)
        m0 = float(sub.filter(c("season") <= 2018)[share].mean())
        v0 = float(sub.filter(c("season") <= 2018).group_by("gsis_id").agg(m=c(share).mean())["m"].var())
        errs = {}
        for lam in (0.003, 0.01, 0.03, 0.1, 0.3):
            e, n = 0.0, 0
            for _, g in sub.filter(c("season") <= 2018).group_by("gsis_id", maintain_order=True):
                yv = g[share].to_numpy()
                v = float(np.var(yv)) if len(yv) > 1 else 1.0
                pre, _ = kalman(yv / max(v, 1e-6) ** 0.5, lam, m0 / max(v, 1e-6) ** 0.5, v0 / max(v, 1e-6), g["brk"].to_numpy())
                e += np.nansum((yv / max(v, 1e-6) ** 0.5 - pre) ** 2)
                n += len(yv) - 1
            errs[lam] = e / n
        best[pos] = (min(errs, key=errs.get), m0, v0)
    out = []
    sd = float(ks[share].std())
    for pos, (lam, m0, v0) in best.items():
        for _, g in ks.filter(c("pos") == pos).group_by("gsis_id", maintain_order=True):
            yv = g[share].to_numpy() / sd
            pre, gap = kalman(yv, lam, m0 / sd, v0 / sd**2, g["brk"].to_numpy())
            out.append(pl.DataFrame({"rid": g["rid"], f"kf_{share}": pre * sd, f"kg_{share}": gap * sd}))
    res[share] = pl.concat(out)
    print(f"    {share}: noise-to-drift ratio picked per position (smaller = slower drift): {', '.join(f'{p} {b[0]}' for p, b in best.items())}")
kal = res["t_sh"].join(res["c_sh"], on="rid")

rows = rows.join(pg.select("gsis_id", "game_id", "rid"), on=["gsis_id", "game_id"]).join(agg, on="rid", how="inner").join(kal, on="rid", how="inner")
rows = rows.drop_nulls(["t_ctrl", "c_ctrl", "kf_t_sh", "kg_t_sh"]).with_columns(
    bct=c("bc_lt") * c("team_targets_hat"), gpt=c("gap_lt") * c("team_targets_hat"), bcc=c("bc_lc") * c("team_carries_hat"), gpc=c("gap_lc") * c("team_carries_hat"),
    hbt=c("bc_ht") * c("team_targets_hat"), hgt=c("gap_ht") * c("team_targets_hat"), hbc=c("bc_hc") * c("team_carries_hat"), hgc=c("gap_hc") * c("team_carries_hat"),
    kft=c("kf_t_sh") * c("team_targets_hat"), kgt=c("kg_t_sh") * c("team_targets_hat"), kfc=c("kf_c_sh") * c("team_carries_hat"), kgc=c("kg_c_sh") * c("team_carries_hat"),
    ctt=c("t_ctrl") * c("team_targets_hat"), ctc=c("c_ctrl") * c("team_carries_hat"),
)
FEATS = ["td_t", "td_c", "targets_r", "carries_r", *snap, "ctt", "ctc", "bct", "gpt", "bcc", "gpc", "hbt", "hgt", "hbc", "hgc", "kft", "kgt", "kfc", "kgc"]
bad = {k: int(rows[k].is_nan().sum() + rows[k].is_null().sum()) for k in FEATS}
print(f"  inputs missing (dropped): {', '.join(f'{k} {v}' for k, v in bad.items() if v) or 'none'}")
rows = rows.with_columns(c(k).fill_nan(None) for k in FEATS).drop_nulls(FEATS)
print(f"  rows with every input: {rows.height:,}")
for y, base, ctrl, lin, tree, kf in (
    ("targets", ["td_t", "targets_r"] + snap, ["ctt"], ["bct", "gpt"], ["hbt", "hgt"], ["kft", "kgt"]),
    ("carries", ["td_c", "carries_r"] + snap, ["ctc"], ["bcc", "gpc"], ["hbc", "hgc"], ["kfc", "kgc"]),
    ("opps", ["td_t", "td_c", "targets_r", "carries_r"] + snap, ["ctt", "ctc"], ["bct", "gpt", "bcc", "gpc"], ["hbt", "hgt", "hbc", "hgc"], ["kft", "kgt", "kfc", "kgc"]),
):
    b0 = walk(rows, y, base)
    bc_ = walk(rows, y, base + ctrl)
    show(f"{y}: the control (last share minus last-8 share), beside the chain, counts, snaps", gain(bc_, b0, y))
    g_lin = gain(walk(rows, y, base + ctrl + lin), bc_, y)
    show(f"{y}: + the backcast pair (linear, latest week), beside the control", g_lin)
    show(f"{y}: + the backcast pair (trees, latest 4 weeks), beside the control", gain(walk(rows, y, base + ctrl + tree), bc_, y))
    show(f"{y}: + the smoother's level and gap, beside the control", gain(walk(rows, y, base + ctrl + kf), bc_, y))
    show(f"{y}: the smoother's level in place of the last-8 share (chain x level)", gain(walk(rows, y, [k for k in kf if k.startswith("kf")] + snap), walk(rows, y, [k for k in base if k.startswith("td")] + snap), y))
    if y == "opps":
        copies = []
        for _ in range(19):
            idx = np.arange(rows.height)
            for w in np.unique(rows["gw"].to_numpy()):
                m = np.flatnonzero(rows["gw"].to_numpy() == w)
                idx[m] = rng.permutation(m)
            sh = rows.with_columns(**{k: pl.Series(rows[k].to_numpy()[idx]) for k in lin})
            copies.append(gain(walk(sh, y, base + ctrl + lin), bc_, y, draws=1)[0])
        print(f"  19 copies of the linear backcast pair (shuffled among players in the same week): best {pct(max(copies))}, mean {pct(float(np.mean(copies)))}; the real pair {pct(g_lin[0])}")

# ---------------------------------------------------------------- the smoother against a plain recency-weighted share (rule k)
# A local-level filter settles into a recency-weighted average (an exponential moving average); what it adds beyond
# one is its start (a new player's share begins at his position's mean) and the season break. The plain one is the
# simpler side and wins a tie.
print("\n  the smoother against a plain recency-weighted share (an exponential moving average, its weight picked per position on 2016-2018)")
ew = pg.select("rid", "gsis_id", "season", "pos", "t_sh", "c_sh")
for share in ("t_sh", "c_sh"):
    picks = {}
    for pos in ("RB", "WR", "TE"):
        sub = ew.filter((c("pos") == pos) & (c("season") <= 2018))
        errs = {}
        for a in (0.05, 0.1, 0.15, 0.2, 0.3, 0.45):
            z = sub.with_columns(p=c(share).ewm_mean(alpha=a, adjust=False).shift(1).over("gsis_id")).drop_nulls("p")
            errs[a] = float(((z[share] - z["p"]) ** 2).mean())
        picks[pos] = min(errs, key=errs.get)
    ew = ew.with_columns(
        pl.coalesce([pl.when(c("pos") == p).then(c(share).ewm_mean(alpha=a, adjust=False).shift(1).over("gsis_id")) for p, a in picks.items()]).alias(f"ew_{share}")
    )
    print(f"    {share}: weight on the latest game picked per position: {', '.join(f'{p} {a}' for p, a in picks.items())}")
rows = rows.join(ew.select("rid", "ew_t_sh", "ew_c_sh"), on="rid").drop_nulls(["ew_t_sh", "ew_c_sh"]).with_columns(
    ewt=c("ew_t_sh") * c("team_targets_hat"), ewc=c("ew_c_sh") * c("team_carries_hat")
)
for y, ewf, kff, kgf in (("targets", ["ewt"], ["kft"], ["kgt"]), ("carries", ["ewc"], ["kfc"], ["kgc"]), ("opps", ["ewt", "ewc"], ["kft", "kfc"], ["kgt", "kgc"])):
    show(f"{y}: the recency-weighted share in place of the last-8 share (chain x share)", gain(walk(rows, y, ewf + snap), walk(rows, y, [k for k in ("td_t", "td_c") if (y != "carries" or k == "td_c") and (y != "targets" or k == "td_t")] + snap), y))
    show(f"{y}: the smoother's level in place of the recency-weighted share", gain(walk(rows, y, kff + snap), walk(rows, y, ewf + snap), y))
    show(f"{y}: + the smoother's gap, beside its level", gain(walk(rows, y, kff + kgf + snap), walk(rows, y, kff + snap), y))
rows.select("gsis_id", "game_id", "season", "td_t", "td_c", "bc_lt", "gap_lt", "bc_lc", "gap_lc", "kf_t_sh", "kg_t_sh", "kf_c_sh", "kg_c_sh", "ew_t_sh", "ew_c_sh", "t_ctrl", "c_ctrl").write_parquet(OUT / "second_look_inputs.parquet")

# The yardstick is scored in fourth_look.py. A first version here joined these inputs (made only for games the player
# went on to play) to the board and filled the rest with the median, which told the board who played: void (W18).
