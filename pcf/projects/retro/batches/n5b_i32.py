# ruff: noqa: E501
"""Night batch N5b, I32: pass defense needs more shrinkage than run defense (team-efficiency F4).

Defense EPA allowed per play over the next 3 games and the rest of the season (team-efficiency's
target), each team-game predicted at its week's moment (the earliest kickoff of the week, 00:00 UTC;
efficiency is known a day after a game, so every earlier week is in). Ratings come from the
package's ridge walk (`team_efficiency.ratings`, a new `Measure` per setting registered here; no
package edit): the pass-only and run-only defense and offense ratings, each at (half-life 16,
lam, pull) from a grid.
- A, shared: pass and run both at the shipped all-plays setting (lam 5, pull 0.7).
- B, tuned: each measure's own (lam, pull) from lam {2.5, 5, 10, 20} x pull {0.5, 0.7, 0.9},
  chosen on 2007-2015 by the in-sample squared error of its own next-3-game target (pass EPA
  allowed per play for pass, run for run). Nothing after 2015 is read when choosing.
- C, control: the all-plays rating at the shipped setting.
Forecast = a + b x own defense rating(s) + c x the opponents' mean offense rating(s) over the
window + d x home share, refit on every earlier season (from 2007), test 2016-2024. Gains are
weeks resampled, 90%; per season in n5b_i32_seasons.csv.

Odds (IDEAS.md, Claude 2026-11-15): medium: ties (P4); 60% ties, 40% clears (N5b.md).
Pass rule, written before the run (N5b.md): graduates if B beats A with the 90% interval above 0 on
either horizon and the tuned pass pull is stronger than the run's (lower pull or higher lam);
otherwise a tie: killed as a gain (F314 already holds the per-play ratio). The 2025 vault is never
read (seasons stop at 2024).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n5b_i32.py | Out-File -Encoding utf8 projects/retro/batches/n5b_i32.txt
"""

from __future__ import annotations

import itertools
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import n4_common as N  # noqa: E402
from pcf.data.gateway import TableSource  # noqa: E402
from pcf.experts.team_efficiency import features as F  # noqa: E402
from pcf.experts.team_efficiency import ratings as R  # noqa: E402

c = pl.col
HERE = Path(__file__).parent
SEASONS = list(range(2006, 2025))
LAMS, PULLS = (2.5, 5.0, 10.0, 20.0), (0.5, 0.7, 0.9)
SHARED = (5.0, 0.7)
DEF = {"pass": ("eff_pass_plays", "eff_pass_epa", 36.1), "run": ("eff_run_plays", "eff_run_epa", 26.5)}


def build_tg() -> pl.DataFrame:
    src = TableSource(seasons=SEASONS)
    s = src.part("team_game", "schedule")
    e = src.part("team_game", "efficiency").rename({"known_at": "efficiency_known_at"}).drop("season")
    return s.join(e, on=["game_id", "team"], how="left")


def register(kind: str, lam: float, pull: float) -> str:
    name = f"{kind}_{lam}_{pull}"
    if name not in R.MEASURES:
        w, wy, scale = DEF[kind]
        st = R.Settings(16.0, lam, pull)
        R.MEASURES[name] = R.Measure(name, "ridge", w, wy, scale, st, st)
    return name


def moments(tg: pl.DataFrame) -> pl.DataFrame:
    reg = tg.filter(c("game_type") == "REG")
    return reg.group_by("season", "week").agg(m=c("kickoff").min()).with_columns(moment=c("m").dt.truncate("1d")).select("season", "week", "moment").with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def rating_table(x, req, names, team_names) -> pl.DataFrame:
    return R.ratings(x, req, names, team_names, None)


def frame(tg, x, req, team_names, kind_cols: dict[str, str], horizon: str, side_target: pl.DataFrame) -> pl.DataFrame:
    """Defense rows: y, own defense ratings (`d_<k>`), the window's mean opponent offense ratings (`o_<k>`), home."""
    n = F.HORIZONS[horizon]
    sched = F._schedule(tg)
    rat = rating_table(x, req, list(kind_cols.values()), team_names)
    tgt = sched.join(req.select("season", "week", "moment"), on=["season", "week"]).select("game_id", "team", "season", "week", "moment")
    w = F._windows(sched, tgt, n)
    at = ["season", "week", "moment"]
    own = tgt.join(rat.select(*at, "team", **{f"d_{k}": c(f"{m}_d") for k, m in kind_cols.items()}), on=[*at, "team"], how="left")
    opp = rat.select(*at, opp="team", **{f"o_{k}": c(f"{m}_o") for k, m in kind_cols.items()})
    w = w.join(opp, on=[*at, "opp"], how="left")
    agg = w.group_by("game_id", "team", "moment").agg(*[c(f"o_{k}").mean() for k in kind_cols], home=c("g_home").mean())
    return own.join(agg, on=["game_id", "team", "moment"], how="left").join(side_target, on=["game_id", "team"], how="inner").sort("game_id", "team")


def targets_kind(tg: pl.DataFrame, kind: str | None, horizon: str) -> pl.DataFrame:
    t = tg
    if kind is not None:
        w, wy, _ = DEF[kind]
        t = tg.with_columns(eff_plays=c(w), eff_epa=c(wy)).filter(c(w) > 0)
    return F.targets(t, "def", horizon).select("game_id", "team", "y")


