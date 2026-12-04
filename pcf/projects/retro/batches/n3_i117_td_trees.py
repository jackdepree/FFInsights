# ruff: noqa: E501
"""Night batch N3: I117, trees for td-expert's other forecasts.

The idea (IDEAS.md I117): trees on rung B's inputs beat B for players' next game by 0.57%. Try them for players' rest of season (with QBs' red-zone carries), and for teams.

Odds (Claude, 2026-11-24): 55% trees beat B (with red-zone carries) for players' rest of season by 0.3% or more, interval clear of 0; 30% for teams.

Pass rule, written before the run: PASS for players if the gain is 0.3% or more and its 90% interval is above 0. Report teams with the same rule, separately.

Run from pcf/: <venv python> projects/retro/batches/n3_i117_td_trees.py > projects/retro/batches/n3_i117_td_trees.txt
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

from pcf.experts.td_expert import features as F
from pcf.experts.td_expert.model import _deviance, fit_poisson, predict_poisson

HERE = Path(__file__).parent
DATA = Path(os.environ.get("PCF_DATA_DIR", str(HERE.parents[3] / "data")))
TREES = dict(loss="poisson", max_iter=300, learning_rate=0.05, random_state=0)


def load_family(family):
    folder = DATA / "interim" / "td_expert" / f"saved_{family}_rest"
    feats = pl.read_parquet(folder / "features.parquet")
    targets = pl.read_parquet(folder / "targets.parquet")
    key = "team" if family == "team" else "gsis_id"
    keys = ["game_id", key]
    df = feats.join(targets, on=keys, how="inner")
    w = (df["step_season"].cast(pl.Int64) * 100 + df["step_week"].cast(pl.Int64)).to_numpy()
    df = df.with_columns(week_ord=w, season=df["step_season"].cast(pl.Int64))
    return df.sort("week_ord")


def matrices(df, cols, family):
    x = df.select(cols).to_numpy().astype(float)
    x = np.nan_to_num(x, nan=0.0)
    y = df["y"].to_numpy().astype(float)
    e = df["games_left"].to_numpy().astype(float) if "games_left" in df.columns else np.ones(len(df))
    return x, y, e


def fit_trees(x, y, w, e):
    keep = e > 0
    return HistGradientBoostingRegressor(**TREES).fit(x[keep], y[keep] / e[keep], sample_weight=w[keep] * e[keep])


def walk_family(family, cols):
    df = load_family(family)
    x, y, e = matrices(df, cols, family)
    seasons = df["season"].to_numpy()
    week_ords = df["week_ord"].to_numpy()
    w = np.ones(len(df))
    rows_out = []
    test_idx = []
    for ts in range(2019, 2024 + 1):
        tr = seasons < ts
        te = seasons == ts
        if te.sum() == 0 or tr.sum() == 0:
            continue
        mb = fit_poisson(x[tr], y[tr], w[tr], e[tr])
        mu_b = predict_poisson(mb, x[te], e[te])
        mt = fit_trees(x[tr], y[tr], w[tr], e[tr])
        mu_t = np.maximum(e[te] * mt.predict(x[te]), 0.0)
        dev_b = _deviance(y[te], mu_b, w[te])
        dev_t = _deviance(y[te], mu_t, w[te])
        gain = 100 * (dev_b - dev_t) / dev_b if dev_b else 0.0
        rows_out.append({"family": family, "season": int(ts), "rows": int(te.sum()),
                         "dev_b": dev_b, "dev_t": dev_t, "gain_pct": gain})
        idx = np.where(te)[0]
        for j, i in enumerate(idx):
            test_idx.append({"y": y[i], "w": w[i], "devb": _deviance(np.array([y[i]]), np.array([mu_b[j]]), np.array([w[i]])),
                             "devt": _deviance(np.array([y[i]]), np.array([mu_t[j]]), np.array([w[i]])),
                             "week": week_ords[i]})
    frame = pl.DataFrame(test_idx)
    wo = np.sort(frame["week"].unique())
    rng = np.random.default_rng(0)
    gains = []
    for _ in range(1000):
        pick = rng.choice(len(wo), size=len(wo), replace=True)
        sel = np.concatenate([np.where(frame["week"].to_numpy() == wo[p])[0] for p in pick])
        sub = frame[sel]
        db = sub["devb"].to_numpy(); dt = sub["devt"].to_numpy(); ww = sub["w"].to_numpy()
        b = float((db * ww).sum() / max(ww.sum(), 1e-12))
        t = float((dt * ww).sum() / max(ww.sum(), 1e-12))
        gains.append(100 * (b - t) / b if b else 0.0)
    lo, hi = np.percentile(gains, [5, 95])
    dev_b_all = float((frame["devb"] * frame["w"]).sum() / frame["w"].sum())
    dev_t_all = float((frame["devt"] * frame["w"]).sum() / frame["w"].sum())
    gain_all = 100 * (dev_b_all - dev_t_all) / dev_b_all
    return rows_out, gain_all, float(lo), float(hi), len(frame)


def main():
    all_rows, summary = [], []
    skill_cols = list(dict.fromkeys([*F.VOLUME, *F.QB_RZ]))
    team_cols = list(F.TEAM_VOLUME)
    for family, cols in (("skill", skill_cols), ("team", team_cols)):
        rows, gain, lo, hi, n = walk_family(family, cols)
        all_rows.extend(rows)
        summary.append((family, gain, lo, hi, n))
        print(f"\n== {family} rest: {n:,} test rows, cols {len(cols)}", flush=True)
        print(f"  overall gain {gain:+.3f}% (90% {lo:+.3f}% to {hi:+.3f}%)", flush=True)
        for r in rows:
            print(f"  {r['season']}: gain {r['gain_pct']:+.3f}% (B dev {r['dev_b']:.6f}, trees dev {r['dev_t']:.6f}, {r['rows']:,} rows)", flush=True)
    pl.DataFrame(all_rows).write_csv(HERE / "n3_i117_td_trees_seasons.csv")
    for family, gain, lo, hi, n in summary:
        passed = gain >= 0.3 and lo > 0
        print(f"{family}: gain {gain:+.3f}% (90% {lo:+.3f}% to {hi:+.3f}%) -> {'PASS' if passed else 'FAIL'} (rule: gain >= 0.3% and 90% interval above 0)", flush=True)


if __name__ == "__main__":
    main()

