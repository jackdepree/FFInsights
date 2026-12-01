# ruff: noqa: E501
"""player-opportunity's build: the backlog on the team's volume (rung 2's inputs) and the boards.
Odds in build/ODDS.md, written before this ran.

The shipped team model (rung 2's Saturday form): the team's next-game targets (carries) from its own
last-8 targets and carries and the opponent's last-8 allowed, walk-forward least squares by season.
Each input below is added to it; scored on the team's targets and carries (2019-2024, team-seasons
resampled, 19 copies with the input moved among teams of the same week), then carried to the
players through the shipped rung (games he played).
- I183: the opponent defense's adjusted faced pass rate over expected and shotgun rate (N2's
  `n2_faced` frame: its faced rate in this season's earlier games less each opponent's usual, shrunk).
- I213: the season trend, (season - 2012) / 10, for the team's carries.
- I214: environment's play-mix taxes (dropbacks, runs) in two parts, weather and schedule (N12's split).
- I51: the chance the last starting QB starts (N1's walk-forward logistic, rebuilt here).
- I252: I183's own forecast (N2's) on the earlier seasons 2010-2017, each half of the season, each season.
- I215: the four play-mix taxes on the receiving board, scored on 2022-2024 only (the forecast-weather
  seasons; decision 0063, call 16), and 2019-2021 beside it.
- I253: (1) on the team yards board, the schedule part's yards-a-play tax alone against its three
  play-mix taxes alone; (2) dome, rest (short, long) and prime time, each alone, 19 copies each.

Run from pcf/:  python projects/player-opportunity/build/backlog_team.py > projects/player-opportunity/build/backlog_team.txt
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import LogisticRegression

from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B
from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import model as M
from pcf.config import get_config
from pcf.data.tables.store import load

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "retro" / "batches"))
import n2_faced as N2  # noqa: E402
import n12_common as N12  # noqa: E402
import n12_two_taxes as N12T  # noqa: E402

c = pl.col
SEED = get_config().seed
ROWS: list[dict] = []
COPIES = 19


def pct(x):
    return f"{100 * x:+.2f}%"


# ---------------------------------------------------------------- the inputs
def faced() -> pl.DataFrame:
    """I183: each defense's adjusted faced rate before each game (N2's frame), per opponent offense."""
    from pcf.experts.stabilization import data as SD

    tg = SD.team_games()
    out = None
    for m in ("proe", "shotgun"):
        f = N2.frame(tg, m).select(c("gsis_id").alias("opponent"), "game_id", c("dpart").alias(f"faced_{m}"))
        out = f if out is None else out.join(f, on=["opponent", "game_id"], how="full", coalesce=True)
    return out


def i252(R) -> None:
    from pcf.experts.stabilization import data as SD
    from pcf.experts.stabilization import evaluate as E

    tg = SD.team_games()
    R("\n== I252: I183's own forecast (N2's form) spot-checked again: next game's faced rate, the defense's part beside the opponent's usual")
    for m in ("proe", "shotgun"):
        f = N2.fit(N2.frame(tg, m)).filter(c("gi") > 0)
        for lab, x in (("earlier seasons 2010-2017", f.filter(c("season").is_between(2010, 2017))),
                       ("2018-2024, weeks 1-9", f.filter(c("season").is_between(2018, 2024) & (c("week") <= 9))),
                       ("2018-2024, weeks 10 on", f.filter(c("season").is_between(2018, 2024) & (c("week") >= 10)))):  # fmt: skip
            g = E.gain(x, "new", "base", seed=SEED)
            R(f"  {m:8s} {lab:26s}: {g.fmt()}")
        per = {s: E.sse_gain(f.filter(c("season") == s), "new", "base") for s in range(2010, 2025)}
        R(f"  {m:8s} by season: " + " ".join(f"{s % 100:02d}:{100 * v:+.1f}" for s, v in per.items()))
        for s, v in per.items():
            ROWS.append({"idea": f"I252 {m}", "target": "faced rate", "season": s, "gain_pct": 100 * v})


def qb_chance() -> pl.DataFrame:
    """I51: the chance the last starting QB starts, N1's walk-forward logistic (n1_qb.py), rebuilt."""
    ALL = list(range(2013, 2025))
    X = ["q", "d", "o", "dnp", "lp", "fp", "off_53", "reserve", "injured_last", "last_share", "streak", "first_game", "pulled"]
    g = load("game", parts=["schedule", "pregame"], seasons=ALL)
    g = g.select("game_id", "season", "week", "game_type", "kickoff", "home_team", "away_team", "home_qb_id", "away_qb_id")
    tg = pl.concat([
        g.select("game_id", "season", "week", "game_type", "kickoff", team="home_team", starter="home_qb_id"),
        g.select("game_id", "season", "week", "game_type", "kickoff", team="away_team", starter="away_qb_id"),
    ]).filter(c("starter").is_not_null()).sort("team", "kickoff")  # fmt: skip
    tg = tg.with_columns(last=c("starter").shift(1).over("team"), last_game=c("game_id").shift(1).over("team"),
                         first_game=(c("season") != c("season").shift(1).over("team")).cast(pl.Float64)).filter(c("last").is_not_null())  # fmt: skip
    tg = tg.with_columns(same=(c("starter") == c("starter").shift(1).over("team")).fill_null(False))
    tg = tg.with_columns(run_id=(~c("same")).cast(pl.Int32).cum_sum().over("team"))
    tg = tg.with_columns(run_len=pl.int_range(1, pl.len() + 1).over("team", "run_id"))
    tg = tg.with_columns(streak=c("run_len").shift(1).over("team").cast(pl.Float64).clip(0, 17), y=(c("starter") == c("last")).cast(pl.Float64))
    pg = load("player_game", parts=["roster", "injury", "snaps"], seasons=ALL)
    pg = pg.select("gsis_id", "game_id", "on_roster", "report_status", "practice_status", "offense_pct")
    spine = pg.filter(c("on_roster").fill_null(True)).select(last="gsis_id", game_id="game_id", on53=pl.lit(1.0))
    rep = pg.select(last="gsis_id", game_id="game_id", report_status="report_status", practice_status="practice_status")
    snaps = pg.select(last=c("gsis_id"), last_game=c("game_id"), last_share=c("offense_pct").fill_null(0.0))
    inj = load("player_game", parts=["injured"], seasons=ALL).select(last="gsis_id", last_game="game_id", injured_last=pl.lit(1.0))
    rw = load("roster_week", parts=["status"], seasons=[s for s in ALL if s >= 2016]).select(last="gsis_id", game_id="game_id", reserve=c("reserve").cast(pl.Float64))
    d = (tg.join(spine.unique(["last", "game_id"]), on=["last", "game_id"], how="left").join(rep.unique(["last", "game_id"]), on=["last", "game_id"], how="left")
         .join(snaps.unique(["last", "last_game"]), on=["last", "last_game"], how="left").join(inj.unique(["last", "last_game"]), on=["last", "last_game"], how="left")
         .join(rw.unique(["last", "game_id"]), on=["last", "game_id"], how="left"))  # fmt: skip
    ps = c("practice_status").fill_null("")
    d = d.with_columns(
        q=(c("report_status") == "Questionable").fill_null(False).cast(pl.Float64), d=(c("report_status") == "Doubtful").fill_null(False).cast(pl.Float64),
        o=(c("report_status") == "Out").fill_null(False).cast(pl.Float64), dnp=ps.str.starts_with("Did Not").cast(pl.Float64),
        lp=ps.str.starts_with("Limited").cast(pl.Float64), fp=ps.str.starts_with("Full").cast(pl.Float64), off_53=(1.0 - c("on53").fill_null(0.0)),
        reserve=c("reserve").fill_null(0.0), injured_last=c("injured_last").fill_null(0.0), last_share=c("last_share").fill_null(0.0),
    ).with_columns(pulled=(c("last_share") < 0.6).cast(pl.Float64), streak=c("streak").fill_null(0.0))  # fmt: skip
    d = d.with_columns(c(k).cast(pl.Float64).fill_nan(0.0).fill_null(0.0) for k in X)
    p = np.full(d.height, np.nan)
    s, x, yv = d["season"].to_numpy(), d.select(X).to_numpy().astype(float), d["y"].to_numpy().astype(int)
    for season in range(2014, 2025):
        tr, te = s < season, s == season
        p[te] = LogisticRegression(C=1.0, max_iter=5000).fit(x[tr], yv[tr]).predict_proba(x[te])[:, 1]
    return d.with_columns(qb_same=pl.Series(p)).select("game_id", "team", "qb_same").drop_nulls()


