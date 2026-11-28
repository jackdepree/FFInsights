"""Aging's walk-forward history in the standard schema (rule e; decision 0056, calls 26-29), and
its MLflow attempt. Four variants, each `outputs/aging/<variant>/<run_id>/history.parquet`:

- `next_share`: next season's touch share (QB, RB, WR, TE) and snap share (everyone), keyed
  gsis_id and season (the target season), with `input_season`; a spike forecast (decision 0014):
  `p_nonzero` the still-playing chance, `if_nonzero_*` his share if he plays, `mean` their product
  (the shipped rung's forecast), `q10`-`q90` the mixture's 80% range. Plus `rung`, `range_scale`.
- `still_playing`: the chance he is on a roster next season (`mean`; `q10`-`q90` the same
  number): touch rows' logistic for QB-TE (fit from 2002), snap rows' for everyone else,
  recalibrated walk-forward where I200 shipped (`recal.py`; `p_nonzero` in `next_share` is the
  same chance).
- `career`: `seasons_left` and `snaps_left` (full horizon, 20 seasons), mean from the chained
  forecast (rung 9) or, where the chain doesn't beat the life table clearly, the life table
  (rung 8); q10-q90 from simulated careers (rung 10), or the life table's own count quantiles;
  `p_play_1`-`p_play_5`, the chance he's on a roster 1-5 seasons on. Snaps left is scaled by the
  part of a season a survivor spends on a roster (`scaled`; the CEO's spot-check, decision 0056,
  call 32): on the chain at every position, as a units fix (the CEO's exception to rule k), and on
  the life table (K, P, LS) only where it beats the unscaled forecast clearly. Seasons left from the touch
  chain at QB-TE, the snap chain elsewhere; snaps left from the snap chain (origins 2015 on).
- `position_stage`: the life table and the survivors' mean share by position and years in the
  league, on every season to 2024 (a description for the other experts).

**Known at** (`as_of`): 1 March after the input season, when every input row was out (the
leakage report checks it). `train_end`: the last `known_at` of the seasons the fit read. Rows for
input season 2024 are the priors for 2025, made from 2024 and earlier only (the vault's outcomes
are never read).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.contract import UTC_TIME, check_output
from pcf.experts.aging import common as K
from pcf.experts.aging import ladder as L

c = pl.col
MODEL, VERSION = "aging", "v1"
VARIANTS = ("next_share", "still_playing", "career", "position_stage")
SPECIALISTS = ("K", "P", "LS")


def _stamp(df: pl.DataFrame, inp: L.Inputs, run_id: str, quantity) -> pl.DataFrame:
    te = inp.seasons.group_by("season").agg(k=c("known_at").max()).sort("season")
    cum = dict(zip(te["season"].to_list(), te["k"].cum_max().to_list(), strict=True))
    q = quantity if isinstance(quantity, pl.Expr) else pl.lit(quantity)
    return df.with_columns(
        as_of=pl.datetime(c("input_season") + 1, 3, 1, time_zone="UTC").cast(UTC_TIME),
        train_end=c("input_season").replace_strict(cum, return_dtype=UTC_TIME),
        quantity=q, model=pl.lit(MODEL), model_version=pl.lit(VERSION), run_id=pl.lit(run_id),
        cadence=pl.lit("retrospective"),
    )  # fmt: skip


def _recal_ships(kind: str) -> bool:
    p = K.report_dir() / "i200.json"
    return p.exists() and bool(json.loads(p.read_text(encoding="utf-8")).get(kind, {}).get("ships"))


def next_share(inp: L.Inputs, verdicts: dict, run_id: str) -> tuple[pl.DataFrame, pl.DataFrame]:
    shares, still = [], []
    for kind in ("touch", "snap"):
        for pos in K.KINDS[kind]:
            v = verdicts[kind][pos]
            f = pl.read_parquet(K.cache_dir() / f"walk_{kind}_{pos}.parquet")
            f = f.filter(c("q10").is_not_null()).with_columns(input_season=c("season"), season=c("T"))
            sh = _stamp(f, inp, run_id, f"{kind}_share_next_season").with_columns(rung=pl.lit(v["shipped"]))
            shares.append(sh.select(
                "gsis_id", "season", "input_season", "pos", "as_of", "quantity", "mean", "q10", "q50", "q90",
                "model", "model_version", "run_id", "train_end", "cadence", "p_nonzero", "if_nonzero_mean",
                "if_nonzero_q10", "if_nonzero_q50", "if_nonzero_q90", "rung", "range_scale",
            ))  # fmt: skip
            if (kind == "touch") == (pos in K.SKILL):
                # I200: the walk-forward recalibrated chance where it shipped (`recal.py`)
                p = c("p:recal") if "p:recal" in f.columns and _recal_ships(kind) else c(f"p:{v['lchamp']}")
                st = _stamp(f.with_columns(mean=p, q10=p, q50=p, q90=p), inp, run_id, "still_playing_next_season")
                still.append(st.select("gsis_id", "season", "input_season", "pos", "as_of", "quantity", "mean",
                                       "q10", "q50", "q90", "model", "model_version", "run_id", "train_end",
                                       "cadence", rung=pl.lit(v["lchamp"])))  # fmt: skip
    a = pl.concat(shares)
    a = a.with_columns(mean=c("p_nonzero") * c("if_nonzero_mean"))
    return a, pl.concat(still)


def _count_q(lp: np.ndarray, qs=(0.1, 0.5, 0.9)) -> np.ndarray:
    """Quantiles of a count from its survival chances: P(N >= j) = lp[:, j-1] (absorbing)."""
    cdf = 1 - np.column_stack([lp, np.zeros(len(lp))])  # P(N <= j) for j = 0..H
    out = np.empty((len(lp), len(qs)))
    for i, q in enumerate(qs):
        out[:, i] = (cdf < q).sum(1)
    return out


def career(inp: L.Inputs, run_id: str) -> pl.DataFrame:
    cj = json.loads((K.report_dir() / "career.json").read_text(encoding="utf-8"))
    rows = []
    for kind in ("touch", "snap"):
        cf = pl.read_parquet(K.cache_dir() / f"career_{kind}.parquet")
        for pos in K.KINDS[kind]:
            x = cf.filter(c("pos") == pos)
            if not x.height:
                continue
            seasons_from = (kind == "touch") == (pos in K.SKILL)
            lp = x.select([f"lp_{h}" for h in range(1, 21)]).to_numpy()
            for q in ("seasons_left", "snaps_left"):
                if q == "seasons_left" and not seasons_from:
                    continue
                if q == "snaps_left" and kind != "snap":
                    continue
                key = f"{pos}_2016-2023" if q == "seasons_left" else f"{pos}_snaps"
                g = (cj.get(kind) or {}).get(key, {}).get("gain")
                chained = g is not None and g[1] > 0
                scaled = False
                if q == "seasons_left":
                    if chained:
                        m, qs = x["sl_full"], x.select("sl_q10", "sl_q50", "sl_q90").to_numpy()
                    else:
                        m, qs = x["lt_full"], _count_q(lp)
                else:
                    if chained:
                        m, qs = x["sn_full"], x.select("sn_q10", "sn_q50", "sn_q90").to_numpy()
                    else:
                        per = (x["ltn_full"] / x["lt_full"].clip(1e-9)).to_numpy()
                        m, qs = x["ltn_full"], _count_q(lp) * per[:, None]
                if q == "snaps_left":
                    # the spot-check's scale (call 32): on the chain at every position, as a units fix
                    # (the CEO's exception to rule k); on the life table only where it beats unscaled clearly
                    sc = (cj.get(kind) or {}).get(key, {}).get("rho_chain" if chained else "rho_life")
                    scaled = chained or (sc is not None and sc[1] > 0)
                    if not scaled:
                        rho = x["rho"].to_numpy()
                        m, qs = m / x["rho"], qs / rho[:, None]
                qs = np.sort(qs, axis=1)
                pp = {f"p_play_{h}": (x[f"p_play_{h}"] if chained else x[f"lp_{h}"]) for h in range(1, 6)}
                rows.append(x.select("gsis_id", input_season="season", pos="pos").with_columns(
                    season=c("input_season") + 1, mean=m, q10=pl.Series(qs[:, 0]), q50=pl.Series(qs[:, 1]),
                    q90=pl.Series(qs[:, 2]), rung=pl.lit("chained" if chained else "life_table"),
                    quantity=pl.lit(q), scaled=pl.lit(scaled), **pp))  # fmt: skip
    df = pl.concat(rows, how="diagonal_relaxed")
    return _stamp(df, inp, run_id, c("quantity")).select(
        "gsis_id", "season", "input_season", "pos", "as_of", "quantity", "mean", "q10", "q50", "q90",
        "model", "model_version", "run_id", "train_end", "cadence", "rung", "scaled",
        *[f"p_play_{h}" for h in range(1, 6)])  # fmt: skip


def position_stage(inp: L.Inputs, run_id: str) -> pl.DataFrame:
    out = []
    for kind in ("touch", "snap"):
        R = inp.base[kind].filter(c("gone").is_not_null())
        t = R.group_by("pos", yrs=c("yrs").clip(0, 15)).agg(
            n=pl.len(), m=(~c("gone")).cast(pl.Float64).mean(),
            sh=c("yraw").filter(~c("gone")).mean(), sd=c("yraw").filter(~c("gone")).std(),
            ns=(~c("gone")).sum(),
        )  # fmt: skip
        life = t.with_columns(se=(c("m") * (1 - c("m")) / c("n")).sqrt()).select(
            "pos", "yrs", "n", mean=c("m"), q10=(c("m") - K.Z80 * c("se")).clip(0, 1), q50=c("m"),
            q90=(c("m") + K.Z80 * c("se")).clip(0, 1), quantity=pl.lit(f"life_table_{kind}"))
        sh = t.filter(c("ns") >= 2).with_columns(se=c("sd") / c("ns").sqrt()).select(
            "pos", "yrs", n="ns", mean=c("sh"), q10=(c("sh") - K.Z80 * c("se")).clip(0, 1), q50=c("sh"),
            q90=(c("sh") + K.Z80 * c("se")).clip(0, 1), quantity=pl.lit(f"{kind}_share_if_playing"))
        out += [life, sh]
    df = pl.concat(out).with_columns(input_season=pl.lit(K.LAST), yrs=c("yrs").cast(pl.Int32))
    return _stamp(df, inp, run_id, c("quantity"))


def save(no_log: bool = False) -> dict:
    inp = L.Inputs()
    verdicts = json.loads((K.report_dir() / "verdicts.json").read_text(encoding="utf-8"))
    out = K.Report("history")
    out("# Aging's walk-forward history (standard schema)", "")

    def build(run_id: str) -> dict[str, pl.DataFrame]:
        ns, sp = next_share(inp, verdicts, run_id)
        tabs = {"next_share": ns, "still_playing": sp, "career": career(inp, run_id),
                "position_stage": position_stage(inp, run_id)}  # fmt: skip
        check_output(tabs["next_share"], ["gsis_id", "season"])
        check_output(tabs["still_playing"], ["gsis_id", "season"], kind="probability")
        check_output(tabs["career"], ["gsis_id", "season"])
        check_output(tabs["position_stage"], ["pos", "yrs"])
        for k, v in tabs.items():
            out(f"- {k}: {v.height:,} rows; quantities {sorted(v['quantity'].unique().to_list())}; "
                f"target seasons {v['season'].min() if 'season' in v.columns else '-'}-{v['season'].max() if 'season' in v.columns else '-'}")
        return tabs

    if no_log:
        tabs = build("no-log")
        out.save()
        return tabs
    from pcf.core import tracking

    passed = "all passed: True" in (K.report_dir() / "leakage.txt").read_text(encoding="utf-8")
    train_end = inp.seasons["known_at"].max()
    metrics = {}
    for kind, d in verdicts.items():
        for pos, v in d.items():
            metrics[f"{kind}_{pos}_shipped_vs_plain"] = v["bar"][0]
            metrics[f"{kind}_{pos}_still_vs_life"] = v["life_bar"][0]
            metrics[f"{kind}_{pos}_coverage"] = v["coverage"]
    with tracking.attempt(K.PROJECT, train_end=train_end, name="aging v1",
                          params={"copies": K.COPIES, "test": "2016-2024", "earlier": "2010-2015",
                                  "vault": "closed"}) as run:  # fmt: skip
        run_id = run.info.run_id
        tabs = build(run_id)
        for k, v in tabs.items():
            folder = get_config().zone("outputs") / K.PROJECT / k / run_id
            folder.mkdir(parents=True, exist_ok=True)
            v.write_parquet(folder / "history.parquet")
        tracking.log_metrics(metrics)
        tracking.log_checks({"leakage": passed})
        for name in ("next_season", "career", "ideas", "leakage", "downstream"):
            p = K.report_dir() / f"{name}.txt"
            if p.exists():
                tracking.log_text(p.read_text(encoding="utf-8"), f"{name}.txt")
        out(f"", f"run {run_id}; leakage passed: {passed}; saved {datetime.now(UTC):%Y-%m-%d %H:%M} UTC")
    out.save()
    (K.report_dir() / "history_run.txt").write_text(run_id + "\n", encoding="utf-8")
    return tabs
