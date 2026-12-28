# ruff: noqa: E501
"""N31, I1221: do the link grid's 20 biggest misses by the simple rule repeat in seasons it never saw?
Design and pass rule in N31_bets.md (committed before `score` is run).

  pick   picks the 20 misses and the matched pools, and runs the power check. Reads main-era values
         (2016-2024, already opened 2026-12-25) and, of the check era, keys and sample sizes only.
  score  reads the check era's values (2006-2015) once.

Run from pcf/:  python projects/retro/batches/n31_i1221.py pick|score
"""

from __future__ import annotations

import hashlib
import io
import subprocess
import sys
from pathlib import Path

from pcf.core.seal import seal

seal()

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

c = pl.col
HERE = Path(__file__).resolve().parent
LINK = HERE.parent.parent / "maps" / "chains" / "link_model"
SEALED = LINK / "sealed"
FROZEN = "e19bed35:pcf/projects/maps/chains/link_model/forecasts.parquet"
KEYS = ["position", "a", "b"]
TOP, NEAR, SEED, DRAWS = 20, 50, 20261227, 10000
Z90, Z95 = 1.645, 1.96


class Out:
    def __init__(self, name):
        self.path, self.lines = HERE / f"{name}.txt", []

    def __call__(self, *a):
        line = " ".join(str(x) for x in a)
        self.lines.append(line)
        print(line, flush=True)

    def save(self):
        self.path.write_text("\n".join(self.lines) + "\n", encoding="utf-8")


def pool() -> pl.DataFrame:
    """Every counted sealed link (final and half-new) that also has a check-era value: the simple
    rule's frozen forecast, the main-era value, and the check era's sample size only."""
    for line in (SEALED / "SHA256.txt").read_text(encoding="utf-8").split("\n"):
        if line:
            digest, name = line.split()
            assert hashlib.sha256((SEALED / name).read_bytes()).hexdigest() == digest, name
    raw = subprocess.run(["git", "show", FROZEN], cwd=LINK, capture_output=True, check=True).stdout
    fc = pl.read_parquet(io.BytesIO(raw)).filter(
        c("part").is_in(["final", "half"]) & (c("ceo") == "")
    )
    main = pl.concat([pl.read_parquet(SEALED / f"{p}_values.parquet") for p in ("final", "half")])
    main = main.filter((c("ceo") == "") & (c("excluded") == 0)).select(*KEYS, "r", "se", "n")
    size = pl.read_parquet(SEALED / "check_values.parquet", columns=[*KEYS, "n"]).rename(
        {"n": "n_check"}
    )
    fams = pl.read_csv(LINK / "links_planned.csv").select(*KEYS, "family_a", "family_b")
    j = (
        main.join(fc.select(*KEYS, "part", "smart"), on=KEYS, how="inner")
        .join(size, on=KEYS, how="inner")
        .join(fams, on=KEYS, how="left")
    )
    j = (
        j.with_columns(miss=c("r") - c("smart"))
        .with_columns(z=c("miss").abs() / c("se"))
        .sort("z", *KEYS, descending=[True, False, False, False])
    )
    return j.with_row_index("rank")


def neighbours(j: pl.DataFrame, by_position: bool = False) -> list[np.ndarray]:
    """For each miss: the NEAR links (not misses) closest in (check-era n, main-era n), logs."""
    x = np.column_stack([np.log(j["n_check"].to_numpy()), np.log(j["n"].to_numpy())])
    x = x / x.std(0)
    pos = j["position"].to_numpy()
    out = []
    for i in range(TOP):
        d = ((x[TOP:] - x[i]) ** 2).sum(1)
        if by_position:
            d = np.where(pos[TOP:] == pos[i], d, np.inf)
        order = np.argsort(d, kind="stable")[:NEAR]
        out.append(TOP + order[np.isfinite(d[order])])
    return out


def family_weights(j: pl.DataFrame, draws: int = 2000) -> np.ndarray:
    """draws x 20 weights from resampling stat families at both ends of each miss."""
    top = j.head(TOP)
    names = sorted(set(top["family_a"]) | set(top["family_b"]))
    idx = {f: i for i, f in enumerate(names)}
    fa = np.array([idx[f] for f in top["family_a"]])
    fb = np.array([idx[f] for f in top["family_b"]])
    rng = np.random.default_rng(SEED)
    k = rng.multinomial(len(names), np.full(len(names), 1 / len(names)), size=draws)
    w = (k[:, fa] * k[:, fb]).astype(float)
    return w[w.sum(1) > 0]


