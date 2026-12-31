"""Version 2.5 search (RULES_V2_5.md): width and miss chance together, bars box by box. The lab's last building round.
Run: python search25.py    Writes search25.txt and search25.json."""

from __future__ import annotations

import json
from multiprocessing import Pool
from pathlib import Path
from time import perf_counter

import numpy as np

import gate
import search24
from search24 import REAL, evaluate, misses, score

HERE = Path(__file__).parent
RANGES = dict(SIX_WIDTH=(0.0, 1.0), MISS_P=(0.0, 0.40), BEAT_RATE=(0.03, 0.20), LB_BEAT=(0.10, 0.80), TACKLE_P=(0.18, 0.60))
NOW = dict(SIX_WIDTH=0.0, MISS_P=0.0, BEAT_RATE=0.09, LB_BEAT=0.35, TACKLE_P=0.28)
COUNT, BEST, PLANT, TOP = 300, 20, 11, 5
SCREEN, TRUTH, RERUN, CONFIRM = 8800, 8801, 8802, 8803
HEAD = (f"{'':9}" + "".join(f"{k[:6]:>7}" for k in RANGES) + f"{'score':>7}{'5+ 6':>6}{'7':>6}{'8':>6}{'stf6':>6}{'7':>6}{'8':>6}"
        f"{'c6-7':>7}{'c7-8':>6}{'mn6':>6}{'mn7':>6}{'mn8':>6}{'line':>6}{'LB':>6}{'CB':>6}{'S':>6}")


def say(text: str) -> None:
    print(text, flush=True)
    with open(HERE / "search25.txt", "a", encoding="utf-8", newline="\n") as f:
        f.write(text + "\n")


def row(name: str, setting: dict, got: dict) -> str:
    f, h = got["fit"], got["held"]
    return (f"{name:9}" + "".join(f"{setting[k]:7.2f}" for k in RANGES) + f"{score(f, REAL):7.2f}"
            + "".join(f"{f[f'five{b}']:6.0f}" for b in (6, 7, 8)) + "".join(f"{f[f'stf{b}']:6.0f}" for b in (6, 7, 8))
            + f"{f['cost67']:7.2f}{f['cost78']:6.2f}" + "".join(f"{h[f'mean{b}']:6.2f}" for b in (6, 7, 8))
            + "".join(f"{h[g]:6.1f}" for g in gate.SHORT))


def main() -> None:
    (HERE / "search25.txt").unlink(missing_ok=True)
    g = np.random.default_rng(8900)
    sets = [NOW] + [{k: float(g.uniform(*r)) for k, r in RANGES.items()} for _ in range(COUNT - 1)]
    start = perf_counter()
    with Pool(4) as pool:
        screen = pool.map(evaluate, [(s, SCREEN, 400) for s in sets], chunksize=1)
        (HERE / "search25_screen.json").write_text(json.dumps([dict(setting=x, **r) for x, r in zip(sets, screen, strict=True)]))
        say(f"screen: {COUNT} settings, 400 plays a box, {(perf_counter() - start) / 60:.1f} min")

        def rerun(target: dict) -> dict:
            order = sorted(range(COUNT), key=lambda k: score(screen[k]["fit"], target))[:BEST]
            got = pool.map(evaluate, [(sets[k], RERUN, 2000) for k in order], chunksize=1)
            return dict(sorted(zip(order, got, strict=True), key=lambda kv: score(kv[1]["fit"], target)))

        truth = pool.apply(evaluate, ((sets[PLANT], TRUTH, 3000),))["fit"]
        got = rerun(truth)
        order = list(got)
        place = order.index(PLANT) + 1 if PLANT in order else None
        say(f"\nplant: setting {PLANT} {{{', '.join(f'{k} {v:.2f}' for k, v in sets[PLANT].items())}}}; "
            f"place after the re-run: {place or 'not among the ' + str(BEST)}; the first six scores "
            + ", ".join(f"{score(got[k]['fit'], truth):.2f}" for k in order[:6]))
        if not place or place > TOP:
            say(f"STOP: the planted setting is not in the best {TOP}")
            return
        got = rerun(REAL)
        first = [k for k in got if not misses(got[k]["fit"])]
        now = pool.apply(evaluate, ((NOW, RERUN, 2000),))
        again = dict(zip(first, pool.map(evaluate, [(sets[k], CONFIRM, 2000) for k in first], chunksize=1), strict=True))
    passing = [k for k in first if not misses(again[k]["fit"])]
    say(f"\nreal targets, 2000 plays a box; {(perf_counter() - start) / 60:.1f} min in all")
    say("real: 5+ 40/36/31, stuffed 14.5/16.7/20.0, cost 0.26; short tackles line 58.9, LB 21.4, CB 8.0, S 11.1")
    say(HEAD)
    say(row("lab now", NOW, now))
    for k, v in got.items():
        say(row(f"set {k}", sets[k], v))
    say(f"\nmeet every bar on the re-run: {first or 'none'}")
    if again:
        say("the same settings on a third set of plays:")
        say(HEAD)
        for k, v in again.items():
            say(row(f"set {k}", sets[k], v))
    say(f"meet every bar both times: {passing or 'none'}")
    for k in list(got)[:5]:
        say(f"  set {k} misses: {', '.join(misses(got[k]['fit'])) or 'nothing'}")
    names = [f"{m} box {b}" for m in ("5+", "stuffed") for b in (6, 7, 8)] + ["cost 6-7", "cost 7-8"]
    say(f"of the {BEST} re-run, how many miss each: " + ", ".join(f"{n} {sum(n in misses(v['fit']) for v in got.values())}" for n in names))
    every = list(screen) + list(got.values())
    six = sum(not {"5+ box 6", "stuffed box 6"} & set(misses(v["fit"])) for v in every)
    say(f"results meeting both box-6 bars (screen and re-run): {six} of {len(every)}")
    (HERE / "search25.json").write_text(json.dumps(dict(settings={k: sets[k] for k in got}, got=got, again=again, passing=passing)))


if __name__ == "__main__":
    main()
