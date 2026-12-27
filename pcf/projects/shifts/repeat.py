# ruff: noqa: E501
"""Plain repeat cards (SHIFT-S3, S4): each lineman's own on/off gap this season against last
season's, for men who played for one team in both. Run a card after committing it:

    PYTHONPATH=src python projects/shifts/repeat.py <card.yaml>

The gap: off minus on within the same game, situation and offense held with one set of pooled
effects, his own error clustered by game. The correlation is taken within position and season."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl
import yaml

from pcf.config import get_config
from pcf.validation import kit, on_off

c = pl.col
H = Path(__file__).resolve().parents[1] / "autopilot"
TABLES = "outputs/autopilot/tables"


def gaps(card: dict, root: Path, seasons=range(2016, 2025)) -> pl.DataFrame:
    """One row per lineman and season: gap, its error, the weight behind it and `stayed`."""
    spec = {
        "plays": f"{TABLES}/plays/9524a1ae5f273a34/table.parquet",
        "men": f"{TABLES}/men/3edeb429baf24816/table.parquet",
        "side": "d", "groups": ["edge", "interior"], "label": {"column": "prod", "top": 40},
        "outcome": card["outcome"], "filter": card["filter"], "hold": ["situation", "offense"],
        "skip_first": False, "off_share": [0.10, 0.60],
    }  # fmt: skip
    d = on_off.build(spec, root, list(seasons), kit.need)
    k = d.th.shape[1]
    A = np.zeros((1 + k, 1 + k))
    A[0, 0], A[0, 1:], A[1:, 0], A[1:, 1:] = d.tt.sum(), d.th.sum(0), d.th.sum(0), d.hh.sum(0)
    held = np.linalg.pinv(A) @ np.r_[d.ty.sum(), d.hy.sum(0)]
    y = d.ty - d.th @ held[1:]
    f = pl.DataFrame({"man": d.man, "season": d.season, "grp": d.grp, "tt": d.tt, "y": y})
    f = f.with_columns(gap=c("y").sum().over("man", "season") / c("tt").sum().over("man", "season"))
    g = f.group_by("man", "season").agg(
        grp=c("grp").first(), w=c("tt").sum(), gap=c("gap").first(), n=pl.len(),
        u2=((c("y") - c("tt") * c("gap")) ** 2).sum(),
    )  # fmt: skip
    g = g.filter(c("n") > 1).with_columns(
        se=(c("u2") * c("n") / (c("n") - 1)).sqrt() / c("w"),
        gsis_id=pl.Series([d.ids[i] for i in g.filter(c("n") > 1)["man"]]),
    )
    men = kit._read(root, spec["men"]).select("season", "gsis_id", "stayed")
    return g.join(men, on=["season", "gsis_id"], how="left").sort("season", "gsis_id")


def pairs(g: pl.DataFrame, floor: float) -> pl.DataFrame:
    g = g.filter(c("w") >= floor)
    last = g.select("gsis_id", season=c("season") + 1, grp="grp", was="gap", se_was="se")
    return (
        g.filter(c("stayed") == 1)
        .join(last, on=["gsis_id", "season", "grp"])
        .sort("season", "gsis_id")
    )


def centre(x: np.ndarray, cell: np.ndarray) -> np.ndarray:
    n = np.bincount(cell)
    return x - (np.bincount(cell, x) / np.maximum(n, 1))[cell]


def corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / np.sqrt((a @ a) * (b @ b)))


def judge(a, b, cell, man, seed: int, reps: int = 400) -> dict:
    rng = np.random.default_rng(seed)
    r = corr(centre(a, cell), centre(b, cell))
    x, z = centre(a, cell), centre(b, cell)
    rows = [np.flatnonzero(man == m) for m in np.unique(man)]
    boot = []
    for _ in range(reps):
        ix = np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))])
        boot.append(corr(x[ix], z[ix]))
    copies = []
    for _ in range(kit.COPIES):
        order = np.lexsort((rng.random(len(a)), cell))
        shuffled = np.empty_like(a)
        shuffled[np.lexsort((np.arange(len(a)), cell))] = a[order]
        copies.append(corr(centre(shuffled, cell), z))
    lo, hi = np.quantile(boot, [0.05, 0.95])
    beaten = int(sum(r > v for v in copies))
    return {"gain": r, "lo": float(lo), "hi": float(hi), "beaten": beaten, "best_copy": float(max(copies)),
            "passed": bool(lo > 0 and beaten == kit.COPIES)}  # fmt: skip


def power(a, b, cell, man, size: float) -> float:
    """Break the real link by shuffling last season's gaps, then add a lasting part to both seasons
    big enough for a correlation of `size`."""
    found = 0
    for i in range(kit.PLANTS):
        rng = np.random.default_rng(10_000 + i)
        order = np.lexsort((rng.random(len(a)), cell))
        was = np.empty_like(a)
        was[np.lexsort((np.arange(len(a)), cell))] = a[order]
        n = np.bincount(cell)
        va = np.bincount(cell, centre(was, cell) ** 2) / n
        vb = np.bincount(cell, centre(b, cell) ** 2) / n
        t = rng.standard_normal(len(a)) * np.sqrt(size * np.sqrt(va * vb) / (1 - size))[cell]
        found += judge(was + t, b + t, cell, man, 20_000 + i, reps=200)["passed"]
    return found / kit.PLANTS


def main(path: str) -> None:
    card = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    log = H / "results.jsonl"
    kit.need(not any(r["id"] == card["id"] for r in kit.read_log(log)), "this card already ran")
    root = get_config().zone("outputs").parent
    g = gaps(card, root)
    p = pairs(g, card["min_weight"])
    cell = p.select(pl.struct("season", "grp").rank("dense")).to_series().to_numpy().astype(int) - 1
    man = p["man"].to_numpy()
    a, b = p["was"].to_numpy(), p["gap"].to_numpy()
    # how much one season says about one man: the share of the spread that isn't his own error
    one = g.filter(c("w") >= card["min_weight"])
    spread = float(
        one.select((c("gap") - c("gap").mean().over("season", "grp")).pow(2).mean()).item()
    )
    noise = float((one["se"] ** 2).mean())
    row = {"time": datetime.now(UTC).isoformat(timespec="seconds"), "id": card["id"], "card": Path(path).name,
           "hash": kit.card_hash(card), "exam": False, "gate": True, "claude": card["odds"]["claude"],
           "effect": card["effect"], "rows": p.height, "men": int(len(np.unique(man))),
           "sd_gap": spread**0.5, "se_one": noise**0.5, "median_se": float(one["se"].median()),
           "share_signal": max(0.0, 1 - noise / spread), "man_seasons": one.height}  # fmt: skip
    row["power"] = power(a, b, cell, man, card["effect"])
    if row["power"] < kit.SEEN:
        row["verdict"] = "cannot_see"
    else:
        r = judge(a, b, cell, man, 1, reps=1000)
        row |= {k: r[k] for k in ("gain", "lo", "hi", "beaten", "best_copy")}
        row["by_season"] = {}
        for s in sorted(p["season"].unique()):
            m = (p["season"] == s).to_numpy()
            row["by_season"][str(s)] = corr(centre(a, cell)[m], centre(b, cell)[m])
        row["verdict"] = "pass" if r["passed"] else "fail"
    kit._append(log, row)
    print(json.dumps(row, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
