"""Team-capital v1's saved walk-forward history (standard schema), to 2024.

    PYTHONPATH=src uv run python projects/team-capital/publish.py

- `team-capital/snap_pay`: each veteran's next-season snap share with pay, in March and on the
  eve of the season, 2018-2024, with a 10-90% range from earlier seasons' misses.
- `team-capital/fair_price`: each veteran's next deal if he signs one, as a percent of the cap,
  2020-2024, on 1 March. No range: it failed its test.
"""

import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R
import score as S

from pcf.config import get_config
from pcf.core import tracking
from pcf.core.contract import OUTPUT_SCHEMA, check_output
from pcf.experts.aging import data as AD
from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import panel as P

c = pl.col
MODEL, VERSION = "team_capital", "1"
BINS = 10


def stamped(df: pl.DataFrame, run_id: str, seasons: pl.DataFrame) -> pl.DataFrame:
    """Add the schema's columns. `df` has gsis_id, season, pos, quantity, as_of, mean, q10-q90."""
    ends = seasons.group_by("season").agg(k=c("known_at").max()).sort("season")
    known = dict(zip(ends["season"].to_list(), ends["k"].cum_max().to_list(), strict=True))
    out = df.with_columns(
        train_end=(c("season") - 1).replace_strict(known, return_dtype=OUTPUT_SCHEMA["train_end"]),
        as_of=c("as_of").cast(OUTPUT_SCHEMA["as_of"]),
        model=pl.lit(MODEL), model_version=pl.lit(VERSION), run_id=pl.lit(run_id),
        cadence=pl.lit("offseason_events"),
    )  # fmt: skip
    return out.select("gsis_id", "season", "pos", *OUTPUT_SCHEMA)


def with_range(y: np.ndarray, pred: np.ndarray, season: np.ndarray, t: int):
    """10/50/90% of the misses of earlier seasons' forecasts of about the same size."""
    past = (season < t) & ~np.isnan(pred)
    now = season == t
    edges = np.quantile(pred[past], np.linspace(0, 1, BINS + 1)[1:-1])
    which = np.searchsorted(edges, pred)
    q = np.zeros((now.sum(), 3))
    for b in range(BINS):
        miss = (y - pred)[past & (which == b)]
        q[which[now] == b] = np.quantile(miss, [0.1, 0.5, 0.9])
    return np.clip(pred[now][:, None] + q, 0, 1)


def snap_pay() -> tuple[pl.DataFrame, pl.DataFrame]:
    """(the saved rows, one row per forecast with its outcome for the report)."""
    a, gw = R.a_panel(), R.gateway()
    y = a["y"].to_numpy()
    season, _, aging, m, e, _ = S.a_arrays(a)
    tests = range(2017, 2025)  # 2017 only gives 2018's range something to learn from
    rows, scored = [], []
    for name, pay in (("march", m), ("eve", e)):
        pred = np.clip(F.ols_walk(np.column_stack([aging, pay]), y, season, tests), 0, 1)
        for t in range(2018, 2025):
            now = season == t
            q = with_range(y, pred, season, t)
            moment = datetime(t, 3, 1, tzinfo=UTC) if name == "march" else P.kickoff(t, gw)
            out = a.filter(pl.Series(now)).select("gsis_id", "pos", season=c("Y")).with_columns(
                quantity=pl.lit(f"snap_share_next_season_{name}"), as_of=pl.lit(moment),
                mean=pl.Series(pred[now]), q10=pl.Series(q[:, 0]), q50=pl.Series(q[:, 1]),
                q90=pl.Series(q[:, 2]),
            )  # fmt: skip
            rows.append(out)
            scored.append(out.with_columns(y=pl.Series(y[now]), aging=pl.Series(aging[now])))
    return pl.concat(rows), pl.concat(scored)


def fair_price() -> pl.DataFrame:
    """B as shipped, for every veteran on 1 March: fit on deals signed between earlier seasons."""
    cols = [k for k in S.B_COLS if k not in S.WEAR]
    signed = S.b_frame(R.b_panel().filter(c("between")))
    y, season = signed["y"].to_numpy(), signed["Y"].to_numpy()
    walked = F.trees_walk(S.filled(signed, cols), y, season, [2019, *S.B_TESTS])
    star_x = np.column_stack([np.ones(len(y)), S.star_columns(signed, walked)])
    a = R.a_panel().filter(c("Y").is_in(list(S.B_TESTS)))
    players = a.select("gsis_id", position="pos", group="pos", Y="Y")
    every = S.b_frame(R.cached("fair_rows", lambda: P.b_rows(
        R.shares(), R.birth(), R.gateway(), S.B_TESTS, players=players)))  # fmt: skip
    out = []
    for t in S.B_TESTS:
        now = every.filter(c("Y") == t)
        x = np.vstack([S.filled(signed, cols)[season < t], S.filled(now, cols)])
        labels = np.concatenate([season[season < t], np.full(now.height, t)])
        target = np.concatenate([y[season < t], np.zeros(now.height)])
        price = F.trees_walk(x, target, labels, [t])[-now.height :]
        past = (season < t) & (np.nan_to_num(walked) >= S.STAR_PRICE)
        coef = np.linalg.lstsq(star_x[past], (y - walked)[past], rcond=None)[0]
        star = price >= S.STAR_PRICE
        fix = np.column_stack([np.ones(now.height), S.star_columns(now, price)]) @ coef
        price = np.clip(np.where(star, price + fix, price), 0.1, None)
        out.append(
            now.select("gsis_id", pos="group", season=c("Y")).with_columns(
                quantity=pl.lit("next_deal_cap_pct"), as_of=pl.lit(datetime(t, 3, 1, tzinfo=UTC)),
                mean=pl.Series(price), q10=pl.lit(None, pl.Float64), q50=pl.lit(None, pl.Float64),
                q90=pl.lit(None, pl.Float64),
            )  # fmt: skip
        )
    return pl.concat(out)


def main() -> None:
    snaps, scored = snap_pay()
    price = fair_price()
    seasons = AD.seasons()
    # everything is read by now (from PCF_DATA_DIR, which may be another checkout's): the history
    # and its MLflow run are written into this checkout's data/
    os.environ["PCF_DATA_DIR"] = str(R.PCF / "data")
    get_config.cache_clear()
    tracking.use_store()
    with tracking.attempt(
        "team-capital", train_end=seasons["known_at"].max(), name="team-capital v1",
        params={"test": "2018-2024", "vault": "closed", "war_version": 7, "aging_version": 1},
    ) as run:  # fmt: skip
        run_id = run.info.run_id
        for variant, df, kind in (("snap_pay", snaps, "amount"), ("fair_price", price, "probability")):
            df = stamped(df, run_id, seasons)
            # fair_price has no range, so it is checked like a forecast that is a mean only
            check_output(df, ["gsis_id", "season"], kind=kind)
            folder = get_config().zone("outputs") / "team-capital" / variant / run_id
            folder.mkdir(parents=True, exist_ok=True)
            df.write_parquet(folder / "history.parquet")
            print(variant, df.height, "rows", df.schema["season"], folder)
    scored.write_parquet(R.OUT / "a_scored.parquet")
    print("run", run_id)


if __name__ == "__main__":
    main()
