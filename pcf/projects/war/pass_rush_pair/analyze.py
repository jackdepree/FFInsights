"""RULES.md's three tests. `python projects/war/pass_rush_pair/analyze.py > .../results.txt` (development,
S = 2018-2023). `PR_NEW=2025 ... analyze.py 2025` is the one held-out read: S = 2024 only."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import core  # noqa: E402

c = pl.col
MODELS = ["voe", "war", "half", "pair", "bar", "top"]
COL = {"voe": "zv", "war": "zw", "half": "half", "pair": "pair", "bar": "bar", "top": "top"}
DIFFS = [("pair", "better"), ("half", "better"), ("pair", "bar"), ("better", "bar"), ("top", "bar")]


def game_rows(out: pl.DataFrame, games: pl.DataFrame) -> pl.DataFrame:
    """The scored men's S+1 games with 10+ pass snaps, each rate z-scored within season and group."""
    g = games.filter(c("snaps") >= 10).select("gsis_id", season=c("season") - 1, snaps="snaps", g_hs=c("hs") / c("snaps"), g_pfr=c("pfr") / c("snaps"))
    g = out.join(g, on=["gsis_id", "season"])
    for k in ("g_hs", "g_pfr"):
        w = c("snaps").filter(c(k).is_not_null()).sum().over("season", "grp")
        mean = (c(k) * c("snaps")).sum().over("season", "grp") / w
        sd = (((c(k) - mean) ** 2 * c("snaps")).sum().over("season", "grp") / w).sqrt()
        g = g.with_columns(((c(k) - mean) / sd).alias(k))
    return g.drop_nulls(["g_hs", "g_pfr"]).sort("season", "gsis_id")


def table(x: pl.DataFrame, ys: list[str], weight: str | None, reps: int = core.B) -> dict:
    """Each model's correlation with each outcome and their mean, with draws by player."""
    base = x[weight].to_numpy().astype(float) if weight else np.ones(x.height)
    W = np.vstack([base, core.draws(x["gsis_id"].to_numpy(), reps) * base])
    out = {}
    for m in MODELS:
        v = x[COL[m]].to_numpy()
        each = [core.corr(W, v, x[y].to_numpy()) for y in ys]
        out[m] = {"mean": np.mean(each, axis=0), **{y: r for y, r in zip(ys, each, strict=True)}}
    # the better single, picked inside each resample (point: by the composite)
    pick = out["voe"]["mean"] >= out["war"]["mean"]
    out["better"] = {k: np.where(pick, out["voe"][k], out["war"][k]) for k in ("mean", *ys)}
    return out


def show(title: str, x: pl.DataFrame, ys: list[str], weight: str | None = None) -> dict:
    t = table(x, ys, weight)
    print(f"\n### {title}: {x.height} rows, {x['gsis_id'].n_unique()} players")
    for m in MODELS:
        each = "; ".join(f"{y.split('_')[1]} {t[m][y][0]:.3f}" for y in ys)
        print(f"  {m:5s} r {core.iv(t[m]['mean'][0], t[m]['mean'][1:])}   [{each}]")
    for a, b in DIFFS:
        d = t[a]["mean"] - t[b]["mean"]
        each = "; ".join(f"{y.split('_')[1]} {t[a][y][0] - t[b][y][0]:+.3f}" for y in ys)
        print(f"  {a} minus {b}: {core.iv(d[0], d[1:])}   [{each}]")
    return t


def repeats(men: pl.DataFrame, r_all: pl.DataFrame, preds: pl.DataFrame, weights: list[dict]) -> None:
    """Does a rating repeat: S against S+1's same rating, movers and stayers."""
    print("\n## Does each rating repeat (season S against S+1, same measure)")
    b = {w["S"]: w for w in weights}
    nxt = r_all.select("gsis_id", season=c("season") - 1, zv1="zv", zw1="zw", half1="half", bar1="bar")
    x = preds.join(nxt, on=["gsis_id", "season"])
    x = x.with_columns(pair1=c("zv1") * c("season").replace_strict({s: w["w_voe"] for s, w in b.items()}) + c("zw1") * c("season").replace_strict({s: w["w_war"] for s, w in b.items()}))
    for name, d in (("movers", x.filter(c("mover"))), ("stayers", x.filter(~c("mover")))):
        print(f"  {name} ({d.height}): " + ", ".join(f"{m} {np.corrcoef(d[COL[m]], d[m + '1' if m in ('half', 'pair', 'bar') else COL[m] + '1'])[0, 1]:.2f}" for m in ("voe", "war", "half", "pair", "bar")))


def main(held_out: bool) -> None:
    men, games = core.load()
    last = 2025 if held_out else 2024
    r = core.rated(men, games, list(range(core.FIRST, last)))
    p = core.pairs(men, r)
    folds = [2024] if held_out else core.DEV
    preds, weights = core.predictions(p, folds)
    ys = ["y_hs", "y_pfr"]
    print(f"seasons rated (S): {folds[0]} to {folds[-1]}; pairs {preds.height}, movers {preds['mover'].sum()}")
    print("\n## Weights fitted on past pairs only")
    for w in weights:
        print("  ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in w.items()})
    print("rating correlations:", preds.select(voe_war=pl.corr("zv", "zw"), voe_bar=pl.corr("zv", "bar"), war_bar=pl.corr("zw", "bar"), pair_bar=pl.corr("pair", "bar")).to_dicts()[0])

    print("\n# 1. Movers (the deciding test)")
    show("movers", preds.filter(c("mover")), ys)
    for grp in ("edge", "interior"):
        show(f"movers, {grp}", preds.filter(c("mover") & (c("grp") == grp)), ys)
    print("\n# 2. Game to game")
    g = game_rows(preds, games)
    show("games, movers", g.filter(c("mover")), ["g_hs", "g_pfr"], "snaps")
    show("games, all men", g, ["g_hs", "g_pfr"], "snaps")
    print("\n# 3. All men")
    show("all men", preds, ys)
    for grp in ("edge", "interior"):
        show(f"all men, {grp}", preds.filter(c("grp") == grp), ys)
    show("stayers", preds.filter(~c("mover")), ys)

    if held_out:
        return
    print("\n## Per season (mean correlation; S = the rating season)")
    for name, d in (("movers", preds.filter(c("mover"))), ("all", preds)):
        for s in folds:
            x = d.filter(c("season") == s)
            rr = {m: np.mean([np.corrcoef(x[COL[m]], x[y])[0, 1] for y in ys]) for m in MODELS}
            print(f"  {name} {s} (n {x.height}): " + " ".join(f"{m} {v:.3f}" for m, v in rr.items()))
    repeats(men, r, preds, weights)
    preds.write_parquet(core.OUT / "preds.parquet")


if __name__ == "__main__":
    main(len(sys.argv) > 1 and sys.argv[1] == "2025")
