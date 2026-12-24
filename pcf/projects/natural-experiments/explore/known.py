# ruff: noqa: E501
"""The three known answers (METHOD.md §7). The only place real effects after a change are read.

Writes explore/known.csv. Run from pcf/:  python projects/natural-experiments/explore/known.py
"""

from __future__ import annotations

import polars as pl

from common import HERE
from rows import QB_KEYS, World, build

QB_OUT = ["QB", "QB benched"]  # out for health, or benched
# name, roles, comparison keys, outcome, worth, our known size, the range the interval must reach
KNOWN = [
    ("F633/F653 starting QB out, points a play", QB_OUT, QB_KEYS, "off_epa", 0.04, -0.056, (-0.059, -0.056)),
    ("F656 lineman out, time to throw (s)", ["lineman"], [("A", "lineman")], "ttt", 0.02, -0.024, (-0.024, -0.024)),
    ("F390 backup QB, pass rate over expected (points)", QB_OUT, QB_KEYS, "pass_oe", 1.5, -1.73, (-1.73, -1.73)),
]


def main():
    out = []
    for version, churn in ((1, True), (2, False)):
        world = World(churn=churn)
        for name, roles, keys, outcome, worth, size, (lo_k, hi_k) in KNOWN:
            for sample in ("clean", "all"):
                row = build(world, roles, outcome, keys, worth, sample == "clean")
                e = row.effect()
                e |= {k: v for k, v in (row.fake() | row.earlier()).items() if k in ("fake_mean", "fake_excl", "fake_ok", "mde", "earlier_n", "earlier_ok")}
                a = row.alike()
                e |= {k: a[k] for k in ("level", "direction", "alike")}
                recovered = bool(e["effect"] < 0 and e["lo"] <= hi_k and e["hi"] >= lo_k)
                out.append({"version": version, "known": name, "sample": sample, "size": size, **e, "recovered": recovered, "excludes_zero": bool(e["lo"] > 0 or e["hi"] < 0)})
                print(f"v{version} {name:48s} {sample:5s} n={e['n']:4d} effect={e['effect']:8.4f} ({e['lo']:8.4f}, {e['hi']:8.4f}) recovered={recovered} fake_ok={e.get('fake_ok')} mde={e.get('mde'):.4f}", flush=True)
    pl.DataFrame(out, infer_schema_length=None).write_csv(HERE / "known.csv", float_precision=5)


if __name__ == "__main__":
    main()
