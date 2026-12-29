# ruff: noqa: E501
"""Claude's two designs: I1740 (same answer everywhere) and I1741 (one swap at a time).

`python designs.py plant` then, for whatever passed, `python designs.py open invariant swap`.
"""

from __future__ import annotations

import json
import sys

import common as C
import numpy as np
import plant
import polars as pl
from scipy.stats import chi2

c = pl.col
K = 400  # dropbacks of league average added to an owner's past rate
ERAS = {"2017-2019": (2017, 2019), "2020-2022": (2020, 2022), "2023-2024": (2023, 2024)}


class Frame:
    def __init__(self):
        self.d = C.outcome("all")
        self.cells = C.Cells(self.d)
        cols = {"q": self.d["qb"], "l": self.d["line"].cast(str), "c": self.d["caller"],
                "ts": self.d["team"] + "|" + self.d["season"].cast(str)}  # fmt: skip
        self.cells.names = {k: np.unique(v.to_numpy().astype(str)) for k, v in cols.items()}
        self.noise = C.Noise(self.d)

    def planted(self, i: int, share) -> pl.Series:
        rng = np.random.default_rng([77, i])
        z = plant.terms_z(rng, self.cells)[0]
        total = plant.TOTAL if share else 0.0
        y = C.planted(self.cells, self.noise, rng, z, share or (1 / 3,) * 3, total, plant.SEASON if share else 0.0)
        return pl.Series("res", y)


# ---------------------------------------------------------------- I1740
def invariant_table(d: pl.DataFrame) -> pl.DataFrame:
    """Cells of 100+ dropbacks, 2017 on, with each owner's shrunk rate in earlier seasons."""
    cells = d.group_by("qb", "team", "season", "line", "caller").agg(y=c("res").mean(), n=pl.len())
    for key, name in (("qb", "pq"), ("line", "pl"), ("caller", "pc")):
        by = d.group_by(key, "season").agg(s=c("res").sum(), m=pl.len()).sort(key, "season")
        past = pl.concat([by.filter(c("season") < s).group_by(key).agg(s=c("s").sum(), m=c("m").sum())
                          .with_columns(season=pl.lit(s, cells["season"].dtype)) for s in range(2017, 2025)])  # fmt: skip
        cells = cells.join(past.select(key, "season", (c("s") / (c("m") + K)).alias(name)), on=[key, "season"], how="left")
    last = cells.sort("season").group_by("qb", maintain_order=True).agg(season=c("season"), team=c("team"))
    moved = []
    for qb, seasons, teams in last.iter_rows():
        for s, t in zip(seasons, teams, strict=True):
            before = [(a, b) for a, b in zip(seasons, teams, strict=True) if a < s]
            if before:
                latest = max(a for a, _ in before)
                moved.append((qb, s, t, t not in [b for a, b in before if a == latest]))
    moved = pl.DataFrame(moved, schema=["qb", "season", "team", "moved"], orient="row").unique(["qb", "season", "team"])
    moved = moved.with_columns(c("season").cast(cells["season"].dtype))
    return cells.join(moved, on=["qb", "season", "team"], how="left").filter((c("season") >= 2017) & (c("n") >= 100)).with_columns(
        c("pq", "pl", "pc").fill_null(0.0)).sort("season", "qb", "team")  # fmt: skip


def wls(t: pl.DataFrame):
    X = np.column_stack([np.ones(t.height), t["pq"], t["pl"], t["pc"]])
    w = t["n"].to_numpy().astype(float)
    y = t["y"].to_numpy()
    A = np.linalg.pinv(X.T @ (w[:, None] * X))
    b = A @ (X.T @ (w * y))
    e = y - X @ b
    V = A @ (X.T @ ((w * e)[:, None] ** 2 * X)) @ A  # robust
    return b[1:], np.diag(V)[1:]


