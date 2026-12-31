"""Version 2.4 search (RULES_V2_4.md): four settings, targets box by box, a planted setting first.
Run: python search24.py    Writes search24.txt and search24.json."""

from __future__ import annotations

import json
from math import floor, sqrt
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

import gate
import search
from back import run_play
from world import draws

HERE = Path(__file__).parent
RANGES = dict(MISS_P=(0.0, 0.7), BEAT_RATE=(0.03, 0.20), LB_BEAT=(0.10, 0.80), TACKLE_P=(0.18, 0.60))
NOW = dict(MISS_P=0.0, BEAT_RATE=0.09, LB_BEAT=0.35, TACKLE_P=0.28)
COUNT, BEST, PLANT = 200, 15, 7
SCREEN, TRUTH, RERUN = 8600, 8602, 8603
REAL = dict(five6=40.0, five7=36.0, five8=31.0, stf6=14.5, stf7=16.7, stf8=20.0, cost67=0.26, cost78=0.26)
UNIT = dict(five6=8.0, five7=8.0, five8=8.0, stf6=5.0, stf7=5.0, stf8=5.0, cost67=0.5, cost78=0.5)


def evaluate(job: tuple) -> dict:
    setting, seed, n = job
    search.apply(setting)
    rows: dict = {6: [], 7: [], 8: []}
    short = []
    for i in range(3 * n):
        run, box = gate.mix(i)
        play, _ = run_play(run, box, draws(seed, i), "smart")
        y = floor(play.yards + 0.5)
        rows[box].append(y)
        if y <= 4 and play.end.startswith("tackle"):
            short.append(gate.GROUP[play.end.split(":")[1]])
    out = {f"five{b}": 100 * mean(y >= 5 for y in r) for b, r in rows.items()}
    out |= {f"stf{b}": 100 * mean(y <= 0 for y in r) for b, r in rows.items()}
    out |= {"cost67": mean(rows[6]) - mean(rows[7]), "cost78": mean(rows[7]) - mean(rows[8])}
    held = {f"mean{b}": mean(r) for b, r in rows.items()} | {g: 100 * short.count(g) / len(short) for g in gate.SHORT}
    return dict(fit=out, held=held)


def score(fit: dict, target: dict) -> float:
    return sqrt(mean(((fit[k] - target[k]) / UNIT[k]) ** 2 for k in target))


def misses(fit: dict) -> list:
    out = [f"5+ box {b}" for b in (6, 7, 8) if abs(fit[f"five{b}"] - REAL[f"five{b}"]) > 8]
    out += [f"stuffed box {b}" for b in (6, 7, 8) if abs(fit[f"stf{b}"] - REAL[f"stf{b}"]) > 5]
    return out + [f"cost {k[4]}-{k[5]}" for k in ("cost67", "cost78") if not 0 <= fit[k] <= 1]


def say(text: str) -> None:
    print(text, flush=True)
    with open(HERE / "search24.txt", "a", encoding="utf-8", newline="\n") as f:
        f.write(text + "\n")


def row(name: str, setting: dict, got: dict) -> str:
    f, h = got["fit"], got["held"]
    return (f"{name:9}" + "".join(f"{setting[k]:7.2f}" for k in RANGES) + f"{score(f, REAL):7.2f}"
            + "".join(f"{f[f'five{b}']:6.0f}" for b in (6, 7, 8)) + "".join(f"{f[f'stf{b}']:6.0f}" for b in (6, 7, 8))
            + f"{f['cost67']:7.2f}{f['cost78']:6.2f}" + "".join(f"{h[f'mean{b}']:6.2f}" for b in (6, 7, 8))
            + "".join(f"{h[g]:6.1f}" for g in gate.SHORT))


HEAD = (f"{'':9}" + "".join(f"{k[:6]:>7}" for k in RANGES) + f"{'score':>7}{'5+ 6':>6}{'7':>6}{'8':>6}{'stf6':>6}{'7':>6}{'8':>6}"
        f"{'c6-7':>7}{'c7-8':>6}{'mn6':>6}{'mn7':>6}{'mn8':>6}{'line':>6}{'LB':>6}{'CB':>6}{'S':>6}")


def main() -> None:
    (HERE / "search24.txt").unlink(missing_ok=True)
    g = np.random.default_rng(8700)
    sets = [NOW] + [{k: float(g.uniform(*r)) for k, r in RANGES.items()} for _ in range(COUNT - 1)]
    start = perf_counter()
    with Pool(4) as pool:
        screen = pool.map(evaluate, [(s, SCREEN, 300) for s in sets], chunksize=1)
        say(f"screen: {COUNT} settings, 300 plays a box, {(perf_counter() - start) / 60:.1f} min")

        def rerun(target: dict) -> dict:
            order = sorted(range(COUNT), key=lambda k: score(screen[k]["fit"], target))[:BEST]
            return dict(zip(order, pool.map(evaluate, [(sets[k], RERUN, 1000) for k in order], chunksize=1), strict=True))

        truth = pool.apply(evaluate, ((sets[PLANT], TRUTH, 1000),))["fit"]
        got = rerun(truth)
        best = min(score(v["fit"], truth) for v in got.values())
        kept = [k for k, v in got.items() if score(v["fit"], truth) <= best + 0.25]
        say(f"\nplant: setting {PLANT} {{{', '.join(f'{k} {v:.2f}' for k, v in sets[PLANT].items())}}}; "
            f"kept after the re-run: {PLANT in kept}; kept {len(kept)}; best score {best:.2f}"
            + (f", planted {score(got[PLANT]['fit'], truth):.2f}" if PLANT in got else ""))
        if PLANT not in kept:
            say("STOP: the search did not find the planted setting")
            return
        got = rerun(REAL)
        now = pool.apply(evaluate, ((NOW, RERUN, 1000),))
    order = sorted(got, key=lambda k: score(got[k]["fit"], REAL))
    passing = [k for k in order if not misses(got[k]["fit"])]
    say(f"\nreal targets, 1000 plays a box; {(perf_counter() - start) / 60:.1f} min in all")
    say("real: 5+ 40/36/31, stuffed 14.5/16.7/20.0, cost 0.26; short tackles line 58.9, LB 21.4, CB 8.0, S 11.1")
    say(HEAD)
    say(row("lab now", NOW, now))
    for k in order:
        say(row(f"set {k}", sets[k], got[k]))
    say(f"\nsettings that meet every bar: {passing or 'none'}")
    for k in order[:5]:
        say(f"  set {k} misses: {', '.join(misses(got[k]['fit'])) or 'nothing'}")
    every = list(screen) + list(got.values())
    both = [v for v in every if not {m for m in misses(v["fit"]) if m.endswith(("7", "8")) and not m.startswith("cost")}]
    say(f"screen or re-run results with 5+ and stuffed met in boxes 7 and 8 both: {len(both)} of {len(every)}"
        + (f"; their lowest box-6 5+ {min(v['fit']['five6'] for v in both):.0f}%" if both else ""))
    closest = {name: sum(name in misses(v["fit"]) for v in got.values()) for name in
               ("5+ box 6", "5+ box 7", "5+ box 8", "stuffed box 6", "stuffed box 7", "stuffed box 8", "cost 6-7", "cost 7-8")}
    say(f"of the {BEST} re-run, how many miss each: " + ", ".join(f"{k} {v}" for k, v in closest.items()))
    (HERE / "search24.json").write_text(json.dumps(dict(settings={k: sets[k] for k in order}, got=got, passing=passing)))


if __name__ == "__main__":
    main()
