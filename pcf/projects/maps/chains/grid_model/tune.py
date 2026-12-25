"""Train on the train families, tune on the tune families; planted and shuffled checks; the
10/30/100% comparison. Reads cells_open.csv only. Writes tuning.csv, checks_planted.csv,
computing.csv and chosen.json."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import polars as pl
import torch

import models as M

c = pl.col
HERE = Path(__file__).resolve().parent


def split_cells(opened: pl.DataFrame, warm: bool) -> tuple[pl.DataFrame, pl.DataFrame]:
    cells = M.with_easy(opened, opened) if warm else opened
    if warm:
        cells = cells.filter(c("question").is_in(M.HARD))
    return cells.filter(c("part") == "train"), cells.filter(c("part") == "tune")


def rival(train, warm: bool):
    return M.Line(train) if warm else M.Mean(train)


def best_setting(name, train, tune, sp, coder, warm):
    out = []
    for setting in M.grid_of(name, warm):
        model = M.build(name, train, tune, sp, coder, warm, setting)
        pred = model.predict(tune)
        out.append((M.score(pred, tune["r"].to_numpy(), tune["se"].to_numpy()), setting, pred))
    return min(out, key=lambda x: x[0])


def climb(train, tune, sp, coder, warm) -> dict:
    """Every rung at its best setting, and the rung chosen: a bigger one only if its gain over
    the current choice is clear of zero on tune."""
    r, se, fam = tune["r"].to_numpy(), tune["se"].to_numpy(), tune["family"].to_list()
    ref = rival(train, warm).predict(tune)
    rungs, chosen = {}, "mean"
    for name in M.LADDER:
        err, setting, pred = best_setting(name, train, tune, sp, coder, warm)
        vs_rival = M.family_interval(ref, pred, r, se, fam)
        rungs[name] = dict(error=err, setting=setting, pred=pred, gain=vs_rival)
        if name != "mean":
            step = M.family_interval(rungs[chosen]["pred"], pred, r, se, fam)
            rungs[name]["step_over"] = (chosen, *step)
            if step[1] > 0:
                chosen = name
        print(f"  {'warm' if warm else 'cold'} {name:10s} error {err:.5f}  "
              f"gain over rival {vs_rival[0]:+.5f} ({vs_rival[1]:+.5f} to {vs_rival[2]:+.5f})"
              f"  {setting}", flush=True)
    best = min(rungs, key=lambda n: rungs[n]["error"])
    floor = M.score(r, r, se) + float(np.sum(M.weights(se) * se**2) / np.sum(M.weights(se)))
    return dict(rungs=rungs, chosen=chosen, lowest=best, floor=floor,
                rival_error=M.score(ref, r, se), rival_pred=ref, cells=tune.height)


def plant(opened: pl.DataFrame, sp: dict, warm: bool) -> pl.DataFrame:
    """A made-up fact about the spelling: stats two or more decisions from the player score 0.15
    higher, the rest 0.15 lower. Warm: only the harder questions, so the easy answers don't
    give it away."""
    sign = pl.Series([1.0 if int(sp[s]["choices"]) >= 2 else -1.0 for s in opened["stat"]])
    hit = c("question").is_in(M.HARD) if warm else pl.lit(True)
    return opened.with_columns(sign=sign).with_columns(
        r=pl.when(hit).then(c("r") + 0.15 * c("sign")).otherwise(c("r"))).drop("sign")


def main() -> None:
    torch.set_num_threads(6)
    opened = pl.read_csv(HERE / "cells_open.csv")
    assert set(opened["part"]) == {"train", "tune"}
    sp = M.spellings()
    coder = M.Coder(sp)
    rows, chosen, plant_rows, comp_rows = [], {}, [], []
    for warm in (False, True):
        way = "warm" if warm else "cold"
        train, tune = split_cells(opened, warm)
        print(way, "train cells", train.height, "tune cells", tune.height)
        got = climb(train, tune, sp, coder, warm)
        r, se, fam = tune["r"].to_numpy(), tune["se"].to_numpy(), tune["family"].to_list()
        print(f"  rival error {got['rival_error']:.5f}  noise floor {got['floor']:.5f}  "
              f"chosen {got['chosen']}  lowest {got['lowest']}")
        rows.append(dict(way=way, model="rival", error=got["rival_error"], gain=0.0, lo=0.0,
                         hi=0.0, setting="", chosen=False, noise_floor=got["floor"],
                         cells=got["cells"]))
        for name, v in got["rungs"].items():
            rows.append(dict(way=way, model=name, error=v["error"], gain=v["gain"][0],
                             lo=v["gain"][1], hi=v["gain"][2], setting=json.dumps(v["setting"]),
                             chosen=name == got["chosen"], noise_floor=got["floor"],
                             cells=got["cells"]))
        chosen[way] = dict(chosen=got["chosen"], lowest=got["lowest"],
                           settings={n: v["setting"] for n, v in got["rungs"].items()})

        # by question, for every model
        for q in (M.HARD if warm else M.QUESTIONS):
            m = tune["question"].to_numpy() == q
            line = f"    {way} {q:9s} rival {M.score(got['rival_pred'][m], r[m], se[m]):.5f}"
            for name, v in got["rungs"].items():
                line += f"  {name} {M.score(v['pred'][m], r[m], se[m]):.5f}"
                rows.append(dict(way=f"{way}:{q}", model=name, error=M.score(v["pred"][m], r[m], se[m]),
                                 gain=M.score(got["rival_pred"][m], r[m], se[m])
                                 - M.score(v["pred"][m], r[m], se[m]), lo=None, hi=None,
                                 setting="", chosen=name == got["chosen"],
                                 noise_floor=None, cells=int(m.sum())))
            print(line)

        # shuffled spellings on the real cells
        for name in M.LADDER[1:]:
            gains = []
            for seed in range(5):
                wrong = M.shuffled(sp, seed)
                pred = M.build(name, train, tune, wrong, coder, warm,
                               got["rungs"][name]["setting"]).predict(tune)
                gains.append(got["rival_error"] - M.score(pred, r, se))
            real = got["rungs"][name]["gain"][0]
            plant_rows.append(dict(way=way, check="shuffled, real cells", model=name,
                                   gain_true=real, gain_shuffled=float(np.mean(gains)),
                                   recovered_step=None))
            print(f"    shuffled {name}: gain {np.mean(gains):+.5f} (true spellings {real:+.5f})")

        # the planted pattern: found with true spellings, not with shuffled ones
        fake = plant(opened, sp, warm)
        ftrain, ftune = split_cells(fake, warm)
        fr, fse = ftune["r"].to_numpy(), ftune["se"].to_numpy()
        fref = rival(ftrain, warm).predict(ftune)
        strong = np.array([int(sp[s]["choices"]) >= 2 for s in ftune["stat"]])
        for name in M.LADDER[1:]:
            _, setting, pred = best_setting(name, ftrain, ftune, sp, coder, warm)
            step = lambda p: float((p - got["rungs"][name]["pred"])[strong].mean()
                                   - (p - got["rungs"][name]["pred"])[~strong].mean())
            wrong = M.shuffled(sp, 100)
            wpred = M.build(name, ftrain, ftune, wrong, coder, warm, setting).predict(ftune)
            base = M.build(name, train, tune, wrong, coder, warm, setting).predict(tune)
            moved = float((wpred - base)[strong].mean() - (wpred - base)[~strong].mean())
            err_ref = M.score(fref, fr, fse)
            plant_rows.append(dict(way=way, check="planted", model=name,
                                   gain_true=err_ref - M.score(pred, fr, fse),
                                   gain_shuffled=err_ref - M.score(wpred, fr, fse),
                                   recovered_step=step(pred), recovered_shuffled=moved))
            print(f"    planted {name}: recovered {step(pred):+.3f} of +0.300 "
                  f"(shuffled {moved:+.3f}); gain over rival {err_ref - M.score(pred, fr, fse):+.5f}"
                  f" (shuffled {err_ref - M.score(wpred, fr, fse):+.5f})", flush=True)

        # more computing: 10%, 30%, 100% of the training cells, settings held
        for share in (0.1, 0.3, 1.0):
            draws = 1 if share == 1.0 else 10
            errs = {n: [] for n in ["rival", *M.LADDER]}
            for d in range(draws):
                sub = train.sample(fraction=share, seed=d) if share < 1 else train
                errs["rival"].append(M.score(rival(sub, warm).predict(tune), r, se))
                for name in M.LADDER:
                    model = M.build(name, sub, tune, sp, coder, warm,
                                    got["rungs"][name]["setting"])
                    errs[name].append(M.score(model.predict(tune), r, se))
            for name, v in errs.items():
                comp_rows.append(dict(way=way, share=share, model=name,
                                      error=float(np.mean(v)), draws=draws))
            print("    share", share, {n: round(float(np.mean(v)), 5) for n, v in errs.items()},
                  flush=True)

    pl.DataFrame(rows, infer_schema_length=None).write_csv(HERE / "tuning.csv",
                                                           float_precision=5)
    pl.DataFrame(plant_rows, infer_schema_length=None).write_csv(HERE / "checks_planted.csv",
                                                                 float_precision=5)
    pl.DataFrame(comp_rows).write_csv(HERE / "computing.csv", float_precision=5)
    (HERE / "chosen.json").write_text(json.dumps(chosen, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