def invariant(d: pl.DataFrame) -> dict:
    t = invariant_table(d)
    groups = {k: t.filter(c("season").is_between(*v)) for k, v in ERAS.items()}
    moves = {"moved": t.filter(c("moved") == True), "stayed": t.filter(c("moved") == False)}  # noqa: E712
    fits = {k: wls(v) for k, v in (groups | moves).items()}
    out = {"pooled": wls(t)[0].tolist(), "pooled_se": np.sqrt(wls(t)[1]).tolist(),
           "n": {k: v.height for k, v in (groups | moves).items()},
           "slopes": {k: v[0].tolist() for k, v in fits.items()},
           "se": {k: np.sqrt(v[1]).tolist() for k, v in fits.items()}}  # fmt: skip
    passes = []
    for j in range(3):
        ok = all(v[0][j] > 0 for v in fits.values())
        for keys in (list(ERAS), list(moves)):
            b = np.array([fits[k][0][j] for k in keys])
            w = 1 / np.array([fits[k][1][j] for k in keys])
            Q = float(np.sum(w * (b - np.sum(w * b) / w.sum()) ** 2))
            ok = ok and chi2.sf(Q, len(keys) - 1) > 0.10
        passes.append(bool(ok))
    out["passes"] = passes
    return out


# ---------------------------------------------------------------- I1741
def swap_table(d: pl.DataFrame):
    main = d.group_by("team", "season", "qb").len().sort(["team", "season", "len", "qb"], descending=[False, False, True, False]).group_by(
        "team", "season", maintain_order=True).agg(main=c("qb").first())  # fmt: skip
    t = d.group_by("team", "season").agg(y=c("res").mean(), n=pl.len(), line=c("line").first(), caller=c("caller").first()).join(main, on=["team", "season"])
    return t.sort("team", "season"), float(d["res"].var())


def swap(d: pl.DataFrame) -> dict:
    t, v = swap_table(d)
    nxt = t.with_columns(season=c("season") - 1)
    p = t.join(nxt, on=["team", "season"], suffix="_next").sort("team", "season")
    p = p.with_columns(d2=(c("y_next") - c("y")) ** 2, noise=v / c("n") + v / c("n_next"),
                       q=c("main") != c("main_next"), l=c("line") != c("line_next"), c_=c("caller") != c("caller_next"))  # fmt: skip
    groups = {"none": ~c("q") & ~c("l") & ~c("c_"), "q": c("q") & ~c("l") & ~c("c_"), "l": ~c("q") & c("l") & ~c("c_"),
              "c": ~c("q") & ~c("l") & c("c_")}  # fmt: skip
    g = {k: p.filter(e) for k, e in groups.items()}
    mean = {k: float(((x["d2"] - x["noise"]).mean()) * 1e4) for k, x in g.items()}
    raw = {k: float(x["d2"].mean() * 1e4) for k, x in g.items()}
    return {"pairs": {k: x.height for k, x in g.items()}, "squared_change_less_noise": mean, "raw_squared_change": raw,
            "excess": {k: mean[k] - mean["none"] for k in "qlc"}, "excess_raw": {k: raw[k] - raw["none"] for k in "qlc"}}  # fmt: skip


def run_plant(f: Frame, n: int = 200):
    sw = {"planted": [], "null": []}
    for i in range(n):
        for key, share in (("planted", (0.50, 0.35, 0.15)), ("null", None)):
            d = f.d.with_columns(f.planted(i, share))
            sw[key].append(swap(d)["excess"]["q"])
    bar = float(np.quantile(sw["null"], 0.9))
    out = {"swap_bar": bar, "swap_found": float(np.mean(np.array(sw["planted"]) > bar)),
           "swap_planted_middle": float(np.median(sw["planted"])), "swap_planted_80": np.quantile(sw["planted"], [0.1, 0.9]).tolist()}  # fmt: skip
    print(out, flush=True)
    passes = np.array([invariant(f.d.with_columns(f.planted(i, (0.50, 0.35, 0.0))))["passes"] for i in range(n)])
    out["invariant_found"] = float(np.mean(passes[:, 0] & ~passes[:, 2]))
    out["invariant_q_passes"] = float(passes[:, 0].mean())
    out["invariant_zero_owner_passes"] = float(passes[:, 2].mean())
    print(out)
    (C.OUT / "plant_designs.json").write_text(json.dumps(out))


if __name__ == "__main__":
    f = Frame()
    if sys.argv[1] == "plant":
        run_plant(f)
    else:
        out = {k: {"invariant": invariant, "swap": swap}[k](f.d) for k in sys.argv[2:]}
        (C.OUT / "designs.json").write_text(json.dumps(out))
        print(json.dumps(out, indent=1))
