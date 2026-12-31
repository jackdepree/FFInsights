"""Freeze the kept settings, forecast 3, 5 and 6 rushers, and run the true-cause demo.

``freeze`` (before real.py test) -> ``forecast`` -> ``demo``.
"""

from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import sim
from real import OUT
from search import RANGES

KEPT = Path(__file__).with_name("kept.json")
PLAYS = 10000
MAX_SETTINGS = 120  # an even random draw of the kept settings, to keep the runs short
SEED = 21
NAMES = ["pressure", "sack", "<2.0", "2.0-2.5", "2.5-3.0", "3.0-4.0", "4.0+"]
FLOOR = np.array([0.03, 0.01] + [0.06] * 5)


def freeze() -> None:
    kept = json.loads((OUT / "kept.json").read_text())
    rows = np.load(OUT / "kept_rows.npy")
    KEPT.write_text(
        json.dumps(
            dict(
                settings=[{k: round(v, 4) for k, v in s.items()} for s in kept],
                four_man=np.round(rows, 4).tolist(),
            ),
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    print("frozen", len(kept))


def kept_settings() -> list[dict]:
    return json.loads(KEPT.read_text())["settings"]


def sample() -> list[dict]:
    kept = kept_settings()
    if len(kept) <= MAX_SETTINGS:
        return kept
    ids = np.random.default_rng(9).choice(len(kept), MAX_SETTINGS, replace=False)
    return [kept[i] for i in sorted(ids)]


def middle_setting() -> dict:
    """The kept setting nearest the middle of all kept settings, knob by knob."""
    kept = kept_settings()
    a = np.array([[s[k] for k in RANGES] for s in kept])
    z = np.where([r[2] for r in RANGES.values()], np.log(a), a)
    z = (z - np.median(z, 0)) / (z.std(0) + 1e-9)
    return kept[int((z**2).sum(1).argmin())]


def throws() -> np.ndarray:
    return np.array(json.loads((OUT / "tune.json").read_text())["throw_q"], np.float32)


def one_setting(args):
    knobs, own_q = args
    dr = sim.draws(PLAYS, SEED)
    q = throws()
    sc = json.loads((OUT / "tune.json").read_text())["scramble"]
    main = [sim.summary(sim.run(n, dr, q, knobs), scramble=sc)[0, :7] for n in (3, 4, 5, 6)]
    own = [
        sim.summary(
            sim.run(n, dr, np.array(own_q[str(n)], np.float32), knobs), scramble=sc
        )[0, :7]
        for n in (3, 4, 5, 6)
    ]
    return np.array([main, own])


def plain(n: int) -> dict:
    four = np.array(json.loads((OUT / "tune.json").read_text())["target"])
    return {
        "same as four": four,
        "line in rushers": np.minimum(four * n / 4, 1),
        "independent rushers": 1 - (1 - four) ** (n / 4),
    }


def gaps(pred: dict, real: dict, weights: dict) -> np.ndarray:
    """Mean gap over 3, 5, 6 rushers: pressure rate, sack rate, curve (bins weighted by throws)."""
    out = []
    for i in (0, 1):
        out.append(np.mean([abs(pred[n][i] - real[n][i]) for n in (3, 5, 6)]))
    out.append(
        np.mean(
            [np.average(np.abs(pred[n][2:7] - real[n][2:7]), weights=weights[n]) for n in (3, 5, 6)]
        )
    )
    return np.array(out)


def forecast() -> None:
    test = json.loads((OUT / "test.json").read_text())
    own_q = {n: test[n]["throw_q"] for n in test}
    sets = sample()
    with Pool(4) as pool:
        res = np.array(pool.map(one_setting, [(s, own_q) for s in sets], chunksize=1))
    np.save(OUT / "forecast.npy", res)  # settings, clock, rush size, number
    sizes = (3, 4, 5, 6)
    real = {n: np.array(test[str(n)]["real"]) for n in sizes}
    boot = {n: np.array(test[str(n)]["boot"]) for n in sizes}
    weights = {n: real[n][7:] for n in sizes}
    mid = np.median(res, 0)
    report = dict(settings=len(sets), numbers={})
    print("settings", len(sets))
    for i, n in enumerate(sizes):
        err = np.maximum(2 * boot[n][:, :7].std(0), FLOOR)
        report["numbers"][n] = dict(
            n=test[str(n)]["n"],
            real=real[n][:7].tolist(),
            raw=test[str(n)]["raw"][:7],
            err=err.tolist(),
            sim=mid[0, i].tolist(),
            sim_own_clock=mid[1, i].tolist(),
            lo=np.quantile(res[:, 0, i], 0.1, 0).tolist(),
            hi=np.quantile(res[:, 0, i], 0.9, 0).tolist(),
            line=plain(n)["line in rushers"].tolist(),
            same=plain(n)["same as four"].tolist(),
        )
        print(f"\n{n} rushers (n={test[str(n)]['n']})")
        for j, nm in enumerate(NAMES):
            d = report["numbers"][n]
            ok = "pass" if abs(d["sim"][j] - d["real"][j]) <= err[j] else "MISS"
            print(
                f"  {nm:8} real {100 * d['real'][j]:5.1f} ±{100 * err[j]:4.1f} raw "
                f"{100 * d['raw'][j]:5.1f} | sim {100 * d['sim'][j]:5.1f} "
                f"({100 * d['lo'][j]:.0f}-{100 * d['hi'][j]:.0f}) own clock "
                f"{100 * d['sim_own_clock'][j]:5.1f} | line {100 * d['line'][j]:5.1f} same "
                f"{100 * d['same'][j]:5.1f} {ok}"
            )
    preds = {
        "sim": {n: mid[0, i] for i, n in enumerate(sizes)},
        "sim, own throw clock (does not decide)": {n: mid[1, i] for i, n in enumerate(sizes)},
    }
    for name in plain(3):
        preds[name] = {n: plain(n)[name] for n in sizes}
    reps = len(boot[3])
    boot_gaps = {
        name: np.array(
            [gaps(p, {n: boot[n][b] for n in sizes}, weights) for b in range(reps)]
        )
        for name, p in preds.items()
    }
    report["gaps"] = {}
    print("\naverage gap over 3/5/6, points: pressure, sack, curve")
    for name, p in preds.items():
        g = gaps(p, real, weights)
        diff = boot_gaps["sim"] - boot_gaps[name]
        rng = np.quantile(diff, [0.1, 0.9], 0)
        report["gaps"][name] = dict(gap=g.tolist(), sim_minus=rng.tolist())
        print(
            f"  {name:40} {np.round(100 * g, 1)}  sim minus it, 80%: "
            f"{np.round(100 * rng[0], 1)} to {np.round(100 * rng[1], 1)}"
        )
    (OUT / "forecast.json").write_text(json.dumps(report))


def one_demo(knobs):
    dr = sim.draws(PLAYS, SEED + 1)
    q = throws()
    worse = np.zeros((6, 2))
    worse[0] = -1  # LT: one step worse feet and strength
    res = []
    for kw in ({}, {"block_add": worse}, {"hold_add": 0.3}):
        o = sim.run(4, dr, q, knobs, **kw)
        res.append([100 * o["pressure"].mean(), 100 * o["sack"].mean()])
    return res


def demo() -> None:
    sets = kept_settings()
    with Pool(4) as pool:
        res = np.array(pool.map(one_demo, sets, chunksize=1))  # setting, case, pressure/sack
    np.save(OUT / "demo.npy", res)
    tackle, hold = res[:, 1] - res[:, 0], res[:, 2] - res[:, 0]
    out = dict(settings=len(sets))
    for name, d in (("left tackle one step worse", tackle), ("QB holds 0.3 s longer", hold)):
        q = np.quantile(d, [0, 0.1, 0.5, 0.9, 1], 0)
        out[name] = q.tolist()
        print(f"{name}: pressures per 100 {q[:, 0].round(1)}, sacks per 100 {q[:, 1].round(1)}")
    out["tackle_over_hold_share"] = (tackle > hold).mean(0).tolist()
    out["tackle_spread"] = (tackle.max(0) / np.maximum(tackle.min(0), 1e-9)).tolist()
    print("tackle costs more than hold, share of settings (pressure, sack)", (tackle > hold).mean(0))
    print("largest over smallest tackle cost", out["tackle_spread"])
    ratio = tackle / np.maximum(hold, 1e-9)
    a = np.array([[s[k] for k in RANGES] for s in sets])
    print("rank correlation of each knob with tackle cost and hold cost (pressure):")
    rank = lambda x: np.argsort(np.argsort(x))  # noqa: E731
    for i, k in enumerate(RANGES):
        print(
            f"  {k:3} tackle {np.corrcoef(rank(a[:, i]), rank(tackle[:, 0]))[0, 1]:+.2f} "
            f"hold {np.corrcoef(rank(a[:, i]), rank(hold[:, 0]))[0, 1]:+.2f}"
        )
    out["tackle_over_hold_q"] = np.quantile(ratio, [0.1, 0.5, 0.9], 0).tolist()
    (OUT / "demo.json").write_text(json.dumps(out))


if __name__ == "__main__":
    {"freeze": freeze, "forecast": forecast, "demo": demo}[sys.argv[1]]()
