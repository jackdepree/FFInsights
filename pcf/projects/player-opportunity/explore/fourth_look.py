# ruff: noqa: E501
"""player-opportunity, the fourth look (2026-11-30): the yardstick, redone without a leak.

Why: the second look's yardstick rows (score_input) joined inputs made only for games the player went on to play;
every other board row got the column's median. Whether a row had a real value therefore told the forecast that he
played, which the board's crude inputs and participation can't know before kickoff. Those rows are void.

Here every board row (player x game, whether or not he played it) gets its inputs from the player's state after his
last game played *before* that game:
  - his last-8 target and carry shares, and the control (his last share minus his last-8 share);
  - H148's backcast pair: a linear model fit on the league week before the board game (snap share x position, the
    team's pass rate and targets, as in the second look), run back over his last 8 games played; backcast mean, gap mean;
  - the smoother's level and gap after his last game (the local-level filter; ratios as the second look picked them on
    2016-2018: targets RB 0.01, WR 0.03, TE 0.03; carries RB 0.1, WR 0.01, TE 0.003);
  - the recency-weighted share after his last game (weights as the second look picked them: targets RB 0.2, WR 0.3,
    TE 0.3; carries RB 0.45, WR 0.2, TE 0.05).
A player with no game before gets the median (the board's own no-history flag covers him).
Each input is scored beside his last-8 share and the control, beside crude and beside participation, with 19 copies
shuffled within each week (R7). Not pre-registered as a separate look; H148's pays rule named the yardstick.

Run from pcf/:  python projects/player-opportunity/explore/fourth_look.py > projects/player-opportunity/explore/fourth_look.txt
"""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.config import get_config

c = pl.col
OUT = get_config().zone("interim") / "player-opportunity"
SEED = get_config().seed
LAM = {"t_sh": {"RB": 0.01, "WR": 0.03, "TE": 0.03}, "c_sh": {"RB": 0.1, "WR": 0.01, "TE": 0.003}}
EWA = {"t_sh": {"RB": 0.2, "WR": 0.3, "TE": 0.3}, "c_sh": {"RB": 0.45, "WR": 0.2, "TE": 0.05}}


def pct(x):
    return f"{100 * x:+.2f}%"


pg = pl.read_parquet(OUT / "player_games.parquet")
weeks = pg.select("season", "week").unique().sort("season", "week").with_row_index("gw").with_columns(c("gw").cast(pl.Int64))
pg = pg.join(weeks, on=["season", "week"]).sort("gsis_id", "gw")
pg = pg.with_columns(
    t_sh=pl.when(c("team_targets") > 0).then(c("targets") / c("team_targets")).otherwise(0.0),
    c_sh=pl.when(c("team_carries") > 0).then(c("carries") / c("team_carries")).otherwise(0.0),
    pass_rate=c("team_targets") / (c("team_targets") + c("team_carries")),
    pos_wr=(c("pos") == "WR").cast(pl.Float64), pos_te=(c("pos") == "TE").cast(pl.Float64),
).with_columns(s_wr=c("snap_share") * c("pos_wr"), s_te=c("snap_share") * c("pos_te"), brk=(c("season") != c("season").shift(1).over("gsis_id")).fill_null(True))
pg = pg.with_row_index("rid").with_columns(k=pl.int_range(pl.len()).over("gsis_id"))

# ---------------------------------------------------------------- the state after each game played
post = pg.select("rid", "gsis_id", "gw", "k", "pos")
for s in ("t_sh", "c_sh"):
    post = post.with_columns(
        pg[s].alias(s),
        pg.select(c(s).rolling_mean(8, min_samples=1).over("gsis_id"))[s].alias(f"{s}_r8"),
    )
    ew = pg.select("pos", "gsis_id", s).with_columns(
        pl.coalesce([pl.when(c("pos") == p).then(c(s).ewm_mean(alpha=a, adjust=False).over("gsis_id")) for p, a in EWA[s].items()]).alias("e")
    )["e"]
    post = post.with_columns(ew.alias(f"ew_{s}"), (c(s) - c(f"{s}_r8")).alias(f"ctl_{s}"))
