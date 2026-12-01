"""dline-play's walk-forward history in the standard schema (rule e; decision 0065, calls 37-40), and its
MLflow attempt. Each variant is `outputs/dline-play/<variant>/<run_id>/history.parquet`:

- `in_season` (per game and offense, keys `game_id`, `team` (the offense), with `defteam`; as of the
  kickoff; shares of a dropback or a designed run over the league's rate in the situation):
  - `matchup_pressure_next_game`: rung 4, line-play's saved `pressure_next_game` (history v2) for
    the offense plus the defense's effect, and (v2, the CEO's answers) last season's pass rating
    fading in over the first games (2019 on);
  - `matchup_pressure_next_game_own`: rung 1, the two sides' own effects (where line-play's
    history is missing; 2018 on);
  - `matchup_sack_next_game`: sacks a dropback, the offense's sacks-and-hits and sacks effects plus
    the defense's sacks-and-hits effect;
  - `matchup_stuff_next_game`: stuffs a designed run, rung 2 (both sides' effects and the defense's
    last season);
  - `front_pass_next_game`: the front's own pressure over expected
    (the offense's habit out), from its sacks-and-hits effect, with (v2) last season's pass rating
    fading in (no rest-of-season pass quantity: it doesn't beat its copies, B14);
  - `front_run_next_game`: the same for stuffs, with (v2) last season's run rating at full weight
    (a fade capped at 4 games was tried at the CEO's ask and lost; the CEO chose full weight, call 54);
    `front_run_rest_of_season`: from the stuff effect alone;
  - columns beside every row: `d_sh`, `d_st` (the defense's pulled effects), `o_sh`, `o_st`
    (the offense's), `ravg` (the expected front's rushers' average), `star_out`.
- `between_seasons` (retrospective, per defense and target season, keys `team` (the defense),
  `season`, with `input_season`; as of 1 March after the input season): `front_pass_season` and
  `front_run_season` (the season's ratings, pulled), and `front_run_next_season` (its walked
  forecast). No `front_pass_next_season`: it doesn't beat its copies (B15).
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import UTC_TIME, check_output
from pcf.experts.dline_play import ceo as CE
from pcf.experts.dline_play import common as K
from pcf.experts.dline_play import data as D
from pcf.experts.dline_play import report as R
from pcf.validation import stabilize as st

c = pl.col
MODEL, VERSION = "dline-play", "v2"
STD = [
    "as_of",
    "quantity",
    "mean",
    "q10",
    "q50",
    "q90",
    "model",
    "model_version",
    "run_id",
    "train_end",
    "cadence",
]
EXTRA = ["d_sh", "d_st", "o_sh", "o_st", "ravg", "star_out"]
# quantity: (target, weight, columns, first season of rows); "fade:<p>" is last season's rating fading in,
# its half-life picked per season on the earlier seasons (decision 0065, the CEO's answers)
IN_SEASON = {
    "matchup_pressure_next_game": ("pr_oe", "pn", ["lp_press", "d_sh", "fade:fp"], 2016),
    "matchup_pressure_next_game_own": ("pr_oe", "pn", ["o_sh", "d_sh"], 2016),
    "matchup_sack_next_game": ("sk_tr", "n", ["o_sh", "o_sk", "d_sh"], 2008),
    "matchup_stuff_next_game": ("st_t", "r", ["o_st", "d_st", "prior_st"], 2008),
    "front_pass_next_game": ("fpoe", "pn", ["d_sh", "fade:fp"], 2016),
    "front_run_next_game": ("fst", "r", ["d_st", "prior_st"], 2008),
    "front_run_rest_of_season": ("fst_rest", "rr", ["d_st"], 2008),
}


def _season_end() -> dict[int, datetime]:
    g = D.load("dropbacks").group_by("season").agg(k=c("known_at").max()).sort("season")
    return dict(zip(g["season"].to_list(), g["k"].cum_max().to_list(), strict=True))


def _stamp(
    df: pl.DataFrame, run_id: str, cadence: str, through: pl.Expr, as_of: pl.Expr
) -> pl.DataFrame:
    return df.with_columns(as_of=as_of.cast(UTC_TIME), train_end=through.replace_strict(_season_end(), default=None, return_dtype=UTC_TIME),
                           model=pl.lit(MODEL), model_version=pl.lit(VERSION), run_id=pl.lit(run_id), cadence=pl.lit(cadence), q50=c("mean"))  # fmt: skip


def in_season(run_id: str) -> tuple[pl.DataFrame, dict]:
    g0 = CE.columns(R.g_all())
    parts, cov = [], {}
    for q, (y, w, cols, first) in IN_SEASON.items():
        base = [x for x in cols if not x.startswith("fade:")]
        fade = [x.removeprefix("fade:") for x in cols if x.startswith("fade:")]
        g = g0.filter(
            c("season") >= first,
            c(w) > 0,
            c(y).is_not_null() if fade else pl.lit(True),
            *[c(x).is_not_null() for x in base],
        )
        fc = CE._fade(g, base, fade[0], y, w)[0] if fade else K.walk(g, cols, y, w)
        sd = K.range_sd(
            g[y].to_numpy(),
            fc,
            g[w].cast(pl.Float64).to_numpy(),
            g[w].cast(pl.Float64).to_numpy(),
            g["season"].to_numpy(),
        )
        x = g.select("game_id", "team", c("dft").alias("defteam"), "season", "week", "kickoff", *EXTRA, y).with_columns(
            quantity=pl.lit(q), mean=pl.Series(fc), q10=pl.Series(fc - K.Z80 * sd), q90=pl.Series(fc + K.Z80 * sd))  # fmt: skip
        x = x.filter(c("mean").is_finite(), c("q10").is_finite())
        tst = x.filter(c("season").is_in(R.TEST), c(y).is_not_null())
        cov[f"coverage_{q}"] = float(
            tst.select(((c(y) >= c("q10")) & (c(y) <= c("q90"))).mean()).item()
        )
        parts.append(x.drop(y))
    t = pl.concat(parts).with_columns(
        c("ravg").fill_null(float("nan")), c("star_out").fill_null(0.0)
    )
    t = _stamp(t, run_id, "in_season", c("season") - 1, c("kickoff"))
    return t.select("game_id", "team", "defteam", "season", "week", *EXTRA, *STD), cov


def between_seasons(run_id: str) -> tuple[pl.DataFrame, dict]:
    p = R.season_pairs()
    rows, cov = [], {}
    # the season's ratings (every defense-season, the 2024 rows are the 2025 priors)
    g = R.g_all()
    ks = eval((D.cache_dir() / "k.txt").read_text(encoding="utf-8"))  # noqa: S307 (our own repr of floats)
    s = g.group_by("dft", "season").agg(
        fp=(c("fpoe") * c("pn")).sum(),
        pn=c("pn").sum(),
        fs=(c("fst") * c("r")).sum(),
        r=c("r").sum(),
    )
    s = s.with_columns(
        x_p=pl.when(c("pn") > 0).then(c("fp") / (c("pn") + c("season").map_elements(lambda t: ks["fpoe"].get(int(t), np.nan), return_dtype=pl.Float64))),
        x_st=c("fs") / (c("r") + c("season").map_elements(lambda t: ks["fst"].get(int(t), np.nan), return_dtype=pl.Float64)),
    )  # fmt: skip
    for q, col in (("front_pass_season", "x_p"), ("front_run_season", "x_st")):
        rows.append(s.filter(c(col).is_not_null(), c(col).is_finite()).select(c("dft").alias("team"), (c("season") + 1).alias("season"), input_season=c("season"),
                                                                            quantity=pl.lit(q), mean=c(col), q10=c(col), q90=c(col)))  # fmt: skip
    # next season's run rating: the walk on earlier pairs, and one variance per target season
    q = p.filter(c("y_st").is_not_null(), c("x_st").is_not_null(), c("r1") > 0)
    X = np.column_stack([np.ones(q.height), q["x_st"].to_numpy()])
    yv, wv, tg = q["y_st"].to_numpy(), q["r1"].cast(pl.Float64).to_numpy(), q["target"].to_numpy()
    co = K.walk_coefs(X, yv, wv, tg, min_rows=60)
    co[D.LAST + 1] = st.wls(X, yv, wv)
    fc = np.array([X[i] @ co[int(t)] if int(t) in co else np.nan for i, t in enumerate(tg)])
    res2 = (yv - fc) ** 2
    var = {
        T: float(
            np.average(res2[(tg < T) & np.isfinite(res2)], weights=wv[(tg < T) & np.isfinite(res2)])
        )
        for T in co
        if ((tg < T) & np.isfinite(res2)).sum() >= 60
    }
    r = s.filter(c("x_st").is_not_null(), c("x_st").is_finite()).with_columns(
        target=c("season") + 1
    )
    mean = np.array(
        [
            co[int(t)][0] + co[int(t)][1] * xv if int(t) in co else np.nan
            for t, xv in zip(r["target"], r["x_st"].to_numpy(), strict=True)
        ]
    )
    sd = np.sqrt(np.array([var.get(int(t), np.nan) for t in r["target"]]))
    nxt = r.with_columns(m=pl.Series(mean), s=pl.Series(sd)).select(c("dft").alias("team"), c("target").alias("season"), input_season=c("season"), quantity=pl.lit("front_run_next_season"),
                                                                     mean=c("m"), q10=c("m") - K.Z80 * c("s"), q90=c("m") + K.Z80 * c("s"))  # fmt: skip
    rows.append(nxt)
    j = nxt.join(
        q.select(c("dft").alias("team"), c("target").alias("season"), "y_st"), on=["team", "season"]
    ).filter(c("q10").is_finite(), c("season").is_in(R.TEST))
    cov["coverage_front_run_next_season"] = float(
        j.select(((c("y_st") >= c("q10")) & (c("y_st") <= c("q90"))).mean()).item()
    )
    t = pl.concat(rows).filter(c("mean").is_finite(), c("q10").is_finite())
    t = _stamp(
        t,
        run_id,
        "retrospective",
        c("input_season"),
        pl.datetime(c("input_season") + 1, 3, 1, time_zone="UTC"),
    )
    return t.select("team", "season", "input_season", *STD), cov


def save(no_log: bool = False) -> dict:
    out = K.Report("history")
    out(
        "# dline-play's walk-forward history (the standard schema)",
        "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.",
        "",
    )

    def build(run_id: str):
        a, ca = in_season(run_id)
        b, cb = between_seasons(run_id)
        check_output(a, ["game_id", "team"])
        check_output(b, ["team", "season"])
        tabs = {"in_season": a, "between_seasons": b}
        for k, v in tabs.items():
            out(
                f"- {k}: {v.height:,} rows; quantities {sorted(v['quantity'].unique().to_list())}; seasons {v['season'].min()}-{v['season'].max()}"
            )
        cov = {**ca, **cb}
        out(
            "",
            "  80% ranges' coverage on the test seasons (2018-2024): "
            + "; ".join(f"{k.removeprefix('coverage_')} {v:.1%}" for k, v in cov.items()),
        )
        return tabs, cov

    if no_log:
        tabs, cov = build("no-log")
    else:
        from pcf.core import tracking

        lk = K.report_dir() / "leakage.txt"
        passed = lk.exists() and "FAIL" not in lk.read_text(encoding="utf-8")
        train_end = D.load("dropbacks")["known_at"].max()
        with tracking.attempt(D.ID, train_end=train_end, name="dline-play v2",
                              params={"copies": K.COPIES, "test": "2018-2024 (PFR 2019-2024)", "earlier": "2008-2015", "vault": "closed",
                                      "pressure": "rung 4 (line-play's pressure_next_game + the defense's sacks-and-hits effect)",
                                      "stuffs": "rung 2 (both sides + the defense's last season)", "sacks": "offense + the defense's sacks-and-hits effect"}) as run:  # fmt: skip
            run_id = run.info.run_id
            tabs, cov = build(run_id)
            for k, v in tabs.items():
                folder = get_config().zone("outputs") / D.ID / k / run_id
                folder.mkdir(parents=True, exist_ok=True)
                v.write_parquet(folder / "history.parquet")
            tracking.log_metrics(cov)
            tracking.log_checks({"leakage": passed})
            for name in (
                "standin",
                "pass",
                "rung4",
                "run",
                "sacks",
                "earlier",
                "next_season",
                "downstream",
                "consistency",
                "misses",
                "leakage",
                "adjustment",
                "fading_prior",
                "spotcheck_f317",
                "run_fade",
            ):
                p = K.report_dir() / f"{name}.txt"
                if p.exists():
                    tracking.log_text(p.read_text(encoding="utf-8"), f"{name}.txt")
            out(
                "",
                f"run {run_id}; leakage passed: {passed}; saved {datetime.now(UTC):%Y-%m-%d %H:%M} UTC",
            )
        (K.report_dir() / "history_run.txt").write_text(run_id + "\n", encoding="utf-8")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    K.save_verdicts({"coverage": cov})
    return tabs
