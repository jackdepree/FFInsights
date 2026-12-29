# ruff: noqa: E501
"""Read the planted draws against RULES.md: the bars, found, and the spread of the errors."""

import json

import common as C
import numpy as np
import plant


def shares(job, side=0):
    return np.array([C.shares(r[side]) for r in json.loads((C.OUT / f"plant_{job}.json").read_text())])


def diffs(job, test):
    """The differences a verdict rests on, per draw (min of the two for 'largest')."""
    a = shares(job)
    q, line, call = a[:, 0], a[:, 1], a[:, 2]
    if test == "H408":
        return np.minimum(line - q, line - call)
    if test == "H412":
        return np.minimum(q - line, q - call)
    return shares(job, 1)[:, 1] - a[:, 1]  # H409: line under center less line from shotgun


def main():
    out = {}
    for job in ("all", "all_half", "all_double"):
        a = shares(job)
        err = a - np.array(plant.JOBS[job][1])
        hit = (np.abs(err) <= 0.10).all(axis=1)
        out[job] = {"average": a.mean(0).round(3).tolist(), "all_three_within_0.10": float(hit.mean()),
                    "each_within_0.10": (np.abs(err) <= 0.10).mean(0).round(3).tolist(),
                    "errors_80": np.quantile(err, [0.1, 0.9], axis=0).round(3).tolist()}  # fmt: skip
    null = json.loads((C.OUT / "plant_all_null.json").read_text())
    out["all_null"] = {k: [float(np.mean([r[0][k] for r in null])), float(np.quantile([r[0][k] for r in null], 0.9))] for k in C.TERMS}
    for test, job, nulljob, ceo in (("H408", "gun", "gun_null", "gun_ceo"), ("H409", "form", "form_null", "form_ceo"),
                                    ("H412", "outside", "outside_null", None)):  # fmt: skip
        bar = float(np.quantile(diffs(nulljob, test), 0.9))
        out[test] = {"bar": bar, "found": float((diffs(job, test) > bar).mean()), "planted_average": shares(job).mean(0).round(3).tolist()}
        if ceo:
            out[test]["found_ceo_size"] = float((diffs(ceo, test) > bar).mean())
    print(json.dumps(out, indent=1))
    (C.OUT / "score.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main()
