# ruff: noqa: E501
"""N31, readings made AFTER the score (2026-12-27). They change no verdict. Why the pass rule's
interval is so wide, and whether the repeat survives counting each story once.

Run from pcf/:  python projects/retro/batches/n31_after.py
"""

from __future__ import annotations

import n31_i1221 as N
import numpy as np
import polars as pl

c = pl.col


def main() -> None:
    out = N.Out("n31_after")
    j = N.pool()
    check = pl.read_parquet(N.SEALED / "check_values.parquet").select(*N.KEYS, r_c="r", se_c="se")
    j = j.join(check, on=N.KEYS, how="left", maintain_order="left")
    fc, sign = j["smart"].to_numpy(), np.sign(j["miss"].to_numpy())
    hit = N.hits(j["r_c"].to_numpy(), j["se_c"].to_numpy(), fc, sign)
    sets = N.neighbours(j)
    base = np.array([hit[s].mean() for s in sets])
    top = j.head(N.TOP)
    snaps = ((top["family_a"] == "snaps") | (top["family_b"] == "snaps")).to_numpy()
    out(
        f"misses with the snaps family at one end: {snaps.sum()} of {N.TOP}. A family draw leaves it out about 35% of the time, and then only the other {N.TOP - snaps.sum()} decide."
    )
    for name, m in (("with snaps", snaps), ("without snaps", ~snaps)):
        out(
            f"  {name}: {int(hit[: N.TOP][m].sum())} of {m.sum()} repeat, matched random {100 * base[m].mean():.0f}%"
        )

    # one link per (stat family at each end): the 20 biggest misses that are 20 different stories
    seen, pick = set(), []
    for i, x in enumerate(j.iter_rows(named=True)):
        key = (x["family_a"], x["family_b"])
        if key not in seen:
            seen.add(key)
            pick.append(i)
        if len(pick) == N.TOP:
            break
    x = np.column_stack([np.log(j["n_check"].to_numpy()), np.log(j["n"].to_numpy())])
    x = x / x.std(0)
    others = np.setdiff1d(np.arange(j.height), pick)
    near = [
        others[np.argsort(((x[others] - x[i]) ** 2).sum(1), kind="stable")[: N.NEAR]] for i in pick
    ]
    b = float(np.mean([hit[s].mean() for s in near]))
    rng = np.random.default_rng(N.SEED)
    draws = np.array([[hit[s[rng.integers(len(s))]] for s in near] for _ in range(N.DRAWS)]).mean(1)
    out(
        f"\none miss per pair of families (20 biggest such): {int(hit[pick].sum())} of {len(pick)} repeat; matched random {100 * b:.0f}%; random sets reaching it {np.mean(draws >= hit[pick].mean()):.4f} (treats links as independent)"
    )
    for i in pick:
        r = j.row(i, named=True)
        out(
            f"  {r['position']} | {r['a']} -> {r['b']} | rule {r['smart']:+.2f}, 2016-24 {r['r']:+.2f}, 2006-15 {r['r_c']:+.2f} | {'repeats' if hit[i] else 'no'}"
        )
    out.save()


if __name__ == "__main__":
    main()