# the simpler cousin of the backcast's gap: his last-8 share per unit of last-8 snap share
post = post.with_columns(pg.select(c("snap_share").rolling_mean(8, min_samples=1).over("gsis_id"))["snap_share"].alias("snap_r8"))
post = post.with_columns(tps=c("t_sh_r8") / c("snap_r8").clip(0.05), cps=c("c_sh_r8") / c("snap_r8").clip(0.05))


def kalman_post(y, lam, m0, p0, breaks):
    """The filtered level after each row, and the mean of actual minus smoothed over its last 8 rows (through it)."""
    n = len(y)
    xf, pf, xp, pp = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    x, p = m0, p0
    for i in range(n):
        q = lam * (4.0 if breaks[i] else 1.0)
        xp[i], pp[i] = x, p + q
        kg = pp[i] / (pp[i] + 1.0)
        x, p = xp[i] + kg * (y[i] - xp[i]), (1 - kg) * pp[i]
        xf[i], pf[i] = x, p
    gap = np.zeros(n)
    for i in range(n):
        xs = xf[i]
        g = [y[i] - xs]
        for j in range(i - 1, max(-1, i - 8), -1):
            xs = xf[j] + pf[j] / pp[j + 1] * (xs - xp[j + 1])
            g.append(y[j] - xs)
        gap[i] = np.mean(g)
    return xf, gap


for s in ("t_sh", "c_sh"):
    sd = float(pg[s].std())
    parts = []
    for pos, lam in LAM[s].items():
        early = pg.filter((c("pos") == pos) & (c("season") <= 2018))
        m0 = float(early[s].mean())
        v0 = float(early.group_by("gsis_id").agg(m=c(s).mean())["m"].var())
        for _, gdf in pg.filter(c("pos") == pos).group_by("gsis_id", maintain_order=True):
            lv, gp = kalman_post(gdf[s].to_numpy() / sd, lam, m0 / sd, v0 / sd**2, gdf["brk"].to_numpy())
            parts.append(pl.DataFrame({"rid": gdf["rid"], f"kf_{s}": lv * sd, f"kg_{s}": gp * sd}))
    post = post.join(pl.concat(parts), on="rid", how="left")

# ---------------------------------------------------------------- the board rows and each one's last game played
XB = ["snap_share", "pos_wr", "pos_te", "s_wr", "s_te", "pass_rate", "team_targets"]
A = pg.select(XB).to_numpy().astype(float)
yt, yc, gwa = pg["t_sh"].to_numpy(), pg["c_sh"].to_numpy(), pg["gw"].to_numpy()
COLS = ["t_sh_r8", "ctl_t_sh", "bc_t", "gap_t", "kf_t_sh", "kg_t_sh", "ew_t_sh", "tps", "c_sh_r8", "ctl_c_sh", "bc_c", "gap_c", "kf_c_sh", "kg_c_sh", "ew_c_sh", "cps", "snap_r8"]


def board_inputs(board):
    b = board.features.select("gsis_id", "game_id", "season", "week").join(weeks, on=["season", "week"], how="left")
    b = b.filter(c("gw").is_not_null()).sort("gw")
    last = post.select("gsis_id", gw_last="gw", rid="rid", k="k").sort("gw_last")
    b = b.join_asof(last, left_on="gw", right_on="gw_last", by="gsis_id", strategy="backward", allow_exact_matches=False).drop_nulls("rid")
    b = b.join(post.drop("gsis_id", "gw", "k", "pos"), on="rid")
    # the backcast: the league week before the board game, run back over his last 8 games played
    pr = b.select("gsis_id", "game_id", "gw", "k").with_row_index("bi")
    hist = pg.select("gsis_id", r0="rid", k0="k")
    pairs = pr.join(hist, on="gsis_id").filter((c("k0") <= c("k")) & (c("k0") > c("k") - 8)).with_columns(anchor=c("gw") - 1)
    anc, r0 = pairs["anchor"].to_numpy(), pairs["r0"].to_numpy()
    lt, lc = np.full(len(r0), np.nan), np.full(len(r0), np.nan)
    for a in np.unique(anc):
        tr = np.flatnonzero(gwa == a)
        if len(tr) < 50:
            continue
        m = np.flatnonzero(anc == a)
        X1 = np.column_stack([np.ones(len(tr)), A[tr]])
        Xp = np.column_stack([np.ones(len(m)), A[r0[m]]])
        lt[m] = Xp @ np.linalg.lstsq(X1, yt[tr], rcond=None)[0]
        lc[m] = Xp @ np.linalg.lstsq(X1, yc[tr], rcond=None)[0]
    pairs = pairs.with_columns(lt=pl.Series(lt), lc=pl.Series(lc), at=pl.Series(yt[r0]), ac=pl.Series(yc[r0])).drop_nans().drop_nulls()
    bc = pairs.group_by("bi").agg(bc_t=c("lt").mean(), gap_t=(c("at") - c("lt")).mean(), bc_c=c("lc").mean(), gap_c=(c("ac") - c("lc")).mean())
    b = b.with_row_index("bi").join(bc, on="bi", how="left")
    return b.select("gsis_id", "game_id", *COLS)


