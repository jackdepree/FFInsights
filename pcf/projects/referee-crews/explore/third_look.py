# ruff: noqa: E501
"""referee-crews, third look (2026-12-07): what a game's crew changes in the game. H187 (category rates on next game's total
and yards a play, beside Elo), H188 (a crew's personal-foul rate and how well defenses play), I414 (does the crew's overall
rate pay), way 3 (the crew as an instrument: balance, first stage, two-stage estimate) and I585 / the yardstick (score_input).
Crew rates are to date (earlier games only, this season and last at half weight, shrunk). Baselines are saved walk-forward
histories: Elo's total and environment's total and yards a play. Walk-forward fits by season, test 2017-2024.
Pass rules: BRIEF.md (committed ffefd37, before any run). Discovery only; the 2025 vault is never read.
Run from pcf/:  PYTHONPATH=src python projects/referee-crews/explore/third_look.py > projects/referee-crews/explore/third_look.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.linear_model import LassoCV, Ridge

sys.path.insert(0, str(Path(__file__).parent))
import common as cm  # noqa: E402

c = pl.col
OUT = cm.DATA.parent.parent / "outputs"
CATS = ["flags", *cm.CATS, "flag_run", "flag_deep"]


def latest(project: str, variant: str, file: str = "history.parquet") -> pl.DataFrame:
    runs = sorted((p for p in (OUT / project / variant).iterdir() if (p / file).exists()), key=lambda p: p.stat().st_mtime)
    return pl.read_parquet(runs[-1] / file)


def baselines() -> pl.DataFrame:
    et = latest("elo", "total").select("game_id", elo_total="mean")
    em = latest("elo", "margin").select("game_id", elo_margin="mean")
    env_dir = next((OUT / "environment").iterdir())
    gm = pl.read_parquet(env_dir / "game.parquet").filter(c("quantity") == "total").select("game_id", env_total="mean")
    th = pl.read_parquet(env_dir / "history.parquet").filter(c("quantity") == "yards_per_play").group_by("game_id").agg(env_ypp=c("mean").mean())
    return et.join(em, on="game_id", how="left").join(gm, on="game_id", how="left").join(th, on="game_id", how="left")


def walk(d: pl.DataFrame, y: str, cols: list[str], lasso: bool = False) -> np.ndarray:
    X = d.select(cols).fill_nan(0.0).fill_null(0.0).to_numpy()
    yy, s = d[y].to_numpy().astype(float), d["season"].to_numpy()
    mu, sd = X.mean(0), X.std(0) + 1e-9
    X = (X - mu) / sd
    pr = np.full(len(yy), np.nan)
    for t in range(2017, 2025):
        tr, te = (s < t) & (s >= 2016), s == t
        m = LassoCV(cv=5, random_state=0).fit(X[tr], yy[tr]) if lasso else Ridge(alpha=1e-3).fit(X[tr], yy[tr])
        pr[te] = m.predict(X[te])
    return pr


def gain(d: pl.DataFrame, y: str, base: np.ndarray, new: np.ndarray):
    t = (d["season"] >= 2017).to_numpy()
    yy = d[y].to_numpy().astype(float)[t]
    ea, eb = (yy - base[t]) ** 2, (yy - new[t]) ** 2
    wk = (d["season"].cast(pl.Utf8) + "_" + d["week"].cast(pl.Utf8)).to_numpy()[t]
    return cm.boot(lambda ix: 1 - eb[ix].sum() / ea[ix].sum(), wk)


def slope(d: pl.DataFrame, y: str, x: str, ctrl: list[str]):
    """y on x beside the controls (OLS, standardized x), 2016-2024, weeks resampled."""
    z = d.filter(c("season") >= 2016).drop_nulls([y, x, *ctrl])
    X = z.select(x, *ctrl).to_numpy().astype(float)
    X[:, 0] = (X[:, 0] - X[:, 0].mean()) / X[:, 0].std()
    X = np.column_stack([np.ones(len(X)), X])
    yy = z[y].to_numpy().astype(float)
    wk = (z["season"].cast(pl.Utf8) + "_" + z["week"].cast(pl.Utf8)).to_numpy()
    return cm.boot(lambda ix: float(np.linalg.lstsq(X[ix], yy[ix], rcond=None)[0][1]), wk)


def main() -> None:
    p = cm.plays()
    g = cm.games(p).filter(c("crew").is_not_null())
    td = cm.crew_to_date(g, CATS, per=None, k=16)
    d = g.join(td, on="game_id").join(baselines(), on="game_id", how="inner").filter(c("season") >= 2016)
    d = d.with_columns(ppass=c("epa_pp"))
    print(f"== THE FRAME == games {d.height:,} (2016-2024; tests 2017-2024), with Elo's and environment's saved forecasts")
    BASE = {"total": ["elo_total", "env_total"], "ypp": ["elo_total", "env_ypp"], "epa_pp": ["elo_total", "env_ypp"]}
    d = d.drop_nulls(["total", "ypp", "epa_pp", "elo_total"]).with_columns(c("env_total").fill_null(c("elo_total")), c("env_ypp").fill_null(c("env_ypp").mean()))
    for y, b in BASE.items():
        pb = walk(d, y, b)
        t = (d["season"] >= 2017).to_numpy()
        print(f"  {y}: baseline rmse {np.sqrt(np.mean((d[y].to_numpy()[t] - pb[t]) ** 2)):.3f} (sd {d[y].to_numpy()[t].std():.3f})")

    # ---- I414 (pays?) and H187: each category's crew rate, alone beside the baseline, and all of them by a lasso inside the walk
    print("\n== H187 / I414: THE CREW'S RATES ON THE GAME (gain in squared error over the baseline; 90% interval, weeks resampled) ==")
    for y in ("total", "ypp"):
        pb = walk(d, y, BASE[y])
        print(f"  target {y}:")
        for k in CATS:
            pn = walk(d, y, [*BASE[y], f"{k}_crew"])
            print(f"    {k + '_crew':<17} {cm.fmt(gain(d, y, pb, pn), pct=True, d=2)}")
        pl_ = walk(d, y, [*BASE[y], *[f"{k}_crew" for k in CATS]], lasso=True)
        print(f"    all, lasso in the walk  {cm.fmt(gain(d, y, pb, pl_), pct=True, d=2)}")
    print(f"  ({2 * len(CATS)} single tests: about one clears a 90% interval by chance alone)")

    # ---- H188: personal fouls and how well defenses play
    print("\n== H188: A CREW'S PERSONAL-FOUL RATE AND THE GAME'S OFFENSE (both offenses; slope per sd of the crew's rate) ==")
    for y in ("ypp", "epa_pp"):
        for x in ("pf_crew", "rtp_crew"):
            print(f"  {y} on {x}: slope {cm.fmt(slope(d, y, x, BASE[y]), d=4)}; gain {cm.fmt(gain(d, y, walk(d, y, BASE[y]), walk(d, y, [*BASE[y], x])), pct=True, d=2)}")

    # ---- way 3: the crew as an instrument
    print("\n== WAY 3: THE CREW AS A NATURAL EXPERIMENT ==")
    print("  balance (the crew's to-date rate per sd, on the game's expected quality; should be zero):")
    for x in ("flags_crew", "pf_crew"):
        for ctl in ("elo_total", "env_total", "elo_margin"):
            z = d.with_columns(abs_m=c("elo_margin").abs()) if ctl == "elo_margin" else d
            yv = "abs_m" if ctl == "elo_margin" else ctl
            print(f"    {yv} on {x}: {cm.fmt(slope(z, yv, x, []), d=3)}")
    pt = d.with_columns(prime=((c("gametime") >= "19:00") | c("weekday").is_in(["Monday", "Thursday"])).cast(pl.Float64))
    print(f"    prime time (share) on flags_crew: {cm.fmt(slope(pt, 'prime', 'flags_crew', []), d=3)}")
    for xflag, xcrew in (("flags", "flags_crew"), ("pf", "pf_crew")):
        z = d.filter(c("season") >= 2016)
        Z = z.select(xcrew).to_numpy().astype(float)
        C = z.select("elo_total", "env_total", "env_ypp").to_numpy().astype(float)
        X1 = np.column_stack([np.ones(len(Z)), Z, C])
        f = z[xflag].to_numpy().astype(float)
        b1, *_ = np.linalg.lstsq(X1, f, rcond=None)
        res = f - X1 @ b1
        se = np.sqrt(res.var() / ((Z[:, 0] - Z[:, 0].mean()) ** 2).sum())
        F = (b1[1] / se) ** 2
        print(f"  first stage: the game's {xflag} on the crew's to-date rate: {b1[1]:+.3f} a game per unit of rate, F {F:.1f}")
        wk = (z["season"].cast(pl.Utf8) + "_" + z["week"].cast(pl.Utf8)).to_numpy()
        for y in ("total", "ypp", "epa_pp"):
            yy = z[y].to_numpy().astype(float)

            def iv(ix, yy=yy, f=f):
                b, *_ = np.linalg.lstsq(X1[ix], f[ix], rcond=None)
                fh = X1[ix] @ b
                X2 = np.column_stack([np.ones(len(ix)), fh, C[ix]])
                return float(np.linalg.lstsq(X2, yy[ix], rcond=None)[0][1])

            print(f"    two-stage: {y} per extra {xflag} flag caused by the crew: {cm.fmt(cm.boot(iv, wk, n=500), d=3)}")

    # ---- the yardstick (score_input): team yards and receivers' yards (I585)
    print("\n== THE YARDSTICK (score_input, 19 shuffled copies) ==")
    try:
        from pcf.baselines.crude.yardstick import load_board, score_input

        fr = d.select("game_id", "flags_crew", "pf_crew", "hold_off_crew")
        for b in ("team", "receiving"):
            B = load_board(b)
            frame = B.features.select(*B.keys).join(fr, on="game_id", how="left")
            for col in ("flags_crew", "pf_crew", "hold_off_crew"):
                r = score_input(B, frame.select(*B.keys, col), f"{col} on {b}", fill=0.0, copies=19)
                print(f"  {b} next game, {col}: {100 * r['alone']:+.3f}% (90% {100 * r['alone_lo']:+.3f} to {100 * r['alone_hi']:+.3f}); copies' best {100 * r['copies_max']:+.3f}%; counts {r['counts']}")
    except Exception as e:  # noqa: BLE001
        print(f"  the yardstick couldn't run: {e!r}")


if __name__ == "__main__":
    main()
