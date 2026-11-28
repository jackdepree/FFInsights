"""Environment's leakage checks (rule c; ARCHITECTURE "Leakage defense in depth"; decision 0057).

1. **Gateway only** (check 1, and 7's splitters): `pcf.validation.leakage.scan_code` on every file
   of this package.
2. **Known-at sanity** (check 2): `game.weather` is known at kickoff, never later (a forecast);
   `game.weather_observed` only after the game; no feature row known after its kickoff.
3. **Future deletion** (checks 3-4): at 12 cutoffs (kickoffs, weeks 3-17 of 2017-2024), the frames
   are rebuilt from a view at the cutoff (every row known after it gone). The games kicking off
   in the 7 days up to the cutoff must have the same conditions, lines and previous-8 means, and
   the same walk-forward forecasts, as in the full build.
4. **Test labels** (check 8): each test season's outcomes shuffled among its rows; the season's
   forecasts must not move (the fit reads earlier seasons only).
5. **Walk-forward** (check 7): every forecast's `train_end` (the last training kickoff) is before
   the row's kickoff.
6. **Vintage** (check 6): roles-archetypes' rows read for a season were made before it began;
   Elo's rows before each game.
The shuffled-weather null (check 9) is in the report: 19 copies a rung.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.environment import data as D
from pcf.experts.environment import ladder as L
from pcf.validation.leakage import scan_code

c = pl.col
CUTOFFS = 12
TOL = 1e-9
FEATURES = (
    *D.TEAM_X,
    "spread",
    "total_line",
    "implied",
    *[f"{o}_{k}" for o in D.TEAM_OUT for k in ("prior", "opp")],
)


def gateway_only() -> tuple[bool, str]:
    import importlib
    import inspect

    bad = []
    for f in sorted(p for p in Path(__file__).parent.glob("*.py") if p.stat().st_size):
        mod = importlib.import_module(f"pcf.experts.environment.{f.stem}")
        g, s = scan_code(inspect.getsource(mod))
        bad += [f"{f.name} {x}" for x in g + s]
    return not bad, "; ".join(bad) or "clean"


def known_at(g: pl.DataFrame, t: pl.DataFrame) -> tuple[bool, str]:
    late = g.filter(c("weather_known_at") > c("kickoff")).height
    early_obs = g.filter(c("weather_observed_known_at") <= c("kickoff")).height
    pre = t.filter(c("pregame_known_at") > c("kickoff")).height
    ok = late == 0 and early_obs == 0 and pre == 0
    return (
        ok,
        f"weather after kickoff {late}; observed by kickoff {early_obs}; lines after kickoff {pre}",
    )


def _diff(a: pl.DataFrame, b: pl.DataFrame, keys: list[str], cols) -> int:
    cols = [k for k in cols if k in a.columns and k in b.columns]
    j = a.select(*keys, *cols).join(b.select(*keys, *cols), on=keys, how="inner", suffix="_b")
    bad = 0
    for k in cols:
        x, y = j[k].cast(pl.Float64), j[f"{k}_b"].cast(pl.Float64)
        both = x.is_null() & y.is_null()
        one = x.is_null() ^ y.is_null()
        d = ((x - y).abs() > TOL * (x.abs().fill_null(0) + 1)).fill_null(False) & ~both
        bad += int(d.sum() + one.sum())
    return bad


def _forecast(x: pl.DataFrame, o: str, rows: pl.DataFrame, s: int) -> np.ndarray:
    cols = [f"{o}_prior", f"{o}_opp", "spread", "total_line", *D.TEAM_X]
    tr = x.filter((c("season") < s) & c(o).is_not_null() & c(o).is_finite()).drop_nulls(cols[:4])
    f = L.fit(tr, tr[o].to_numpy(), cols)
    return L.predict(f, rows)


def future_deletion(g: pl.DataFrame, t: pl.DataFrame, seed: int) -> tuple[bool, str]:
    rng = np.random.default_rng(seed)
    pool = (
        g.filter(c("season").is_between(2017, 2024) & c("week").is_between(3, 17))["kickoff"]
        .unique()
        .sort()
    )
    cuts = sorted(pool[int(i)] for i in rng.choice(pool.len(), CUTOFFS, replace=False))
    bad, rows, fbad = 0, 0, 0
    for cut in cuts:
        v = D.view(at=cut)
        gc = D.games(v)
        tc = D.team_games(v, gc)
        win = (c("kickoff") > cut - timedelta(days=7)) & (c("kickoff") <= cut)
        a, b = t.filter(win), tc.filter(win)
        rows += a.height
        bad += _diff(a, b, ["game_id", "team"], FEATURES)
        bad += _diff(g.filter(win), gc.filter(win), ["game_id"], (*D.GAME_X, "close_total"))
        s = int(a["season"][0]) if a.height else None
        if s is not None:
            for o in ("dropbacks", "yards_per_play"):
                pa = _forecast(t, o, a.drop_nulls([f"{o}_prior", f"{o}_opp"]), s)
                pb = _forecast(
                    tc,
                    o,
                    b.join(
                        a.drop_nulls([f"{o}_prior", f"{o}_opp"]).select("game_id", "team"),
                        on=["game_id", "team"],
                        how="semi",
                    ).sort("kickoff", "game_id", "team"),
                    s,
                )
                if len(pa) != len(pb) or np.max(np.abs(pa - pb), initial=0) > 1e-6:
                    fbad += 1
    ok = bad == 0 and fbad == 0 and rows > 0
    return (
        ok,
        f"{CUTOFFS} cutoffs, {rows} team-game rows compared: {bad} features and {fbad} forecasts differ",
    )


def test_labels(t: pl.DataFrame, seed: int) -> tuple[bool, str]:
    o = "dropbacks"
    cols = [f"{o}_prior", f"{o}_opp", "spread", "total_line", *D.TEAM_X]
    x = t.filter(c(o).is_not_null()).drop_nulls(cols[:4])
    test = (2018, 2021, 2024)
    a = L.walk(x, o, cols, test)
    rng = np.random.default_rng(seed)
    moved = 0
    for s in test:
        m = (x["season"] == s).to_numpy()
        y = x[o].to_numpy().copy()
        y[m] = rng.permutation(y[m])
        b = L.walk(x.with_columns(pl.Series(o, y)), o, cols, [s])
        j = a.filter(c("season") == s).join(b, on=["game_id", "team"], suffix="_b")
        moved += int(((j["mean"] - j["mean_b"]).abs() > 1e-9).sum())
    return moved == 0, f"forecasts moved when their own season's outcomes were shuffled: {moved}"


def walk_forward(walks: list[pl.DataFrame], kick: pl.DataFrame) -> tuple[bool, str]:
    bad = 0
    for w in walks:
        j = w.join(kick, on="game_id", how="left")
        bad += j.filter(c("train_end") >= c("kickoff")).height
    return bad == 0, f"rows whose model trained on a game at or after their kickoff: {bad}"


def vintage(v, g: pl.DataFrame) -> tuple[bool, str]:
    first = g.group_by("season").agg(start=c("kickoff").min())
    mix = D.role_mix(v).join(first, on="season", how="inner")
    late = mix.filter(c("as_of") > c("start")).height
    e = D.elo_margin(v).join(g.select("game_id", "kickoff"), on="game_id", how="inner")
    elate = e.filter(c("elo_as_of") > c("kickoff")).height
    return (
        late == 0 and elate == 0,
        f"role mixes made after their season began {late}; Elo rows after kickoff {elate}",
    )


def run_all(out, seed: int, walks: list[pl.DataFrame] | None = None) -> dict[str, bool]:
    out("\n== Leakage checks")
    v = D.view()
    g = D.games(v)
    t = D.team_games(v, g)
    res = {}
    for name, fn in (
        ("gateway_only", gateway_only),
        ("known_at", lambda: known_at(g, t)),
        ("future_deletion", lambda: future_deletion(g, t, seed)),
        ("test_labels", lambda: test_labels(t, seed)),
        ("walk_forward", lambda: walk_forward(walks or [], g.select("game_id", "kickoff"))),
        ("vintage", lambda: vintage(v, g)),
    ):
        ok, detail = fn()
        res[name] = bool(ok)
        out(f"  {name}: {'passed' if ok else 'FAILED'} ({detail})")
    return res
