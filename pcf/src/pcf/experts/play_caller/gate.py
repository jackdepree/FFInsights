"""The planted-effect gate (W37) and the power checks. Nothing here reads a score on the real
men: the two histories are always another same-season unit's (`rows.fake`), so the only link
between calls and histories is the one planted."""

from __future__ import annotations

import numpy as np
import polars as pl

from pcf.experts.play_caller import data as D
from pcf.experts.play_caller import ladder as L
from pcf.experts.play_caller.rows import Rows, fake

c = pl.col
SHARES_PLANTED = (0.0, 0.5, 0.8, 1.0)
TOLERANCE = {"off": 0.10, "def": 0.15}  # the recovered share against the planted one (brief)
SLOPE_TOLERANCE = 0.10
DIFF_PLANTED = (0.8, 0.3)  # the coordinator's share under a defensive head coach, and the rest
DIFF_TOLERANCE = {"off": 0.20, "def": 0.30}  # twice the share's: a difference of two
BAND = (0.10, 0.90)
STRETCH_PART = 0.3  # a stretch needs this much of a season's minimum plays


def plant(rows: Rows, strength: float, pi, rng: np.random.Generator) -> Rows:
    """Real calls plus `strength` x one (fake) man's history: the coordinator's with chance `pi`
    (a number, or one per unit-season), else the head coach's."""
    coord = rng.random(len(rows)) < pi
    h = np.where(coord[:, None], L.nan0(rows.hco), L.nan0(rows.hh))
    return rows.replace(z=rows.z + strength * h)


def estimate(rows: Rows, rung: str):
    """(side share, per unit-season share) as the rung's shipped estimator gives it."""
    mask = rows.mask(own=False)
    lam = L.choose_lambda(rows, mask) if rung == "R2" else None
    share, w = L.fit_shares(rows, mask, rung, lam)
    side = float(w[0]) if rung == "R3" else L._mean(share)
    return side, share


def slopes(rows: Rows) -> np.ndarray:
    """Unbounded joint weights on own, head coach and coordinator (no clipping to flatter)."""
    X, y = L.pooled(rows, rows.mask(own=False), [rows.own, rows.hh, rows.hco])
    return np.linalg.lstsq(X, y, rcond=None)[0]


def gate(rows: Rows, unit: str, rung: str, labels_def: np.ndarray, seed: int = 37,
         draws: int = 40, band_draws: int = 200, make=fake) -> dict:  # fmt: skip
    """`rows`: attribution rows (all seasons). `labels_def`: the head coach is labelled
    defensive (the CEO's labels), for R2 and R3's planted per-unit difference."""
    rng = np.random.default_rng(seed)
    band = np.array([estimate(make(rows, rng), rung)[0] for _ in range(band_draws)])
    lo, hi = np.nanquantile(band, BAND)
    out = {"band": [float(lo), float(hi)], "band_undefined": float(np.isnan(band).mean())}

    nothing = [make(rows, rng) for _ in range(draws)]
    share0 = np.array([estimate(r, rung)[0] for r in nothing])
    slope0 = np.mean([slopes(r) for r in nothing], 0)
    m0 = float(np.nanmean(share0))
    out["nothing"] = {
        "share": m0,
        "slope_hc": float(slope0[1]),
        "slope_coord": float(slope0[2]),
        "pass": bool(lo <= m0 <= hi and np.abs(slope0[1:]).max() <= SLOPE_TOLERANCE),
    }
    out["planted"] = {}
    for pi in SHARES_PLANTED:
        got = np.array([estimate(plant(make(rows, rng), 1.0, pi, rng), rung)[0]
                        for _ in range(draws)])  # fmt: skip
        m = float(np.nanmean(got))
        out["planted"][str(pi)] = {
            "share": m,
            "q10": float(np.nanquantile(got, 0.1)),
            "q90": float(np.nanquantile(got, 0.9)),
            "pass": bool(abs(m - pi) <= TOLERANCE[unit]),
        }
    ok = out["nothing"]["pass"] and all(v["pass"] for v in out["planted"].values())
    if rung in ("R2", "R3"):
        pi = np.where(labels_def, *DIFF_PLANTED)
        diffs = []
        for _ in range(20):
            share = estimate(plant(make(rows, rng), 1.0, pi, rng), rung)[1]
            diffs.append(L._mean(share[labels_def]) - L._mean(share[~labels_def]))
        diffs = np.array(diffs)
        truth = DIFF_PLANTED[0] - DIFF_PLANTED[1]
        out["difference"] = {
            "mean": float(np.nanmean(diffs)),
            "right_sign": float(np.mean(diffs > 0)),
            "pass": bool(np.mean(diffs > 0) >= 0.9
                         and abs(np.nanmean(diffs) - truth) <= DIFF_TOLERANCE[unit]),
        }  # fmt: skip
        ok = ok and out["difference"]["pass"]
    out["pass"] = bool(ok)
    return out