def taxes() -> pl.DataFrame:
    """I214: environment's dropbacks and runs taxes in two parts (N12's split), per team-game."""
    _, t = N12.load()
    out = None
    for tag, part in (("weather", N12T.WEATHER), ("schedule", N12T.SCHEDULE)):
        f = N12T.taxes(t, part, tag).select("game_id", "team", f"env_dropbacks_{tag}", f"env_runs_{tag}")
        out = f if out is None else out.join(f, on=["game_id", "team"], how="full", coalesce=True)
    return out


# ---------------------------------------------------------------- scoring on the team, then the players
def team_score(t, R, name, cols_t, cols_c, start):
    """The team model with the input against without, both trained from `start`, 2019-2024."""
    res = {}
    for y, extra in (("team_targets", cols_t), ("team_carries", cols_c)):
        if not extra:
            continue
        f0 = B.TEAM_BASE[y]
        tt = t.filter(c("season") >= start).drop_nulls([*f0, *extra, y])
        a = B.team_walk(tt, y, [*f0, *extra], B.TEST, start)
        b = B.team_walk(tt, y, f0, B.TEST, start)
        j = a.join(b.rename({f"{y}_hat": "b"}), on=["game_id", "team"]).join(tt.select("game_id", "team", "season", y), on=["game_id", "team"])
        ea, eb = (j[f"{y}_hat"] - j[y]).pow(2).to_numpy(), (j["b"] - j[y]).pow(2).to_numpy()
        cl = (j["team"] + j["season"].cast(pl.String)).to_numpy()
        g = M.gain(ea, eb, cl, SEED)
        per = M.by_season(ea, eb, j["season"].to_numpy())
        cps = []
        for k in range(1, COPIES + 1):
            ts = M.shuffle_within(tt, list(extra), ["season", "week"], SEED + 500 + k)
            a2 = B.team_walk(ts, y, [*f0, *extra], B.TEST, start)
            j2 = a2.join(b.rename({f"{y}_hat": "b"}), on=["game_id", "team"]).join(tt.select("game_id", "team", y), on=["game_id", "team"])
            cps.append(float(1 - (j2[f"{y}_hat"] - j2[y]).pow(2).sum() / (j2["b"] - j2[y]).pow(2).sum()))
        ok = g[1] > 0 and g[0] > max(cps)
        R(f"  {name:44s} {y:12s}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])}); copies' best {pct(max(cps))}; counts {ok} [{' '.join(f'{s % 100:02d}:{100 * v:+.1f}' for s, v in per.items())}] n={j.height:,}")
        for s, v in per.items():
            ROWS.append({"idea": name, "target": y, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2], "copies_max_pct": 100 * max(cps), "counts": ok})
        res[y] = (g, ok)
    return res


