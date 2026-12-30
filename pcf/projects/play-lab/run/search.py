"""The settings search (RULES_SEARCH.md): screen, plant test, then the real targets. Run: python search.py
Writes search_screen.json, search_plant.json, search_kept.json and search.txt."""

from __future__ import annotations

import json
from math import floor, sqrt
from multiprocessing import Pool
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import numpy as np

import back as back_module
import gate
import world
from back import run_play
from world import LINEMEN, draws

HERE = Path(__file__).parent
RANGES = dict(BEAT_RATE=(0.03, 0.20), LB_BEAT=(0.10, 0.80), OFF_RATE=(0.3, 3.0), MIN_HOLD=(0.5, 1.4),
              PUSH=(0.4, 1.2), SPREAD=(0.3, 1.2), TACKLE_P=(0.18, 0.60), LUNGE_P=(0.15, 0.60),
              FALL=(0.2, 1.2), NOISE=(0.10, 1.00), REACT=(0.10, 0.50), WAIT=(0.10, 0.60))
NOW = {k: getattr(back_module if k == "NOISE" else world, k) for k in RANGES}
COUNT, SCREEN_SEED, TRUTH_SEED, RERUN_SEED, PLANT = 300, 8501, 8502, 8503, 7
REAL = dict(stuffed6=14.5, stuffed7=16.7, stuffed8=20.0, med6=4, med7=3, med8=3, five=37.0)
UNIT = dict(stuffed6=2.5, stuffed7=2.5, stuffed8=2.5, med6=1, med7=1, med8=1, five=3.0)
WEIGHT = {6: 0.45, 7: 0.40, 8: 0.15}
NEAR, MOST = 0.25, 30


def apply(setting: dict) -> None:
    for name, value in gate.ON.items():
        setattr(world, name, value)
    for name, value in setting.items():
        setattr(back_module if name == "NOISE" else world, name, value)


def settings() -> list:
    g = np.random.default_rng(8500)
    return [NOW] + [{k: float(g.uniform(*r)) for k, r in RANGES.items()} for _ in range(COUNT - 1)]


def evaluate(job: tuple) -> dict:
    """One setting on ``n`` plays a box. The same seed gives every setting the same luck."""
    setting, seed, n = job
    apply(setting)
    rows: dict = {6: [], 7: [], 8: []}
    short = []
    depth: dict = {1.0: [], 2.0: []}

    def watch(play, _):
        if play.t in depth and not play.end:
            depth[play.t].append(mean(play.men[k].y for k in LINEMEN))

    for i in range(3 * n):
        run, box = gate.mix(i)
        play, _ = run_play(run, box, draws(seed, i), "smart", watch)
        y = floor(play.yards + 0.5)
        rows[box].append(y)
        if y <= 4 and play.end.startswith("tackle"):
            short.append(gate.GROUP[play.end.split(":")[1]])
    out = {f"stuffed{b}": 100 * mean(y <= 0 for y in r) for b, r in rows.items()}
    out |= {f"med{b}": median(r) for b, r in rows.items()}
    out["five"] = 100 * sum(WEIGHT[b] * mean(y >= 5 for y in r) for b, r in rows.items())
    held = {f"mean{b}": mean(r) for b, r in rows.items()}
    held |= {g: 100 * short.count(g) / len(short) for g in gate.SHORT}
    moves = dict(g1=mean(depth[1.0]), g2=mean(depth[2.0]))
    return dict(fit=out, held=held, moves=moves)


def score(fit: dict, target: dict) -> float:
    return sqrt(mean(((fit[k] - target[k]) / UNIT[k]) ** 2 for k in target))


def rerun(pool, sets: list, order: list, n: int, target: dict) -> tuple[dict, list]:
    got = dict(zip(order, pool.map(evaluate, [(sets[k], RERUN_SEED, n) for k in order], chunksize=1), strict=True))
    scores = {k: score(v["fit"], target) for k, v in got.items()}
    best = min(scores.values())
    kept = sorted((k for k in scores if scores[k] <= best + NEAR), key=scores.__getitem__)[:MOST]
    for k in got:
        got[k]["score"] = scores[k]
    return got, kept


def say(text: str) -> None:
    print(text, flush=True)
    with open(HERE / "search.txt", "a", encoding="utf-8", newline="\n") as f:
        f.write(text + "\n")


