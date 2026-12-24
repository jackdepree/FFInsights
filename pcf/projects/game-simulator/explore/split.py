"""The second-half give-back, split (MEASURES2.md). Usage: python split.py WINDOW SPEC

Real games against the fake games of SPEC, with two planted give-backs of 0.12 a point in the fake
games (`lead`: the leader's offense gets worse; `other`: the other side's gets better)."""

# ruff: noqa: E501
from __future__ import annotations

import json
import sys
from multiprocessing import Pool as Workers

import numpy as np
import polars as pl
from data import CACHE, PASS, PEN, RUN
from engine import simulate
from measures import epa_home
from run import CHUNK, REPS, WINDOWS, load
from run2 import OUT, calibrate, make_pool, options, parse, safe, season_games, tilts

c = pl.col
PLANT = 0.12
PARTS = ("calls", "well", "rest")


def half_stats(ev: pl.DataFrame, n: int, ep: np.ndarray) -> dict[str, np.ndarray]:
    """Per game: the home side's first-half margin, and per side its second-half points, runs,
    passes-and-penalties and those plays' points-value."""
    sim = ev["sim"].to_numpy().astype(np.int64)
    off = ev["off"].to_numpy().astype(np.int64)
    half, kind = ev["half"].to_numpy(), ev["kind"].to_numpy()
    po, pd = ev["pts_off"].to_numpy().astype(float), ev["pts_def"].to_numpy().astype(float)
    v = epa_home(ev, ep) * (1 - 2 * off)  # from the offense's side
    one, two = half == 1, half == 2
    cell, other = sim * 2 + off, sim * 2 + 1 - off

    def side(w_off, mask, w_def=None):
        x = np.bincount(cell[mask], weights=w_off[mask], minlength=2 * n)
        if w_def is not None:
            x += np.bincount(other[mask], weights=w_def[mask], minlength=2 * n)
        return x.reshape(n, 2)

    ones = np.ones(sim.size)
    run, pp = two & (kind == RUN), two & ((kind == PASS) | (kind == PEN))
    h1 = side(po, one, pd)
    return {"h1": h1[:, 0] - h1[:, 1], "pts": side(po, two, pd), "n_run": side(ones, run), "v_run": side(v, run),
            "n_pp": side(ones, pp), "v_pp": side(v, pp)}  # fmt: skip


def quantities(st: dict) -> tuple[np.ndarray, np.ndarray]:
    """h1 margin, and (games, side, [points, calls, well, rest])."""
    vr = st["v_run"].sum() / st["n_run"].sum()
    vp = st["v_pp"].sum() / st["n_pp"].sum()
    calls = st["n_run"] * vr + st["n_pp"] * vp
    well = st["v_run"] + st["v_pp"] - calls
    return st["h1"], np.stack([st["pts"], calls, well, st["pts"] - calls - well], 2)


def split(h1: np.ndarray, q: np.ndarray, gap: np.ndarray) -> dict[str, float]:
    """The give-back slope and its parts: `lead_*` the leader's own scoring, `allow_*` scoring allowed."""
    x = np.c_[np.ones(gap.size), gap]
    proj = np.linalg.pinv(x)

    def resid(y):
        return y - x @ (proj @ y)

    r1 = resid(h1)
    q = q.copy()
    for s in (0, 1):
        q[:, s] = resid(q[:, s])
    a, lead = np.abs(r1), np.where(r1 > 0, 0, 1)
    i = np.arange(gap.size)
    mine, theirs = a @ q[i, lead] / (a @ a), -(a @ q[i, 1 - lead]) / (a @ a)
    out = {"total": float(mine[0] + theirs[0]), "lead": float(mine[0]), "allow": float(theirs[0])}
    for j, name in enumerate(PARTS, 1):
        out[f"lead_{name}"], out[f"allow_{name}"] = float(mine[j]), float(theirs[j])
    return out


def real_stats(season: int) -> dict:
    rec, _, ep = load()
    r = rec.filter(c("season") == season).with_columns(sim=c("game_id").rank("dense").cast(pl.Int32) - 1)
    return half_stats(r, r["sim"].max() + 1, ep)


