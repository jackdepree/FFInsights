# ruff: noqa: E501
"""Stage 1's ranges for each season and position (RULES: "with ranges, for each season, and by
position"), by the same parametric bootstrap as the all-seasons ranges. 100 draws a cut.
"""

from __future__ import annotations

import json

import common as C
import numpy as np
import polars as pl
import stage1 as S1

c = pl.col


def main(draws: int = 100) -> None:
    real = json.loads((C.OUT / "stage1_shares.json").read_text())
    out = {}
    for part in ("A", "B"):
        q = S1.part_rows(part)
        cuts = [(f"season {s}", q.filter(c("season") == s), ("qs", "rs", "ts")) for s in range(2016, 2025)]
        cuts += [(p, q.filter(c("pos") == p), C.TERMS) for p in ("WR", "TE", "RB")]
        for name, f, terms in cuts:
            key = f"{part}|{name}"
            d, noise = C.Design(f), S1.Noise(f, part)
            rows = []
            for i in range(draws):
                rng = np.random.default_rng(5000 + i)
                sim = noise.draw(rng) + C.effects(d, real[key]["var"], rng)
                rows.append(C.shares(C.fit(d, sim, terms=terms)["var"]))
            out[key] = {k: [float(np.quantile([r[k] for r in rows], x)) for x in (0.1, 0.9)] for k in rows[0]}
            print(key, " ".join(f"{k} {real[key]['shares'][k]:.2f} [{a:.2f}, {b:.2f}]" for k, (a, b) in out[key].items()), flush=True)
            (C.OUT / "stage1_ranges_cuts.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
