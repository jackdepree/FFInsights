# ruff: noqa: E501
"""N15 / I532 (N14's I495 form on the REST board, plus 2017-2018): qb-talent's rung-2 next-game forecast (his pooled part plus the opponent's), made for EVERY row of the passing
board from games before kickoff, with the shipped walk's own choices (delta, kd) and weights: no refit, no backup-start
offset. Then the coverage check and the passing board beside participation, 19 copies, by season.
Run from pcf/ -> n15_i532.txt"""
from __future__ import annotations

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.experts.qb_talent import common as K  # noqa: E402
from pcf.experts.qb_talent import data as D  # noqa: E402
from pcf.experts.qb_talent import inseason as I  # noqa: E402
from pcf.experts.qb_talent import value as V  # noqa: E402
from pcf.validation import stabilize as st  # noqa: E402

c = pl.col
SEED = get_config().seed
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
OUT: list[str] = []


def say(s=""):
    print(s, flush=True)
    OUT.append(s)


o = I.run_all()
g = D.qb_games()
s = D.qb_seasons(g)
pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
x = o["next"]
yf = np.where(x["scored"], x["y"], np.nan)
co = {}  # season -> (delta, b_pool, b_opp, kd): exactly rung 2's walk-forward choice and fit
for T, (dl, kd) in x["r2_pick"].items():
    X = np.column_stack([x["pools"][dl], x["opp"][kd]])
    ok = (x["season"] < T) & np.isfinite(yf) & np.isfinite(X).all(1)
    b = st.wls(X[ok], yf[ok], x["w"][ok])
    co[int(T)] = (float(dl), float(b[0]), float(b[1]), float(kd))

tg = D.load("team_games").select("season", "game_id", "team", "kickoff")
teams = tg.select("game_id", "team").join(tg.select("game_id", opp="team"), on="game_id").filter(c("team") != c("opp"))
# the defense's sums through each of its games, and last season's
dg = (g.filter(c("db") > 0).group_by("season", "game_id", "defteam").agg(ae=c("epa_x").sum(), an=c("db").sum(), kickoff=c("kickoff").min())
      .sort("kickoff", "game_id").with_columns(cae=c("ae").cum_sum().over("season", "defteam"), can=c("an").cum_sum().over("season", "defteam")))
dlast = dg.group_by("season", "defteam").agg(h_ae=c("ae").sum(), h_an=c("an").sum()).with_columns(c("season") + 1)


def forecast(rows: pl.DataFrame) -> pl.DataFrame:
    """rows: id, season, kickoff, defteam (any extra columns kept). Games strictly before the kickoff only."""
    rows = rows.with_row_index("_i")
    rt = V.rate_at(rows.select("season", "id", "kickoff"), V.qb_clock(g, s), s, {k: (v[0], v[1], v[3]) for k, v in co.items()}, pull).sort("_r")
    j = rows.sort("kickoff").join_asof(dg.select("season", "defteam", "kickoff", "cae", "can").sort("kickoff"), on="kickoff", by=["season", "defteam"], strategy="backward", allow_exact_matches=False)
    j = j.join(dlast, on=["season", "defteam"], how="left").sort("_i").with_columns(c("cae", "can", "h_ae", "h_an").fill_null(0.0))
    sea = j["season"].to_numpy()
    kd = np.array([co.get(int(t), (0, np.nan, np.nan, np.nan))[3] for t in sea])
    bo = np.array([co.get(int(t), (0, np.nan, np.nan, np.nan))[2] for t in sea])
    opp = (j["cae"].to_numpy() + 0.5 * j["h_ae"].to_numpy()) / (j["can"].to_numpy() + 0.5 * j["h_an"].to_numpy() + kd)
    return j.with_columns(qb_part=pl.Series(rt["rate"].to_numpy()), qb_next=pl.Series(rt["rate"].to_numpy() + bo * opp))


