"""N20, I729: five autoencoder seeds, matched and averaged, against the shipped PCA. Rules: N20_bets.md."""

# ruff: noqa: E501, E702, E731, I001, N806
from __future__ import annotations

import numpy as np
import polars as pl
from scipy.optimize import linear_sum_assignment

import n20_common as N
from pcf.experts.roles_archetypes_v2 import embed as E
from pcf.experts.roles_archetypes_v2 import evaluate as V

c = pl.col


def ensemble(X: np.ndarray, seeds: range) -> tuple[E.Rung, float]:
    """The averaged rung, and the mean correlation between matched codes (how alike the seeds are)."""
    rungs = [E.fit_ae(X, seed=i) for i in seeds]
    Z = [r.f(X) for r in rungs]
    orders, alike = [], []
    for z in Z:
        R = np.array([[np.corrcoef(Z[0][:, i], z[:, j])[0, 1] if Z[0][:, i].std() > 0 and z[:, j].std() > 0 else 0.0 for j in range(E.K)] for i in range(E.K)])
        rows, cols = linear_sum_assignment(-R)
        orders.append(cols)
        if z is not Z[0]:
            alike.append(R[rows, cols][Z[0].std(0) > 0].mean())
    f = lambda A: np.mean([r.f(A)[:, o] for r, o in zip(rungs, orders, strict=True)], axis=0)
    return E.Rung("autoencoder", f, float("nan")), float(np.mean(alike))


def median_halves(sz, hz, codes, seasons) -> float:
    return float(np.nanmedian([V.halves_r(hz, sz, k, seasons) for k in codes]))


def main() -> None:
    s = N.load()
    _, h = N.D.frames()
    fit = s.filter(c("season").is_in(list(N.D.FIT)))
    X, Ex = V.rates_expo(fit)
    sc = E.Scale(X)
    arms, scores, coded = {}, {}, {}
    for name, rung in (("PCA", E.fit_pca(sc(X))), ("ensemble 0-4", None), ("ensemble 5-9", None)):
        if rung is None:
            rung, alike = ensemble(sc(X), range(0, 5) if "0-4" in name else range(5, 10))
            print(f"{name}: matched codes correlate {alike:.2f} with the first seed's")
        arms[name] = E.freeze(rung, sc, sc(X), Ex)
        R, sz, hz = V.code_checks(arms[name], s, h)
        scores[name], coded[name] = V.rung_scores(R), (sz, hz, R["code"].to_list())
        sc_ = scores[name]
        print(f"{name}: active {sc_['active']}, repeat {sc_['repeat']}, follow {sc_['follow']} (share {sc_['F']:.2f}), median halves r {sc_['H']:.3f}, persist {sc_['persist']:.3f}, position {V.position_recovery(arms[name], s, sz):.1%}")
        print("   per season (median halves r): " + ", ".join(f"{y} {median_halves(sz, hz, coded[name][2], (y,)):.3f}" for y in N.TEST))
    for name in ("ensemble 0-4", "ensemble 5-9"):
        ok = V.beats(scores[name], scores["PCA"]) and scores[name]["active"] > scores["PCA"]["active"]
        print(f"{name} against PCA: H {scores[name]['H'] - scores['PCA']['H']:+.3f}, beats() {V.beats(scores[name], scores['PCA'])}, more codes {scores[name]['active'] > scores['PCA']['active']} -> {'PASS' if ok else 'FAIL'}")

    rng = np.random.default_rng(0)
    ids = coded["PCA"][0]["gsis_id"].unique().sort()
    diffs = {n: [] for n in ("ensemble 0-4", "ensemble 5-9")}
    for _ in range(400):
        pick = pl.DataFrame({"gsis_id": ids.gather(rng.integers(0, len(ids), len(ids)))}).with_columns(copy=pl.int_range(pl.len()).cast(pl.Utf8))

        def H(name, pick=pick):
            sz, hz, act = coded[name]
            sz, hz = (d.join(pick, on="gsis_id").with_columns(gsis_id=c("gsis_id") + "_" + c("copy")).drop("copy") for d in (sz, hz))
            return median_halves(sz, hz, act, N.TEST)

        base = H("PCA")
        for n in diffs:
            diffs[n].append(H(n) - base)
    for n, d in diffs.items():
        lo, hi = np.quantile(d, [0.05, 0.95])
        print(f"{n} less PCA, median halves r, players resampled: 90% {lo:+.3f} to {hi:+.3f}")

    # earlier seasons: fit 2016-2018, score 2019-2020
    fit = s.filter(c("season") <= 2018)
    X, Ex = V.rates_expo(fit)
    sc = E.Scale(X)
    for name, rung in (("PCA", E.fit_pca(sc(X))), ("ensemble 0-4", ensemble(sc(X), range(5))[0])):
        placed = E.freeze(rung, sc, sc(X), Ex)
        sz, hz = V.coded(placed, s, h)
        A = sz.filter(c("season").is_in(list(N.EARLIER[1:]))).select([f"a{k}" for k in range(E.K)]).to_numpy()
        act = E.active_codes(A)
        print(f"earlier (fit 2016-2018, scored 2019-2020), {name}: active {len(act)}, median halves r {median_halves(sz, hz, act, (2019, 2020)):.3f}")


if __name__ == "__main__":
    main()
