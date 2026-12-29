# ruff: noqa: E501
"""Does a split carry (RULES.md)? `python carry.py plant`, then `python carry.py open` if it passed."""

from __future__ import annotations

import json
import sys

import common as C
import numpy as np
import plant
import polars as pl

from pcf.config import get_config

c = pl.col
BOOT = 500


def load() -> pl.DataFrame:
    """Every pass play with a passer: its value parts, formation and pocket."""
    p = pl.read_parquet(get_config().zone("interim") / "voe_share_design" / "priced.parquet",
                        columns=["game_id", "play_id", "q", "sack", "targeted", "y", "sresid"]).drop_nulls("q")  # fmt: skip
    d = C.dropbacks().select("game_id", "play_id", "season", "week", "team", "shotgun", "is_qb_out_of_pocket")
    p = p.with_columns(c("play_id").cast(pl.Int64)).join(d, on=["game_id", "play_id"])
    sack = c("sack") == 1
    return p.select(
        "game_id", "season", "week", "team", "q", "shotgun", out=c("is_qb_out_of_pocket").fill_null(False),
        sack=sack.cast(pl.Float64),
        pas=pl.when(sack).then(0.0).when(c("targeted")).then(0.5 * c("y")).otherwise(c("y")),
        sv=pl.when(sack).then(c("sresid")).otherwise(0.0)).sort("season", "q", "week", "game_id")  # fmt: skip


def games(p: pl.DataFrame) -> pl.DataFrame:
    """One row per passer-game with the sums a split needs."""
    s = c("sv")
    return p.group_by("q", "season", "week", "game_id", "team").agg(
        n=pl.len(), pas=c("pas").sum(), gun=s.filter(c("shotgun") == 1).sum(), under=s.filter(c("shotgun") == 0).sum(),
        out_gun=s.filter(c("out") & (c("shotgun") == 1)).sum(), out_under=s.filter(c("out") & (c("shotgun") == 0)).sum(),
    ).sort("q", "season", "week", "game_id")  # fmt: skip


def splits(one: float, form: tuple) -> dict:
    """name: (shotgun share, under-center share, share outside the pocket or None)."""
    out = {"plain": (1.0, 1.0, None), "one split": (one, one, None), "by formation": (*form, None),
           "CEO, formation": (0.30, 0.10, None), "CEO, with pocket": (0.30, 0.10, 0.85)}  # fmt: skip
    for s in (0.0, 0.25, 0.5, 0.75):
        out[f"s={s}"] = (s, s, None)
    return out


class Carry:
    def __init__(self, g: pl.DataFrame):
        g = g.with_columns(odd=(pl.int_range(pl.len()).over("q", "season") % 2))
        keys = ["pas", "gun", "under", "out_gun", "out_under", "n"]
        self.year = g.group_by("q", "season").agg(*[c(k).sum() for k in keys], team=c("team").mode().sort().first()).sort("q", "season")
        half = g.group_by("q", "season", "odd").agg(*[c(k).sum() for k in keys])
        self.half = half.filter(c("odd") == 0).join(half.filter(c("odd") == 1), on=["q", "season"], suffix="_b").sort("q", "season")
        self.half = self.half.filter(c("n") + c("n_b") >= 150)
        y = self.year.filter(c("n") >= 150).with_row_index("i")
        prev = y.sort("q", "season").with_columns(before=c("i").shift(1).over("q"), team0=c("team").shift(1).over("q"))
        self.pairs = prev.filter(c("before").is_not_null() & (c("team") != c("team0")))
        self.y = y

    def value(self, t: pl.DataFrame, split, suffix="") -> np.ndarray:
        g, u, o = split
        v = {k: t[k + suffix].to_numpy() for k in ("pas", "gun", "under", "out_gun", "out_under", "n")}
        sack = g * v["gun"] + u * v["under"]
        if o is not None:
            sack = sack + (o - g) * v["out_gun"] + (o - u) * v["out_under"]
        return (v["pas"] + sack) / v["n"]

    def run(self, table: dict, rng) -> dict:
        i, j = self.pairs["before"].to_numpy(), self.pairs["i"].to_numpy()
        who_t = self.pairs["q"].to_numpy().astype(str)
        who_g = self.half["q"].to_numpy().astype(str)
        data = {"team": (who_t, {k: (self.value(self.y, s)[i], self.value(self.y, s)[j]) for k, s in table.items()}),
                "game": (who_g, {k: (self.value(self.half, s), self.value(self.half, s, "_b")) for k, s in table.items()})}  # fmt: skip
        out = {}
        for m, (who, vals) in data.items():
            names = np.unique(who)
            rows = [np.flatnonzero(who == n) for n in names]
            draws = [np.concatenate([rows[x] for x in rng.integers(0, len(names), len(names))]) for _ in range(BOOT)]

            def r(a, b, k):
                return float(np.corrcoef(a[k], b[k])[0, 1])

            base = vals["plain"]
            b0 = r(*base, slice(None))
            boot0 = np.array([r(*base, k) for k in draws])
            out[m] = {"n": len(who), "men": len(names)}
            for k, (a, b) in vals.items():
                d = np.array([r(a, b, x) for x in draws]) - boot0
                out[m][k] = {"r": r(a, b, slice(None)), "gain": r(a, b, slice(None)) - b0,
                             "range": np.quantile(d, [0.1, 0.9]).tolist()}  # fmt: skip
        return out


