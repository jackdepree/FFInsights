"""qb-talent downstream, on the yardstick (the brief's downstream test; decision 0061, call 31).

The shipped in-season rung's forecast for the QB on each passing-board row (his pooled rate's part
and the opponent's, from games before the row's game, the walk-forward weights of that season),
scored beside participation on the QB passing yards boards (next game and rest of season), against
19 copies shuffled within each week (`score_input(copies=19)`). Writes `downstream.txt`.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime

import numpy as np
import polars as pl

from pcf.baselines.crude import yardstick as Y
from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import inseason as I
from pcf.experts.qb_talent import report as Rp
from pcf.experts.qb_talent import value as V

c = pl.col


def frame_for(rows: pl.DataFrame) -> pl.DataFrame:
    """rows: gsis_id, game_id, season, team -> qbt_rate (his part) and qbt_game (his part plus the
    opponent's), both before the game."""
    g = D.qb_games()
    s = D.qb_seasons(g)
    o = I.run_all(g)
    co = V.coefs_r2(o, o["frame"])
    pull = K.Pull(g, s, "epa_x", "db", K.FLOOR)
    tg = D.load("team_games").select("game_id", "team", "opponent", "kickoff")
    r = rows.join(tg, on=["game_id", "team"], how="left")
    q = r.select("season", c("gsis_id").alias("id"), "kickoff")
    rt = V.rate_at(q, V.qb_clock(g, s), s, co, pull)
    fr = o["frame"].select("game_id", "defteam", "pre_ae", "pre_an", "h_ae", "h_an").unique(["game_id", "defteam"])
    r = r.with_columns(qbt_rate=rt["rate"]).join(fr.rename({"defteam": "opponent"}), on=["game_id", "opponent"], how="left")
    kd = np.array([co.get(int(t), (0, 0, 1000.0))[2] for t in r["season"]])
    b_opp = []
    x = o["next"]
    from pcf.validation import stabilize as st

    yf = np.where(x["scored"], x["y"], np.nan)
    bo = {}
    for T, (dl, kdd) in x["r2_pick"].items():
        X = np.column_stack([x["pools"][dl], x["opp"][kdd]])
        ok = (x["season"] < T) & np.isfinite(yf) & np.isfinite(X).all(1)
        bo[int(T)] = float(st.wls(X[ok], yf[ok], x["w"][ok])[1])
    b_opp = np.array([bo.get(int(t), np.nan) for t in r["season"]])
    opp = ((r["pre_ae"].fill_null(0) + 0.5 * r["h_ae"].fill_null(0)) / (r["pre_an"].fill_null(0) + 0.5 * r["h_an"].fill_null(0) + kd)).to_numpy()
    bko = pl.read_parquet(D.cache_dir() / "values.parquet").select("game_id", "team", "qb_id", "bk_off")
    r = r.with_columns(qbt_game=c("qbt_rate") + pl.Series(b_opp * opp)).join(bko, on=["game_id", "team"], how="left")
    r = r.with_columns(qbt_v2=c("qbt_game") + pl.when(c("gsis_id") == c("qb_id")).then(c("bk_off")).otherwise(0.0).fill_null(0.0))
    return r.select("gsis_id", "game_id", "qbt_rate", "qbt_game", "qbt_v2")


def report() -> dict:
    out = K.Report("downstream")
    out("# qb-talent downstream: the in-season rate on the yardstick's QB passing yards", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "",
        "| Board | Input | Rows | Gain (share of squared error) | 90% interval | Range score change | Copies' best | Counts |",
        "|---|---|---|---|---|---|---|---|")  # fmt: skip
    res = {}
    for horizon in ("next", "rest"):
        board = Y.load_board("passing", horizon)
        rows = board.features.select(*board.keys, "season", "team")
        f = frame_for(rows)
        cover = f["qbt_rate"].is_finite().mean()
        groups = board.base.expert_groups()
        beside = ("participation",) if "participation" in groups else ()
        for name, cols in (("his rate (rung 2's QB part)", ["qbt_rate"]), ("his rate plus the opponent (rung 2)", ["qbt_game"]),
                           ("rung 2 with the backup-start offset (v2, shipped)", ["qbt_v2"])):  # fmt: skip
            fr = f.select(*board.keys, *cols)
            r = Y.score_input(board, fr, f"qb-talent {name}", beside=beside, copies=K.COPIES)
            res[(horizon, name)] = r
            out(f"| passing {horizon} | {name} | {r['rows']:,} | {100 * r['alone']:+.2f}% | {100 * r['alone_lo']:+.2f}% to {100 * r['alone_hi']:+.2f}% | {100 * r['range_alone']:+.2f}% | {100 * r['copies_max']:+.2f}% | {r['counts']} |")
        out("", f"  passing {horizon}: board rows with a qb-talent rate {cover:.1%} (the rest get the median); beside {beside or 'the crude inputs'}")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    Rp.save_verdicts({"downstream": {f"{h}|{n}": {k: v for k, v in r.items() if isinstance(v, (int, float, bool))} for (h, n), r in res.items()}})
    return res


def team_efficiency() -> dict:
    """The brief's second downstream reading: team-efficiency's published offense rating (and the
    opponent's defense rating), made before the game, beside our starter-less-usual rate difference,
    on the team's EPA per dropback (over the situation) that game; walk-forward by season (its
    history starts in 2016, so tests are 2017-2024), weighted by dropbacks, teams resampled. Scored
    on backup starts (the starter isn't the usual one) and on every team-game."""
    from pcf.data.gateway import END_OF_TIME, Gateway

    out = K.Report("downstream_team")
    out("# qb-talent downstream: team-efficiency's offense rating beside the QB change (I54's lag, I68's first games)", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.")
    key = "team-efficiency/off_next3_change"
    h = Gateway().view(END_OF_TIME, "in_season", {key: 1}).output(key)
    h = h.sort("as_of").unique(["game_id", "team"], keep="last").select("game_id", "team", "off_rating", "def_rating")
    vt = pl.read_parquet(D.cache_dir() / "values.parquet") if (D.cache_dir() / "values.parquet").exists() else V.values()["team_games"]
    vt = vt.with_columns(d_rate=c("st_rate") - c("us_rate"))
    g = D.qb_games().group_by("game_id", c("posteam").alias("team")).agg(e=c("epa_x").sum(), n=c("db").sum())
    x = vt.select("game_id", "season", "team", "opponent", "backup", "d_rate").join(h, on=["game_id", "team"], how="inner")
    x = x.join(h.select("game_id", c("team").alias("opponent"), opp_def=c("def_rating")), on=["game_id", "opponent"], how="left")
    x = x.join(g, on=["game_id", "team"], how="inner").filter(c("n") > 0, c("d_rate").is_finite(), c("opp_def").is_not_null())
    x = x.with_columns(y=c("e") / c("n")).sort("season", "game_id", "team")
    y, w, s, ids = x["y"].to_numpy(), x["n"].to_numpy().astype(float), x["season"].to_numpy(), x["team"].to_numpy()
    X0 = np.column_stack([x["off_rating"].to_numpy(), x["opp_def"].to_numpy()])
    X1 = np.column_stack([X0, x["d_rate"].to_numpy()])
    f0 = K.walk_ols(X0, y, w, s, intercept=True)
    f1 = K.walk_ols(X1, y, w, s, intercept=True)
    bk = x["backup"].to_numpy()
    res = {}
    for lab, m in (("backup starts", bk & np.isfinite(f0)), ("every team-game", np.isfinite(f0))):
        gd = K.gain(y[m], w[m], f0[m], f1[m], ids[m])
        Rp.line(out, f"the QB difference beside team-efficiency's ratings, {lab}", gd, K.per_season(y[m], w[m], f0[m], f1[m], s[m]))
        res[lab] = gd
    b = K.walk_coefs(np.column_stack([np.ones(len(y)), X1]), y, w, s)
    last = max(b)
    out(f"  the last fit's weights (target {last}): intercept {b[last][0]:+.3f}, off_rating {b[last][1]:+.3f}, opponent's def_rating {b[last][2]:+.3f}, the QB difference {b[last][3]:+.3f}")
    out(f"  rows {len(y):,}, backup starts {int(bk.sum()):,}")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    Rp.save_verdicts({"downstream_team": res})
    return res