def spread_of(sets: list, kept: list) -> str:
    lines = [f"  {'setting':10} {'lab now':>8} {'kept median':>12} {'kept low':>9} {'kept high':>10} {'range used':>11}"]
    for k, (lo, hi) in RANGES.items():
        v = [sets[j][k] for j in kept]
        lines.append(f"  {k:10} {NOW[k]:8.2f} {median(v):12.2f} {min(v):9.2f} {max(v):10.2f} {(max(v) - min(v)) / (hi - lo):11.0%}")
    return "\n".join(lines)


def main() -> None:
    (HERE / "search.txt").unlink(missing_ok=True)
    sets, start = settings(), perf_counter()
    with Pool(4) as pool:
        screen = pool.map(evaluate, [(s, SCREEN_SEED, 200) for s in sets], chunksize=1)
        (HERE / "search_screen.json").write_text(json.dumps([dict(setting=s, **r) for s, r in zip(sets, screen, strict=True)]))
        say(f"screen: {COUNT} settings, 200 plays a box, seed {SCREEN_SEED}, {(perf_counter() - start) / 60:.1f} min")

        truth = pool.apply(evaluate, ((sets[PLANT], TRUTH_SEED, 1000),))["fit"]
        order = sorted(range(COUNT), key=lambda k: score(screen[k]["fit"], truth))[:30]
        got, kept = rerun(pool, sets, order, 700, truth)
        (HERE / "search_plant.json").write_text(json.dumps(dict(truth=truth, got=got, kept=kept)))
        say(f"\nplant test: setting {PLANT} is the pretend truth")
        say(f"  in the screen's best 30: {PLANT in order}; kept after the re-run: {PLANT in kept}; "
            f"kept {len(kept)}; best score {min(v['score'] for v in got.values()):.2f}"
            + (f", the planted setting's {got[PLANT]['score']:.2f}" if PLANT in got else ""))
        say(spread_of(sets, kept).replace("lab now", "lab now") + "\n  planted: "
            + ", ".join(f"{k} {sets[PLANT][k]:.2f}" for k in RANGES))
        if PLANT not in kept:
            say("\nSTOP: the search did not find the planted setting")
            return

        order = sorted(range(COUNT), key=lambda k: score(screen[k]["fit"], REAL))[:40]
        if 0 not in order:
            order.append(0)
        got, kept = rerun(pool, sets, order, 1000, REAL)
        (HERE / "search_kept.json").write_text(json.dumps(dict(got=got, kept=kept, settings={k: sets[k] for k in kept})))
    best, now = min(v["score"] for v in got.values()), got[0]["score"]
    say(f"\nreal targets: best score {best:.2f}, lab now {now:.2f}, kept {len(kept)} (the lab now is "
        f"{'' if 0 in kept else 'not '}among them); {(perf_counter() - start) / 60:.1f} min in all")
    if best > now - 0.10:
        say("STOP: nothing beats the lab now by 0.10")
    show = [("lab now", got[0]), *((f"set {k}", got[k]) for k in kept)]
    say(f"\n{'':9}{'score':>6}{'stf6':>7}{'stf7':>7}{'stf8':>7}{'md6':>4}{'md7':>4}{'md8':>4}{'5+':>6}{'G1':>6}{'G2':>6}")
    for name, v in show:
        f = v["fit"]
        say(f"{name:9}{v['score']:6.2f}{f['stuffed6']:7.1f}{f['stuffed7']:7.1f}{f['stuffed8']:7.1f}{f['med6']:4.0f}"
            f"{f['med7']:4.0f}{f['med8']:4.0f}{f['five']:6.1f}{v['moves']['g1']:6.2f}{v['moves']['g2']:6.2f}")
    say(f"\nheld out (real: linemen 58.9, inside LB 21.4, corner 8.0, safety 11.1; slope about -0.30 yd a man)")
    say(f"{'':9}{'line':>7}{'LB':>7}{'CB':>7}{'S':>7}{'mean6':>7}{'mean7':>7}{'mean8':>7}{'slope':>7}")
    for name, v in show:
        h = v["held"]
        say(f"{name:9}{h['linemen']:7.1f}{h['inside LB']:7.1f}{h['corner']:7.1f}{h['safety']:7.1f}{h['mean6']:7.2f}"
            f"{h['mean7']:7.2f}{h['mean8']:7.2f}{(h['mean8'] - h['mean6']) / 2:7.2f}")
    say("\nhow far the kept settings pin each guess down")
    say(spread_of(sets, kept))


if __name__ == "__main__":
    main()