def player_score(d, t, picks, R, name, cols_t, cols_c, start):
    """The shipped rung with the new team volume against the shipped rung, games he played, 2019-2024."""
    out = {}
    for tag, extra_t, extra_c in (("new", cols_t, cols_c), ("base", [], [])):
        dd = d
        for y, extra in (("team_targets", extra_t), ("team_carries", extra_c)):
            tt = t.filter(c("season") >= start).drop_nulls([*B.TEAM_BASE[y], *cols_t, *cols_c, y]) if (cols_t or cols_c) else t
            w = B.team_walk(tt, y, [*B.TEAM_BASE[y], *extra], list(range(max(start + 1, 2016), 2025)), start).rename({f"{y}_hat": f"{y}_x"})
            dd = dd.join(w, on=["game_id", "team"], how="left").with_columns(c(f"{y}_x").fill_null(c(f"{y}_sat")))
        dd = dd.drop("team_targets_sat", "team_carries_sat").rename({"team_targets_x": "team_targets_sat", "team_carries_x": "team_carries_sat"})
        parts = []
        for s in B.TEST:
            pk = picks["rung1"][str(s)]
            pp = [B.rung_preds(dd, 1, pk[tg], [s], 2016, team="_sat").select(*B.KEYS, f"{tg}_pred") for tg in ("targets", "carries")]
            parts.append(pp[0].join(pp[1], on=B.KEYS))
        out[tag] = pl.concat(parts).with_columns(opps_pred=c("targets_pred") + c("carries_pred"))
    y = d.select(*B.KEYS, "season", "played", "targets", "carries", "opps", "team_season")
    j = out["new"].join(out["base"].select(*B.KEYS, *[c(f"{x}_pred").alias(f"{x}_b") for x in ("targets", "carries", "opps")]), on=B.KEYS).join(y, on=B.KEYS).filter(c("played") & c("season").is_in(B.TEST))
    for x in ("targets", "carries", "opps"):
        ea, eb = (j[f"{x}_pred"] - j[x]).pow(2).to_numpy(), (j[f"{x}_b"] - j[x]).pow(2).to_numpy()
        g = M.gain(ea, eb, j["team_season"].to_numpy(), SEED)
        per = M.by_season(ea, eb, j["season"].to_numpy())
        v = "counts" if g[1] > 0 else ("worse" if g[2] < 0 else "tie")
        R(f"    players, {name:36s} {x:8s}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])}) {v} [{' '.join(f'{s % 100:02d}:{100 * w:+.1f}' for s, w in per.items())}]")
        for s, w in per.items():
            ROWS.append({"idea": f"{name} (players)", "target": x, "season": s, "gain_pct": 100 * w, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2]})


