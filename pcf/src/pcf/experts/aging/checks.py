"""Aging's leakage checks (rule c; decision 0056, call 25). Writes `projects/aging/build/leakage.txt`.

1. **Future deletion:** the season and game tables cut after a season C (every later row
   deleted), the rows rebuilt and walked again; every forecast whose target is C+1 or earlier (the
   usage share, the still-playing chance, the trees) must be identical.
2. **Test-label scrambling:** next season's outcomes (`y`, `yraw`, `gone`) shuffled among the rows
   whose target is T* or later; every forecast for T* or earlier must not move.
3. **Known-at:** every input row of a player-season was known (`known_at`) before the forecast's
   moment, 1 March of the target season.
4. **The code scan** (`pcf.validation.leakage.scan_code`) on aging's files and the shared
   pull-back module: no random splitter; reads around the gateway only where named (`data.py`
   reads its own cache of rows it read through the gateway; `history.py` and `downstream.py` read
   aging's own saved walks and reports; `career.py`, `checks.py` and `recal.py` read the build's own JSON and
   source).
The shuffled-stage null (19 copies) runs in the report.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.aging import common as K
from pcf.experts.aging import frame as F
from pcf.experts.aging import ladder as L
from pcf.validation import leakage as Lk

c = pl.col
TOL = 1e-9
CASES = (("touch", "WR"), ("touch", "QB"), ("snap", "DL"), ("snap", "OL"))
SPECS = {"touch": ("plain", "years", "age", "mileage"), "snap": ("plain", "years", "age")}


def _diff(a: pl.DataFrame, b: pl.DataFrame) -> tuple[int, int]:
    cols = [x for x in a.columns if x.startswith(("f:", "p:")) and x in b.columns]
    j = a.select("gsis_id", "season", *cols).join(
        b.select("gsis_id", "season", *cols), on=["gsis_id", "season"], how="full", suffix="_b"
    )
    bad = int(j["gsis_id"].is_null().sum() + j["gsis_id_b"].is_null().sum())
    for x in cols:
        d = (j[x] - j[f"{x}_b"]).abs() / (j[x].abs() + 1e-12)
        bad += int((d > TOL).fill_null(False).sum())
    return j.height, bad


class _Cut(L.Inputs):
    def __init__(self, full: L.Inputs, last: int):
        self.seasons = full.seasons.filter(c("season") <= last)
        self.games = full.games.filter(c("season") <= last)
        self.base = {k: F.base_rows(self.seasons, k) for k in K.KINDS}
        self._k = {}


def deletion(inp: L.Inputs, out: K.Report) -> bool:
    ok = True
    for kind, pos in CASES:
        spec = SPECS[kind]
        for C in (2017, 2021):
            Ts = list(range(C - 1, C + 2))
            full = L.walk(inp, kind, pos, [spec], [spec], trees=spec, Ts=Ts)
            cut = L.walk(_Cut(inp, C), kind, pos, [spec], [spec], trees=spec, Ts=Ts)
            n, bad = _diff(full, cut)
            ok &= bad == 0
            out(f"- future deletion, {kind} {pos}, cut after {C}: {n} forecasts for {Ts[0]}-{Ts[-1]}, {bad} differ -> {'pass' if bad == 0 else 'FAIL'}")
    return ok


def scramble(inp: L.Inputs, out: K.Report) -> bool:
    ok = True
    for kind, pos in CASES:
        spec = SPECS[kind]
        for Tstar in (2018, 2022):
            R = inp.base[kind]
            late = R.filter(c("T") >= Tstar)
            perm = K.rng(Tstar).permutation(late.height)
            sh = late.select("y", "yraw", "gone")[perm]
            S = pl.concat([R.filter(c("T") < Tstar), late.with_columns(y=sh["y"], yraw=sh["yraw"], gone=sh["gone"])])
            Ts = [Tstar - 1, Tstar]
            a = L.walk(inp, kind, pos, [spec], [spec], trees=spec, Ts=Ts)
            b = L.walk(inp, kind, pos, [spec], [spec], trees=spec, Ts=Ts, rows=S)
            n, bad = _diff(a, b)
            ok &= bad == 0
            out(f"- test-label scrambling, {kind} {pos}, outcomes from {Tstar} on: {n} forecasts for {Ts[0]}-{Ts[-1]}, {bad} move -> {'pass' if bad == 0 else 'FAIL'}")
    return ok


def known_at(inp: L.Inputs, out: K.Report) -> bool:
    s = inp.seasons.with_columns(as_of=pl.datetime(c("season") + 1, 3, 1, time_zone="UTC"))
    late = s.filter(c("known_at") >= c("as_of")).height
    out(f"- known-at: player-season rows known on or after 1 March of the next season: {late} of {s.height:,} -> {'pass' if late == 0 else 'FAIL'}")
    return late == 0


def code_scan(out: K.Report) -> bool:
    expected = {"data.py": ("read_parquet",), "history.py": ("read_parquet", "read_text"),
                "downstream.py": ("read_parquet", "read_text"), "career.py": ("read_text",),
                "checks.py": ("read_text",), "recal.py": ("read_parquet", "read_text"), "report.py": (),
                "ideas.py": ()}  # fmt: skip
    here = Path(__file__).parent
    files = sorted(here.glob("*.py")) + [Path(Lk.__file__).with_name("pullback.py")]
    ok, flags = True, {}
    for f in files:
        gw, sp = Lk.scan_code(f.read_text(encoding="utf-8"))
        allowed = expected.get(f.name, ())
        bad_gw = [g for g in gw if not any(f"calls {x}()" in g for x in allowed)]
        if sp or bad_gw:
            ok = False
        if gw or sp:
            flags[f.name] = gw + sp
    out(f"- code scan of {len(files)} files: random splitters none; reads around the gateway: "
        + ("; ".join(f"{k}: {', '.join(v)}" for k, v in flags.items()) or "none")
        + " (each a named read of aging's own cache, reports or source) -> " + ("pass" if ok else "FAIL"))
    return ok


def report(inp: L.Inputs | None = None) -> bool:
    inp = inp or L.Inputs()
    out = K.Report("leakage")
    out("# Aging's leakage checks", "")
    res = {"known_at": known_at(inp, out), "code": code_scan(out), "deletion": deletion(inp, out),
           "scramble": scramble(inp, out)}  # fmt: skip
    passed = all(res.values())
    out("", f"all passed: {passed}")
    out.save()
    return passed


__all__ = ["report", "np"]
