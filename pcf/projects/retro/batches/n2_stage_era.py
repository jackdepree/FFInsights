# ruff: noqa: E501
"""Night batch N2, stabilization v2: I229, why QB and TE touch share's career stage ties before
2016 (the CEO, 2026-11-28, sending W14's flag back for a fix; the rung stays shipped until this
runs).

Aging's next-season touch-share walk (`pcf.experts.aging`: the same rows, k, design, scaler and
weighted least squares; refit here for every target season T on rows with earlier targets only).
The shipped rungs: QB `plain+years+age`, TE `plain+years+mileage`. On 2016-2024 they beat plain
clearly; on 2010-2015 they tie (QB +0.26%, TE +0.07%; aging's `next_season.txt`).

The looks (fixed before the run, 2026-11-29):
1. **By season:** the shipped rung's gain over plain in every target season 2010-2024, to see
   whether the stage gain steps up in 2016 or grows slowly.
2. **An era term:** the shipped rung plus its stage columns (years, years squared, and age's at QB)
   times the season trend, (T - 2016) / 10, so the stage curve's weight may drift with the era.
   Walk-forward like the rest. Scored against plain and against the shipped rung on both windows.
3. **The stage curve fit on its own window:** for test targets, the shipped rung fit only on rows
   whose targets are 2016 or later (targets 2017-2024 forecast; the earlier window's fits already
   read only pre-2016 rows). Against the shipped rung fit on everything, on 2017-2024.
4. **The rotation measure:** the row asks for the team's two-TE rate and QB changes. Personnel
   (two-TE sets) exists only from 2016 in free data (FTN, participation), so it can't explain a
   pre-2016 difference. In its place, on both windows: how shared his team's position was in the
   input season (one less the top player's share of the position's touches), which play-by-play
   has every season; it measures rotation the same way in both eras. Added to the shipped rung,
   and the league's mean of it by season reported.

Discovery only. Gains are the share of the base's weighted squared error removed, players resampled
(1,000 draws, aging's `cluster_gain`). Per-season gains (W13) to `n2_stage_era_seasons.csv`. The
2025 vault is never read (targets stop at 2024).

Odds (the row's, written 2026-11-28 before any test; not changed here): 45% an era term explains it
(the stage gain is real in both windows once the era is in); 30% the earlier tie stands and QB and
TE fall back to plain; about +0.3% on the earlier seasons (80% -0.3% to +1.0%).

Pass rules (written before the run):
- **"An era term explains it" holds** if, at both QB and TE, the shipped rung with the era term
  beats plain with a 90% interval above 0 on 2010-2015 **and** on 2016-2024. Scored per position
  too.
- **"The earlier tie stands"** holds if no look (2, 3 or 4) makes the earlier window's gain over
  plain clear at QB or TE. Then the fix is "none found": the rung's W14 status is a tie, which W14
  as amended reports and doesn't block, so the rung stays shipped (the CEO's call stands) and
  "fall back to plain" is not done by this batch.
- **A fix** is a look that makes the earlier window clear at a position without making its test
  window clearly worse than the shipped rung (interval below 0). Its earlier-seasons gain is the
  size scored against +0.3% (80% -0.3% to +1.0%).

Run from pcf/ (PCF_DATA_DIR set): <venv python> projects/retro/batches/n2_stage_era.py > projects/retro/batches/n2_stage_era.txt
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.aging import common as K
from pcf.experts.aging import frame as F
from pcf.experts.aging import ladder as L

c = pl.col
EARLY = list(range(2010, 2016))
TEST = list(range(2016, 2025))
SHIPPED = {"QB": ("plain", "years", "age"), "TE": ("plain", "years", "mileage")}
OUT = Path(__file__).with_name("n2_stage_era_seasons.csv")


def rotation(seasons: pl.DataFrame) -> pl.DataFrame:
    """Per team-position-season: one less the top player's share of the position's touches."""
    s = seasons.filter(c("pos").is_in(["QB", "TE"]) & (c("t_num") > 0))
    t = s.group_by("team", "pos", "season").agg(rot=1 - c("t_num").max() / c("t_num").sum())
    return t


def stage_cols(spec: tuple[str, ...], A: np.ndarray) -> np.ndarray:
    idx = F.stage_columns(spec)
    return A[:, idx]


def designs(r: pl.DataFrame, spec: tuple[str, ...]) -> dict[str, np.ndarray]:
    base = F.design(r, spec)
    era = ((r["T"].to_numpy().astype(float) - 2016) / 10)[:, None]
    rot = r["rot"].fill_null(0.0).to_numpy()[:, None]
    return {
        "plain": F.design(r, ("plain",)),
        "shipped": base,
        "era": np.column_stack([base, stage_cols(spec, base) * era, era]),
        "rot": np.column_stack([base, rot]),
    }


def walk(inp: L.Inputs, pos: str, rot: pl.DataFrame) -> pl.DataFrame:
    R = inp.base["touch"].filter(c("pos") == pos).join(rot.filter(c("pos") == pos).drop("pos"), on=["team", "season"], how="left")
    spec = SHIPPED[pos]
    out = []
    for T in range(2007, K.LAST + 1):
        k = inp.k("touch", pos, T)
        if not np.isfinite(k):
            continue
        P = F.pulled(R, {pos: k})
        tr = P.filter((c("T") < T) & c("y").is_not_null())
        te = P.filter((c("T") == T) & c("y").is_not_null())
        if tr.height < 100 or te.height == 0:
            continue
        y, w = tr["y"].to_numpy(), tr["w"].to_numpy()
        A, B = designs(tr, spec), designs(te, spec)
        cols = {}
        for nm in A:
            sc = F.Scaler(A[nm])
            cols[f"f:{nm}"] = F.apply(F.wls(sc(A[nm]), y, w), sc(B[nm]))
        # 3: the shipped rung fit on its own window (rows with targets 2016 on), for T >= 2017
        own = tr.filter(c("T") >= 2016)
        if T >= 2017 and own.height >= 100:
            Ao, Bo = F.design(own, spec), F.design(te, spec)
            sc = F.Scaler(Ao)
            cols["f:own"] = F.apply(F.wls(sc(Ao), own["y"].to_numpy(), own["w"].to_numpy()), sc(Bo))
        else:
            cols["f:own"] = np.full(te.height, np.nan)
        out.append(te.with_columns(**{k_: pl.Series(v) for k_, v in cols.items()}))
    return pl.concat(out, how="diagonal_relaxed").with_columns(c("f:own").fill_nan(None))


def g(f: pl.DataFrame, new: str, old: str, Ts) -> tuple[float, float, float]:
    x = f.filter(c("T").is_in(list(Ts))).drop_nulls([new, old])
    return L.gain(x, new, old, seed=229)


def main() -> None:
    inp = L.Inputs()
    rot = rotation(inp.seasons)
    per = []
    res = {}
    print("I229: QB and TE touch share, next season: the career stage by era (aging's walk, refit here; players resampled)\n")
    for pos in ("QB", "TE"):
        f = walk(inp, pos, rot)
        spec = "+".join(SHIPPED[pos])
        print(f"### {pos} (shipped `{spec}`; {f.filter(c('T').is_in(EARLY)).height} rows 2010-2015, {f.filter(c('T').is_in(TEST)).height} rows 2016-2024)")
        r = {}
        for lab, Ts in (("2010-2015", EARLY), ("2016-2024", TEST)):
            r[("shipped", lab)] = g(f, "f:shipped", "f:plain", Ts)
            r[("era", lab)] = g(f, "f:era", "f:plain", Ts)
            r[("era_vs_shipped", lab)] = g(f, "f:era", "f:shipped", Ts)
            r[("rot", lab)] = g(f, "f:rot", "f:plain", Ts)
            r[("rot_vs_shipped", lab)] = g(f, "f:rot", "f:shipped", Ts)
            print(f"- {lab}: shipped vs plain {K.fmt(r[('shipped', lab)])}; with the era term vs plain {K.fmt(r[('era', lab)])} (vs shipped {K.fmt(r[('era_vs_shipped', lab)])}); with rotation vs plain {K.fmt(r[('rot', lab)])} (vs shipped {K.fmt(r[('rot_vs_shipped', lab)])})")
        r["own"] = g(f, "f:own", "f:shipped", range(2017, 2025))
        r["own_plain"] = g(f, "f:own", "f:plain", range(2017, 2025))
        print(f"- the stage curve fit on 2016-on rows only (targets 2017-2024): vs the shipped fit on everything {K.fmt(r['own'])}; vs plain {K.fmt(r['own_plain'])}")
        print("- shipped vs plain by target season: " + ", ".join(f"{T} {100 * v:+.1f}%" for T, v in L.per_season(f, "f:shipped", "f:plain").items()))
        for T, v in L.per_season(f, "f:shipped", "f:plain").items():
            e = L.per_season(f.filter(c("T") == T), "f:era", "f:plain").get(T, float("nan"))
            per.append({"pos": pos, "target": T, "window": "earlier" if T < 2016 else "test", "shipped_vs_plain": v, "era_vs_plain": e, "rows": f.filter(c("T") == T).height})
        rr = rot.filter(c("pos") == pos).group_by("season").agg(c("rot").mean()).sort("season")
        print(f"- rotation (one less the top player's share of the team's {pos} touches), league mean by input season: " + ", ".join(f"{s} {v:.2f}" for s, v in rr.filter(c("season").is_between(2008, 2023)).iter_rows()))
        res[pos] = r
        print()
    pl.DataFrame(per).write_csv(OUT)
    era_holds = all(K.clear(res[p][("era", "2010-2015")]) and K.clear(res[p][("era", "2016-2024")]) for p in ("QB", "TE"))
    any_early = {p: [lk for lk in ("era", "rot") if K.clear(res[p][(lk, "2010-2015")])] for p in ("QB", "TE")}
    print(f"== an era term explains it (clear over plain in both windows at QB and TE): {era_holds}")
    print(f"== a look that makes 2010-2015 clear over plain: QB {any_early['QB'] or 'none'}; TE {any_early['TE'] or 'none'} (the own-window fit can't score 2010-2015: those fits already read only pre-2016 rows)")


if __name__ == "__main__":
    main()
