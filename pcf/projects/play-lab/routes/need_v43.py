"""Fit how much clearance 4.3's quarterback wants per yard of depth, to the same real depth mix as
4.2, then the pass spread once, then the clearance again (RULES_V43.md). ``python need_v43.py``.

No catch rate is computed or printed."""

from __future__ import annotations

import json
from pathlib import Path

import fit_v41
import full
import numpy as np
from need_v42 import BANDS, N

HERE = Path(__file__).parent
RUN = full.V43


def lab_shares(data: dict, g: float, dr: dict) -> np.ndarray:
    d = dict(data, need43=g)
    out = 0
    for man, w in ((True, data["man_share"]), (False, 1 - data["man_share"])):
        o = full.play(dr, man, d, sw=RUN, far=np.inf)
        a = o["air"][~o["away"]]
        out = out + w * np.array([((a >= lo) & (a < hi)).mean() for lo, hi in zip(BANDS[:-1], BANDS[1:], strict=True)])
    return out


def fit_g(data: dict, real: list[float], dr: dict) -> float:
    cost = lambda g: float(((lab_shares(data, g, dr) - real) ** 2).sum())  # noqa: E731
    tried = {g: cost(g) for g in (-0.4, -0.3, -0.2, -0.1, -0.05, 0.0, 0.05, 0.15)}
    for step in (0.025, 0.012):
        best = min(tried, key=tried.get)
        for g in (round(best - step, 4), round(best + step, 4)):
            tried[g] = cost(g)
    return min(tried, key=tried.get)


def fit_miss(data: dict, g: float, dr: dict) -> dict:
    bands = json.loads((HERE / "real_v41.json").read_text())["bands"]
    real = np.array([b["untouched"] for b in bands])
    weight = np.array([b["n"] for b in bands], float)
    seen: dict = {}

    def at(a, b):
        key = (round(a, 3), round(b, 4))
        if key not in seen:
            d = dict(data, need43=g, miss43=dict(a=key[0], b=key[1]))
            got = np.array([v for v, _ in fit_v41.lab(d, *key, dr, sw=RUN)])
            ok = np.isfinite(got)
            seen[key] = float(np.average((got[ok] - real[ok]) ** 2, weights=weight[ok]))
        return seen[key], *key

    best = at(data["miss42"]["a"], data["miss42"]["b"])
    for step_a, step_b in ((0.15, 0.015), (0.07, 0.007)):
        while True:
            _, a0, b0 = best
            new = min(at(a0 + i * step_a, max(b0 + j * step_b, 0)) for i in (-1, 0, 1) for j in (-1, 0, 1))
            if new[0] >= best[0]:
                break
            best = new
    return dict(a=best[1], b=best[2])


def main() -> None:
    data = full.inputs()
    data.pop("miss43", None)
    real = json.loads((HERE / "need_v42.json").read_text())["real"]
    dr = full.draws(N, 403)
    g = fit_g(data, real, dr)
    print(f"first clearance per yard of depth {g:.3f}", flush=True)
    miss = fit_miss(data, g, dr)
    print(f"spread {miss['a']:.2f} + {miss['b']:.4f} x depth", flush=True)
    g = fit_g(dict(data, miss43=miss), real, dr)
    print(f"clearance per yard of depth {g:.3f}")
    (HERE / "need_v43.json").write_text(json.dumps(dict(g=g, miss=miss)), newline="\n")
    print("depth band (yd)   real   lab")
    for lo, hi, r, v in zip(BANDS[:-1], BANDS[1:], real, lab_shares(dict(data, miss43=miss), g, dr), strict=True):
        print(f"  {lo:4} to {hi:3}   {100 * r:5.1f}  {100 * v:5.1f}")


if __name__ == "__main__":
    main()