class Rep:
    def __init__(self):
        self.lines = []

    def __call__(self, s=""):
        print(s, flush=True)
        self.lines.append(s)


def main() -> None:
    R = Rep()
    d = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
    _, t = B.rows()
    picks = json.loads((F.cache_dir() / "picks.json").read_text(encoding="utf-8"))
    t = t.with_columns(season=c("season").cast(pl.Int32))
    R("== The team's volume: the shipped team model with each input, 2019-2024 (team-seasons resampled, 19 copies)")
    fc = faced()
    t1 = t.join(fc, on=["opponent", "game_id"], how="left")
    team_score(t1, R, "I183: the opponent's faced rates", ["faced_proe", "faced_shotgun"], ["faced_proe", "faced_shotgun"], 2010 if t1["season"].min() <= 2010 else 2013)
    player_score(d, t1, picks, R, "I183", ["faced_proe", "faced_shotgun"], ["faced_proe", "faced_shotgun"], 2013)
    team_score(t, R, "I213: the season trend", [], ["trend"], 2013)
    player_score(d, t, picks, R, "I213", [], ["trend"], 2013)
    tx = taxes()
    t2 = t.join(tx, on=["game_id", "team"], how="left")
    for tag in ("weather", "schedule"):
        cols = [f"env_dropbacks_{tag}", f"env_runs_{tag}"]
        team_score(t2, R, f"I214: the {tag} part of the tax", cols, cols, 2016)
        player_score(d, t2, picks, R, f"I214 {tag}", cols, cols, 2016)
    # the weather part on the forecast seasons only (the weather rule)
    qb = qb_chance()
    t3 = t.join(qb, on=["game_id", "team"], how="left")
    team_score(t3, R, "I51: the chance the last starting QB starts", ["qb_same"], ["qb_same"], 2014)
    player_score(d, t3, picks, R, "I51", ["qb_same"], ["qb_same"], 2014)
    i252(R)

    # ---------------------------------------------------------------- I215 and I253 on the boards
    R("\n== I215: the four play-mix taxes on the receiving board beside participation (N12's frame), by era")
    _, te = N12.load()
    tx4 = None
    for o in ("dropbacks", "runs", "proe", "yards_per_play"):
        x = N12.mix_rows(te, o)
        from pcf.experts.environment import data as ED
        from pcf.experts.environment import ladder as EL

        w = EL.walk(x, o, [*N12.base_cols(o), *ED.TEAM_X], N12.TEST, tax_cols=list(ED.TEAM_X)).select("game_id", "team", c("tax").alias(f"env_{o}_tax"))
        tx4 = w if tx4 is None else tx4.join(w, on=["game_id", "team"], how="full", coalesce=True)
    board = Y.load_board("receiving", "next")
    f = board.features.select(*board.keys, "team").join(tx4, on=["game_id", "team"], how="left").drop("team")
    for lab, ss in (("2022-2024 (forecast weather: the rule)", [2022, 2023, 2024]), ("2019-2021 (observed weather)", [2019, 2020, 2021])):
        rows = board.features.filter(c("season").is_in(ss)).select(board.keys)
        r = Y.score_input(board, f, "tax", fill=0.0, rows=rows, beside=("participation",), copies=COPIES, seed=SEED)
        R(f"  receiving, {lab}: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}")
        ROWS.append({"idea": f"I215 receiving {lab}", "target": "receiving yards", "season": ss[0], "gain_pct": 100 * r["alone"], "lo_pct": 100 * r["alone_lo"], "hi_pct": 100 * r["alone_hi"], "counts": r["counts"]})

    R("\n== I253: on the team yards board (next game, beside crude), the schedule facts")
    tb = Y.load_board("team", "next")
    sch = None
    for o in ("dropbacks", "runs", "proe", "yards_per_play"):
        x = N12.mix_rows(te, o)
        w = EL.walk(x, o, [*N12.base_cols(o), *ED.TEAM_X], N12.TEST, tax_cols=list(N12T.SCHEDULE)).select("game_id", "team", c("tax").alias(f"sch_{o}"))
        sch = w if sch is None else sch.join(w, on=["game_id", "team"], how="full", coalesce=True)
    fs = tb.features.select(*tb.keys).join(sch, on=["game_id", "team"], how="left")
    early = dataclasses.replace(tb, test=[st.index for st in tb.steps if st.season == 2018], preds={})
    for lab, cols in (("(1) yards a play's schedule tax alone", ["sch_yards_per_play"]), ("(1) the three play-mix schedule taxes alone", ["sch_dropbacks", "sch_runs", "sch_proe"])):
        r = Y.score_input(tb, fs.select(*tb.keys, *cols), lab, fill=0.0, copies=COPIES, seed=SEED)
        e = Y.score_input(early, fs.select(*tb.keys, *cols), lab, fill=0.0)
        R(f"  {lab:46s}: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; 2018 {pct(e['alone'])} ({pct(e['alone_lo'])} to {pct(e['alone_hi'])})")
    facts = te.select("game_id", "team", "dome", "short_rest", "long_rest", "primetime")
    ff = tb.features.select(*tb.keys).join(facts, on=["game_id", "team"], how="left")
    for lab, cols in (("(2) dome", ["dome"]), ("(2) rest (short, long)", ["short_rest", "long_rest"]), ("(2) prime time", ["primetime"])):
        r = Y.score_input(tb, ff.select(*tb.keys, *cols), lab, fill=0.0, copies=COPIES, seed=SEED)
        e = Y.score_input(early, ff.select(*tb.keys, *cols), lab, fill=0.0, copies=COPIES, seed=SEED)
        R(f"  {lab:46s}: {pct(r['alone'])} (90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}); copies' best {pct(r['copies_max'])}; counts {r['counts']}; 2018 {pct(e['alone'])} (copies' best {pct(e['copies_max'])}, counts {e['counts']})")
    pl.DataFrame(ROWS).write_csv(HERE / "backlog_team_seasons.csv")


if __name__ == "__main__":
    main()