def power(rows: Rows, seasons, pi: float, strengths, draws: int = 40, copies: int = 19,
          seed: int = 74, make=fake) -> list[dict]:  # fmt: skip
    """R1 against R0 on walk rows with fake men and a planted habit of each strength: the mean
    gain, how often its interval clears zero, and how often it also beats every shuffled copy."""
    rng = np.random.default_rng(seed)
    out = []
    for s in strengths:
        gains, above, both = [], [], []
        for _ in range(draws):
            planted = plant(make(rows, rng), s, pi, rng)
            w = L.walk(planted, seasons, rungs=("R0", "R1"))
            g, lo, _ = L.gain_interval(w.err("R1"), w.err("R0"), w.rows.team, draws=500)
            gains.append(g)
            above.append(lo > 0)
            ok = lo > 0
            for _ in range(copies if ok else 0):
                v = L.walk(fake(planted, rng), seasons, rungs=("R0", "R1"))
                if L.gain(v.err("R1"), v.err("R0")) >= g:
                    ok = False
                    break
            both.append(ok)
        out.append({"strength": float(s), "gain": float(np.mean(gains)),
                    "interval_above_zero": float(np.mean(above)),
                    "also_beats_copies": float(np.mean(both))})  # fmt: skip
    return out


# ------------------------------------------------------------------ the mid-season detector
def stretch_z(plays: pl.DataFrame, unit: str, cuts: dict) -> dict:
    """(team, season) -> z after the cut minus z before it, per measure, against the season's
    league. `cuts`: (team, season) -> the game ids before the cut."""
    before = pl.DataFrame(
        [(t, s, g) for (t, s), ids in cuts.items() for g in ids],
        schema={"t": pl.String, "s": pl.Int64, "game_id": pl.String},
        orient="row",
    )
    ms = list(D.MEASURES[unit])
    full = (
        D.unit_values(plays, unit)
        .group_by("season", "measure")
        .agg(mu=c("v").mean(), sd=c("v").std())
    )
    col = "team" if unit == "off" else "dteam"
    keys = pl.DataFrame(
        {"t": [t for t, _ in cuts], "s": [s for _, s in cuts]},
        schema={"t": pl.String, "s": pl.Int64},
    )  # fmt: skip
    mine = plays.join(keys, left_on=[col, "season"], right_on=["t", "s"], how="semi")
    mine = mine.join(before.with_columns(early=pl.lit(True)), left_on=[col, "season", "game_id"],
                     right_on=["t", "s", "game_id"], how="left")  # fmt: skip
    got = {}
    for early, part in (("a", mine.filter(c("early"))), ("b", mine.filter(c("early").is_null()))):
        # a stretch is a fraction of a season, so it needs a fraction of the plays
        v = D.unit_values(part, unit, STRETCH_PART).join(full, on=["season", "measure"])
        for t, s, m, z in v.select("team", "season", "measure",
                                   (c("v") - c("mu")) / c("sd")).iter_rows():  # fmt: skip
            got.setdefault((t, s), np.full((2, len(ms)), np.nan))[
                int(early == "b"), ms.index(m)
            ] = z
    return {k: a[1] - a[0] for k, a in got.items()}


def midseason(plays: pl.DataFrame, games: pl.DataFrame, table, draws: int = 20,
              seed: int = 12) -> dict:  # fmt: skip
    """Unchanged team-seasons cut where the head-coach changes fell, each shifted by a random
    man's history at strength 0 and 1: how often the slope's interval clears zero."""
    rng = np.random.default_rng(seed)
    ids, coaches = {}, {}
    for r in games.sort("team", "season", "week").to_dicts():
        ids.setdefault((r["team"], r["season"]), []).append(r["game_id"])
        coaches.setdefault((r["team"], r["season"]), []).append(r["hc"])
    ks = []
    for k, hcs in coaches.items():
        if k[1] >= 2006 and len(set(hcs)) > 1:
            i = next(i for i, x in enumerate(hcs) if x != hcs[0])
            if i >= 3 and len(hcs) - i >= 3:
                ks.append(i)
    pool = sorted(k for k, v in coaches.items() if k[1] >= 2006 and len(set(v)) == 1)
    tau = D.repeat(table.z, len(table.ms))
    men = sorted(m for m in table.by_man if m)
    out = {0.0: [], 1.0: []}
    slopes_ = {0.0: [], 1.0: []}
    for _ in range(draws):
        cuts = {}
        for i in rng.choice(len(pool), len(ks), replace=False):
            key = pool[i]
            k = ks[len(cuts)]
            cuts[key] = ids[key][:k]
        base = stretch_z(plays, table.unit, cuts)
        keys = sorted(base)
        d = np.array([base[k] for k in keys])
        h = np.array([table.history(men[rng.integers(len(men))], "", None, tau)[0] for _ in keys])
        for strength in (0.0, 1.0):
            x, y = L.nan0(h), d + strength * L.nan0(h)
            ok = ~np.isnan(y) & ~np.isnan(h)
            x = np.where(ok, x, 0.0)
            y = L.nan0(y)
            boot = []
            for _ in range(200):
                p = rng.integers(0, len(keys), len(keys))
                boot.append((x[p] * y[p]).sum() / max((x[p] ** 2).sum(), 1e-9))
            out[strength].append(np.quantile(boot, 0.05) > 0)
            slopes_[strength].append((x * y).sum() / max((x**2).sum(), 1e-9))
    found0, found1 = float(np.mean(out[0.0])), float(np.mean(out[1.0]))
    return {
        "events": len(ks),
        "found_at_0": found0,
        "found_at_1": found1,
        "slope_at_1": float(np.mean(slopes_[1.0])),
        "pass": bool(found1 >= 0.9 and found0 <= 0.05),
    }
