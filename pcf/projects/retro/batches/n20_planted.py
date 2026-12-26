"""N20 power checks, run before the bets were committed. Every target here is synthetic (the shipped
fit, its residuals shuffled, plus a known planted effect), so no real gain of any idea is seen."""

# ruff: noqa: E501, E702, E731, I001, N806
from __future__ import annotations

import numpy as np
import polars as pl

import n20_common as N

c = pl.col
SIZE = 0.05  # the planted part, as a share of the residual variance


def check(label: str, s: pl.DataFrame, targets: list, column: str, new: list[str], sep: bool = False) -> None:
    planted = [N.plant(s, t, column, SIZE, seed=i, sep=sep) for i, t in enumerate(targets)]
    ship = N.errors(s, N.D.RN, planted, N.TEST)
    real = N.errors(s, [*N.D.RN, *new], planted, N.TEST, sep=sep)
    groups = [new] if sep else [[k, f"e_{k}"] for k in new]
    sT = N.with_separation(s, 2024) if sep else s
    if sep:
        groups = [[*new, *[f"e_{k}" for k in new], "sep_sum", "ngs_n"]]
    fake = N.errors(N.shuffled(sT, groups, 1), [*N.D.RN, *new], planted, N.TEST, sep=sep)
    # the oracle: the planted column itself beside the codes
    oracle = []
    for t in planted:
        col = (N.with_separation(s, 2024) if sep else s).select("gsis_id", "season", oracle=c(column))
        oracle.append(N.Target(t.name, t.p.join(col, on=["gsis_id", "season"], maintain_order="left"), [*t.fixed, "oracle"], t.movers))
    best = N.errors(s, N.D.RN, oracle, N.TEST)
    print(f"{label} | planted {column}\n   column beside the codes: {N.fmt(N.gain(ship, best))}\n"
          f"   through the revised space: {N.fmt(N.gain(ship, real))}\n   the same, columns shuffled: {N.fmt(N.gain(ship, fake))}")


def power(label: str, s: pl.DataFrame, targets: list, column: str, new: list[str], sep: bool = False, seeds: int = 20) -> None:
    """Across planted draws: how often the revised space's 90% interval clears zero, planted and not."""
    out = []
    for size in (SIZE, 0.10, 0.0):
        hits, gains = 0, []
        for seed in range(seeds):
            planted = [N.plant(s, t, column, size, seed=100 * seed + i, sep=sep) for i, t in enumerate(targets)]
            g = N.gain(N.errors(s, N.D.RN, planted, N.TEST), N.errors(s, [*N.D.RN, *new], planted, N.TEST, sep=sep))
            hits += g["lo"] > 0
            gains.append(g["gain"])
        out.append(f"{size:.0%} planted: passes {hits}/{seeds}, median gain {100 * np.median(gains):+.2f}%")
    print(f"{label}\n   " + "\n   ".join(out))


def i729_power(s: pl.DataFrame) -> None:
    """The ladder rule's margin (+0.03 on median halves repeat) against PCA's own sampling spread."""
    from pcf.experts.roles_archetypes_v2 import embed as E
    from pcf.experts.roles_archetypes_v2 import evaluate as V

    _, h = N.D.frames()
    fit = s.filter(c("season").is_in(list(N.D.FIT)))
    X, Ex = V.rates_expo(fit)
    sc = E.Scale(X)
    placed = E.freeze(E.fit_pca(sc(X)), sc, sc(X), Ex)
    sz, hz = V.coded(placed, s, h)
    act = E.active_codes(sz.filter(c("season").is_in(list(N.D.TEST))).select([f"a{k}" for k in range(8)]).to_numpy())

    def med(sz_, hz_):
        return float(np.median([V.halves_r(hz_, sz_, k) for k in act]))

    base = med(sz, hz)
    for share in (0.05, 0.10, 0.20):  # planted: each half's code pulled toward his season code
        hz2 = hz.join(sz.select("gsis_id", "season", *[c(f"z{k}").alias(f"s{k}") for k in act]), on=["gsis_id", "season"], how="left")
        hz2 = hz2.with_columns([((1 - share) * c(f"z{k}") + share * c(f"s{k}").fill_null(c(f"z{k}"))).alias(f"z{k}") for k in act])
        print(f"I729 planted: halves noise pulled {share:.0%} toward the season code -> H {med(sz, hz2):.3f} against {base:.3f}")
    rng = np.random.default_rng(0)
    ids = sz["gsis_id"].unique().sort()
    boots = []
    for _ in range(200):
        pick = pl.DataFrame({"gsis_id": ids.gather(rng.integers(0, len(ids), len(ids)))}).with_columns(copy=pl.int_range(pl.len()).cast(pl.Utf8))
        relabel = lambda d, pick=pick: d.join(pick, on="gsis_id").with_columns(gsis_id=c("gsis_id") + "_" + c("copy")).drop("copy")
        boots.append(med(relabel(sz), relabel(hz)))
    print(f"I729: PCA's H {base:.3f}, sampling sd over players {np.std(boots):.3f} ({len(act)} active codes)")


def main() -> None:
    s = N.load()
    print("player-seasons", s.height)
    for k in N.LEFTOVERS:
        have = s.filter(c(f"e_{k}") > 0).height
        print(f"  {k}: applies to {have} player-seasons")
    print("  NGS separation:", s.filter(c("ngs_n") > 0).height)
    new = list(N.LEFTOVERS)
    ut, mt = N.usage_targets(s), N.mover_targets(s)
    check("I709 no-noise (targets a pass snap, from screen share)", s, [ut[0]], "screen share", new)
    check("I709 no-noise (pressures, from man share)", s, [ut[3]], "man share", new)
    check("I709 movers (targets a dropback, from screen share)", s, [mt[2]], "screen share", new)
    check("I709 movers (all three, from shotgun share)", s, mt, "shotgun share", new)
    check("I700 movers' yards (from separation above average)", s, N.yard_target(s), "separation above average", N.SEP_COLS, sep=True)
    yards_all = N.yard_target(s, movers=False)
    check("I700 all pass-catchers' yards", s, yards_all, "separation above average", N.SEP_COLS, sep=True)
    power("POWER I709 no-noise, four targets pooled (shotgun share)", s, ut, "shotgun share", new)
    power("POWER I709 movers, three targets pooled (shotgun share)", s, mt, "shotgun share", new)
    power("POWER I709 movers, three targets pooled (screen share)", s, mt, "screen share", new)
    power("POWER I700 movers' yards", s, N.yard_target(s), "separation above average", N.SEP_COLS, sep=True)
    power("POWER I700 all pass-catchers' yards", s, yards_all, "separation above average", N.SEP_COLS, sep=True)
    i729_power(s)


if __name__ == "__main__":
    main()
