"""Fit on train links, tune on tune links (METHOD.md). Writes tuning.csv, tune_by_position.csv,
computing.csv and chosen.json. Reads only what link_models.load() reads."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import polars as pl
import torch

import link_models as M

c = pl.col
HERE = Path(__file__).resolve().parent


def family_interval(a, b, rows: pl.DataFrame, draws: int = 2000, seed: int = 2026):
    """Error of `a` less error of `b` (positive: b is better), with its 95% interval from draws of
    families; a link's weight is the product of its two families' draws."""
    r = rows["r"].to_numpy()
    w = M.weights(rows["se"].to_numpy())
    names = sorted(set(rows["family_a"]) | set(rows["family_b"]))
    index = {f: i for i, f in enumerate(names)}
    fa = np.array([index[f] for f in rows["family_a"]])
    fb = np.array([index[f] for f in rows["family_b"]])
    gain = (a - r) ** 2 - (b - r) ** 2
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(draws):
        k = np.bincount(rng.integers(0, len(names), len(names)), minlength=len(names))
        m = w * k[fa] * k[fb]
        if m.sum() > 0:
            boot.append(np.sum(m * gain) / m.sum())
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return float(np.sum(w * gain) / np.sum(w)), float(lo), float(hi)


def main() -> None:
    torch.set_num_threads(6)
    labelled, _ = M.load()
    train = labelled.filter(c("part") == "train")
    tune = labelled.filter(c("part") == "tune")
    r, se = tune["r"].to_numpy(), tune["se"].to_numpy()
    err = lambda p: M.score(p, r, se)
    floor = float(np.sum(M.weights(se) * se**2) / np.sum(M.weights(se)))
    print("train links", train.height, "tune links", tune.height, "noise floor", round(floor, 5))

    smart = {v: M.Smart(train, v).predict(tune) for v in M.VARIANTS}
    variant = min(smart, key=lambda v: err(smart[v]))
    preds = {"zero": M.Zero(train).predict(tune), "average": M.Average(train).predict(tune),
             "smart": smart[variant], "smart_literal": smart[("next", False)]}
    for v, p in smart.items():
        print("  smart rule", v, round(err(p), 5), "(rival)" if v == variant else "")

    sp = M.spellings()
    coder = M.Coder(sp)
    settings, chosen = {}, "ridge"
    steps = {}
    for name in M.LADDER:
        tried = []
        for s in M.grid(name, settings):
            p = M.CLASSES[name](train, sp, coder, variant, **s).predict(tune)
            tried.append((err(p), s, p))
        best = min(tried, key=lambda x: x[0])
        settings[name], preds[name] = best[1], best[2]
        if name != chosen:
            step = family_interval(preds[chosen], preds[name], tune)
            steps[name] = (chosen, *step)
            if step[1] > 0:
                chosen = name
        print(f"  {name:8s} error {best[0]:.5f} of {len(tried)} settings {best[1]}", flush=True)

    rows = []
    for name, p in preds.items():
        gain = family_interval(preds["smart"], p, tune)
        row = dict(model=name, error=err(p), gain_over_smart=gain[0], lo=gain[1], hi=gain[2],
                   step_from="", step_gain=None, step_lo=None, step_hi=None,
                   shuffled_gain_over_smart=None, chosen=name == chosen,
                   setting=json.dumps(settings.get(name, "")), noise_floor=floor)
        if name in steps:
            row.update(dict(zip(["step_from", "step_gain", "step_lo", "step_hi"], steps[name])))
        if name in M.LADDER:  # does a model with the spellings dealt to other stats do as well?
            gains = [err(preds["smart"]) - err(M.CLASSES[name](
                train, M.shuffled(sp, seed), coder, variant, **settings[name]).predict(tune))
                for seed in range(1, 6)]
            row["shuffled_gain_over_smart"] = float(np.mean(gains))
        rows.append(row)
        print(f"  {name:13s} error {row['error']:.5f} gain over smart {gain[0]:+.5f} "
              f"({gain[1]:+.5f} to {gain[2]:+.5f}) shuffled {row['shuffled_gain_over_smart']}",
              flush=True)
    print("chosen", chosen)
    pl.DataFrame(rows, infer_schema_length=None).write_csv(HERE / "tuning.csv",
                                                           float_precision=6)

    by_pos = []
    for pos in M.POSITIONS:
        m = tune["position"].to_numpy() == pos
        if m.any():
            by_pos.append(dict(position=pos, links=int(m.sum()),
                               **{n: M.score(p[m], r[m], se[m]) for n, p in preds.items()}))
    pl.DataFrame(by_pos).write_csv(HERE / "tune_by_position.csv", float_precision=6)

    comp = []
    for share in (0.1, 0.3, 1.0):
        draws = 1 if share == 1.0 else 5
        errs = {n: [] for n in ["smart", *M.LADDER]}
        for d in range(draws):
            sub = train.sample(fraction=share, seed=d) if share < 1 else train
            errs["smart"].append(err(M.Smart(sub, variant).predict(tune)))
            for name in M.LADDER:
                errs[name].append(err(M.CLASSES[name](
                    sub, sp, coder, variant, **settings[name]).predict(tune)))
        comp += [dict(share=share, model=n, error=float(np.mean(v)), draws=draws)
                 for n, v in errs.items()]
        print("  share", share, {n: round(float(np.mean(v)), 5) for n, v in errs.items()},
              flush=True)
    pl.DataFrame(comp).write_csv(HERE / "computing.csv", float_precision=6)

    (HERE / "chosen.json").write_text(json.dumps(
        dict(chosen=chosen, smart=list(variant), settings=settings), indent=1),
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
