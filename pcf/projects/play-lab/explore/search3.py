"""Version 1.2 targets and tuning (../RULES_V3.md): ``targets``, ``screen``, ``refine``, ``more``, ``keep``."""

from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool

import numpy as np
import polars as pl
import real
import sim3
from real import OUT


def four_man(seasons_frames: dict) -> dict:
    main = pl.concat([seasons_frames[s] for s in real.MAIN])
    a = real.arrays(main)
    w = np.ones(main.height)
    t = real.numbers(a, w)[:7]
    se = real.boot(a, main["game_id"].to_numpy(), w)[:, :7].std(0)
    by = {
        s: real.numbers(real.arrays(d), np.ones(d.height))[:7] for s, d in seasons_frames.items()
    }
    floor = np.array([0.015, 0.007] + [0.04] * 5)
    tol = np.maximum.reduce([2 * se, np.abs(by[2023] - by[2024]), floor])
    run = ~a["sack"].astype(bool) & ~main["throw"].to_numpy()
    hot = a["pressure"].astype(bool) & ~a["sack"].astype(bool)
    return dict(
        n=main.height,
        target=t.tolist(),
        tol=tol.tolist(),
        scramble=[float(run[hot].mean()), float(run[~a["pressure"].astype(bool)].mean())],
        throw_q=real.clock(main).tolist(),
    )


def targets() -> None:
    every = {s: real.dropbacks(s) for s in real.MAIN}
    behind = pl.col("throw") & (pl.col("air") < 0).fill_null(False)
    versions = dict(
        all_throws={s: d.filter(pl.col("rushers") == 4) for s, d in every.items()},
        no_screens={s: d.filter((pl.col("rushers") == 4) & ~behind) for s, d in every.items()},
    )
    res = {k: four_man(v) for k, v in versions.items()}
    for k, v in res.items():
        print(f"{k:11} n {v['n']}  " + " ".join(f"{100 * x:.1f}" for x in v["target"]),
              "| bars", np.round(100 * np.array(v["tol"]), 1).tolist())
    one = json.loads((OUT / "tune2.json").read_text())
    main = pl.concat(list(every.values())).filter(pl.col("rushers").is_between(3, 6))
    share = {str(n): float((main["rushers"] == n).mean()) for n in (3, 4, 5, 6)}
    new = dict(res["no_screens"], **{k: one[k] for k in ("times", "times_tol", "times_n", "mix")})
    new.update(share=share, other=res["all_throws"])
    (OUT / "tune3.json").write_text(json.dumps(new))
    print("league rush mix", {k: round(v, 3) for k, v in share.items()})


def target() -> dict:
    return json.loads((OUT / "tune3.json").read_text())


# ---- tuning: ``screen``, ``refine``, ``more``, ``keep`` ----
RANGES = dict(  # (low, high, on a log scale)
    lw=(0.01, 2.0, True),
    v0=(0.1, 4.5, False),
    R=(1.0, 4.0, False),
    lr=(0.3, 10.0, True),
    k=(0.2, 1.2, False),
    d=(0.1, 0.9, False),
    ps=(0.05, 1.0, False),
    bust=(0.0, 0.4, False),
    snap=(0.0, 0.5, False),
)
Q = [0.1, 0.5, 0.9]
N_SETTINGS = 8000
SLACK = 2.6
KEEP_BAR = 2.0
QUICK = 0.02  # pressure on throws under 2.0 s must be above this


def weighted_quantiles(times: list, weights: list) -> np.ndarray:
    v, w = np.concatenate(times), np.concatenate(weights)
    if not len(v):
        return np.full(len(Q), 99.0)
    order = v.argsort()
    c = w[order].cumsum() / w.sum()
    return v[order][np.minimum(np.searchsorted(c, Q), len(v) - 1)]


def evaluate(args) -> np.ndarray:
    """Per setting: the seven four-man numbers, then sack-time 10th, 50th, 90th."""
    block, n_plays, seed, sizes = args
    t = target()
    q = np.array(t["throw_q"], np.float32)
    dr = sim3.draws(n_plays, seed)
    m = len(block)
    big = {k: np.concatenate([v] * m) for k, v in dr.items()}
    knobs = {name: np.repeat(block[:, i], n_plays) for i, name in enumerate(RANGES)}
    out = {n: sim3.run(n, big, q, knobs) for n in sizes}
    rows = sim3.summary(out[4], (m, n_plays), t["scramble"])[:, :7]
    times = []
    for i in range(m):
        vs, ws = [], []
        for n in sizes:
            part = slice(i * n_plays, (i + 1) * n_plays)
            v = out[n]["time"][part][out[n]["sack"][part]]
            share = t["mix"].get(str(n), 0) if len(sizes) > 1 else 1.0
            vs.append(v)
            ws.append(np.full(len(v), share / max(len(v), 1)))
        times.append(weighted_quantiles(vs, ws))
    return np.concatenate([rows, np.array(times)], 1)


def misses(rows: np.ndarray) -> np.ndarray:
    """Each of the ten numbers' gap from its target, in error bars."""
    t = target()
    goal = np.array(t["target"] + t["times"])
    tol = np.array(t["tol"] + t["times_tol"])
    return np.abs(rows - goal) / tol


