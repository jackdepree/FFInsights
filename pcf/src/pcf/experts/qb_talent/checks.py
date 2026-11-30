"""qb-talent's leakage checks (rule c; ARCHITECTURE "Leakage defense in depth"; decision 0061).
Writes `leakage.txt`.

1. **The code scan** (check 1, and 7's splitters): `scan_code` on every file of this package. The
   reads it finds must be named ones: `data.py` reads its own cache of rows it read through the
   gateway; the other files read that cache through `D.load`, or their own reports.
2. **Known-at** (check 2): each QB game's previous game was known before its kickoff (its plays'
   `known_at`); the spread and the starter were known before kickoff; the roster rows the forecasts
   read (`D.roster()`) were known by their game's kickoff.
3. **Future deletion** (checks 3-4): at 8 cutoffs (Sunday kickoffs in weeks 3-17 of 2017-2024),
   every QB game from a day after the cutoff is deleted and the window's own results (the day from
   the cutoff: no team plays twice in it) are wiped; the rating, this season's sums, the two
   seasons before and the defense's are recomputed. The window's games must keep the same pre-game
   values. (A 7-day window, the first try, can hold a team's Monday game and its next game, whose
   pre-game values rightly read the first one.)
4. **Test labels** (check 8): a season's outcomes shuffled among its rows; that season's walked
   forecasts must not move, and the next season's must (so the check can see a leak).
5. **The vault:** no cached table holds a season after 2024.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.qb_talent import common as K
from pcf.experts.qb_talent import data as D
from pcf.experts.qb_talent import inseason as I
from pcf.experts.qb_talent import rating as R
from pcf.validation.leakage import scan_code

c = pl.col
CUTOFFS = 8
TOL = 1e-9
# each file's named reads: its own cache (through D.load or the cache folder), its reports or source
NAMED = {"data.py": ("read_parquet", "load"), "checks.py": ("read_parquet", "load", "read_text"),
         "report.py": ("read_text", "read_csv", "open", "load"), "history.py": ("read_parquet", "load", "read_text"),
         "downstream.py": ("read_parquet", "load")}  # fmt: skip
DEFAULT = ("load", "read_parquet")


def gateway_only() -> tuple[bool, str]:
    files = sorted(p for p in Path(__file__).parent.glob("*.py") if p.stat().st_size)
    ok, flags = True, []
    for f in files:
        gw, sp = scan_code(f.read_text(encoding="utf-8"))
        allowed = NAMED.get(f.name, DEFAULT)
        bad = [g for g in gw if not any(f"calls {x}()" in g for x in allowed)]
        if sp or bad:
            ok = False
            flags.append(f"{f.name}: {', '.join(bad + sp)}")
    n = sum(len(scan_code(f.read_text(encoding="utf-8"))[0]) for f in files)
    return ok, (f"{len(files)} files; imports around the gateway or random splitters: none; {n} reads, each a named "
                "read of the package's own cache (built through the gateway), its reports or its source"
                + (f"; unexpected: {'; '.join(flags)}" if flags else ""))


def known_at(g: pl.DataFrame) -> tuple[bool, str]:
    q = g.filter(c("db") > 0).sort("kickoff", "game_id").with_columns(prev_known=c("known_at").shift(1).over("season", "id"))
    late = q.filter(c("prev_known") > c("kickoff")).height
    tg = D.load("team_games")
    pre = tg.filter(c("pregame_known_at") > c("kickoff")).height
    k = tg.select("game_id", "team", "kickoff")
    raw = D.load("roster").join(k, on=["game_id", "team"], how="inner").filter(c("known_at") > c("kickoff")).height
    used = D.roster().join(k, on=["game_id", "team"], how="inner")
    rl = used.filter(c("known_at") > c("kickoff")).height
    ok = late == 0 and pre == 0 and rl == 0
    return ok, (f"QB games whose previous game was known after this kickoff {late} of {q.height:,}; spreads or starters known "
                f"after kickoff {pre} of {tg.height:,}; roster rows read that were known after kickoff {rl} of {used.height:,} "
                f"({raw} late rows in the raw roster, left out by D.roster())")


PRE = ("pre_q", "var_q", "pre_d", "var_d", "pre_db", "pre_epa_x", "pre_games", "pre_ae", "pre_an", "h1_epa_x", "h1_db", "h2_epa_x", "h_ae", "h_an")


def future_deletion(o: dict, seed: int = 0) -> tuple[bool, str]:
    g = D.qb_games()
    fr = o["frame"]
    pool = fr.filter(c("season").is_between(2017, 2024), c("week").is_between(3, 17), c("kickoff").dt.weekday() == 7)["kickoff"].unique().sort()
    rng = np.random.default_rng(seed)
    cuts = sorted(pool[int(i)] for i in rng.choice(pool.len(), CUTOFFS, replace=False))
    bad, rows = 0, 0
    for cut in cuts:
        end = cut + timedelta(days=1)
        win = (c("kickoff") >= cut) & (c("kickoff") < end)
        gc = g.filter(c("kickoff") < end).with_columns(
            epa_x=pl.when(win).then(0.0).otherwise(c("epa_x")), sq=pl.when(win).then(0.0).otherwise(c("sq")))
        season = int(gc.filter(win)["season"][0])
        a = R.arrays(gc.filter(c("db") > 0))
        _, pre, _ = R.run(a, o["drifts"][season], o["tau2"], o["sig2"], record=True)
        fc = I.frame(gc, D.qb_seasons(gc), pre.with_columns(drifts=pl.lit("")))
        j = fr.filter(win).select("game_id", "id", *PRE).join(
            fc.filter(win).select("game_id", "id", *PRE), on=["game_id", "id"], suffix="_b", how="full")
        rows += j.height
        bad += int(j["game_id"].is_null().sum() + j["game_id_b"].is_null().sum())
        for x in PRE:
            bad += int(((j[x].cast(pl.Float64) - j[f"{x}_b"].cast(pl.Float64)).abs() > TOL).sum())
    return bad == 0, (f"{CUTOFFS} cutoffs ({', '.join(f'{x:%Y-%m-%d}' for x in cuts)}), {rows} QB games in the windows, "
                      f"{bad} pre-game values moved when the future was deleted and the window's own results wiped")


def test_labels(o: dict) -> tuple[bool, str]:
    from pcf.experts.qb_talent import nextseason as N

    rng = K.rng(11)
    x = o["next"]
    gg = D.qb_games()
    ss = D.qb_seasons(gg)
    p = N.pairs(ss, K.Pull(gg, ss, "epa_x", "db", K.FLOOR), K.FLOOR)
    sets = (("in season, rung 1", np.nan_to_num(x["x1"]), np.where(x["scored"], x["y"], np.nan), x["w"], x["season"]),
            ("next season, rung 1", p["m1"].to_numpy(), p["y"].to_numpy(), p["w"].to_numpy().astype(float), p["target"].to_numpy()))  # fmt: skip
    moved, seen, n = 0, 0, 0
    for _, X, y, w, t in sets:
        base = K.walk_ols(X, y, w, t)
        for T in (2018, 2022):
            ys = y.copy()
            m = np.where(t == T)[0]
            ys[m] = ys[rng.permutation(m)]
            b = K.walk_ols(X, ys, w, t)
            moved += int(np.nanmax(np.abs(base[t == T] - b[t == T])) > 1e-12)
            seen += int(np.nanmax(np.abs(base[t == T + 1] - b[t == T + 1])) > 1e-12)
            n += 1
    return moved == 0 and seen == n, (f"forecasts that moved when their own season's outcomes were shuffled: {moved} of {n}; "
                                      f"next season's forecasts that moved (the check can see a leak): {seen} of {n}")


def vault() -> tuple[bool, str]:
    hi = {}
    for f in sorted(D.cache_dir().glob("*.parquet")):
        df = pl.read_parquet(f, columns=None)
        if "season" in df.columns:
            hi[f.stem] = int(df["season"].max())
    bad = {k: v for k, v in hi.items() if v > D.LAST}
    return not bad, f"latest season in each of {len(hi)} cached tables: {max(hi.values())}" + (f"; after 2024: {bad}" if bad else "")


def report() -> dict:
    out = K.Report("leakage")
    out("# qb-talent build: the leakage checks", "", f"Started {datetime.now():%Y-%m-%d %H:%M} local.", "")
    o = I.run_all()
    res = {}
    for name, fn in (("code scan", gateway_only), ("known-at", lambda: known_at(D.qb_games())),
                     ("future deletion", lambda: future_deletion(o)), ("test labels", lambda: test_labels(o)),
                     ("the vault", vault)):  # fmt: skip
        ok, msg = fn()
        res[name] = ok
        out(f"- {name}: {msg} -> {'pass' if ok else 'FAIL'}")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    from pcf.experts.qb_talent import report as Rp

    Rp.save_verdicts({"leakage": res})
    return res
