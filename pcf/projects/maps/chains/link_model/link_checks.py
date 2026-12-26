"""Checks run before any real link is measured (LINK_RULES "Checks before any real link").

Planted: made-up A and B on the real player-seasons of real links (only *who* has a value is taken
from the data), measured by the same code. Shuffled: real values with A swapped among players of
the same position and season; only summaries over all links are written.
Writes checks_planted.csv, checks_talent.csv and checks_shuffled.csv."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl

import link_core as core

c = pl.col
HERE = Path(__file__).resolve().parent
RHOS = (0.0, 0.05, 0.10, 0.20)
TARGET_N = (60, 120, 300, 800, 2000, 5000)
REPS = 400
SE_REPS = 25
PHI, SHARED = 0.45, 0.6  # B's repeat; how much of A is this season's B (talent and luck)


def samples(players, stats) -> list[tuple]:
    """Real links whose pair counts sit nearest each target size: (label, has_a, has_b, has_next)."""
    inputs = pl.read_csv(HERE / "inputs.csv")
    cache, out, used = {}, [], set()
    for target in TARGET_N:
        row = inputs.with_columns(d=(c("n") - target).abs()).sort("d", "position", "a", "b") \
            .filter(~(c("position") + c("a") + c("b")).is_in(list(used))).row(0, named=True)
        used.add(row["position"] + row["a"] + row["b"])
        pos = row["position"]
        if pos not in cache:
            cache[pos] = core.Position(players, pos, stats)
        p = cache[pos]
        i, j = p.names.index(row["a"]), p.names.index(row["b"])
        years = list(core.pair_seasons(core.MAIN))
        out.append((f"{pos}: {row['a']} / {row['b']}", row["n"],
                    [np.isfinite(p.values[y][:, i]) for y in years],
                    [np.isfinite(p.values[y][:, j]) for y in years],
                    [np.isfinite(p.values[y + 1][:, j]) for y in years]))
    return out


def fake_world(rng, has_a, has_b, has_next, rho: float):
    """B(s+1) = PHI B(s) + gamma a(s) + noise; A(s) = SHARED B(s) + sqrt(1 - SHARED^2) a(s).
    The partial correlation of A(s) with B(s+1), B(s) held, is exactly rho, while A shares this
    season's B, luck and all."""
    k = has_a[0].shape[0]
    gamma = rho * np.sqrt(1 - PHI**2)
    b = rng.standard_normal(k)
    xs, zs, ys = [], [], []
    for ma, mb, mn in zip(has_a, has_b, has_next):
        own = rng.standard_normal(k)
        a = SHARED * b + np.sqrt(1 - SHARED**2) * own
        nxt = PHI * b + gamma * own + np.sqrt(1 - PHI**2 - gamma**2) * rng.standard_normal(k)
        xs.append(np.where(ma, a, np.nan)[:, None])
        zs.append(np.where(mb, b, np.nan)[:, None])
        ys.append(np.where(mn, nxt, np.nan)[:, None])
        b = nxt
    return xs, zs, ys


def planted(players, stats) -> pl.DataFrame:
    rng = np.random.default_rng(11)
    rows = []
    for label, n, ha, hb, hn in samples(players, stats):
        for rho in RHOS:
            got, ses = [], []
            for rep in range(REPS):
                xs, zs, ys = fake_world(rng, ha, hb, hn, rho)
                got.append(core.link(xs, zs, ys)["r"][0, 0])
                if rep < SE_REPS:
                    ses.append(core.bootstrap_se(xs, zs, ys, seed=rep)[0, 0])
            rows.append(dict(sample=label, n=n, planted=rho, measured=float(np.mean(got)),
                             bias=float(np.mean(got) - rho), sd=float(np.std(got)),
                             mean_se=float(np.mean(ses)), reps=REPS))
            print(rows[-1], flush=True)
    return pl.DataFrame(rows)


def talent_world(players, stats) -> pl.DataFrame:
    """No direct link at all: A and B are two noisy readings of one fixed talent (share `rep` of
    each reading's variance), their season luck shared by `luck`. The partial correlation is not
    zero, because B this season is a noisy reading: it is computed by hand beside the measure."""
    rng = np.random.default_rng(12)
    label, n, ha, hb, hn = samples(players, stats)[-2]
    rows = []
    for rep_share in (0.2, 0.4, 0.6, 0.8):
        for luck in (0.0, 0.5):
            r_ab = rep_share + (1 - rep_share) * luck
            expect = rep_share * (1 - r_ab) / np.sqrt((1 - r_ab**2) * (1 - rep_share**2))
            got = []
            for _ in range(200):
                k = ha[0].shape[0]
                t = rng.standard_normal(k)
                e = [rng.standard_normal(k) for _ in range(len(ha) + 1)]
                read = [np.sqrt(rep_share) * t + np.sqrt(1 - rep_share) * x for x in e]
                xs, zs, ys = [], [], []
                for y, (ma, mb, mn) in enumerate(zip(ha, hb, hn)):
                    f = luck * e[y] + np.sqrt(1 - luck**2) * rng.standard_normal(k)
                    a = np.sqrt(rep_share) * t + np.sqrt(1 - rep_share) * f
                    xs.append(np.where(ma, a, np.nan)[:, None])
                    zs.append(np.where(mb, read[y], np.nan)[:, None])
                    ys.append(np.where(mn, read[y + 1], np.nan)[:, None])
                got.append(core.link(xs, zs, ys)["r"][0, 0])
            rows.append(dict(sample=label, n=n, repeat=rep_share, shared_luck=luck,
                             expected=float(expect), measured=float(np.mean(got))))
            print(rows[-1], flush=True)
    return pl.DataFrame(rows)


def shuffle_within(xs: list, rng) -> list:
    out = []
    for x in xs:
        y = x.copy()
        for j in range(x.shape[1]):
            i = np.flatnonzero(np.isfinite(x[:, j]))
            y[i, j] = x[rng.permutation(i), j]
        out.append(y)
    return out


def shuffled(players, stats) -> pl.DataFrame:
    inputs = pl.read_csv(HERE / "inputs.csv")
    rng = np.random.default_rng(13)
    rows = []
    for pos in core.link_spec.POSITIONS:
        p = core.Position(players, pos, stats)
        mine = inputs.filter(c("position") == pos)
        i = np.array([p.names.index(a) for a in mine["a"]])
        j = np.array([p.names.index(b) for b in mine["b"]])
        xs, zs, ys = core.tables_for(p, core.MAIN)
        for draw in range(3):
            sx = shuffle_within(xs, rng)
            r = core.link(sx, zs, ys)["r"][i, j]
            se = core.bootstrap_se(sx, zs, ys, seed=draw)[i, j]
            ok = np.isfinite(r) & np.isfinite(se) & (se > 0)
            z = r[ok] / se[ok]
            rows.append(dict(position=pos, draw=draw, links=int(ok.sum()),
                             mean_r=float(r[ok].mean()), sd_r=float(r[ok].std()),
                             mean_se=float(se[ok].mean()), sd_z=float(z.std()),
                             share_beyond_1_96=float((np.abs(z) > 1.96).mean())))
            print(rows[-1], flush=True)
    return pl.DataFrame(rows)


def main() -> None:
    players, stats = core.load_players(), core.read_stats()
    planted(players, stats).write_csv(HERE / "checks_planted.csv", float_precision=5)
    talent_world(players, stats).write_csv(HERE / "checks_talent.csv", float_precision=5)
    shuffled(players, stats).write_csv(HERE / "checks_shuffled.csv", float_precision=5)


if __name__ == "__main__":
    main()
