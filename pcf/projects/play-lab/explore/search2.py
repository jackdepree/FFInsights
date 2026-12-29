"""Tune version 1.1: ``targets``, ``screen``, ``refine``, ``more``, ``keep`` (../RULES_V2.md). Ravens not read."""

from __future__ import annotations

import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import sim2
from real import DATA, OUT

HERE = Path(__file__).parent
TIMES = HERE.parent / "sack_times" / "matched.csv"  # the Commanders' sacks only are taken from it
N_SETTINGS = 6000
RANGES = dict(  # (low, high, on a log scale)
    lw=(0.01, 2.0, True),
    v0=(0.1, 4.5, False),
    R=(1.0, 3.0, False),
    lr=(0.3, 10.0, True),
    k=(0.2, 1.2, False),
    d=(0.1, 0.9, False),
    ps=(0.05, 1.0, False),
)
Q = [0.1, 0.5, 0.9]
SLACK = 2.6
KEEP_BAR = 2.0


def targets() -> None:
    m = pd.read_csv(TIMES)
    m = m[m.game_id.str.startswith("2024")]
    part = pd.concat(
        pd.read_parquet(f, columns=["nflverse_game_id", "play_id", "number_of_pass_rushers"])
        for f in (Path(DATA) / "raw/nflverse/participation/season=2024").glob("*.parquet")
    ).rename(columns={"nflverse_game_id": "game_id"})
    x = m.merge(part, on=["game_id", "play_id"], how="left", validate="one_to_one")
    x = x[(x.seconds > 1) & (x.passer_player_name != "S.Barkley")]
    y = x.seconds.to_numpy()
    mix = x.number_of_pass_rushers.clip(3, 6).value_counts(normalize=True)
    boot = np.random.default_rng(1).choice(y, (4000, len(y)))
    se = np.quantile(boot, Q, axis=1).std(1)
    old = json.loads((OUT / "tune.json").read_text())
    new = dict(
        old,
        times=np.quantile(y, Q).tolist(),
        times_tol=np.maximum(2 * se, 0.25).tolist(),
        times_n=len(y),
        mix={str(int(k)): float(v) for k, v in mix.items()},
    )
    (OUT / "tune2.json").write_text(json.dumps(new))
    print("Commanders sacks", len(y), "q10/50/90", np.round(new["times"], 2))
    print("error bars", np.round(new["times_tol"], 2), "rusher mix", new["mix"])


def target() -> dict:
    return json.loads((OUT / "tune2.json").read_text())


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
    dr = sim2.draws(n_plays, seed)
    m = len(block)
    big = {k: np.concatenate([v] * m) for k, v in dr.items()}
    knobs = {name: np.repeat(block[:, i], n_plays) for i, name in enumerate(RANGES)}
    out = {n: sim2.run(n, big, q, knobs) for n in sizes}
    rows = sim2.summary(out[4], (m, n_plays), t["scramble"])[:, :7]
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


def settings(n: int = N_SETTINGS, seed: int = 5) -> np.ndarray:
    u = np.random.default_rng(seed).random((n, len(RANGES)))
    cols = [
        lo * (hi / lo) ** u[:, i] if log else lo + (hi - lo) * u[:, i]
        for i, (lo, hi, log) in enumerate(RANGES.values())
    ]
    return np.stack(cols, 1)


def first_sets() -> np.ndarray:
    """The first round's settings, drawn with the first ranges."""
    wide, RANGES["R"] = RANGES["R"], (1.0, 3.0, False)
    out = settings()
    RANGES["R"] = wide
    return out


def near_best(sets: np.ndarray, rows: np.ndarray, n: int, seed: int, best: int = 150) -> np.ndarray:
    miss = misses(rows)
    score = miss[:, :7].max(1) + 0.3 * miss[:, 7:].max(1)  # screen times are noisy
    near = sets[np.argsort(score)[:best]]
    g = np.random.default_rng(seed)
    lo, hi, log = (np.array(x) for x in zip(*RANGES.values(), strict=True))
    z = np.where(log, np.log(near), near)
    lo_z, hi_z = np.where(log, np.log(lo), lo), np.where(log, np.log(hi), hi)
    new = z[g.integers(0, best, n)] + g.normal(0, 0.06, (n, len(lo))) * (hi_z - lo_z)
    new = np.clip(new, lo_z, hi_z)
    return np.where(log, np.exp(new), new)


