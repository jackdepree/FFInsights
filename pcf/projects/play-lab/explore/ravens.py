"""Version 1.2 against the CEO's fresh sack times (../RULES_V3.md, "Scoring the fresh defenses").

``python ravens.py sim`` plays the committed final settings (kept3.json here); it opens no sack file.
``python ravens.py ravens`` then ``python ravens.py broncos`` open one defense each, once.
"""

from __future__ import annotations

import csv
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl
import sim3
from real import DATA, OUT
from search3 import target

HERE = Path(__file__).resolve().parent
TIMES = HERE.parent / "sack_times"
STORE = OUT / "ravsim3"
SIZES = (3, 4, 5, 6)
PLAYS, SEED = 10000, 33
Q = [0.1, 0.25, 0.5, 0.75, 0.9]
BOOT = 2000


def final() -> list[dict]:
    return json.loads((HERE / "kept3.json").read_text())


# ---- the lab's sacks ----
def one(job) -> None:
    i, knobs = job
    q = np.array(target()["throw_q"], np.float32)
    res = {}
    for n in SIZES:
        o = sim3.run(n, sim3.draws(PLAYS, SEED), q, knobs)
        res[str(n)] = np.sort(o["time"][o["sack"]])
    np.savez(STORE / f"{i}.npz", **res)


def sim_stage() -> None:
    STORE.mkdir(exist_ok=True)
    jobs = [(i, k) for i, k in enumerate(final()) if not (STORE / f"{i}.npz").exists()]
    print("settings to play", len(jobs), flush=True)
    with Pool(4) as pool:
        for done, _ in enumerate(pool.imap_unordered(one, jobs), 1):
            if done % 20 == 0:
                print("done", done, "of", len(jobs), flush=True)
    print("done", flush=True)


class Lab:
    """Each setting's sack times, sorted once so a new rush mix is quick to weigh."""

    def __init__(self) -> None:
        self.sets = []
        for i in range(len(final())):
            z = np.load(STORE / f"{i}.npz")
            t = np.concatenate([z[str(n)] for n in SIZES])
            size = np.concatenate([np.full(len(z[str(n)]), j) for j, n in enumerate(SIZES)])
            order = t.argsort()
            count = np.array([max(len(z[str(n)]), 1) for n in SIZES])
            self.sets.append((t[order], size[order], count))

    def weights(self, mix: np.ndarray, k: int) -> np.ndarray:
        t, size, count = self.sets[k]
        w = (mix / count)[size]
        return w / w.sum()

    def quantiles(self, mix: np.ndarray) -> np.ndarray:
        out = np.zeros((len(self.sets), len(Q)))
        for k, (t, _, _) in enumerate(self.sets):
            c = self.weights(mix, k).cumsum()
            out[k] = t[np.minimum(np.searchsorted(c, Q), len(t) - 1)]
        return out

    def plain(self, mix: np.ndarray) -> np.ndarray:
        """Per setting: mean, 10th, 90th, share under 2.5 s, share 4 s or more."""
        q = self.quantiles(mix)
        rows = []
        for k, (t, _, _) in enumerate(self.sets):
            w = self.weights(mix, k)
            rows.append([(w * t).sum(), q[k, 0], q[k, -1], w[t < 2.5].sum(), w[t >= 4].sum()])
        return np.array(rows)


# ---- the CEO's sacks ----
def rows_of(path: Path, keep) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if keep(r)]


def commanders() -> list[dict]:
    return rows_of(
        TIMES / "matched.csv",
        lambda r: r["game_id"].startswith("2024_")
        and r["row"] != "69"
        and r["passer_player_name"] != "S.Barkley"
        and float(r["seconds"]) > 1,
    )


def defense(name: str) -> list[dict]:
    if name == "ravens":
        return rows_of(TIMES / "matched_ravens_2023_SEALED.csv", lambda r: float(r["seconds"]) > 1)

    def den(r):  # filtered as it is read: nothing past Week 16 is kept
        season, week = r["game_id"].split("_")[:2]
        return (
            season == "2025" and r["defteam"] == "DEN" and int(week) <= 16
            and float(r["seconds"]) > 1
        )

    return rows_of(TIMES / "matched.csv", den)


def rushers(rows: list[dict], season: int) -> list:
    """Charted rushers on those plays; only the named games and this one column are read."""
    files = sorted((DATA / "raw/nflverse/participation" / f"season={season}").glob("*.parquet"))
    games = sorted({r["game_id"] for r in rows})
    p = (
        pl.scan_parquet(files)
        .filter(pl.col("nflverse_game_id").is_in(games))
        .select("nflverse_game_id", "play_id", "number_of_pass_rushers")
        .collect()
    )
    known = {(g, int(i)): n for g, i, n in p.iter_rows()}
    return [known.get((r["game_id"], int(float(r["play_id"])))) for r in rows]