def score(rows: np.ndarray) -> np.ndarray:
    miss = misses(rows)
    return miss[:, :7].max(1) + 0.3 * miss[:, 7:].max(1) + 5 * (rows[:, 2] <= QUICK)


def settings(n: int = N_SETTINGS, seed: int = 15) -> np.ndarray:
    u = np.random.default_rng(seed).random((n, len(RANGES)))
    cols = [
        lo * (hi / lo) ** u[:, i] if log else lo + (hi - lo) * u[:, i]
        for i, (lo, hi, log) in enumerate(RANGES.values())
    ]
    return np.stack(cols, 1)


def near_best(sets, rows, n: int, seed: int, width: float, best: int = 150) -> np.ndarray:
    near = sets[np.argsort(score(rows))[:best]]
    g = np.random.default_rng(seed)
    lo, hi, log = (np.array(x) for x in zip(*RANGES.values(), strict=True))
    z = np.where(log, np.log(np.maximum(near, 1e-6)), near)
    lo_z = np.where(log, np.log(np.maximum(lo, 1e-6)), lo)
    hi_z = np.where(log, np.log(np.maximum(hi, 1e-6)), hi)
    new = z[g.integers(0, best, n)] + g.normal(0, width, (n, len(lo))) * (hi_z - lo_z)
    new = np.clip(new, lo_z, hi_z)
    return np.where(log, np.exp(new), new)


def sweep(sets, n_plays, seed, per_block, sizes, tag) -> np.ndarray:
    """Blocks on four workers, each saved so a stopped run carries on."""
    store = OUT / f"parts3_{tag}"
    store.mkdir(exist_ok=True)
    blocks = [
        (sets[i : i + per_block], n_plays, seed, sizes) for i in range(0, len(sets), per_block)
    ]
    todo = [i for i in range(len(blocks)) if not (store / f"{i}.npy").exists()]
    print(tag, "parts to run", len(todo), "of", len(blocks), flush=True)
    t0 = time.time()
    with Pool(4) as pool:
        for done, (i, rows) in enumerate(
            zip(todo, pool.imap(evaluate, [blocks[i] for i in todo]), strict=True), 1
        ):
            np.save(store / f"{i}.npy", rows)
            if done % max(1, len(todo) // 16) == 0:
                print(tag, "done", done, "of", len(todo), f"{time.time() - t0:.0f}s", flush=True)
    return np.concatenate([np.load(store / f"{i}.npy") for i in range(len(blocks))])


def report(rows: np.ndarray, sets: np.ndarray) -> None:
    miss = misses(rows)
    quick = rows[:, 2] > QUICK
    w = np.where(quick, miss.max(1), np.inf)
    print(
        "tried", len(rows), "| fit (ten within 2 bars and quick above 2%)", int((w <= 2).sum()),
        "| ten within 2 bars, any quick", int((miss.max(1) <= 2).sum()),
        "| seven within 2", int((miss[:, :7].max(1) <= 2).sum()),
        "| quick above 2%", int(quick.sum()),
    )
    i = w.argmin()
    print("closest with quick pressure: worst miss", round(float(w[i]), 2))
    print("  knobs", dict(zip(RANGES, sets[i].round(3).tolist(), strict=True)))
    print("  numbers", rows[i].round(3).tolist())
    print("  misses", miss[i].round(1).tolist(), flush=True)


ROUNDS = dict(screen=None, refine=(16, 0.08), more=(17, 0.04))


def done_so_far(upto: str):
    """Settings and rows of the rounds before ``upto``."""
    names = list(ROUNDS)[: list(ROUNDS).index(upto)] if upto in ROUNDS else list(ROUNDS)
    sets = [np.load(OUT / f"{a}3_sets.npy") for a in names]
    rows = [np.load(OUT / f"{a}3.npy") for a in names]
    return np.concatenate(sets), np.concatenate(rows)


def search(stage: str) -> None:
    t0 = time.time()
    if stage in ROUNDS:
        if stage == "screen":
            sets = settings()
        else:
            seed, width = ROUNDS[stage]
            sets = near_best(*done_so_far(stage), N_SETTINGS, seed, width)
        rows = sweep(sets, 1000, 11, 10, (4,), stage)
        np.save(OUT / f"{stage}3_sets.npy", sets)
        np.save(OUT / f"{stage}3.npy", rows)
        report(rows, sets)
    else:
        sets, rows = done_so_far("keep")
        ok = (misses(rows)[:, :7].max(1) <= SLACK) & (rows[:, 2] > QUICK)
        ids = np.flatnonzero(ok)
        ids = ids[np.argsort(score(rows)[ids])][:400]
        print("re-running", len(ids), "of", int(ok.sum()), flush=True)
        if not len(ids):
            ids = np.argsort(score(rows))[:100]
        fine = sweep(sets[ids], 10000, 12, 1, (4, 5, 6), "keep")
        report(fine, sets[ids])
        fit = (misses(fine).max(1) <= KEEP_BAR) & (fine[:, 2] > QUICK)
        np.save(OUT / "keep3_rows.npy", fine)
        np.save(OUT / "keep3_sets.npy", sets[ids])
        kept = [dict(zip(RANGES, s.tolist(), strict=True)) for s in sets[ids][fit]]
        (OUT / "kept3.json").write_text(json.dumps(kept))
        print("kept", len(kept))
    print(stage, "seconds", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "targets":
        targets()
    else:
        search(sys.argv[1])
