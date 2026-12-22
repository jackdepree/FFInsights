"""Step 2, the noise ceiling for single players: how much of R1's range score a hindsight width or
shape by player could remove, how much of that is overfit, and the fit noise."""

from __future__ import annotations

import numpy as np
import od
import polars as pl

c = pl.col
GRID = np.array([0.4, 0.55, 0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.4, 1.6, 2.0])
MIN_GAMES = 6


def losses(d: pl.DataFrame) -> dict[str, np.ndarray]:
    """Each row's q10 loss and q90 loss under every stretch of its own half-width."""
    y = d["y"].to_numpy()
    q10, q50, q90 = (d[n].to_numpy() for n in ("q10", "q50", "q90"))
    out = {}
    for name, q, lv in (("lo", q10, 0.1), ("hi", q90, 0.9)):
        new = q50[None, :] + GRID[:, None] * (q - q50)[None, :]
        err = y[None, :] - new
        out[name] = np.maximum(lv * err, (lv - 1) * err)
    err = y - q50
    out["mid"] = 0.5 * np.abs(err)
    return out


def oracle(d: pl.DataFrame, group: np.ndarray, both: bool, fit: np.ndarray, score: np.ndarray) -> float:
    """% of the range score removed on `score` rows by the best stretch per group, chosen on the
    group's `fit` rows. both=False: one width; True: floor and ceiling apart."""
    ls = losses(d)
    uniq, g = np.unique(group, return_inverse=True)
    totals = {}
    for k in ("lo", "hi"):
        totals[k] = np.zeros((len(uniq), len(GRID)))
        np.add.at(totals[k], g[fit], ls[k].T[fit])
    seen = np.zeros(len(uniq), bool)
    seen[g[fit]] = True
    one = int(np.where(GRID == 1.0)[0][0])
    if both:
        pick = {k: np.where(seen, totals[k].argmin(1), one) for k in ("lo", "hi")}
    else:
        p = np.where(seen, (totals["lo"] + totals["hi"]).argmin(1), one)
        pick = {"lo": p, "hi": p}
    n = np.arange(len(g))
    new = ls["lo"][pick["lo"][g], n] + ls["hi"][pick["hi"][g], n] + ls["mid"]
    old = ls["lo"][one] + ls["hi"][one] + ls["mid"]
    return float(100 * (1 - new[score].sum() / old[score].sum()))


def main() -> None:
    f = od.frame()
    r1 = pl.read_parquet(od.CACHE / "base_r1.parquet").sort("gsis_id", "week_id")
    r1 = r1.join(od.tiers(f.filter(c("week_id") >= 201901).select(
        *od.KEYS, "position", "week_id", "mean")).select(*od.KEYS, "tier"), on=od.KEYS)
    r1 = r1.with_columns(n=pl.len().over("gsis_id", "season"),
                         half=pl.int_range(pl.len()).over("gsis_id", "season") % 2)
    d = r1.filter(c("n") >= MIN_GAMES)
    everything = np.ones(d.height, bool)
    player = (d["gsis_id"] + d["season"].cast(pl.String)).to_numpy()
    print(f"rows {d.height} of {r1.height} (players with {MIN_GAMES}+ scored games in the season)")
    rng = np.random.default_rng(0)
    key = d["position"] + d["season"].cast(pl.String) + d["tier"].cast(pl.String)

    def shuffled_players() -> np.ndarray:
        out = player.copy()
        for k in np.unique(key.to_numpy()):
            i = np.where(key.to_numpy() == k)[0]
            out[i] = player[rng.permutation(i)]
        return out

    for both, label in ((False, "one width per player-season"), (True, "floor and ceiling apart")):
        real = oracle(d, player, both, everything, everything)
        null = [oracle(d, shuffled_players(), both, everything, everything) for _ in range(od.COPIES)]
        print(f"hindsight {label}: removes {real:.2f}%; the same with players shuffled "
              f"{np.mean(null):.2f}% (max {np.max(null):.2f}%), so {real - np.mean(null):.2f} "
              f"points are the player's own")
        half = d["half"].to_numpy()
        for a, b in ((0, 1), (1, 0)):
            v = oracle(d, player, both, half == a, half == b)
            print(f"   chosen on half {a}, scored on the other: {v:+.2f}%")
    for name, g in (("position x tier x season", key.to_numpy()),
                    ("position x season", (d["position"] + d["season"].cast(pl.String)).to_numpy())):
        print(f"hindsight width by {name} (calibration room): "
              f"{oracle(d, g, True, everything, everything):.2f}%")

    # fit noise: the offsets from resampled past weeks
    base = r1["loss"].mean()
    mean = f.filter(c("week_id") >= 201901).select(*od.KEYS, "mean")
    p = od.tiers(mean.join(f.select(*od.KEYS, "y", "position", "season", "week_id"), on=od.KEYS))
    weeks = sorted(p["week_id"].unique().to_list())
    scores = []
    from pcf.baselines.common import fit_offsets, with_ranges

    for seed in range(8):
        rs = np.random.default_rng(seed + 1)
        out = []
        for step in weeks:
            if step < od.FIRST_WEEK:
                continue
            past = [w for w in weeks if w < step]
            draw = pl.DataFrame({"week_id": rs.choice(past, len(past))}, schema={"week_id": p["week_id"].dtype})
            resid = draw.join(p.filter(c("y").is_not_null() & c("y").is_not_nan()), on="week_id")
            resid = resid.select("position", "tier", resid=c("y") - c("mean"),
                                 weight=0.5 ** ((step // 100 - c("season")) / od.HALF_LIFE))
            off = fit_offsets(resid, ["position", "tier"])
            out.append(with_ranges(p.filter(c("week_id") == step), off, ["position", "tier"]))
        s = od.with_loss(pl.concat(out).filter(c("y").is_not_null() & c("y").is_not_nan()))
        scores.append(od.on_rows(s, f)["loss"].mean())
    print(f"fit noise (past weeks resampled, 8 seeds): score {min(scores):.4f} to {max(scores):.4f} "
          f"around {base:.4f}, spread {100 * (max(scores) - min(scores)) / base:.2f}%")
    # repeatability of the size of a player's misses
    m = r1.with_columns(z=(c("y") - c("q50")).abs() / (c("q90") - c("q10")))
    s = m.group_by("gsis_id", "season", "position", "half").agg(c("z").mean(), k=pl.len())
    w = s.pivot("half", index=["gsis_id", "season", "position"], values=["z", "k"])
    w = w.filter((c("k_0") >= 4) & (c("k_1") >= 4))
    print("split-half repeat of a player's miss size (miss / range width):", {
        pos: round(float(np.corrcoef(g["z_0"], g["z_1"])[0, 1]), 3)
        for (pos,), g in w.group_by("position", maintain_order=True)}, "n", w.height)


if __name__ == "__main__":
    main()