def league_mix() -> np.ndarray:
    return np.array([target()["share"][str(n)] for n in SIZES])


def mix_of(sizes: np.ndarray) -> np.ndarray:
    return np.array([(sizes == n).sum() for n in SIZES], float)


def plain_numbers(y: np.ndarray) -> list[float]:
    return [y.mean(), *np.quantile(y, [0.1, 0.9]), (y < 2.5).mean(), (y >= 4).mean()]


def show(label: str, v) -> None:
    print(
        f"{label:11} mean {v[0]:.2f}s  10th {v[1]:.2f}  90th {v[2]:.2f}  "
        f"under 2.5s {100 * v[3]:.0f}%  4s or more {100 * v[4]:.0f}%"
    )


def score(name: str) -> None:
    rows = defense(name)
    season = dict(ravens=2023, broncos=2025)[name]
    y = np.array([float(r["seconds"]) for r in rows])
    n_rush = rushers(rows, season)
    missing = np.mean([n is None for n in n_rush])
    sizes = np.array([0 if n is None else min(max(n, 3), 6) for n in n_rush])
    league = missing > 0.1
    games = np.array([r["game_id"] for r in rows])
    ids = np.unique(games)
    by_game = [np.flatnonzero(games == g) for g in ids]

    lab = Lab()
    base = np.quantile([float(r["seconds"]) for r in commanders()], Q)
    mix = league_mix() if league else mix_of(sizes)
    goal = np.quantile(y, Q)
    lab_q = lab.quantiles(mix)
    gaps = np.abs(lab_q - goal).mean(1)
    sim_gap, plain_gap = float(np.median(gaps)), float(np.abs(base - goal).mean())

    g = np.random.default_rng(7)
    boot = np.zeros((BOOT, 2))
    for b in range(BOOT):
        take = np.concatenate([by_game[i] for i in g.integers(0, len(ids), len(ids))])
        q = np.quantile(y[take], Q)
        lq = lab_q if league else lab.quantiles(mix_of(sizes[take]))
        boot[b] = np.median(np.abs(lq - q).mean(1)), np.abs(base - q).mean()
    diff = boot[:, 0] - boot[:, 1]
    lo, hi = np.quantile(diff, [0.05, 0.95])

    print(f"{name}: {len(y)} sacks, {len(ids)} games; rushers missing {100 * missing:.0f}%; "
          f"mix 3/4/5/6 {np.round(mix / mix.sum(), 2).tolist()} ({'2024 league' if league else 'own'})")
    print("quantiles 10/25/50/75/90: real", goal.round(2).tolist(), "| plain", base.round(2).tolist(),
          "| lab (middle setting)", np.median(lab_q, 0).round(2).tolist())
    print(f"gap: lab {sim_gap:.3f}s (settings 10th-90th {np.quantile(gaps, 0.1):.3f}-"
          f"{np.quantile(gaps, 0.9):.3f}; 90% from games {np.quantile(boot[:, 0], 0.05):.3f}-"
          f"{np.quantile(boot[:, 0], 0.95):.3f}) | plain {plain_gap:.3f}s")
    print(f"lab minus plain {sim_gap - plain_gap:+.3f}s, 90% range {lo:+.3f} to {hi:+.3f}: "
          f"{'lab beats the plain rule' if hi < 0 else 'plain rule holds'}; settings closer than "
          f"plain {int((gaps < plain_gap).sum())}/{len(gaps)}")
    split = json.loads((HERE / "split3.json").read_text())
    on = (np.array(split) >= 0.65) & (np.array(split) <= 0.75)
    if on.any() and (~on).any():
        print(f"on the 65-75% unblocked split: {int(on.sum())} settings, gap {np.median(gaps[on]):.3f}s; "
              f"off it: {int((~on).sum())}, gap {np.median(gaps[~on]):.3f}s")
    show(name, plain_numbers(y))
    show("commanders", plain_numbers(np.array([float(r["seconds"]) for r in commanders()])))
    show("lab", np.median(lab.plain(mix), 0))
    (OUT / f"score3_{name}.json").write_text(json.dumps(dict(
        n=len(y), sim_gap=sim_gap, plain_gap=plain_gap, lo=float(lo), hi=float(hi))))


if __name__ == "__main__":
    if sys.argv[1] == "sim":
        sim_stage()
    else:
        score(sys.argv[1])