def ols_walk(d: pl.DataFrame, xs: list[str], first: int, last: int = 2024) -> np.ndarray:
    pred = np.full(d.height, np.nan)
    s = d["season"].to_numpy()
    x = np.column_stack([np.ones(d.height)] + [d[v].to_numpy().astype(float) for v in xs])
    y = d["y"].to_numpy().astype(float)
    ok = np.isfinite(x).all(1) & np.isfinite(y)
    for T in range(first, last + 1):
        tr, te = ok & (s < T), (s == T) & np.isfinite(x).all(1)
        if tr.sum() < 200:
            continue
        pred[te] = x[te] @ np.linalg.lstsq(x[tr], y[tr], rcond=None)[0]
    return pred


def insample_mse(d: pl.DataFrame, xs: list[str], lo: int, hi: int) -> float:
    d = d.filter(c("season").is_between(lo, hi)).drop_nulls([*xs, "y"])
    x = np.column_stack([np.ones(d.height)] + [d[v].to_numpy() for v in xs])
    y = d["y"].to_numpy()
    b = np.linalg.lstsq(x, y, rcond=None)[0]
    return float(np.mean((y - x @ b) ** 2))


def pct(x: float) -> str:
    return f"{100 * x:+.3f}%"


def main() -> None:
    t0 = time.time()
    tg = build_tg()
    names = R.teams(tg)
    req = moments(tg)
    # register every setting before prepare() reads the measure columns
    for kind in DEF:
        for lam, pull in itertools.product(LAMS, PULLS):
            register(kind, lam, pull)
    x = R.prepare(tg, names)
    print(f"ratings: {len(names)} teams, {req.height} weekly moments, {x.height:,} team-games ({time.time() - t0:.0f}s)", flush=True)
    # --- tuning on 2007-2015
    chosen = {}
    for kind in DEF:
        tkind = targets_kind(tg, kind, "next3")
        best = None
        for lam, pull in itertools.product(LAMS, PULLS):
            m = register(kind, lam, pull)
            d = frame(tg, x, req.filter(c("season") <= 2015), names, {kind: m}, "next3", tkind)
            mse = insample_mse(d, [f"d_{kind}", f"o_{kind}", "home"], 2007, 2015)
            print(f"  tune {kind} lam {lam} pull {pull}: mse {mse:.6f} ({time.time() - t0:.0f}s)", flush=True)
            if best is None or mse < best[0] - 1e-12 or ((lam, pull) == SHARED and mse < best[0] + 1e-12):
                best = (mse, lam, pull)
        chosen[kind] = (best[1], best[2])
        print(f"tuned {kind}: lam {best[1]}, pull {best[2]} (shared: lam {SHARED[0]}, pull {SHARED[1]})", flush=True)
    stronger = chosen["pass"][0] > chosen["run"][0] or chosen["pass"][1] < chosen["run"][1]
    print(f"pass pull stronger than run's: {stronger}")
    rows = []
    shared = {k: register(k, *SHARED) for k in DEF}
    tuned = {k: register(k, *chosen[k]) for k in DEF}
    allp = "ridge"
    for horizon in ("next3", "rest"):
        y = targets_kind(tg, None, horizon)
        fa = frame(tg, x, req, names, shared, horizon, y)
        fb = frame(tg, x, req, names, tuned, horizon, y)
        fc = frame(tg, x, req, names, {"all": allp}, horizon, y)
        cols = lambda ks: [f"{p}_{k}" for k in ks for p in ("d", "o")] + ["home"]  # noqa: E731
        pa, pb = ols_walk(fa, cols(DEF), 2016), ols_walk(fb, cols(DEF), 2016)
        pc = ols_walk(fc, cols(["all"]), 2016)
        # same rows for all three
        keep = np.isfinite(pa) & np.isfinite(pb) & np.isfinite(pc)
        yy = fa["y"].to_numpy()
        assert (fa["game_id"].to_numpy() == fb["game_id"].to_numpy()).all() and (fa["game_id"].to_numpy() == fc["game_id"].to_numpy()).all()
        key = N.wkey(fa.with_columns(week=c("week").cast(pl.Int32)))[keep]
        for lab, base, new in (("B tuned vs A shared", pa, pb), ("A shared vs C all-plays", pc, pa), ("B tuned vs C all-plays", pc, pb)):
            g = N.gain((yy - new)[keep] ** 2, (yy - base)[keep] ** 2, key)
            per = {}
            for s in range(2016, 2025):
                m = keep & (fa["season"].to_numpy() == s)
                per[s] = float(1 - np.sum((yy[m] - new[m]) ** 2) / np.sum((yy[m] - base[m]) ** 2))
            print(f"{horizon}, {lab}: rows {int(keep.sum()):,}: {pct(g[0])} (90% {pct(g[1])} to {pct(g[2])}); per season [{N.seasons_txt(per)}]; positive {sum(v > 0 for v in per.values())}/9", flush=True)
            for s, v in per.items():
                rows.append({"horizon": horizon, "comparison": lab, "season": s, "gain_pct": 100 * v, "pooled_pct": 100 * g[0], "lo_pct": 100 * g[1], "hi_pct": 100 * g[2]})
    pl.DataFrame(rows).write_csv(HERE / "n5b_i32_seasons.csv")
    print(f"done ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
