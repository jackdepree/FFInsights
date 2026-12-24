# ruff: noqa: E501
"""H314: do throws past the second read lose more than first to second does? Charted reads, 2022-2024.
Checkdowns and scramble drills stand in for "past the second read". Same QB-season, throw depth and
pressure held. Throws only (sacks and scrambles have no read)."""

import common as K
import numpy as np
import polars as pl
from common import c, say

LEVELS = ["first", "second", "checkdown", "scramble drill", "designed"]
CODE = {"1": "first", "2": "second", "CHK": "checkdown", "SD": "scramble drill", "DES": "designed"}
BINS = [-2, 2, 5, 8, 11, 15, 20, 28]


def fit(y, read, cells, extra):
    """Effects of each read against the first, holding QB-season, depth x pressure (within transform)."""
    x = np.column_stack([(read == k).astype(float) for k in range(1, len(LEVELS))] + [extra])
    z = np.column_stack([y, x])
    for _ in range(30):
        for g in cells:
            n = np.bincount(g)
            for j in range(z.shape[1]):
                z[:, j] -= (np.bincount(g, z[:, j]) / n)[g]
    return np.linalg.lstsq(z[:, 1:], z[:, 0], rcond=None)[0][: len(LEVELS) - 1], z


def contrasts(b):
    second, chk, sd, _ = b
    return {"second minus first": second, "checkdown minus second": chk - second, "scramble drill minus second": sd - second}


def main():
    d = K.dropbacks((2022, 2023, 2024)).filter(c("thrown"), c("air_yards").is_not_null(), c("pressure").is_not_null())
    d = d.with_columns(c("read_thrown").replace_strict(CODE, default=None).alias("read"))
    say(f"Throws 2022-24: {d.height}; with a charted read: {d['read'].is_not_null().sum()}.")
    d = d.filter(c("read").is_not_null(), c("is_screen_pass") == False)  # noqa: E712
    say(f"Without screens: {d.height}. Counts: " + ", ".join(f"{k} {d.filter(c('read') == k).height}" for k in LEVELS))
    read = np.array([LEVELS.index(x) for x in d["read"]])
    air = d["air_yards"].to_numpy().astype(float)
    bins = np.digitize(air, BINS)
    pres = d["pressure"].to_numpy()
    qb = K.codes([f"{a}{b}" for a, b in zip(d["season"], d["qb"], strict=True)])
    cell = K.codes([f"{a}-{int(p)}" for a, p in zip(bins, pres, strict=True)])
    cells, extra = [qb, cell], air  # air yards also held in a straight line within each depth band
    games = K.codes(d["game_id"])
    rows = np.split(np.argsort(games, kind="stable"), np.flatnonzero(np.diff(np.sort(games))) + 1)
    rng = np.random.default_rng(5)
    outcomes = [("points added a throw", d["epa"].to_numpy().astype(float), 1.0),
                ("catch rate, points of share", d["complete_pass"].fill_null(0).to_numpy().astype(float), 100.0),
                ("time to throw, seconds", d["time_to_throw"].to_numpy().astype(float), 1.0)]
    for name, y, k in outcomes:
        ok = np.isfinite(y)
        yy, rr, ex = y[ok] * k, read[ok], extra[ok]
        cc = [K.codes(g[ok]) for g in cells]
        b, z = fit(yy, rr, cc, ex)
        gm = K.codes(games[ok])
        # bootstrap whole games on the already held-fixed table
        n = gm.max() + 1
        xx = np.zeros((n, z.shape[1] - 1, z.shape[1] - 1))
        xy = np.zeros((n, z.shape[1] - 1))
        r = np.split(np.argsort(gm, kind="stable"), np.flatnonzero(np.diff(np.sort(gm))) + 1)
        for i, idx in enumerate(r):
            xx[i], xy[i] = z[idx, 1:].T @ z[idx, 1:], z[idx, 1:].T @ z[idx, 0]
        boots = []
        for _ in range(1000):
            t = rng.integers(0, n, n)
            boots.append(contrasts(np.linalg.solve(xx[t].sum(0), xy[t].sum(0))[:4]))
        null = []
        cellrows = [np.flatnonzero(cc[1] == v) for v in range(cc[1].max() + 1)]
        for _ in range(19):
            s = rr.copy()
            for i in cellrows:
                s[i] = s[rng.permutation(i)]
            null.append(contrasts(fit(yy, s, cc, ex)[0]))
        say(f"\n{name} (first read's plain average {yy[rr == 0].mean():+.3f}):")
        for key, v in contrasts(b).items():
            lo, hi = np.percentile([x[key] for x in boots], [5, 95])
            say(f"  {key}: {v:+.3f} [{lo:+.3f}, {hi:+.3f}]; copies {min(x[key] for x in null):+.3f} to {max(x[key] for x in null):+.3f}")
        step = contrasts(b)
        extra_loss = {key: step[key] - step["second minus first"] for key in ("checkdown minus second", "scramble drill minus second")}
        for key, v in extra_loss.items():
            vals = [x[key] - x["second minus first"] for x in boots]
            lo, hi = np.percentile(vals, [5, 95])
            say(f"  is the step past second bigger? ({key}) less (second minus first): {v:+.3f} [{lo:+.3f}, {hi:+.3f}]")
        if name.startswith("points"):
            for size in (0.0, 0.05, 0.10):
                add = yy - size * np.isin(rr, [2, 3])
                got = contrasts(fit(add, rr, cc, ex)[0])
                say(f"    planted: {size:.2f} points taken off checkdowns and scramble drills -> checkdown step moves {got['checkdown minus second'] - step['checkdown minus second']:+.3f}, scramble drill {got['scramble drill minus second'] - step['scramble drill minus second']:+.3f}")
    say(f"\nGames resampled: {len(rows)}.")
    say("By season, points added, checkdown minus second / scramble drill minus second / second minus first:")
    for s in (2022, 2023, 2024):
        ok = d["season"].to_numpy() == s
        got = contrasts(fit(d["epa"].to_numpy()[ok].astype(float), read[ok], [K.codes(g[ok]) for g in cells], extra[ok])[0])
        say(f"  {s}: {got['checkdown minus second']:+.3f} / {got['scramble drill minus second']:+.3f} / {got['second minus first']:+.3f}")


if __name__ == "__main__":
    main()
