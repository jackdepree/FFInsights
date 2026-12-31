"""Experiments A and B on every kept setting. Run: python exp.py a   (or b). Writes exp_a.txt / exp_b.txt and .json.
``python exp.py b 8602`` repeats on other plays and writes exp_b_8602.*."""

from __future__ import annotations

import json
import sys
from math import sqrt
from multiprocessing import Pool
from pathlib import Path
from statistics import mean, median, stdev

import search
import swap
from world import LINEMEN

HERE = Path(__file__).parent
N = 2000
WEIGHT = search.WEIGHT


def conditions(which: str, setting: dict) -> dict:
    """name -> (strength added, back, box)."""
    s = setting["SPREAD"]
    out = dict(base=({}, "smart", None))
    if which == "a":
        for name, step in (("line", s), ("team", s / sqrt(5))):
            out[f"{name}_up"] = ({m: step for m in LINEMEN}, "smart", None)
            out[f"{name}_down"] = ({m: -step for m in LINEMEN}, "smart", None)
        out |= dict(called=({}, "called", None), random=({}, "random", None))
        out |= {f"box{b}": ({}, "smart", b) for b in (6, 7, 8)}
    else:
        t = 2 * s
        for sign, word in ((1, "up"), (-1, "down")):
            out[f"even_{word}"] = ({m: sign * t / 5 for m in LINEMEN}, "smart", None)
        for m in LINEMEN:
            out[f"great_{m}"] = ({m: t}, "smart", None)
            out[f"weak_{m}"] = ({m: -t}, "smart", None)
    return out


def value(rows: list, outcome: str, run: str | None = None) -> float:
    """Mean yards, or % gaining 4 or more, with boxes at their real shares (one box if the rows hold one)."""
    got: dict = {}
    for r, box, y in rows:
        if run in (None, r):
            got.setdefault(box, []).append(y if outcome == "yards" else 100.0 * (y >= 4))
    total = sum(WEIGHT[b] for b in got)
    return sum(WEIGHT[b] * mean(v) for b, v in got.items()) / total


def steps_a(res: dict, outcome: str) -> dict:
    v = {k: value(r, outcome) for k, r in res.items()}
    return {
        "line, one spread": (v["line_up"] - v["line_down"]) / 2,
        "line, team spread": (v["team_up"] - v["team_down"]) / 2,
        "lane: smart - called": v["base"] - v["called"],
        "lane: smart - random": v["base"] - v["random"],
        "one man fewer in box": (WEIGHT[6] * (v["box6"] - v["box7"]) + WEIGHT[7] * (v["box7"] - v["box8"]))
        / (WEIGHT[6] + WEIGHT[7]),
    }


def steps_b(res: dict, outcome: str) -> dict:
    out = {}
    for run in ("zone", "gap"):
        even_up, even_down = value(res["even_up"], outcome, run), value(res["even_down"], outcome, run)
        for m in LINEMEN:
            out[f"great {run} {m}"] = value(res[f"great_{m}"], outcome, run) - even_up
            out[f"weak {run} {m}"] = even_down - value(res[f"weak_{m}"], outcome, run)
    for word in ("great", "weak"):
        out[f"{word}, all"] = mean(v for k, v in out.items() if k.startswith(f"{word} "))
    out["weak - great"] = out["weak, all"] - out["great, all"]
    return out


def main(which: str, seed: int | None = None) -> None:
    tag = f"{which}_{seed}" if seed else which
    seed = seed or (8600 if which == "a" else 8601)
    kept = json.loads((HERE / "search_kept.json").read_text())
    sets = {0: search.NOW} | {int(k): kept["settings"][k] for k in map(str, kept["kept"])}
    jobs, keys = [], []
    for k, setting in sets.items():
        for name, (add, kind, box) in conditions(which, setting).items():
            jobs.append((k, setting, seed, N, add, kind, box))
            keys.append((k, name))
    with Pool(4) as pool:
        got = dict(zip(keys, pool.map(swap.condition, jobs, chunksize=1), strict=True))
    steps = steps_a if which == "a" else steps_b
    res = {k: {name: got[k, name] for name in conditions(which, sets[k])} for k in sets}
    out = {o: {k: steps(res[k], o) for k in sets} for o in ("yards", "success")}
    base = {o: {k: value(res[k]["base"], o) for k in sets} for o in ("yards", "success")}
    (HERE / f"exp_{tag}.json").write_text(json.dumps(dict(steps=out, base=base)))
    report(which, tag, sets, res, out, base, kept["kept"])


def report(which: str, tag: str, sets: dict, res: dict, out: dict, base: dict, kept: list) -> None:
    lines = [f"experiment {which.upper()}: {N} plays a condition, {len(kept)} kept settings and the lab now. About the lab only.",
             f"base: lab now {base['yards'][0]:.2f} yd, {base['success'][0]:.1f}% of 4+; kept median "
             f"{median(base['yards'][k] for k in kept):.2f} yd, {median(base['success'][k] for k in kept):.1f}%"]
    for outcome in ("yards", "success"):
        unit = "yd" if outcome == "yards" else "points of success"
        lines.append(f"\n{unit:26}{'lab now':>9}{'kept median':>13}{'low':>8}{'high':>8}{'above 0':>9}")
        for name in out[outcome][0]:
            v = [out[outcome][k][name] for k in kept]
            lines.append(f"{name:26}{out[outcome][0][name]:9.2f}{median(v):13.2f}{min(v):8.2f}{max(v):8.2f}"
                         f"{sum(x > 0 for x in v):5}/{len(v)}")
        if which == "a":
            names = ("line, one spread", "line, team spread", "lane: smart - called", "one man fewer in box")
            lines.append("  pairs, in how many kept settings the first is bigger:")
            for i, a in enumerate(names):
                for b in names[i + 1 :]:
                    n = sum(out[outcome][k][a] > out[outcome][k][b] for k in kept)
                    lines.append(f"    {a} > {b}: {n}/{len(kept)}")
    if which == "a":  # how noisy one step is: paired difference on the lab now
        for name, (x, y) in dict(line=("line_up", "line_down"), lane=("base", "called")).items():
            d = [p[2] - q[2] for p, q in zip(res[0][x], res[0][y], strict=True)]
            lines.append(f"noise, lab now, {name}: standard error {stdev(d) / sqrt(len(d)) / (2 if name == 'line' else 1):.2f} yd")
    text = "\n".join(lines) + "\n"
    (HERE / f"exp_{tag}.txt").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
