# ruff: noqa: E501
"""The grades (METHOD.md §5): alike before, fake dates, smallest visible effect.

Real changes are read only BEFORE the change; every effect after a change here is on a fake date.
Writes explore/grades.csv (both versions of METHOD.md). Run from pcf/:  python projects/natural-experiments/explore/grade.py
"""

from __future__ import annotations

import time

import polars as pl

from common import HERE
from rows import F_SPEC, SPEC, SeasonWorld, World, build


def grade(row) -> dict:
    out = row.alike()
    out |= row.fake()
    out |= row.earlier()
    fake_ok = bool(out.get("fake_ok")) and out.get("earlier_ok") is not False
    seen = bool(out.get("seen"))
    out["fake_pass"] = fake_ok
    out["passes"] = bool(out["alike"]) and fake_ok and seen
    out["passes_2_3"] = fake_ok and seen
    return out


def main():
    worlds, seasons = {1: World(), 2: World(churn=False)}, SeasonWorld()
    results = []
    for version, world in worlds.items():
        jobs = [(n, k, counts, lambda clean, r=roles, w=worth, o=outcome, ke=keys: build(world, r, o, ke, w, clean), worth, outcome) for n, k, roles, worth, outcome, keys, counts in SPEC]
        if version == 1:  # F has no starter-churn rule
            jobs += [(n, "F", True, lambda clean, r=role, w=worth: seasons.row(r, w, clean), worth, "run_epa") for n, role, worth in F_SPEC]
        for name, kind, counts, make, worth, outcome in jobs:
            for sample in ("clean", "all"):
                if version == 2 and sample == "all" and kind == "F":
                    continue
                t = time.time()
                row = make(sample == "clean")
                g = grade(row)
                results.append({"version": version, "row": name, "kind": kind, "counts": counts, "sample": sample, "outcome": outcome, "worth": worth, "changes": len(row.changes), **g})
                print(f"v{version} {name:28s} {sample:5s} n={g['n']:4d} alike={g['alike']} fake={g['fake_pass']} mde={g.get('mde', float('nan')):.4f} seen={g.get('seen')} shift={g.get('plant_shift', float('nan')):.4f} [{time.time() - t:.0f}s]", flush=True)
    pl.DataFrame(results, infer_schema_length=None).write_csv(HERE / "grades.csv", float_precision=5)


if __name__ == "__main__":
    main()
