"""The miss map: R1's range score minus the ECR bar's on every 2022-2024 yardstick row, summed by
lens; R1's parts' share of the bar's edge (I1002); news weeks in the disputed third (I1003); early
season and new faces (I1004). Saves `flags.parquet` and `miss_rows.parquet`.

    uv run python projects/fantasy-projections/explore/09_miss_map.py
"""

from __future__ import annotations

import warnings

import numpy as np
import polars as pl

from common import CACHE, KEYS, POSITIONS, load, save
from engine import on_rows, ranges
from pcf.validation.compare import block_interval
from round2 import bar_rows, flags, fr, parts

warnings.filterwarnings("ignore")
c = pl.col
MIN_ROWS = 50


def build() -> pl.DataFrame:
    f = load("model_frame")
    fl = flags()
    save(fl, "flags")
    bar = bar_rows()
    r1 = load("rungs").filter(c("rung") == "R1_half").select(*KEYS, r1_loss="loss")
    x = bar.select(*KEYS, "position", "season", "week_id", "y", bar_loss="loss", bar_mean="mean")
    x = x.join(r1, on=KEYS).join(fl.drop("plays"), on=KEYS, how="left")
    pre = fr.table("team_game/pregame", [2022, 2023, 2024]).select(
        "game_id", "team", total="total_line")
    meta = f.select(*KEYS, "team", "week", "ecr_rank", "ecr_sd", "r1")
    x = x.join(meta, on=KEYS).join(pre, on=["game_id", "team"], how="left")
    band = (pl.when(c("ecr_rank") <= 12).then(1).when(c("ecr_rank") <= 24).then(2)
            .when(c("ecr_rank") <= 36).then(3).otherwise(4))
    x = x.with_columns(band=band)
    third = ((c("ecr_sd").rank("ordinal").over("position", "band") - 1) * 3
             // pl.len().over("position", "band")).cast(pl.Int32)
    x = x.with_columns(sdt=pl.when(c("ecr_sd").is_not_null()).then(third))
    return x.with_columns(gap=c("r1_loss") - c("bar_loss"))


def lenses() -> dict[str, dict[str, pl.Expr]]:
    yes = lambda n: c(n).fill_null(False)  # noqa: E731
    return {
        "week": {"weeks 1-4": c("week") <= 4, "weeks 5+": c("week") >= 5},
        "news": {"any news": yes("news"), "no news": ~yes("news"),
                 "on the injury report": yes("on_report"),
                 "a regular teammate on the report": yes("mate_report"),
                 "first start": yes("first_start"), "back after 3+ games": yes("returned"),
                 "a regular newly out": yes("mate_out")},
        "newness": {"rookie": yes("rookie"), "mover": yes("mover"),
                    "veteran, same team": ~yes("rookie") & ~yes("mover")},
        "game total": {"total under 41": c("total") < 41,
                       "total 41 to 44.5": (c("total") >= 41) & (c("total") < 45),
                       "total 45 to 48.5": (c("total") >= 45) & (c("total") < 49),
                       "total 49+": c("total") >= 49},
        "tier": {f"ECR {n}": c("band") == k for k, n in
                 ((1, "1-12"), (2, "13-24"), (3, "25-36"), (4, "37+"))},
        "disagreement": {f"ecr_sd third {k + 1}": c("sdt") == k for k in (0, 1, 2)},
    }


def cell(d: pl.DataFrame) -> dict:
    """Points lost (R1 minus bar, summed), per row, as % of the bar's score, with a week interval."""
    per = d.group_by("week_id").agg(s=c("gap").sum(), n=pl.len()).sort("week_id")
    lo, hi = block_interval(per["s"].to_numpy(), per["n"].to_numpy().astype(float), seed=0)
    n = d.height
    return {"rows": n, "lost": d["gap"].sum(), "per_row": d["gap"].mean(),
            "pct": 100 * d["gap"].sum() / d["bar_loss"].sum(), "lo_row": lo, "hi_row": hi}


def table(x: pl.DataFrame) -> pl.DataFrame:
    out = []
    for pos in (*POSITIONS, "ALL"):
        d = x if pos == "ALL" else x.filter(c("position") == pos)
        out.append({"position": pos, "lens": "position", "value": "all rows", **cell(d)})
        for lens, values in lenses().items():
            for name, expr in values.items():
                s = d.filter(expr)
                if s.height >= MIN_ROWS:
                    out.append({"position": pos, "lens": lens, "value": name, **cell(s)})
    return pl.DataFrame(out)


def stat_parts(x: pl.DataFrame) -> None:
    """I1002: how much of the ECR bar's squared-error edge over R1 each stat part carries.
    With d = bar mean - R1, e = y - R1 = sum of part errors e_k:
    (y - R1)^2 - (y - bar)^2 = 2 d e - d^2, so part k's share of the 2 d e term is d e_k / d e."""
    f = parts(load("model_frame"))
    f = f.with_columns(
        p_pass_yds=0.04 * (c("a_pass_yds") - c("m_pass_yds")),
        p_pass_td=4 * (c("a_pass_td") - c("m_pass_td")),
        p_int=-2 * (c("a_int") - c("m_int")),
        p_rush_yds=0.1 * (c("a_rush_yds") - c("m_rush_yds")),
        p_rec_yds=0.1 * (c("a_rec_yds") - c("m_rec_yds")),
        p_td=6 * (c("a_td") - c("m_td")),
        p_rec=0.5 * (c("a_rec") - c("m_rec")))
    names = ["p_pass_yds", "p_pass_td", "p_int", "p_rush_yds", "p_rec_yds", "p_td", "p_rec"]
    j = x.join(f.select(*KEYS, *[c(n).fill_null(0) for n in names]), on=KEYS)
    j = j.with_columns(d=c("bar_mean") - c("r1"), e=c("y") - c("r1"))
    j = j.with_columns(p_other=c("e") - pl.sum_horizontal(names))
    print("\n== I1002: the bar's edge by stat part (share of 2*d*e, its aligned disagreement)")
    for pos in POSITIONS:
        g = j.filter(c("position") == pos)
        total = (2 * g["d"] * g["e"]).sum()
        edge = ((g["y"] - g["r1"]) ** 2 - (g["y"] - g["bar_mean"]) ** 2).sum()
        cost = (g["d"] ** 2).sum()
        shares = {n[2:]: round(100 * (2 * g["d"] * g[n]).sum() / total, 1)
                  for n in (*names, "p_other") if abs(g[n].sum()) > 0 or (g[n] != 0).any()}
        # per-week resampling of the shares
        weeks = g.group_by("week_id").agg(
            [(2 * c("d") * c(n)).sum().alias(n) for n in (*names, "p_other")]).sort("week_id")
        m = weeks.select(names + ["p_other"]).to_numpy()
        rng = np.random.default_rng(0)
        draws = np.array([m[rng.integers(0, len(m), len(m))].sum(0) for _ in range(1000)])
        draws = 100 * draws / draws.sum(1, keepdims=True)
        lo, hi = np.percentile(draws, [5, 95], axis=0)
        ci = {n[2:]: (round(a, 0), round(b, 0)) for n, a, b in zip(names + ["p_other"], lo, hi)}
        print(f"{pos}: squared-error edge {edge:.0f} (2de {total:.0f}, d^2 {cost:.0f}); mse R1 "
              f"{((g['y'] - g['r1']) ** 2).mean():.2f} bar {((g['y'] - g['bar_mean']) ** 2).mean():.2f}")
        print(f"   shares % {shares}\n   90% {ci}")
        # R1's own bias by part (mean actual minus predicted, points)
        print("   mean part miss (points)", {n[2:]: round(g[n].mean(), 2) for n in names
                                           if (g[n] != 0).any()})


def i1003(x: pl.DataFrame) -> None:
    print("\n== I1003: the bar's edge in the disputed third (ecr_sd third 3), by news")
    d = x.filter(c("sdt") == 2)
    for pos in (*POSITIONS, "ALL"):
        g = d if pos == "ALL" else d.filter(c("position") == pos)
        n = g.filter(c("news"))
        print(f"{pos}: rows {g.height}, news rows {100 * n.height / g.height:.0f}%, edge "
              f"{g['gap'].sum():+.1f} points, from news rows {n['gap'].sum():+.1f} "
              f"({100 * n['gap'].sum() / g['gap'].sum():+.0f}% of it), no-news "
              f"{g.filter(~c('news'))['gap'].sum():+.1f}")
    # interval of the news share and of news minus no-news per row, all positions
    weeks = d.group_by("week_id").agg(
        tot=c("gap").sum(), news=c("gap").filter(c("news")).sum(),
        nn=c("news").sum(), n=pl.len()).sort("week_id")
    a = weeks.select("tot", "news", "nn", "n").to_numpy().astype(float)
    rng = np.random.default_rng(0)
    draws = np.array([a[rng.integers(0, len(a), len(a))].sum(0) for _ in range(4000)])
    diff = draws[:, 1] / draws[:, 2] - (draws[:, 0] - draws[:, 1]) / (draws[:, 3] - draws[:, 2])
    share = draws[:, 1] / draws[:, 0]
    print(f"   news share of the edge, 90% {np.percentile(share, [5, 95]).round(2)}; the edge per "
          f"row, news minus no news, 90% {np.percentile(diff, [5, 95]).round(4)} points; "
          f"P(total edge > 0) {np.mean(draws[:, 0] > 0):.2f}")
    print("   and all rows: news rows",
          f"{100 * x['news'].mean():.0f}% of rows, "
          f"{100 * x.filter(c('news'))['gap'].sum() / x['gap'].sum():.0f}% of the whole gap "
          f"({x['gap'].sum():.1f} points)")


def i1004(x: pl.DataFrame) -> None:
    print("\n== I1004: weeks 1-4, rookies, movers: share of the gap against share of rows")
    for name, expr in (("weeks 1-4", c("week") <= 4), ("rookie", c("rookie")),
                       ("mover", c("mover"))):
        for pos in (*POSITIONS, "ALL"):
            g = x if pos == "ALL" else x.filter(c("position") == pos)
            s = g.filter(expr)
            rows, gap = s.height / g.height, s["gap"].sum() / g["gap"].sum()
            rest = g.filter(~expr)
            print(f"{name:9s} {pos:3s}: {100 * rows:4.1f}% of rows, {100 * gap:+5.0f}% of the gap "
                  f"({gap / rows:+.1f}x); per row {s['gap'].mean():+.4f} against the rest "
                  f"{rest['gap'].mean():+.4f}; gap {g['gap'].sum():+.1f} pts")
        a = x.group_by("week_id").agg(
            s=c("gap").filter(expr).sum(), sn=expr.sum(), r=c("gap").filter(~expr).sum(),
            rn=(~expr).sum()).sort("week_id").select("s", "sn", "r", "rn").to_numpy().astype(float)
        rng = np.random.default_rng(0)
        dr = np.array([a[rng.integers(0, len(a), len(a))].sum(0) for _ in range(4000)])
        with np.errstate(divide="ignore", invalid="ignore"):
            d = dr[:, 0] / dr[:, 1] - dr[:, 2] / dr[:, 3]
        print(f"   {name}: per-row difference, 90% {np.nanpercentile(d, [5, 95]).round(4)}")


def fixed_map(x: pl.DataFrame) -> None:
    """The same map for R1 with the passing-TD split fixed (made by 10_qb.py)."""
    f = load("model_frame").join(load("r1_fix"), on=KEYS, how="left", maintain_order="left")
    d = on_rows(ranges(f.filter(c("week_id") >= 201901).select(*KEYS, mean=c("r1_fix")), f), f)
    y = x.drop("r1_loss", "gap").join(d.select(*KEYS, r1_loss="loss"), on=KEYS).with_columns(
        gap=c("r1_loss") - c("bar_loss"))
    t = table(y)
    print("\n== R1 with the passing-TD fix: gap points", round(y["gap"].sum(), 1))
    print(t.filter(c("lens") == "position"))
    print(t.filter(c("position") != "ALL", c("lens") != "position").sort("lost", descending=True)
          .head(10))


def main():
    x = build()
    save(x, "miss_rows")
    print("rows", x.height, "R1", round(x["r1_loss"].mean(), 4), "bar",
          round(x["bar_loss"].mean(), 4), "gap points", round(x["gap"].sum(), 1))
    print("by season", x.group_by("season").agg(c("gap").sum(), n=pl.len()).sort("season").to_dicts())
    t = table(x)
    save(t, "miss_map")
    pl.Config.set_tbl_rows(80)
    pl.Config.set_tbl_cols(10)
    pl.Config.set_fmt_str_lengths(40)
    print("\n== top 15 cells by position")
    print(t.filter(c("position") != "ALL").sort("lost", descending=True).head(15))
    print("\n== bottom 8 (where R1 gains)")
    print(t.filter(c("position") != "ALL").sort("lost").head(8))
    print("\n== pooled over positions")
    print(t.filter(c("position") == "ALL").sort("lost", descending=True))
    print("\n== position totals")
    print(t.filter(c("lens") == "position"))
    stat_parts(x)
    i1003(x)
    i1004(x)
    if (CACHE / "r1_fix.parquet").exists():
        fixed_map(x)


if __name__ == "__main__":
    main()


def r2_check() -> None:
    """I1003 on R2 (the rung round 1's I993 measured the disputed third on)."""
    x = load("miss_rows")
    r2 = load("rungs").filter(c("rung") == "R2_half").select(*KEYS, r1_loss="loss")
    y = x.drop("r1_loss", "gap").join(r2, on=KEYS).with_columns(gap=c("r1_loss") - c("bar_loss"))
    print("\n== R2 instead of R1")
    i1003(y)
    print("top 36 and deeper, R1:", x.group_by(c("band") <= 3).agg(
        c("gap").sum(), pct=100 * c("gap").sum() / c("bar_loss").sum()).to_dicts())
    print("top 36 and deeper, by position:", x.group_by("position", c("band") <= 3).agg(
        c("gap").sum(), pct=100 * c("gap").sum() / c("bar_loss").sum()).sort(
        "position", "band").to_dicts())
