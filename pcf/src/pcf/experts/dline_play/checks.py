"""dline-play's leakage checks (rule c; ARCHITECTURE "Leakage defense in depth"; decision 0065, call 36).
Writes `leakage.txt`.

1. **The code scan:** `scan_code` on every file of this package. `data.py` reads through the gateway
   (line-play's views); the others read the package's own cache, its reports or the saved histories
   by name.
2. **Known-at:** every window's latest game was known before the row's kickoff (both sides, every
   input), last season's prior comes from earlier seasons, and line-play's saved forecast was made
   by a walk that ended before the row's season.
3. **Future deletion:** at 8 Sunday cutoffs (weeks 3-17, 2018-2024), every game from a day after the
   cutoff is deleted and the window's own results wiped; both sides' habits and windows are
   recomputed and must keep the same values. (The base's offense columns are line-play's, checked by
   line-play's own future deletion.)
4. **Test labels:** a season's outcomes shuffled; that season's walked forecasts must not move, and
   the next season's must (so the check can see a leak).
5. **The vault:** no cached table holds a season after 2024.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import stored_outputs
from pcf.experts.dline_play import common as K
from pcf.experts.dline_play import data as D
from pcf.experts.dline_play import frame as F
from pcf.experts.dline_play import ladder as L
from pcf.validation.leakage import scan_code

c = pl.col
CUTOFFS = 8
TOL = 1e-9
NAMED = {"data.py": ("read_parquet", "load"), "common.py": ("read_text", "open"), "checks.py": ("read_parquet", "load", "read_text"),
         "report.py": ("read_text", "read_parquet", "load"), "history.py": ("read_parquet", "load", "read_text"),
         "ladder.py": ("read_parquet", "open", "load", "read_text"), "frame.py": ("read_parquet", "load"), "ceo.py": ("read_parquet", "load", "table")}  # fmt: skip
DEFAULT = ("load", "read_parquet")
LIVE = tuple(
    f"{p}_{s}_{x}" for s in F.SIDES for p in ("d", "draw", "o") for x in ("x8", "n8")
) + tuple(f"{h}_{s}" for s in F.SIDES for h in ("oh", "dh"))
WIPE = ("sh_res", "sk_res", "pf_res", "st_res", "yb_res")


def gateway_only() -> tuple[bool, str]:
    files = sorted(p for p in Path(__file__).parent.glob("*.py") if p.stat().st_size)
    ok, flags, n = True, [], 0
    for f in files:
        gw, sp = scan_code(f.read_text(encoding="utf-8"))
        n += len(gw)
        allowed = NAMED.get(f.name, DEFAULT)
        bad = [x for x in gw if not any(f"calls {a}()" in x for a in allowed)]
        if sp or bad:
            ok = False
            flags.append(f"{f.name}: {', '.join(bad + sp)}")
    return ok, (f"{len(files)} files; imports around the gateway or random splitters: none; {n} reads, each a named read of the "
                "package's own cache (built through the gateway), its reports or a pinned saved history"
                + (f"; unexpected: {'; '.join(flags)}" if flags else ""))  # fmt: skip


def known_at() -> tuple[bool, str]:
    g = L.features()
    late = {}
    for s in F.SIDES:
        for p in ("d", "draw", "o"):
            col = f"{p}_{s}_known_max"
            late[col] = g.filter(c(col).is_not_null(), c(col) >= c("kickoff")).height
    late["prior from this season"] = g.filter(
        c("season") == D.RETRO_FIRST, c("prior_p").is_not_null()
    ).height
    lp = (
        stored_outputs("line-play/in_season", 2)
        .filter(c("quantity") == "pressure_next_game")
        .select("game_id", "team", "train_end", "as_of")
    )
    j = g.select("game_id", "team", "kickoff").join(lp, on=["game_id", "team"])
    late["line-play's forecast after the kickoff"] = j.filter(c("as_of") > c("kickoff")).height
    late["line-play's walk past the row's season start"] = j.filter(
        c("train_end") >= c("kickoff")
    ).height
    ok = sum(late.values()) == 0
    return ok, "rows read after their kickoff, by input: " + "; ".join(
        f"{k} {v}" for k, v in late.items()
    ) + f" (of {g.height:,} game-offense rows)"


def future_deletion(seed: int = 0) -> tuple[bool, str]:
    raw = F.raw_inputs()
    full = F.derive(raw)
    pool = (
        full.filter(
            c("season").is_between(2018, 2024),
            c("week").is_between(3, 17),
            c("kickoff").dt.weekday() == 7,
        )["kickoff"]
        .dt.date()
        .unique()
        .sort()
    )
    cuts = sorted(
        pool[int(i)] for i in np.random.default_rng(seed).choice(pool.len(), CUTOFFS, replace=False)
    )
    bad, rows = 0, 0
    for day in cuts:
        cut = datetime(day.year, day.month, day.day, tzinfo=UTC)
        end = cut + timedelta(days=1)
        win = (c("kickoff") >= cut) & (c("kickoff") < end)
        r = raw.filter(c("kickoff") < end).with_columns(
            *[pl.when(win).then(0.0).otherwise(c(x)).alias(x) for x in WIPE]
        )
        b = F.derive(r)
        j = (
            full.filter(win)
            .select("game_id", "team", *LIVE)
            .join(
                b.filter(win).select("game_id", "team", *LIVE),
                on=["game_id", "team"],
                suffix="_b",
                how="full",
            )
        )
        rows += j.height
        bad += int(j["game_id"].is_null().sum() + j["game_id_b"].is_null().sum())
        for x in LIVE:
            d = (j[x].cast(pl.Float64) - j[f"{x}_b"].cast(pl.Float64)).abs()
            bad += int((d > TOL).sum()) + int((j[x].is_null() != j[f"{x}_b"].is_null()).sum())
    return (
        bad == 0,
        f"{CUTOFFS} cutoffs ({', '.join(str(x) for x in cuts)}), {rows} game-offense rows in the windows, {bad} live values moved when the future was deleted and the window's own results wiped",
    )


def test_labels() -> tuple[bool, str]:
    g = L.features().filter(c("season") >= 2016).with_columns(c("prior_st").fill_null(0.0))
    rng = np.random.default_rng(11)
    moved, seen, n = 0, 0, 0
    for y, w, cols in (
        ("pr_oe", "pn", ["o_sh", "d_sh"]),
        ("st_t", "r", ["o_st", "d_st", "prior_st"]),
    ):
        q = g.filter(c(y).is_not_null(), c(w) > 0)
        base = K.walk(q, cols, y, w)
        t = q["season"].to_numpy()
        for T in (2020, 2022):
            ys = q[y].to_numpy().copy()
            m = np.where(t == T)[0]
            ys[m] = ys[rng.permutation(m)]
            b = K.walk(q.with_columns(pl.Series(y, ys)), cols, y, w)
            moved += int(np.nanmax(np.abs(base[t == T] - b[t == T])) > 1e-12)
            seen += int(np.nanmax(np.abs(base[t == T + 1] - b[t == T + 1])) > 1e-12)
            n += 1
    return (
        moved == 0 and seen == n,
        f"forecasts that moved when their own season's outcomes were shuffled: {moved} of {n}; next season's forecasts that moved (the check can see a leak): {seen} of {n}",
    )


def vault() -> tuple[bool, str]:
    hi = {}
    for f in sorted(D.cache_dir().glob("*.parquet")):
        df = pl.read_parquet(f)
        if "season" in df.columns:
            hi[f.stem] = int(df["season"].max())
    bad = {k: v for k, v in hi.items() if v > D.LAST}
    return not bad, f"latest season in each of {len(hi)} cached tables: {max(hi.values())}" + (
        f"; after 2024: {bad}" if bad else ""
    )


def report() -> dict:
    out = K.Report("leakage")
    out(
        "# dline-play build: the leakage checks",
        "",
        f"Started {datetime.now():%Y-%m-%d %H:%M} local.",
        "",
    )
    res = {}
    for name, fn in (
        ("code scan", gateway_only),
        ("known-at", known_at),
        ("future deletion", future_deletion),
        ("test labels", test_labels),
        ("the vault", vault),
    ):
        ok, msg = fn()
        res[name] = ok
        out(f"- {name}: {msg} -> {'pass' if ok else 'FAIL'}")
    out("", f"Ended {datetime.now():%Y-%m-%d %H:%M} local.")
    out.save()
    K.save_verdicts({"leakage": res})
    return res