def judge(hit: np.ndarray, sets: list[np.ndarray], w: np.ndarray) -> dict:
    """hit: yes/no per pool link. The misses' share less the matched and the plain random share,
    each with a 90% interval from family draws."""
    top = hit[:TOP].astype(float)
    base = {
        "matched": np.array([hit[s].mean() for s in sets]),
        "plain": np.full(TOP, hit[TOP:].mean()),
    }
    out = {"share": float(top.mean())}
    for k, b in base.items():
        d = top - b
        boot = (w @ d) / w.sum(1)
        out[k] = (
            float(b.mean()),
            float(d.mean()),
            float(np.quantile(boot, 0.05)),
            float(np.quantile(boot, 0.95)),
        )
    out["pass"] = out["matched"][2] > 0 and out["plain"][2] > 0
    return out


def hits(
    value: np.ndarray, se: np.ndarray, forecast: np.ndarray, sign: np.ndarray, z: float = Z90
) -> np.ndarray:
    off = value - forecast
    return (np.sign(off) == sign) & (np.abs(off) > z * se)


def power(j: pl.DataFrame, sets, w, out, sims: int = 400) -> None:
    """Made-up check values. Background: each link keeps the part of its main-era miss that the
    noise can't explain. Misses get kappa times their miss on top. Nothing planted: every link's
    check-era deviation is drawn afresh, so misses are no more persistent than any link."""
    miss, se = j["miss"].to_numpy(), j["se"].to_numpy()
    se_c = se * np.sqrt(j["n"].to_numpy() / j["n_check"].to_numpy())  # no check value read
    fc, sign = j["smart"].to_numpy(), np.sign(miss)
    tau2 = max(float(np.mean(miss**2 - se**2)), 1e-6)
    keep = tau2 / (tau2 + se**2)
    out(
        f"background spread of true misses (main era, noise removed): sd {np.sqrt(tau2):.3f}; median check-era se (guessed from n) {np.median(se_c):.3f}"
    )
    rng = np.random.default_rng(SEED + 1)
    worlds = [
        ("nothing planted", None),
        ("planted: every miss is real as far as main-era noise allows", 0.0),
    ]
    worlds += [
        (f"planted: misses keep {int(100 * k)}% of their main-era miss", k)
        for k in (0.25, 0.35, 0.4, 0.5, 0.75)
    ]
    for name, k in worlds:
        res, ex = [], []
        for _ in range(sims):
            noise = rng.normal(0, se_c)
            if k is None:
                dev = rng.normal(0, np.sqrt(tau2), len(miss))
            else:
                dev = keep * miss + rng.normal(0, np.sqrt(tau2 * (1 - keep)))
                if k > 0:
                    dev[:TOP] = k * miss[:TOP]
            r = judge(hits(fc + dev + noise, se_c, fc, sign), sets, w)
            res.append(r["pass"])
            ex.append((r["share"], r["matched"][0], r["matched"][1]))
        ex = np.array(ex)
        out(
            f"  {name}: share misses {100 * ex[:, 0].mean():.0f}%, matched random {100 * ex[:, 1].mean():.0f}%, excess {100 * ex[:, 2].mean():+.0f} points; passes in {100 * np.mean(res):.0f}% of {sims} draws"
        )


def pick() -> None:
    out = Out("n31_i1221_pick")
    j = pool()
    out(
        f"pool: {j.height} counted sealed links (final {j.filter(c('part') == 'final').height}, half-new {j.filter(c('part') == 'half').height}) that have a check-era value"
    )
    top = j.head(TOP)
    out(
        "the 20 biggest misses (main era 2016-2024; miss = measured less the rule, in noise units):"
    )
    for x in top.iter_rows(named=True):
        out(
            f"  {x['rank'] + 1:2d} {x['position']} | {x['a']} -> {x['b']} | rule {x['smart']:+.2f}, measured {x['r']:+.2f}, miss {x['miss']:+.2f} ({x['z']:.1f} noise units) | pairs {x['n']}, check {x['n_check']} | {x['part']}"
        )
    out(
        f"families at the two ends: {sorted(set(top['family_a']) | set(top['family_b']))}; positions {dict(top['position'].value_counts().iter_rows())}"
    )
    sets = neighbours(j)
    out(
        f"median pairs: misses {top['n'].median():.0f} / check {top['n_check'].median():.0f}; matched pools {np.median(j['n'].to_numpy()[np.concatenate(sets)]):.0f} / {np.median(j['n_check'].to_numpy()[np.concatenate(sets)]):.0f}; all {j['n'].median():.0f} / {j['n_check'].median():.0f}"
    )
    out("\npower check:")
    power(j, sets, family_weights(j), out)
    out.save()