# check: on games he played, this rebuild equals rung 2
fr = o["frame"]
chk = forecast(fr.select("id", "season", "kickoff", "defteam", "game_id"))
diff = chk["qb_next"].to_numpy() - x["r2"]
m = np.isfinite(diff) & (chk["season"].to_numpy() >= 2016)
say(f"rebuild against rung 2 on {m.sum():,} QB games 2016-2024: largest |difference| {np.abs(diff[m]).max():.5f}, mean {np.abs(diff[m]).mean():.6f}, r {np.corrcoef(chk['qb_next'].to_numpy()[m], x['r2'][m])[0, 1]:.5f}")

board = Y.load_board("passing", "rest")
say(f"passing board columns used: keys {board.keys}")
b = board.features.select(*board.keys)
team_col = "team" if "team" in board.features.columns else ("posteam" if "posteam" in board.features.columns else None)
if team_col:
    b = board.features.select(*board.keys, team=team_col)
else:
    ro = D.roster().select("game_id", "gsis_id", "team").unique(["game_id", "gsis_id"], keep="first", maintain_order=True)
    b = b.join(ro, on=["game_id", "gsis_id"], how="left")
    say(f"  team from the game roster: known for {1 - b['team'].null_count() / b.height:.3f} of board rows")
b = b.join(teams, on=["game_id", "team"], how="left").join(tg.select("game_id", "team", "season", "kickoff"), on=["game_id", "team"], how="left")
have = b.drop_nulls(["opp", "kickoff"])
say(f"  board rows {b.height:,}; with a team, opponent and kickoff {have.height:,}")
f = forecast(have.select(c("gsis_id").alias("id"), "season", "kickoff", c("opp").alias("defteam"), "game_id"))
frame = b.select(*board.keys).join(f.select("game_id", c("id").alias("gsis_id"), "qb_next", "qb_part"), on=board.keys, how="left")
frame = frame.with_columns(c("qb_next", "qb_part").fill_nan(None))
played = Y.played_rows()
CSV = []
seasons = {st_.index: st_.season for st_ in board.steps}
for window, years in (("2019-2024", range(2019, 2025)), ("2017-2018 (earlier)", range(2017, 2019))):
    board = Y.load_board("passing", "rest")
    board.test = [i for i, sn in seasons.items() if sn in years]
    for col, label in (("qb_next", "rung 2 next game: his part plus the opponent's (I532)"), ("qb_part", "his part alone")):
        fr1 = frame.select(*board.keys, col)
        cv = Y.coverage_check(board, fr1, played)
        say(f"\n{window} {label}: coverage played / not played {cv['columns'][col]}; leak flag {cv['leak']}")
        if cv["leak"]:
            continue
        fr1 = fr1.with_columns(c(col).fill_null(c(col).median()))
        r = Y.score_input(board, fr1, label, beside=("participation",), copies=19, seed=SEED, played=played)
        feats = board.features.join(fr1, on=board.keys, how="left")
        base = board.forecast(("participation",)).select(*board.keys, "season", "y", base="mean")
        new = board.forecast(("participation",), extra=[col], feats=feats).select(*board.keys, "mean")
        per = base.join(new, on=board.keys).drop_nulls().group_by("season").agg(a=((c("mean") - c("y")) ** 2).sum(), bb=((c("base") - c("y")) ** 2).sum()).sort("season")
        say(f"  rest passing board beside participation: {pct(r['alone'])} ({pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; range score {pct(r['range_alone'])}: {r['verdict']}; rows {r['rows']:,}")
        say("  per season: " + " ".join(f"{sn % 100:02d}:{100 * (1 - a / bb):+.2f}" for sn, a, bb in per.iter_rows()))
        CSV += [{"window": window, "input": col, "season": sn, "gain_pct": 100 * (1 - a / bb), "pooled_pct": 100 * r["alone"], "copies_max_pct": 100 * r["copies_max"]} for sn, a, bb in per.iter_rows()]
pl.DataFrame(CSV).write_csv("projects/retro/batches/n15_i532_seasons.csv")
open("projects/retro/batches/n15_i532.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
