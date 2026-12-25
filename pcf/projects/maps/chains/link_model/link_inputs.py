"""What the model may know about a link (METHOD.md): how well each stat repeats, how A and B go
together this season, and the sample size. Never a correlation of A with a later B: this file
passes the link arithmetic nothing of next season but who has a value. Writes inputs.csv, one row
per measurable planned link."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

import link_core as core

HERE = Path(__file__).resolve().parent


def corr_by_season(xs: list, ys: list) -> tuple[np.ndarray, np.ndarray]:
    """Per stat: the season-centred correlation of x with y over player-seasons having both."""
    k = xs[0].shape[1]
    sxx, syy, sxy, n = (np.zeros(k) for _ in range(4))
    for x, y in zip(xs, ys):
        m = np.isfinite(x) & np.isfinite(y)
        cnt = m.sum(0)
        xm = np.where(m, x, 0.0).sum(0) / np.maximum(cnt, 1)
        ym = np.where(m, y, 0.0).sum(0) / np.maximum(cnt, 1)
        dx, dy = np.where(m, x - xm, 0.0), np.where(m, y - ym, 0.0)
        sxx += (dx * dx).sum(0)
        syy += (dy * dy).sum(0)
        sxy += (dx * dy).sum(0)
        n += cnt
    with np.errstate(invalid="ignore", divide="ignore"):
        r = sxy / np.sqrt(sxx * syy)
    return np.where(n >= core.MIN_REPEAT, r, np.nan), n


def repeats(p: core.Position) -> dict[str, tuple[float, float]]:
    years = list(range(core.MAIN[0], core.MAIN[1] + 1))
    within, _ = corr_by_season([p.odd[y] for y in years], [p.even[y] for y in years])
    nxt, _ = corr_by_season([p.values[y] for y in years[:-1]], [p.values[y] for y in years[1:]])
    return {s: (within[j], nxt[j]) for j, s in enumerate(p.names)}


def inputs_for(p: core.Position, links: list[dict]) -> list[dict]:
    years = list(core.pair_seasons(core.MAIN))
    has_next = [np.isfinite(p.values[y + 1]).astype(float) for y in years]
    m = core.same_season([p.values[y] for y in years], [p.values[y] for y in years], has_next)
    with np.errstate(invalid="ignore", divide="ignore"):
        rab = m["cxz"] / np.sqrt(m["cxx"] * m["czz"])
    rep = repeats(p)
    index = {s: j for j, s in enumerate(p.names)}
    out = []
    for x in links:
        i, j = index[x["a"]], index[x["b"]]
        n, r = m["n"][i, j], rab[i, j]
        if n < core.MIN_PAIRS or not np.isfinite(r) or r * r > core.MAX_R_AB:
            continue
        out.append(dict(position=p.pos, a=x["a"], b=x["b"], part=x["part"], ceo=x["ceo"],
                        family_a=x["family_a"], family_b=x["family_b"],
                        excluded=int(x["same_family"] == "1" or x["overlap"] == "1"),
                        within_a=rep[x["a"]][0], next_a=rep[x["a"]][1],
                        within_b=rep[x["b"]][0], next_b=rep[x["b"]][1],
                        r_ab=float(r), n=int(n)))
    return out


def main() -> None:
    players, stats, links = core.load_players(), core.read_stats(), core.planned()
    out = []
    for pos in core.link_spec.POSITIONS:
        p = core.Position(players, pos, stats)
        out += inputs_for(p, [x for x in links if x["position"] == pos])
    frame = pl.DataFrame(out, infer_schema_length=None).with_columns(
        pl.col("within_a", "next_a", "within_b", "next_b", "r_ab").fill_nan(None))
    frame.write_csv(HERE / "inputs.csv", float_precision=5)
    print("measurable links", frame.height, "of", len(links), "planned")
    print(frame.group_by("part").len().sort("part"))


if __name__ == "__main__":
    main()
