"""Step 1, the gate: R1, the I992 blend and the ECR bar at their reported range scores, with 80%
coverage by position and tier. Also checks the quantile fit against an exact solver."""

from __future__ import annotations

import numpy as np
import od
import polars as pl
from sklearn.linear_model import QuantileRegressor

c = pl.col
KEYS = od.KEYS


def bar(f: pl.DataFrame) -> pl.DataFrame:
    b = od.load("bars").filter((c("variant") == "ecr_lasso_half") & c("y").is_not_null())
    b = b.select(*KEYS, "mean", "q10", "q50", "q90", "y").join(od.on_rows_keys(), on=KEYS, how="semi")
    b = b.join(f.select(*KEYS, "position", "season", "week_id"), on=KEYS)
    return od.with_loss(b.filter(c("season").is_in(od.TEST)))


def blend(b: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    """06_ecr_tests' I992: the bar's quantiles moved by k x (R2 - bar), k from earlier weeks."""
    all_bar = od.load("bars").filter((c("variant") == "ecr_lasso_half") & c("y").is_not_null())
    f = od.load("model_frame").select(*KEYS, "position", "week_id", "season")
    ours = od.load("mean_R2_half").rename({"mean": "ours"})
    j = all_bar.select(*KEYS, "mean", "q10", "q50", "q90", "y").join(f, on=KEYS).join(ours, on=KEYS)
    j = j.sort("week_id", *KEYS)
    grid = np.linspace(0, 1, 21)
    out, ks = [], {}
    for p in od.POSITIONS:
        g = j.filter(c("position") == p)
        week, y = g["week_id"].to_numpy(), g["y"].to_numpy()
        q = [g[n].to_numpy() for n in ("q10", "q50", "q90")]
        d = (g["ours"] - g["mean"]).to_numpy()
        loss = np.array([od.pinball_np(y, *[v + k * d for v in q]) for k in grid])
        k_row = np.zeros(g.height)
        for w in np.unique(week):
            past = week < w
            if past.sum() >= 200:
                k_row[week == w] = grid[loss[:, past].sum(axis=1).argmin()]
        ks[p] = round(float(k_row[week >= od.FIRST_WEEK].mean()), 2)
        out.append(g.with_columns(k=pl.Series(k_row)))
    j = pl.concat(out).with_columns(s=c("k") * (c("ours") - c("mean")))
    j = j.with_columns(q10=c("q10") + c("s"), q50=c("q50") + c("s"), q90=c("q90") + c("s"),
                       mean=c("mean") + c("s"))
    return od.with_loss(j).join(b.select(KEYS), on=KEYS, how="semi"), ks


def show(name: str, d: pl.DataFrame, reported: float) -> None:
    print(f"{name}: rows {d.height} score {d['loss'].mean():.4f} (reported {reported:.4f}) "
          f"cover {d['cover'].mean():.3f}")


def main() -> None:
    f = od.frame()
    r1 = od.on_rows(od.ranges(f.filter(c("week_id") >= 201901).select(*KEYS, "mean"), f), f)
    b = bar(f)
    bl, ks = blend(b)
    show("R1", r1, 1.2437)
    show("ECR bar", b, 1.2417)
    show("I992 blend", bl, 1.2354)
    print("blend vs bar", od.fmt(od.compare(bl, b)), "(reported +0.51%)  k", ks)
    print("R1 vs bar", od.fmt(od.compare(r1, b)), "(reported -0.16%)")
    r1.write_parquet(od.CACHE / "base_r1.parquet")
    b.write_parquet(od.CACHE / "base_bar.parquet")
    bl.write_parquet(od.CACHE / "base_blend.parquet")

    tier = od.tiers(f.filter(c("week_id") >= 201901).select(*KEYS, "position", "week_id", "mean"))
    print("\n80% coverage by position and tier (R1 | ECR bar | blend)")
    for name, d in (("R1", r1), ("bar", b), ("blend", bl)):
        t = d.join(tier.select(*KEYS, "tier"), on=KEYS)
        g = t.group_by("position", "tier").agg(n=pl.len(), cover=c("cover").mean()).sort(
            "position", "tier")
        print(name, {f"{p}{k}": (n, round(v, 3)) for p, k, n, v in g.rows()})
        print(name, "by position", dict(t.group_by("position").agg(c("cover").mean()).sort("position").rows()),
              "by season", dict(t.group_by("season").agg(c("cover").mean()).sort("season").rows()))

    # the quantile fit against an exact linear-program solver, on one position's misses
    g = f.filter((c("position") == "WR") & c("y").is_not_null() & (c("week_id") >= 201901)
                 & (c("week_id") < 202101))
    t = od.tiers(g.select(*KEYS, "position", "week_id", "mean", "y"))
    x = od.base_design(t["mean"].to_numpy(), t["tier"].to_numpy())
    y = (t["y"] - t["mean"]).to_numpy()
    w = np.ones(len(y))
    for lv in od.LEVELS:
        mm = od.fit_q(x, y, w, lv)
        lp = QuantileRegressor(quantile=lv, alpha=0, fit_intercept=False, solver="highs").fit(x, y)
        loss = lambda beta: np.maximum(lv * (y - x @ beta), (lv - 1) * (y - x @ beta)).mean()  # noqa
        print(f"q{int(lv * 100)}: fit loss {loss(mm):.5f}, exact {loss(lp.coef_):.5f}, n {len(y)}")


if __name__ == "__main__":
    main()
