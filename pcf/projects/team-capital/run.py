"""The scored run, once, after BETS.md is committed. Order: the gate, then A, then B.

    PYTHONPATH=src uv run python projects/team-capital/run.py gate|a|b|b_ship

Numbers go to `projects/team-capital/results/<step>.json`; forecasts to
`data/outputs/team-capital/v1/`.
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import run_common as R
import score as S

from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import gate as G
from pcf.experts.team_capital import panel as P

c = pl.col
HERE = Path(__file__).parent / "results"
OUT = R.PCF / "data" / "outputs" / "team-capital" / "v1"


def save(name: str, values: dict) -> None:
    HERE.mkdir(exist_ok=True)

    def plain(o):
        if isinstance(o, dict):
            return {str(k): plain(v) for k, v in o.items() if k not in ("preds", "rows")}
        if isinstance(o, (list, tuple)):
            return [plain(v) for v in o]
        if isinstance(o, (np.floating, np.integer, np.bool_)):
            return o.item()
        return o

    (HERE / f"{name}.json").write_text(json.dumps(plain(values), indent=1) + "\n", encoding="utf-8")


def keep(df: pl.DataFrame, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df.write_parquet(OUT / f"{name}.parquet")


def gate_step() -> None:
    g = R.gate_panel()
    r = S.gate_test(g)
    r["holds"] = S.gate_holds(r)
    any_team = S.gate_test(g, g["y_any"].to_numpy())
    r["any_team"] = {"effect": any_team["effect"], "level": any_team["level"]}
    ti, ci = r["rows"]
    y, s1 = g["y_team"].to_numpy(), g["share_1"].to_numpy()
    d = G.difference(y - s1, ti, ci)
    season, group = g["season"].to_numpy()[ti], g["group"].to_numpy()[ti]
    r["by_season"] = {int(t): float(d[season == t].mean()) for t in np.unique(season)}
    r["by_group"] = {str(k): [float(d[group == k].mean()), int((group == k).sum())]
                     for k in np.unique(group)}  # fmt: skip
    off = np.where(y == 0, 1.0, 0.0)
    r["off_team"] = G.mean_ci(G.difference(off, ti, ci), g["gsis_id"].to_numpy()[ti])
    r["matched_controls"] = len(np.unique(ci[ci >= 0]))
    save("gate", r)
    print(json.dumps({k: v for k, v in r.items() if k != "rows"}, default=str, indent=1))


def a_step() -> None:
    a = R.a_panel()
    y = a["y"].to_numpy()
    r = S.a_test(a, y)
    r["march_ships"] = S.march_ships(r)
    r["eve_ships"] = S.a_ships(r["eve_vs_march"], r["eve_copies"])
    season, ids, aging, m, _, _ = S.a_arrays(a)
    preds = r["preds"]
    dated = a["m_has"].to_numpy() == 0
    r["no_deal_in_force"] = F.gain(y, np.where(np.isin(season, S.A_TESTS), aging, np.nan),
                                   preds["march"], ids, season, mask=dated)  # fmt: skip
    r["with_deal_in_force"] = F.gain(y, np.where(np.isin(season, S.A_TESTS), aging, np.nan),
                                     preds["march"], ids, season, mask=~dated)  # fmt: skip
    r["undated_new_share"] = float(a.filter(c("Y") >= 2018)["undated_new"].mean())
    save("a", r)
    for k in ("march_vs_aging", "march_vs_line", "eve_vs_march"):
        print(k, F.show(r[k]))
    print("copies", max(r["march_copies"]), max(r["march_line_copies"]), max(r["eve_copies"]))
    print("ships", r["march_ships"], r["eve_ships"])
    for k in ("with_deal_in_force", "no_deal_in_force"):
        print(k, F.show(r[k]))
    keep(a.select("gsis_id", "Y", "pos", "aging", "y").with_columns(
        march=pl.Series(preds["march"]), eve=pl.Series(preds["eve"])), "a")  # fmt: skip


def b_range(b: pl.DataFrame, y: np.ndarray):
    """10-90% range: quantile trees, widened by what they missed in earlier seasons."""
    season = b["Y"].to_numpy()
    x = S.filled(b, S.B_COLS)
    lo = F.trees_walk(x, y, season, [2019, *S.B_TESTS], loss="quantile", alpha=0.1)
    hi = F.trees_walk(x, y, season, [2019, *S.B_TESTS], loss="quantile", alpha=0.9)
    out_lo, out_hi = lo.copy(), hi.copy()
    for t in S.B_TESTS:
        past = (season < t) & ~np.isnan(lo)
        miss = np.maximum(lo[past] - y[past], y[past] - hi[past])
        w = np.quantile(miss, 0.8)
        out_lo[season == t], out_hi[season == t] = lo[season == t] - w, hi[season == t] + w
    return np.clip(out_lo, 0, None), out_hi


def coverage(y, lo, hi, season, mask) -> dict:
    m = mask & np.isin(season, S.B_TESTS)
    inside = (y >= lo) & (y <= hi)
    return {"all": float(inside[m].mean()), "n": int(m.sum()),
            "by": {int(t): float(inside[m & (season == t)].mean()) for t in S.B_TESTS}}  # fmt: skip


def b_step(ship: bool = False) -> None:
    """`ship`: the configuration that ships after I1140 tied, so without career and recent snaps."""
    if ship:
        S.B_COLS = [k for k in S.B_COLS if k not in S.WEAR]
    every = S.b_frame(R.b_panel())
    b = every.filter(c("between"))
    y, season = b["y"].to_numpy(), b["Y"].to_numpy()
    r = S.b_test(b, y)
    preds = r["preds"]
    wear = None if ship else S.wear_test(b, y, preds["b"])
    star = S.star_part(b, y, preds["b"])
    lo, hi = b_range(b, y)
    big = y >= 5
    r["range"] = {"under_5": coverage(y, lo, hi, season, ~big),
                  "5_plus": coverage(y, lo, hi, season, big),
                  "width": float(np.nanmean(hi - lo))}  # fmt: skip
    r["wear"], r["star"] = wear, {k: v for k, v in star.items() if k != "preds"}
    r["star_ships"] = S.star_ships(star)
    test = np.isin(season, S.B_TESTS)
    for name, p in preds.items():
        err = (y - p)[test]
        big_err = (y - p)[test & big]
        r[f"{name}_error"] = {"rmse": float(np.sqrt((err**2).mean())),
                              "mean_abs": float(np.abs(err).mean()),
                              "low_on_5plus": float(big_err.mean()),
                              "r2": float(1 - (err**2).sum() / ((y[test] - y[test].mean()) ** 2).sum())}  # fmt: skip
    by = {}
    for g in S.GROUPS:
        m = test & (b["group"].to_numpy() == g)
        by[g] = [float(np.sqrt(((y - preds["b"])[m] ** 2).mean())), int(m.sum())]
    r["by_group"] = by
    # mid-season deals (fit on between-season deals of earlier years), and every deal not dated
    # mid-season, the undated ones with them: both read apart, neither decides anything
    mid = every.filter(c("inseason"))
    xm, ym, sm = S.filled(mid, S.B_COLS), mid["y"].to_numpy(), mid["Y"].to_numpy()
    xb = S.filled(b, S.B_COLS)
    miss = []
    for t in S.B_TESTS:
        past, now = season < t, sm == t
        labels = np.concatenate([season[past], sm[now]])
        p = F.trees_walk(np.vstack([xb[past], xm[now]]), np.concatenate([y[past], ym[now]]),
                         labels, [t])  # fmt: skip
        miss.append(ym[now] - p[past.sum():])
    miss = np.concatenate(miss)
    r["inseason"] = {"n": len(miss), "rmse": float(np.sqrt((miss**2).mean())),
                     "bias": float(miss.mean())}  # fmt: skip
    loose = every.filter(~c("inseason"))
    rr = S.b_test(loose, loose["y"].to_numpy())
    r["not_midseason"] = {k: v for k, v in rr.items() if k != "preds"}
    name_out = "b_ship" if ship else "b"
    save(name_out, r)
    for k in ("vs_comps", "vs_line", "line_vs_comps"):
        print(k, F.show(r[k]))
    if wear:
        print("wear", F.show(wear["wear"]), "| no 2023", F.show(wear["no_2023"]), "| copies max",
              max(wear["copies"]))  # fmt: skip
    print("star", json.dumps({k: v for k, v in r["star"].items() if k not in ("eligible", "all")}))
    print("star eligible", F.show(star["eligible"]), "| all", F.show(star["all"]), r["star_ships"])
    print("range", json.dumps(r["range"]))
    for name in ("b", "comps", "line"):
        print(name, r[f"{name}_error"])
    print("inseason", r.get("inseason"))
    print("not mid-season vs comps", F.show(r["not_midseason"]["vs_comps"]), "| vs line",
          F.show(r["not_midseason"]["vs_line"]))  # fmt: skip
    print(json.dumps(by))
    keep(b.select("gsis_id", "Y", "position", "group", "y", "signed_on").with_columns(
        fair=pl.Series(preds["b"]), comps=pl.Series(preds["comps"]), line=pl.Series(preds["line"]),
        star=pl.Series(star["preds"]), lo=pl.Series(lo), hi=pl.Series(hi)), name_out)  # fmt: skip


if __name__ == "__main__":
    {"gate": gate_step, "a": a_step, "b": b_step, "b_ship": lambda: b_step(True)}[sys.argv[1]]()