def job(j: tuple) -> None:
    spec, season, variant = j
    cfg = parse(spec)
    _, _, ep = load()
    pool = make_pool(cfg, season)
    cal = calibrate((spec, season))
    gap = season_games(season)["gap"].to_numpy()
    add = 4 * PLANT / cal["k"]
    half = {"clean": cfg["half"], "lead": (cfg["half"][0] + add, cfg["half"][1]), "other": (cfg["half"][0], cfg["half"][1] + add)}[variant]
    cfg = cfg | {"half": half}
    out = []
    for i, start in enumerate(range(0, REPS, CHUNK)):
        r = min(CHUNK, REPS - start)
        g = np.tile(gap, r)
        t = tilts(cfg, season, cal, gap, r, cal["lambda"])
        ev = simulate(pool, t, seed=np.random.SeedSequence([0, season, i]).generate_state(1)[0], opts=options(cfg), gap=g)
        out.append(half_stats(ev, g.size, ep) | {"gap": g})
    np.savez(path(spec, season, variant), **{k: np.concatenate([o[k] for o in out]) for k in out[0]})


def path(spec: str, season: int, variant: str):
    return CACHE / f"split_{safe(spec)}_{variant}_{season}.npz"


def pooled(frames: list[dict]) -> dict:
    return {k: np.concatenate([f[k] for f in frames]) for k in frames[0]}


def main() -> None:
    window, spec = sys.argv[1], sys.argv[2]
    seasons = WINDOWS[window]
    jobs = [(spec, s, v) for s in seasons for v in ("clean", "lead", "other") if not path(spec, s, v).exists()]
    if jobs:
        with Workers(8) as w:
            w.map(job, jobs, chunksize=1)
    real = pooled([real_stats(s) | {"gap": season_games(s)["gap"].to_numpy()} for s in seasons])
    h1, q = quantities(real)
    r = split(h1, q, real["gap"])
    fake = {}
    for v in ("clean", "lead", "other"):
        st = pooled([dict(np.load(path(spec, s, v))) for s in seasons])
        fake[v] = split(*quantities(st), st["gap"])
    rng = np.random.default_rng(0)
    n = h1.size
    boots = []
    for _ in range(2000):
        i = rng.integers(0, n, n)
        st = {k: v[i] for k, v in real.items()}
        boots.append(split(*quantities(st), st["gap"]))
    ci = {k: np.quantile([b[k] for b in boots], [0.025, 0.975]).tolist() for k in r}
    diff = {k: r[k] - fake["clean"][k] for k in r}
    dci = {k: [ci[k][0] - fake["clean"][k], ci[k][1] - fake["clean"][k]] for k in r}
    share = {k: {"share": diff[k] / diff["total"], "ci": np.quantile([(b[k] - fake["clean"][k]) / (b["total"] - fake["clean"]["total"]) for b in boots], [0.025, 0.975]).tolist()} for k in r}  # fmt: skip
    planted = {v: {k: fake[v][k] - fake["clean"][k] for k in r} for v in ("lead", "other")}
    out = {"window": window, "spec": spec, "games": n, "real": r, "real_ci": ci, "fake": fake["clean"], "diff": diff, "diff_ci": dci, "share": share, "planted": planted}  # fmt: skip
    OUT.mkdir(exist_ok=True)
    # fix 5's own file, so it never writes over the kept simulator's split
    (OUT / f"split_{window}{'_fix5' if 'half=' in spec else ''}.json").write_text(json.dumps(out, indent=1))
    print(f"{window}: {n} real games; slopes per point of first-half surprise (negative = leader gives back)")
    print(f"{'part':12s}{'real':>8s}{'95%':>18s}{'fake':>8s}{'real-fake':>10s}{'95%':>18s}{'share':>7s}{'95%':>16s}{'plant lead':>11s}{'plant other':>12s}")
    for k in r:
        print(f"{k:12s}{r[k]:8.3f}  [{ci[k][0]:6.3f},{ci[k][1]:6.3f}]{fake['clean'][k]:8.3f}{diff[k]:10.3f}  [{dci[k][0]:6.3f},{dci[k][1]:6.3f}]"
              f"{share[k]['share']:7.2f}  [{share[k]['ci'][0]:5.2f},{share[k]['ci'][1]:5.2f}]{planted['lead'][k]:11.3f}{planted['other'][k]:12.3f}")  # fmt: skip


if __name__ == "__main__":
    main()