SETS = {
    "receiving": (["t_sh_r8", "ctl_t_sh"], {
        "H148 the backcast pair": ["bc_t", "gap_t"],
        "the share per snap (the simpler cousin)": ["tps", "snap_r8"],
        "H148 the backcast pair, beside the share per snap": ("tps", "snap_r8", "bc_t", "gap_t"),
        "the smoother's level": ["kf_t_sh"],
        "the smoother's level and gap": ["kf_t_sh", "kg_t_sh"],
        "the recency-weighted share": ["ew_t_sh"],
    }),
    "rushing": (["c_sh_r8", "ctl_c_sh"], {
        "H148 the backcast pair": ["bc_c", "gap_c"],
        "the share per snap (the simpler cousin)": ["cps", "snap_r8"],
        "H148 the backcast pair, beside the share per snap": ("cps", "snap_r8", "bc_c", "gap_c"),
        "the smoother's level": ["kf_c_sh"],
        "the smoother's level and gap": ["kf_c_sh", "kg_c_sh"],
        "the recency-weighted share": ["ew_c_sh"],
    }),
}
print("== The yardstick: next game's yards, every board row with the player's state before the game")
for target, (base_cols, adds) in SETS.items():
    board = Y.load_board(target, "next")
    keys = board.keys
    fr = board_inputs(board)
    used = sorted(set(base_cols) | {x for v in adds.values() for x in v})  # tuples flatten the same way
    feats = board.features.join(fr.select(*keys, *used), on=keys, how="left").with_columns(c(x).fill_nan(None).fill_null(c(x).median()) for x in used)
    print(f"  {target}: board rows {board.features.height:,} (seasons {board.features['season'].min()}-{board.features['season'].max()}); with a game before them {fr.height / board.features.height:.2f}")
    for beside in ((), ("participation",)):
        crude = board.forecast(beside)
        base = board.forecast(beside, extra=base_cols, feats=feats)
        g0 = Y.gain(base, crude, keys)
        lab = "+".join(beside) or "crude"
        null0 = [Y.gain(board.forecast(beside, extra=base_cols, feats=Y.shuffle_within_weeks(feats, base_cols, seed=SEED + 3000 + k)), crude, keys).share for k in range(1, 20)]
        print(f"    beside {lab}: his last-8 share and the control add {pct(g0.share)} (90% {pct(g0.lo)} to {pct(g0.hi)}); copies max {pct(float(np.max(null0)))}")
        for name, add in adds.items():
            pre = []
            if isinstance(add, tuple):  # (pre-columns..., added pair): the pair beside the base and the pre-columns
                pre, add = list(add[:2]), list(add[2:])
            b2 = board.forecast(beside, extra=[*base_cols, *pre], feats=feats) if pre else base
            new = board.forecast(beside, extra=[*base_cols, *pre, *add], feats=feats)
            g = Y.gain(new, b2, keys)
            null = [Y.gain(board.forecast(beside, extra=[*base_cols, *pre, *add], feats=Y.shuffle_within_weeks(feats, add, seed=SEED + 2000 + k)), b2, keys).share for k in range(1, 20)]
            counts = g.lo > 0 and g.share > max(null)
            print(f"      + {name:30s}: {pct(g.share)} (90% {pct(g.lo)} to {pct(g.hi)}); copies max {pct(float(np.max(null)))}; counts {'yes' if counts else 'no'}; range score {g.verdict}")
