"""The real numbers for H347 to H350, run once (RULES_H347_H350.md, METHOD.md).

Run from pcf/ like links_build.py, after links_checks.py (the calls read its power). Writes
results_calls.csv, results_beside.csv and results_scales.csv beside itself. `--dry` scrambles
every outcome first (to try the code on made-up outcomes) and writes nothing.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

import links_build as L
import links_stats as S

import analyze as A  # picks/analyze.py

c = pl.col
HERE = Path(__file__).resolve().parent
THINNINGS = 100


class Sheet:
    """The beside readings, one row each."""

    def __init__(self):
        self.rows = []

    def add(self, test, reading, term, f, point, boot=None, lo=None, hi=None):
        if boot is not None:
            lo, hi = S.interval(boot)
        self.rows.append({"test": test, "reading": reading, "term": term, "estimate": float(point),
                          "lo": lo, "hi": hi, "pairs": f.height, "players": f["gsis_id"].n_unique(),
                          "first_season": f["season"].min()})  # fmt: skip

    def weights(self, test, reading, fit: S.Fitter, x, y):
        point, boot = fit.slopes(tuple(x), y)
        for j, term in enumerate(x):
            self.add(test, reading, term, fit.f, point[j], boot[:, j])

    def read(self, test, reading, term, fit: S.Fitter, fits):
        point, boot = fit.part(fits)
        self.add(test, reading, term, fit.f, point, boot)


def decide(rows: dict, power: pl.DataFrame) -> list[dict]:
    out = []
    for hunch, (key, parts) in S.TESTS.items():
        f = rows[key]
        fit = S.Fitter(f)
        calls = []
        for part, fits in parts.items():
            point, boot = fit.part(fits)
            lo, hi = S.interval(boot)
            # H348's parts have their own planted check; the others are planted as the hunch is
            how = "planted alone" if hunch == "H348" else "planted"
            found = power.filter((c("test") == hunch) & (c("part") == part) & (c("how") == how)
                                 & ((c("size") - 0.10).abs() < 1e-9))["held"].item()  # fmt: skip
            calls.append(S.call(lo, hi, found))
            out.append({"test": hunch, "part": part, "estimate": point, "lo": lo, "hi": hi,
                        "found_010": found, "call": calls[-1], "pairs": f.height,
                        "players": f["gsis_id"].n_unique()})  # fmt: skip
        out.append({"test": hunch, "part": "whole hunch", "estimate": None, "lo": None, "hi": None,
                    "found_010": None, "call": S.overall(calls), "pairs": f.height,
                    "players": f["gsis_id"].n_unique()})  # fmt: skip
    return out


# ---------------------------------------------------------------- H347


def reliability(f: pl.DataFrame, col: str, stat: str) -> float:
    """Split halves (odd and even weeks) across the rows that have both, stepped up to a season."""
    h = f.drop_nulls([f"{col}1_{stat}", f"{col}2_{stat}"])
    r = float(np.corrcoef(h[f"{col}1_{stat}"], h[f"{col}2_{stat}"])[0, 1])
    return 2 * r / (1 + r)


def beside_347(sheet: Sheet, f: pl.DataFrame) -> None:
    fit = S.Fitter(f)
    for short, main in (("cush", S.CUSH), ("sep", S.SEP)):
        a, b, y = f"a_{short}", f"b_{short}", f"y_{short}"
        sheet.weights("H347", f"deciding weights, {short}", fit, (a, b), y)
        for col in (a, b):
            sheet.add("H347", f"plain correlation with {y}", col, f, *fit.corr(col, y))
        # the season before he arrived
        g = f.drop_nulls([f"p_{short}"])
        gf = S.Fitter(g)
        sheet.weights("H347", f"team-mates the season before he arrived, {short}", gf, (a, f"p_{short}"), y)
        sheet.weights("H347", f"both team-mate seasons, {short}", gf, (a, b, f"p_{short}"), y)
        # coverage and depth, on the rows that have them, with and without
        g = f.drop_nulls(["man", "depth"])
        gf = S.Fitter(g)
        sheet.weights("H347", f"coverage rows, without coverage, {short}", gf, (a, b), y)
        sheet.weights("H347", f"with man share and depth, {short}", gf, (a, b, "man", "depth"), y)
        sheet.read("H347", f"with man share and depth, {short}", "new team minus own", gf,
                   [(1, S.Fit(y, (a, b, "man", "depth"), main.read))])  # fmt: skip
        # noise taken out of both
        rel = np.array([reliability(f, "a", short), reliability(f, "b", short)])
        for col, value in zip((a, b), rel, strict=True):
            sheet.add("H347", "reliability (split weeks)", col, f, value)
        point, boot = fit.corrected((a, b), y, rel)
        for j, col in enumerate((a, b)):
            sheet.add("H347", f"noise-corrected, {short}", col, f, point[j], boot[:, j])
            sheet.add("H347", f"noise-corrected per true SD, {short}", col, f,
                      point[j] * np.sqrt(rel[j]), boot[:, j] * np.sqrt(rel[j]))  # fmt: skip
        sheet.add("H347", f"noise-corrected, {short}", "new team minus own", f,
                  point[1] - point[0], boot[:, 1] - boot[:, 0])  # fmt: skip
        if short == "cush":
            cush = (point, boot, rel)
        else:
            sheet.add("H347", "noise-corrected", "gap, cushion over separation", f,
                      (cush[0][1] - cush[0][0]) - (point[1] - point[0]),
                      (cush[1][:, 1] - cush[1][:, 0]) - (boot[:, 1] - boot[:, 0]))  # fmt: skip
    # old separation forecasting new cushion
    sheet.weights("H347", "old separation alone", fit, ("a_sep",), "y_cush")
    sheet.weights("H347", "own cushion and own separation", fit, ("a_cush", "a_sep"), "y_cush")
    sheet.weights("H347", "with team-mates and own separation", fit, ("a_cush", "b_cush", "a_sep"), "y_cush")


# ---------------------------------------------------------------- H348


def thinned_rows(seasons: pl.DataFrame, sample: pl.DataFrame) -> tuple[pl.DataFrame, list[str]]:
    """The mover pairs of `sample` with each player's tackles thinned to the sack's rarity
    (his group's sacks over its tackles), THINNINGS times."""
    q = L.rusher_qualified(seasons)
    rate = q.filter(c("ok")).group_by("group").agg(p=c("sacks_count").sum() / c("tackle_count").sum())
    q = q.join(rate, on="group", how="left")
    rng = np.random.default_rng(A.SEED)
    n = q["tackle_count"].to_numpy()
    p = q["p"].fill_null(0).to_numpy()
    cols = [f"t{i}" for i in range(THINNINGS)]
    q = q.with_columns([pl.Series(k, rng.binomial(n, p) / q["dsnaps"].to_numpy()) for k in cols])
    all_cols = [*cols, "tackles", "other", "sack", "tfl", "big"]
    pairs = L.paired(q, all_cols, all_cols).filter(c("moved"))
    return pairs.join(sample.select(L.KEY), on=L.KEY, how="semi").sort("gsis_id", "season"), cols


def beside_348(sheet: Sheet, seasons: pl.DataFrame, f: pl.DataFrame) -> None:
    pairs, cols = thinned_rows(seasons, f)
    fit = S.Fitter(pairs)
    for name in ("tackles", "other", "sack", "tfl", "big"):
        sheet.add("H348", "carries to a new team", name, pairs, *fit.corr(f"x_{name}", f"y_{name}"))
    got = [fit.corr(f"x_{k}", f"y_{k}") for k in cols]
    points = np.array([g[0] for g in got])
    sheet.add("H348", "carries to a new team", "tackles thinned to a sack's rarity (mean)", pairs,
              points.mean(), np.mean([g[1] for g in got], axis=0))  # fmt: skip
    sheet.add("H348", "across the thinnings (5th to 95th)", "tackles thinned", pairs, np.median(points),
              lo=float(np.percentile(points, 5)), hi=float(np.percentile(points, 95)))  # fmt: skip

    fit = S.Fitter(f)
    for col in ("x_big", "x_press", "x_other", "x_near", "x_far"):
        sheet.add("H348", "plain correlation with next big plays", col, f, *fit.corr(col, "y_big"))
    sheet.weights("H348", "deciding weights, part 1", fit, S.OTHER.x, "y_big")
    sheet.weights("H348", "deciding weights, part 2", fit, S.NEAR_FAR.x, "y_big")
    for kind in ("run", "pass"):
        x = ("x_big", "x_press", f"x_{kind}")
        sheet.read("H348", f"{kind} plays only", "other tackles add", fit,
                   [(1, S.Fit("y_big", x, {f"x_{kind}": 1.0}))])  # fmt: skip
        x = ("x_big", "x_press", f"x_{kind}_near", f"x_{kind}_far")
        sheet.read("H348", f"{kind} plays only", "near over far", fit,
                   [(1, S.Fit("y_big", x, S.diff(f"x_{kind}_near", f"x_{kind}_far")))])  # fmt: skip
    for group, label in (("interior", "linemen"), ("edge", "edge")):
        g = S.Fitter(f.filter(c("group") == group))
        sheet.read("H348", f"{label} only", "other tackles add", g, [(1, S.OTHER)])
        sheet.read("H348", f"{label} only", "near over far", g, [(1, S.NEAR_FAR)])
    # per tackle rather than per standard deviation: near and far are not equally spread
    point, boot = fit.slopes(S.NEAR_FAR.x, "y_big")
    sd = {k: f[k].std() for k in ("x_near", "x_far", "y_big")}
    per = np.array([0, 0, sd["y_big"] / sd["x_near"], -sd["y_big"] / sd["x_far"]])
    sheet.add("H348", "per tackle, not per standard deviation", "near minus far (big plays per tackle)",
              f, point @ per, boot @ per)  # fmt: skip


# ---------------------------------------------------------------- H349, H350


def plain(sheet: Sheet, test: str, f: pl.DataFrame, new: str, own: str, y: str) -> None:
    fit = S.Fitter(f)
    a, b = fit.corr(new, y), fit.corr(own, y)
    sheet.add(test, "plain correlation", new, f, *a)
    sheet.add(test, "plain correlation", own, f, *b)
    sheet.add(test, "plain correlation", f"{new} minus {own}", f, a[0] - b[0], a[1] - b[1])
    got = S.loso(f, (own,), new, y)
    sheet.add(test, "gain in squared error, season by season (share of it)", new, f, got["estimate"],
              lo=got["lo"], hi=got["hi"])  # fmt: skip


def beside_349(sheet: Sheet, f: pl.DataFrame, rb: pl.DataFrame) -> None:
    sheet.weights("H349", "deciding weights", S.Fitter(f), S.SHARE.x, "y_rprr")
    plain(sheet, "H349", f, "x_share", "x_rprr", "y_rprr")
    sheet.weights("H349", "targets per pass play in the base", S.Fitter(f), ("x_rprr", "x_tprr", "x_share"), "y_rprr")
    got = S.loso(f, ("x_rprr", "x_tprr"), "x_share", "y_rprr")
    sheet.add("H349", "gain in squared error over targets per pass play too", "x_share", f,
              got["estimate"], lo=got["lo"], hi=got["hi"])  # fmt: skip
    for name, g in (("running backs", rb), ("movers", f.filter(c("moved"))), ("stayers", f.filter(~c("moved")))):
        sheet.weights("H349", name, S.Fitter(g), S.SHARE.x, "y_rprr")
        plain(sheet, f"H349 {name}", g, "x_share", "x_rprr", "y_rprr")


def beside_350(sheet: Sheet, f: pl.DataFrame, teams: pl.DataFrame) -> None:
    fit = S.Fitter(f)
    sheet.weights("H350", "deciding weights", fit, S.HIT.x, "y_sack")
    plain(sheet, "H350", f, "x_hit", "x_sack", "y_sack")
    sheet.weights("H350", "hits without sacks", fit, ("x_sack", "x_hit_nosack"), "y_sack")
    sheet.weights("H350", "play-by-play hit credit only", fit, ("x_sack", "x_hit_pbp"), "y_sack")
    sheet.weights("H350", "pressure rate in the base", fit, ("x_sack", "x_press", "x_hit"), "y_sack")
    got = S.loso(f, ("x_sack", "x_press"), "x_hit", "y_sack")
    sheet.add("H350", "gain in squared error over pressure rate too", "x_hit", f, got["estimate"],
              lo=got["lo"], hi=got["hi"])  # fmt: skip
    for group, label in (("interior", "linemen"), ("edge", "edge")):
        g = f.filter(c("group") == group)
        sheet.weights("H350", f"{label} only", S.Fitter(g), S.HIT.x, "y_sack")
        plain(sheet, f"H350 {label}", g, "x_hit", "x_sack", "y_sack")
    sheet.weights("H350", "team defenses", S.Fitter(teams), S.HIT.x, "y_sack")
    plain(sheet, "H350 team defenses", teams, "x_hit", "x_sack", "y_sack")


def scales(rows: dict) -> pl.DataFrame:
    """One standard deviation of every deciding column, in its own units."""
    out = []
    for hunch, (key, parts) in S.TESTS.items():
        cols = dict.fromkeys(k for p in parts.values() for _, f in p for k in (*f.x, f.y))
        out += [{"test": hunch, "column": k, "one_sd": float(rows[key][k].std())} for k in cols]
    return pl.DataFrame(out)


def scramble(f: pl.DataFrame) -> pl.DataFrame:
    ys = [k for k in f.columns if k.startswith("y_")]
    take = np.random.default_rng(1).permutation(f.height)
    return f.drop(ys).hstack(f.select(ys)[take])


def main() -> None:
    dry = "--dry" in sys.argv
    pl.Config.set_tbl_rows(300)
    pl.Config.set_tbl_cols(12)
    pl.Config.set_tbl_width_chars(220)
    pl.Config.set_fmt_str_lengths(60)
    pl.Config.set_float_precision(3)
    power = pl.read_csv(HERE / "checks_planted.csv")
    rows = L.build_all(L.load())
    if dry:
        rows = {k: v if k == "rusher_seasons" else scramble(v) for k, v in rows.items()}
    calls = pl.DataFrame(decide(rows, power), infer_schema_length=None)
    sheet = Sheet()
    beside_347(sheet, rows["h347"])
    beside_348(sheet, rows["rusher_seasons"], rows["rushers"])
    beside_349(sheet, rows["h349"], rows["h349_rb"])
    beside_350(sheet, rows["rushers"], rows["teams"])
    beside = pl.DataFrame(sheet.rows, infer_schema_length=None)
    for name, frame in (("calls", calls), ("beside", beside), ("scales", scales(rows))):
        if dry:
            print(f"== {name} (DRY): {frame.height} rows, nulls in estimate:",
                  frame["estimate"].null_count() if "estimate" in frame.columns else 0)  # fmt: skip
        else:
            frame.write_csv(HERE / f"results_{name}.csv", float_precision=4)
            print(f"\n== {name}")
            print(frame)


if __name__ == "__main__":
    main()