def score() -> None:
    out = Out("n31_i1221_score")
    j = pool()
    check = pl.read_parquet(SEALED / "check_values.parquet").select(*KEYS, r_c="r", se_c="se")
    j = j.join(check, on=KEYS, how="left", maintain_order="left")
    assert j["r_c"].null_count() == 0
    fc, sign = j["smart"].to_numpy(), np.sign(j["miss"].to_numpy())
    rc, se = j["r_c"].to_numpy(), j["se_c"].to_numpy()
    w, sets = family_weights(j), neighbours(j)
    by_pos = neighbours(j, by_position=True)
    zero = np.zeros(len(fc))
    readings = [
        ("THE RULE: off the rule the same way, 90% interval clear", hits(rc, se, fc, sign), sets),
        ("same, 95% interval", hits(rc, se, fc, sign, Z95), sets),
        ("same direction only", np.sign(rc - fc) == sign, sets),
        (
            "the link itself: same sign as main era, clear of zero (90%)",
            hits(rc, se, zero, np.sign(j["r"].to_numpy())),
            sets,
        ),
        (
            "the rule's measure, random links matched on position too",
            hits(rc, se, fc, sign),
            by_pos,
        ),
    ]
    for name, h, s in readings:
        r = judge(h, s, w)
        out(f"{name}: misses {int(h[:TOP].sum())} of {TOP} ({100 * r['share']:.0f}%)")
        for k in ("matched", "plain"):
            b, d, lo, hi = r[k]
            out(
                f"    {k} random {100 * b:.1f}%, excess {100 * d:+.1f} points (90% {100 * lo:+.0f} to {100 * hi:+.0f})"
            )
    hit = hits(rc, se, fc, sign)
    rng = np.random.default_rng(SEED)
    draws = np.array([[hit[s[rng.integers(len(s))]] for s in sets] for _ in range(DRAWS)]).mean(1)
    plain = np.array(
        [hit[rng.choice(np.arange(TOP, len(hit)), TOP, replace=False)].mean() for _ in range(DRAWS)]
    )
    out(
        f"random sets of 20 with a share at least the misses': matched {np.mean(draws >= hit[:TOP].mean()):.3f}, plain {np.mean(plain >= hit[:TOP].mean()):.3f}"
    )
    one = rng.choice(np.arange(TOP, len(hit)), TOP, replace=False)
    out(f"one plain set of 20 random links: {int(hit[one].sum())} of {TOP}")
    top = j.head(TOP)
    ratio = (rc[:TOP] - fc[:TOP]) / top["miss"].to_numpy()
    out(
        f"how much of a miss is left in 2006-2015: median {100 * np.median(ratio):.0f}%, mean size {np.mean(np.abs(rc[:TOP] - fc[:TOP])):.2f} against {np.mean(np.abs(top['miss'].to_numpy())):.2f}"
    )
    j.head(TOP).with_columns(hit=pl.Series(hit[:TOP])).select(
        "position", "a", "b", "part", "smart", "r", "se", "n", "r_c", "se_c", "n_check", "hit"
    ).write_csv(HERE / "n31_i1221_top.csv", float_precision=4)
    out("\nthe 20, in the check era (2006-2015):")
    for i, x in enumerate(j.head(TOP).iter_rows(named=True)):
        out(
            f"  {i + 1:2d} {x['position']} | {x['a']} -> {x['b']} | rule {x['smart']:+.2f}; 2016-24 {x['r']:+.2f}; 2006-15 {x['r_c']:+.2f} (90% {x['r_c'] - Z90 * x['se_c']:+.2f} to {x['r_c'] + Z90 * x['se_c']:+.2f}) | {'REPEATS' if hit[i] else 'no'}"
        )
    r = judge(hit, sets, w)
    out(f"\nPASS RULE: {'YES' if r['pass'] else 'no'}")
    out.save()


if __name__ == "__main__":
    {"pick": pick, "score": score}[sys.argv[1]]()