def sweep(sets, n_plays, seed, per_block, sizes, tag) -> np.ndarray:
    """Blocks on four workers, each saved so a stopped run carries on."""
    store = OUT / f"parts2_{tag}"
    store.mkdir(exist_ok=True)
    blocks = [
        (sets[i : i + per_block], n_plays, seed, sizes) for i in range(0, len(sets), per_block)
    ]
    todo = [i for i in range(len(blocks)) if not (store / f"{i}.npy").exists()]
    with Pool(4) as pool:
        for i, rows in zip(todo, pool.imap(evaluate, [blocks[i] for i in todo]), strict=True):
            np.save(store / f"{i}.npy", rows)
    return np.concatenate([np.load(store / f"{i}.npy") for i in range(len(blocks))])


def report(rows: np.ndarray, sets: np.ndarray) -> None:
    miss = misses(rows)
    w = miss.max(1)
    print("tried", len(rows), "| all ten within 2 bars", int((w <= 2).sum()), "within 1",
          int((w <= 1).sum()), "| four-man seven within 2", int((miss[:, :7].max(1) <= 2).sum()),
          "| sack times within 2", int((miss[:, 7:].max(1) <= 2).sum()))
    i = w.argmin()
    print("closest worst miss", round(float(w[i]), 2), "knobs", sets[i].round(3).tolist())
    print("  its numbers", rows[i].round(3).tolist())
    print("  its misses", miss[i].round(1).tolist())


def main(stage: str) -> None:
    t0 = time.time()
    if stage == "targets":
        targets()
    elif stage == "screen":
        sets = settings()
        rows = sweep(sets, 1000, 11, 10, (4,), "screen")
        np.save(OUT / "screen2.npy", rows)
        report(rows, sets)
    elif stage == "refine":
        first = settings()
        sets = near_best(first, np.load(OUT / "screen2.npy"), N_SETTINGS, 6)
        rows = sweep(sets, 1000, 11, 10, (4,), "refine")
        np.save(OUT / "refine2.npy", rows)
        np.save(OUT / "refine2_sets.npy", sets)
        report(rows, sets)
    elif stage == "more":  # a third round, with the pressure radius allowed out to 4 yd
        RANGES["R"] = (1.0, 4.0, False)
        sets = np.concatenate([first_sets(), np.load(OUT / "refine2_sets.npy")])
        rows = np.concatenate([np.load(OUT / "screen2.npy"), np.load(OUT / "refine2.npy")])
        new = near_best(sets, rows, N_SETTINGS, 7)
        rows = sweep(new, 1000, 11, 10, (4,), "more")
        np.save(OUT / "more2.npy", rows)
        np.save(OUT / "more2_sets.npy", new)
        report(rows, new)
    else:
        sets = np.concatenate(
            [first_sets(), np.load(OUT / "refine2_sets.npy"), np.load(OUT / "more2_sets.npy")]
        )
        miss = misses(
            np.concatenate([np.load(OUT / f"{a}2.npy") for a in ("screen", "refine", "more")])
        )
        score = miss[:, :7].max(1) + 0.3 * miss[:, 7:].max(1)
        ids = np.flatnonzero(miss[:, :7].max(1) <= SLACK)
        ids = ids[np.argsort(score[ids])][:400]
        print("re-running", len(ids), "of", int((miss[:, :7].max(1) <= SLACK).sum()))
        if not len(ids):
            ids = np.argsort(score)[:100]
        rows = sweep(sets[ids], 10000, 12, 1, (4, 5, 6), "keep")
        report(rows, sets[ids])
        ok = misses(rows).max(1) <= KEEP_BAR
        np.save(OUT / "keep2_rows.npy", rows)
        np.save(OUT / "keep2_sets.npy", sets[ids])
        kept = [dict(zip(RANGES, s.tolist(), strict=True)) for s in sets[ids][ok]]
        (OUT / "kept2.json").write_text(json.dumps(kept))
        print("kept", len(kept))
    print("seconds", round(time.time() - t0))


if __name__ == "__main__":
    main(sys.argv[1])
