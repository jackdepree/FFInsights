"""line-play's walk-forward history in the standard schema (rule e; decision 0064, calls 33-36), and its
MLflow attempt. Each variant is `outputs/line-play/<variant>/<run_id>/history.parquet`:

- `in_season` (per team-game, keys `game_id`, `team`; as of the kickoff):
  - `line_pass_next_game`: the line's own pressure over expected a dropback next game, the
    starter's part out (v2, the CEO's answers, 2026-12-01: sacks and hits over the previous 8
    games, with last season's QB-adjusted rating fading in over the first games; points of
    pressure rate / 100), q10-q90 from the walked spread at the game's expected dropbacks;
  - `line_pass_rest_of_season`: the same over the rest of the season;
  - `pressure_next_game`: the team's pressure over expected with the starter's own part added
    (rung 1 + I300, graduated), for the sack and QB models;
  - `line_run_next_game`, `line_run_rest_of_season`: yards before contact over expected a carry
    (the live PFR rate and last season's run rating at full weight; a fade capped at 4 games was tried
    and lost, call 55, and the CEO chose full weight, call 58), 2020 on;
  - columns beside every row: `five_pm` (the expected five's mean plus-minus from last season,
    points of pressure rate), `five_snaps` (their snaps together), `qb_pm` (the starter's part),
    `m_sh`, `m_yb` (the pulled live rates), `m_shq` (the line's window with each past game's
    starter's part out: the QB-free reading, not shipped as the rating; decision 0064, call 44).
- `between_seasons` (retrospective, per team and target season, keys `team`, `season`, with
  `input_season`; as of 1 March after the input season): `line_pass_season` (the season's
  retrospective rating: participation's poe with its QBs' parts out, pulled), `line_pass_next_season` (its walked forecast
  of next season's poe), `line_run_season`, `line_run_next_season`. Input season 2024's rows are
  the 2025 priors (made from 2024 and earlier; the vault's outcomes are never read).

`train_end`: the last play known in the seasons the walk was fit on (in season: the seasons
before the row's; between seasons: through the input season).
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import UTC_TIME, check_output
from pcf.experts.line_play import common as K
from pcf.experts.line_play import data as D
from pcf.experts.line_play import ladder as L
from pcf.experts.line_play import report as R

c = pl.col
MODEL, VERSION = "line-play", "v2"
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
EXTRA = ["five_pm", "five_snaps", "qb_pm", "m_sh", "m_shq", "m_yb"]


def _season_end() -> dict[int, datetime]:
    g = D.load("dropbacks").group_by("season").agg(k=c("known_at").max()).sort("season")
    return dict(zip(g["season"].to_list(), g["k"].cum_max().to_list(), strict=True))


def _stamp(
    df: pl.DataFrame, run_id: str, cadence: str, through: pl.Expr, as_of: pl.Expr
) -> pl.DataFrame:
    return df.with_columns(
        as_of=as_of.cast(UTC_TIME), train_end=through.replace_strict(_season_end(), default=None, return_dtype=UTC_TIME),
        model=pl.lit(MODEL), model_version=pl.lit(VERSION), run_id=pl.lit(run_id), cadence=pl.lit(cadence), q50=c("mean"),
    )  # fmt: skip


def _amount(df: pl.DataFrame, q: str, mean: str, sd: str) -> pl.DataFrame:
    return df.with_columns(
        quantity=pl.lit(q), mean=c(mean), q10=c(mean) - K.Z80 * c(sd), q90=c(mean) + K.Z80 * c(sd)
    )


def in_season(run_id: str) -> tuple[pl.DataFrame, dict]:
    from pcf.experts.line_play import ceo

    g = ceo.columns().filter(c("season") >= 2016)
    # the CEO's answers (2026-12-01; decision 0064, calls 41-50): the line's pass rating forecasts its own
    # pressure (the starter's part out) with last season's QB-adjusted rating fading in; runs keep last season's rating at full weight (the CEO, call 58)
    fc = pl.read_parquet(D.cache_dir() / "forecast_ceo.parquet")
    fp = fc.select(
        "game_id", "team", "pass_next_mean", "pass_next_sd", "pass_rest_mean", "pass_rest_sd"
    )
    fr = fc.select(
        "game_id", "team", "run_next_mean", "run_next_sd", "run_rest_mean", "run_rest_sd"
    )
    pr = R._forecast_table(g, ["m_sh", "qb_pm"], "poe", "pn", "pressure_next")
    x = g.select(
        "game_id",
        "team",
        "season",
        "week",
        "kickoff",
        "poe",
        "pn",
        "poe_rest",
        "poe_q",
        "poe_rest_q",
        "yb_oe",
        "car",
        "yb_rest",
        *EXTRA,
    )
    x = (
        x.join(fp, on=["game_id", "team"], how="left")
        .join(fr, on=["game_id", "team"], how="left")
        .join(pr, on=["game_id", "team"], how="left")
    )
    parts = [_amount(x, "line_pass_next_game", "pass_next_mean", "pass_next_sd"), _amount(x, "line_pass_rest_of_season", "pass_rest_mean", "pass_rest_sd"),
             _amount(x, "pressure_next_game", "pressure_next_mean", "pressure_next_sd"), _amount(x, "line_run_next_game", "run_next_mean", "run_next_sd"),
             _amount(x, "line_run_rest_of_season", "run_rest_mean", "run_rest_sd")]  # fmt: skip
    keep = ["game_id", "team", "season", "week", "kickoff", *EXTRA]
    t = pl.concat([p.select(*keep, "quantity", "mean", "q10", "q90") for p in parts]).filter(
        c("mean").is_finite(), c("q10").is_finite()
    )
    t = t.with_columns(c("five_pm").fill_null(0.0), c("five_snaps").fill_null(0.0))
    t = _stamp(t, run_id, "in_season", c("season") - 1, c("kickoff")).select(
        "game_id", "team", "season", "week", *EXTRA, *STD
    )
    cov = {}
    for q, y in (
        ("line_pass_next_game", "poe_q"),
        ("line_pass_rest_of_season", "poe_rest_q"),
        ("pressure_next_game", "poe"),
        ("line_run_next_game", "yb_oe"),
        ("line_run_rest_of_season", "yb_rest"),
    ):
        j = (
            t.filter(c("quantity") == q, c("season").is_in(L.TEST))
            .join(x.select("game_id", "team", y), on=["game_id", "team"])
            .filter(c(y).is_not_null())
        )
        cov[f"coverage_{q}"] = float(
            j.select(((c(y) >= c("q10")) & (c(y) <= c("q90"))).mean()).item()
        )
    return t, cov


def between_seasons(run_id: str) -> tuple[pl.DataFrame, dict]:
    p = R.season_pairs()
    g = L.features()
    ks = eval((D.cache_dir() / "k.txt").read_text(encoding="utf-8"))  # noqa: S307 (our own repr of floats)
    s = g.group_by("team", "season").agg(
        ps=c("poe_sum").sum(),
        pn=c("pn").sum(),
        ys=(c("yb_oe") * c("car")).sum(),
        car=c("car").sum(),
    )

    def kmap(r):
        return c("season").map_elements(
            lambda t: ks[r].get(int(t), np.nan), return_dtype=pl.Float64
        )  # noqa: E731

    s = s.with_columns(
        x_poe=pl.when(c("pn") > 0).then(c("ps") / (c("pn") + kmap("poe"))),
        x_ybt=pl.when(c("car") > 0).then(c("ys") / (c("car") + kmap("yb"))),
    )
    from pcf.experts.line_play import ceo

    sq, pq = (
        ceo.season_q()
    )  # the pass rating with its QBs' parts out (the CEO, 2026-12-01; call 47)
    rows, cov = [], {}
    for name, xcol, y, w, pp, ss in (
        ("pass", "x_pq", "y_pq1", "pn1", pq, sq),
        ("run", "x_ybt", "y_yb1", "car1", p, s),
    ):
        q = pp.filter(c(y).is_not_null(), c(w) > 0, c(xcol).is_not_null())
        X = np.column_stack([np.ones(q.height), q[xcol].to_numpy()])
        yv, wv, tg = q[y].to_numpy(), q[w].cast(pl.Float64).to_numpy(), q["target"].to_numpy()
        co = L.K.walk_coefs(X, yv, wv, tg, min_rows=30)
        from pcf.validation import stabilize as st

        co[D.LAST + 1] = st.wls(X, yv, wv)
        fc = np.array([X[i] @ co[int(t)] if int(t) in co else np.nan for i, t in enumerate(tg)])
        res2 = (yv - fc) ** 2
        var = {
            T: float(
                np.average(
                    res2[(tg < T) & np.isfinite(res2)], weights=wv[(tg < T) & np.isfinite(res2)]
                )
            )
            for T in co
            if ((tg < T) & np.isfinite(res2)).sum() >= 30
        }
        r = ss.filter(c(xcol).is_not_null()).with_columns(target=c("season") + 1)
        b = [co.get(int(t)) for t in r["target"]]
        mean = np.array(
            [
                np.nan if bb is None else bb[0] + bb[1] * xv
                for bb, xv in zip(b, r[xcol].to_numpy(), strict=True)
            ]
        )
        sd = np.sqrt(np.array([var.get(int(t), np.nan) for t in r["target"]]))
        r = r.with_columns(mean_n=pl.Series(mean), sd_n=pl.Series(sd), sd_s=pl.lit(0.0))
        season_q = r.select(
            "team",
            c("target").alias("season"),
            input_season=c("season"),
            quantity=pl.lit(f"line_{name}_season"),
            mean=c(xcol),
            q10=c(xcol),
            q90=c(xcol),
        )
        nxt = r.select("team", c("target").alias("season"), input_season=c("season"), quantity=pl.lit(f"line_{name}_next_season"), mean=c("mean_n"),
                       q10=c("mean_n") - K.Z80 * c("sd_n"), q90=c("mean_n") + K.Z80 * c("sd_n"))  # fmt: skip
        rows += [season_q, nxt]
        j = nxt.join(
            q.select("team", c("target").alias("season"), y), on=["team", "season"]
        ).filter(c("q10").is_finite())
        cov[f"coverage_{name}_next_season"] = float(
            j.select(((c(y) >= c("q10")) & (c(y) <= c("q90"))).mean()).item()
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
        "# line-play's walk-forward history (the standard schema)",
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
            "  80% ranges' coverage on the test seasons: "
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
        with tracking.attempt(D.ID, train_end=train_end, name="line-play v2",
                              params={"copies": K.COPIES, "test": "2018-2024 (runs 2019-2024)", "earlier": "2008-2015", "vault": "closed",
                                      "pass": "the line's own pressure: sacks and hits + last season's QB-adjusted rating fading in", "run": "rung 2 (PFR yards before contact + last season)", "pressure": "rung 1 + I300"}) as run:  # fmt: skip
            run_id = run.info.run_id
            tabs, cov = build(run_id)
            for k, v in tabs.items():
                folder = get_config().zone("outputs") / D.ID / k / run_id
                folder.mkdir(parents=True, exist_ok=True)
                v.write_parquet(folder / "history.parquet")
            tracking.log_metrics(cov)
            tracking.log_checks({"leakage": passed})
            for name in (
                "spotcheck_f306",
                "qb_adjusted",
                "fading_prior",
                "next_season_q",
                "standin",
                "pass",
                "run",
                "next_season",
                "sacks",
                "earlier",
                "readings",
                "downstream",
                "leakage",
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