def run_plant(n: int = 200):
    """Sacks redrawn from the situation chance plus lasting effects; passing plays stay real."""
    d = C.outcome("all")
    cells = C.Cells(d)
    cols = {"q": d["qb"], "l": d["line"].cast(str), "c": d["caller"], "ts": d["team"] + "|" + d["season"].cast(str)}
    cells.names = {k: np.unique(v.to_numpy().astype(str)) for k, v in cols.items()}
    chance = d["y"].to_numpy() - d["res"].to_numpy()
    p = load()
    pool = p.filter(c("sack") == 1)["sv"].to_numpy()
    passes = games(p.filter(c("sack") == 0)).drop("gun", "under", "out_gun", "out_under")
    keys = d.select(q="qb", game_id="game_id", gun=c("shotgun") == 1)
    shares = (0.50, 0.35, 0.15)
    table = splits(0.5, (0.40, 0.35))
    found = {m: {k: [] for k in table if k != "plain"} for m in ("team", "game")}
    for draw in range(n):
        rng = np.random.default_rng([99, draw])
        z = plant.terms_z(rng, cells)[0]
        var = [s * plant.TOTAL for s in shares] + [plant.SEASON]
        eff = sum(np.sqrt(v) / 100 * z[k][cells.id[k]] for k, v in zip(C.TERMS, var, strict=True))[cells.cell]
        hit = rng.random(d.height) < np.clip(chance + eff, 0, 1)
        val = np.where(hit, rng.choice(pool, d.height), 0.0)
        s = keys.with_columns(v=pl.Series(val), k=pl.Series(hit)).group_by("q", "game_id").agg(
            g=c("v").filter(c("gun")).sum(), u=c("v").filter(~c("gun")).sum(), ns=c("k").sum())  # fmt: skip
        g = passes.join(s, on=["q", "game_id"], how="left").with_columns(
            n=c("n") + c("ns").fill_null(0), gun=c("g").fill_null(0.0), under=c("u").fill_null(0.0),
            out_gun=pl.lit(0.0), out_under=pl.lit(0.0)).sort("q", "season", "week", "game_id")  # fmt: skip
        res = Carry(g).run(table, rng)
        for m in found:
            for k in found[m]:
                found[m][k].append([res[m][k]["gain"], *res[m][k]["range"]])
    out = {}
    for m in found:
        out[m] = {}
        for k, rows in found[m].items():
            a = np.array(rows)
            up = a[:, 0].mean() > 0
            out[m][k] = {"average_gain": float(a[:, 0].mean()), "found": float(np.mean(a[:, 1] > 0 if up else a[:, 2] < 0))}
    print(json.dumps(out, indent=1))
    (C.OUT / "plant_carry.json").write_text(json.dumps(out))


def run_open():
    """Only what the planted check cleared: game to game, 2016-2024. Team to team stays closed.
    The one split is 0.5 (RULES: I1670 wasn't found); 0.9 (S1's figure) is printed beside, added
    after it was seen."""
    table = splits(0.5, (0.40, 0.35)) | {"s=0.9 (S1, added)": (0.9, 0.9, None)}
    out = Carry(games(load())).run(table, np.random.default_rng(3))["game"]
    print(json.dumps(out, indent=1))
    (C.OUT / "carry.json").write_text(json.dumps(out))


if __name__ == "__main__":
    if sys.argv[1] == "plant":
        run_plant()
    else:
        run_open()
