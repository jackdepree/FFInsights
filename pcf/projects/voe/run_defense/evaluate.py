# ruff: noqa: E501
"""The tests of METHOD.md on the values `versions.py build` wrote.
`python evaluate.py decisions | plant | describe | look`, from pcf/ with PYTHONPATH=src."""

from __future__ import annotations

import sys

import numpy as np
import polars as pl
from versions import (
    DATA,
    OUT,
    SEASONS,
    TWA,
    D,
    K,
    P2010_runs,
    V,
    all_runs,
    load,
    presence,
    prices,
    rct,
)

c = pl.col
MAIN = ("V0", "V1", "V2", "V3", "V4")
PERIODS = (("2019-2024", {}), ("2017-2018", {"seasons": rct.EARLIER, "others": True}))


def vals() -> dict[str, pl.DataFrame]:
    v = pl.read_parquet(OUT / "values.parquet")
    return {
        k: v.filter(c("version") == k).select("gsis_id", "season", "v", "n", "x")
        for k in v["version"].unique().to_list()
    }


def sums(on, cols: dict[str, pl.DataFrame]) -> pl.DataFrame:
    s = rct.sums_of(on, {k: t.select("gsis_id", "season", "v") for k, t in cols.items()})
    return s.filter(c("side") == "defense").with_columns(c(pl.Float64).fill_null(0.0))


def run_rates(runs: pl.DataFrame, P: pl.DataFrame, what: str) -> pl.DataFrame:
    """The defense's run result by team-season, signed so higher is better: success over expected
    (`success`) or EPA over expected (`epa`)."""
    if what == "success":
        q = runs.select("season", team="defteam", r=c("success") - c("exp"))
    else:
        q = P.filter(c("play_type") == "run").select("season", team="defteam", r="resid")
    return (
        q.group_by("team", "season")
        .agg(rate=-c("r").mean(), n=pl.len())
        .with_columns(side=pl.lit("defense"), season=c("season").cast(pl.Int32))
    )


def show(label: str, x) -> str:
    g, lo, hi = x if isinstance(x, tuple) else (x.gain, x.lo, x.hi)
    return f"{label:34s} {100 * g:+.2f} ({100 * lo:+.2f} to {100 * hi:+.2f})"


def yard(tr, s_by, cols_by, label):
    """Gain of each version and each against V1, both periods."""
    for yrs, kw in PERIODS:
        g = {k: rct.gain(tr, s_by[k], "defense", cols_by[k], **kw) for k in s_by}
        print(f"-- {label}, {yrs}")
        for k in g:
            print(
                "  ",
                show(k, g[k]),
                "| by season",
                {t: round(100 * q, 1) for t, q in g[k].by_season.items()},
            )
        for k in g:
            if k != "V1" and "V1" in g:
                print("  ", show(f"{k} over V1", rct.versus(g[k], g["V1"])))
        if "V4" in g and "V2" in g:
            print("  ", show("V4 over V2", rct.versus(g["V4"], g["V2"])))


def setup():
    P, on, info = load()
    P, on = P.with_columns(c("season").cast(pl.Int32)), on.with_columns(c("season").cast(pl.Int32))
    info = info.with_columns(c("season").cast(pl.Int32))
    return P, on, info, all_runs().with_columns(c("season").cast(pl.Int32))


def decisions():
    P, on, info, runs = setup()
    v = vals()
    pooled = V.job_tables(P, on, info, near=False, by_group=True)
    rush = V.value(pooled["rush"], V.K["rush"]).select("gsis_id", "season", "v", "n")
    names = [*MAIN, "V2_no_twa"]
    s_pub = {k: sums(on, {"rush": rush, "run_d": v[k]}) for k in names}
    s_run = {k: sums(on, {"run_d": v[k]}) for k in names}
    s_both = {k: s_pub[k] for k in names}
    s_share = {k: sums(on.filter(c("play_type") == "run"), {"run_d": v[k]}) for k in names}
    s_parts = sums(
        on,
        {"rush": rush, "run_d": v["V1"], "db_stops": v["db_stops"], "front_rush": v["front_rush"]},
    )
    tr = rct.team_rates(P)

    print("== PUBLISHED TEST (defense, columns rush + run_d). Decision 1: V3 against V0")
    for yrs, kw in PERIODS:
        g = {k: rct.gain(tr, s_pub[k], "defense", ["rush", "run_d"], **kw) for k in names}
        g["V3 as separate columns"] = rct.gain(
            tr, s_parts, "defense", ["rush", "run_d", "db_stops", "front_rush"], **kw
        )
        g["rush alone"] = rct.gain(tr, s_pub["V0"], "defense", ["rush"], **kw)
        print(f"-- {yrs}")
        for k in g:
            print(
                "  ",
                show(k, g[k]),
                "| by season",
                {t: round(100 * q, 1) for t, q in g[k].by_season.items()},
            )
        for a, b in (
            ("V1", "V0"),
            ("V2", "V0"),
            ("V3", "V0"),
            ("V4", "V0"),
            ("V3 as separate columns", "V0"),
            ("V3", "V1"),
            ("V1", "rush alone"),
        ):
            print("  ", show(f"{a} over {b}", rct.versus(g[a], g[b])))

    print("\n== RUN YARDSTICK (column run_d only). Decision 2: V4 against V1")
    for what, lab in (("success", "success over expected (main)"), ("epa", "EPA a run (second)")):
        yard(run_rates(runs, P, what), s_run, {k: ["run_d"] for k in names}, lab)
    rt = run_rates(runs, P, "success")
    print("\n== Sensitivities (success over expected)")
    yard(rt, s_both, {k: ["rush", "run_d"] for k in names}, "with the rush column too")
    yard(rt, s_share, {k: ["run_d"] for k in names}, "roster shares of run plays")

    print("\n== Twin: values shuffled within season and group, run yardstick, 2019-2024, 20 seeds")
    for k in MAIN:
        g = [
            rct.gain(
                rt,
                sums(
                    on,
                    shuffle(v[k], info, seed),
                ),
                "defense",
                ["run_d"],
            ).gain
            for seed in range(20)
        ]
        print(
            f"   {k}: mean {100 * np.mean(g):+.2f}, 5-95% {100 * np.quantile(g, 0.05):+.2f} to {100 * np.quantile(g, 0.95):+.2f}"
        )


def shuffle(v: pl.DataFrame, info: pl.DataFrame, seed: int) -> dict[str, pl.DataFrame]:
    """`rct.shuffled` in a fixed order, so a seed gives the same draw on every run."""
    x = v.select("gsis_id", "season", "v").join(
        info.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left"
    )
    x = x.sort("season", "group", "gsis_id", nulls_last=True)
    rng = np.random.default_rng(seed)
    parts = [
        g.with_columns(v=pl.Series(rng.permutation(g["v"].to_numpy())))
        for g in x.partition_by("season", "group", maintain_order=True)
    ]
    return {"run_d": pl.concat(parts)}


# ---------------------------------------------------------------- planted effects
def plant():
    P, on, info, runs = setup()
    v = vals()
    front = info.filter(c("group").is_in(["DL", "LB"]))["gsis_id"].unique().sort().to_list()
    P10 = P2010_runs()
    price = prices(P10, [*D.TACKLE_IDS, *TWA])
    snaps = on.filter((c("side") == "defense") & (c("play_type") == "run")).select(
        "gsis_id", "game_id", "play_id"
    )
    print("== Plant in the plays: 20% of DL and LB turn successes into failures while on the field")
    for p_ in (0.0, 0.05, 0.10):
        rows = []
        for seed in range(5 if p_ else 1):
            rng = np.random.default_rng(100 + seed)
            planted = pl.DataFrame(
                {
                    "gsis_id": [
                        g for g, u in zip(front, rng.random(len(front)), strict=True) if u < 0.2
                    ]
                }
            )
            m = snaps.join(planted, on="gsis_id", how="semi").group_by("game_id", "play_id").len()
            r = runs.join(
                m, on=["game_id", "play_id"], how="left", maintain_order="left"
            ).with_columns(c("len").fill_null(0))
            r = r.sort("game_id", "play_id")
            u = pl.Series(rng.random(r.height))
            r = r.with_columns(
                success=pl.when((c("success") == 1) & (u < 1 - (1 - p_) ** c("len")))
                .then(0.0)
                .otherwise(c("success"))
            ).drop("len")
            pres = presence(r, on)
            j = (
                v["V2"]
                .join(
                    pres.select("gsis_id", "season", "pres"), on=["gsis_id", "season"], how="left"
                )
                .join(price.select("season", "p_fail"), on="season")
            )
            v4 = j.select("gsis_id", "season", v=c("v") + c("pres").fill_null(0.0) * c("p_fail"))
            if p_ == 0:
                gap = (
                    v4.join(v["V4"], on=["gsis_id", "season"], suffix="_o")
                    .select((c("v") - c("v_o")).abs().max())
                    .item()
                )
                print(f"   nothing planted: V4 rebuilt, largest gap {gap:.1e}")
            d = pres.join(
                info.select("gsis_id", "season", "group"), on=["gsis_id", "season"]
            ).filter(c("group").is_in(["DL", "LB"]) & (c("neff") >= 100))
            is_p = c("gsis_id").is_in(planted["gsis_id"].to_list())
            sep = d.filter(is_p)["pres"].mean() - d.filter(~is_p)["pres"].mean()
            tr = run_rates(r, P, "success")
            g = {
                k: rct.gain(tr, sums(on, {"run_d": t}), "defense", ["run_d"])
                for k, t in (("V1", v["V1"]), ("V2", v["V2"]), ("V4", v4))
            }
            d41, d42 = rct.versus(g["V4"], g["V1"]), rct.versus(g["V4"], g["V2"])
            rows.append(
                (
                    100 * sep,
                    100 * g["V1"].gain,
                    100 * g["V4"].gain,
                    100 * d41[0],
                    d41[1] > 0,
                    100 * d42[0],
                    d42[1] > 0,
                )
            )
        a = np.array(rows, dtype=float)
        print(
            f"   planted {100 * p_:.0f} points: planted players' presence higher by {a[:, 0].mean():+.2f} points; V1 gain {a[:, 1].mean():+.2f}, V4 {a[:, 2].mean():+.2f}; "
            f"V4 over V1 {a[:, 3].mean():+.2f} (range above 0 in {int(a[:, 4].sum())}/{len(a)}); V4 over V2 {a[:, 5].mean():+.2f} ({int(a[:, 6].sum())}/{len(a)})"
        )

    print(
        "\n== Plant in the team result (published test): V3's part not explained by V0 or rush, sized at 2% of the target's variance"
    )
    pooled = V.job_tables(P, on, info, near=False, by_group=True)
    rush = V.value(pooled["rush"], V.K["rush"])
    s0, s3 = sums(on, {"rush": rush, "run_d": v["V0"]}), sums(on, {"rush": rush, "run_d": v["V3"]})
    tr = rct.team_rates(P).filter(c("side") == "defense")
    j = tr.join(s0, on=["team", "season"]).join(
        s3.select("team", "season", r3="run_d"), on=["team", "season"]
    )
    X = np.column_stack([np.ones(j.height), j["rush"], j["run_d"]])
    res = j["r3"].to_numpy() - X @ np.linalg.lstsq(X, j["r3"].to_numpy(), rcond=None)[0]
    for share in (0.0, 0.02, 0.05):
        gamma = np.sqrt(share * j["rate"].var() / res.var())
        t2 = j.with_columns(rate=c("rate") + pl.Series(gamma * res)).select(tr.columns)
        a, b = (
            rct.gain(t2, s3, "defense", ["rush", "run_d"]),
            rct.gain(t2, s0, "defense", ["rush", "run_d"]),
        )
        print(f"   planted {100 * share:.0f}%:", show("V3 over V0", rct.versus(a, b)))


# ---------------------------------------------------------------- repeats, movers, link, positions
def describe():
    P, on, info, _ = setup()
    v = vals()
    team = (
        on.group_by("gsis_id", "season", "team")
        .len()
        .sort("len", "team", descending=True)
        .unique(["gsis_id", "season"], keep="first")
        .select("gsis_id", "season", "team")
    )
    rush = v["rush"].filter(c("n") >= 300).select("gsis_id", "season", z="v")
    rows = []
    for k in MAIN:
        for raw in (False, True) if k in ("V0", "V1") else (False,):
            t = v[k].filter(c("n") >= 300)
            t = t.with_columns(y=c("x") / c("n") if raw else c("v"))
            t = (
                t.join(info.select("gsis_id", "season", "group"), on=["gsis_id", "season"])
                .join(team, on=["gsis_id", "season"])
                .filter(c("group").is_in(["DL", "LB", "DB"]))
            )
            q = t.join(
                t.select("gsis_id", season=c("season") - 1, y2="y", t2="team"),
                on=["gsis_id", "season"],
            )
            link = t.join(rush, on=["gsis_id", "season"])
            for grp in ("all", "DL", "LB", "DB"):
                f = q if grp == "all" else q.filter(c("group") == grp)
                lk = link if grp == "all" else link.filter(c("group") == grp)
                r = lambda x, a="y", b="y2": (
                    round(float(np.corrcoef(x[a], x[b])[0, 1]), 2) if x.height >= 30 else None
                )
                st, mv = f.filter(c("team") == c("t2")), f.filter(c("team") != c("t2"))
                rows.append(
                    {
                        "version": k + (" raw" if raw else ""),
                        "group": grp,
                        "repeats": r(f),
                        "pairs": f.height,
                        "stayers": r(st),
                        "movers": r(mv),
                        "n_movers": mv.height,
                        "with_rush": r(lk, "y", "z"),
                        "n_link": lk.height,
                    }
                )
    with pl.Config(
        tbl_rows=60, tbl_cols=12, tbl_hide_dataframe_shape=True, tbl_hide_column_data_types=True
    ):
        print(pl.DataFrame(rows))


# ---------------------------------------------------------------- the look
def look(proposed: str = "V1"):
    _, _, info, _ = setup()
    v = vals()
    names = (
        pl.read_csv(
            f"{DATA}raw/nflverse/player_ids/db_playerids.csv",
            infer_schema_length=0,
            null_values="NA",
        )
        .select("gsis_id", "name")
        .drop_nulls()
        .unique("gsis_id")
    )
    g = info.select("gsis_id", "season", "group")
    ranked = {}
    for k in MAIN:
        t = v[k].filter(c("n") >= 200).join(g, on=["gsis_id", "season"])
        ranked[k] = t.with_columns(
            pct=(c("v").rank().over("season", "group") - 1)
            / (pl.len().over("season", "group") - 1)
            * 100,
            rank=c("v").rank(descending=True).over("season", "group"),
            of=pl.len().over("season", "group"),
        )
    for pid, nm in (
        ("00-0032424", "D.J. Reader"),
        ("00-0036621", "Nick Bolton"),
        ("00-0035718", "Quinnen Williams"),
    ):
        rows = None
        for k in MAIN:
            t = (
                ranked[k]
                .filter(c("gsis_id") == pid)
                .select("season", "group", "n", pl.col("pct").round(0).alias(k))
            )
            rows = t if rows is None else rows.join(t.select("season", k), on="season")
        print(f"\n== {nm}: percentile within position group, 200+ run snaps")
        with pl.Config(tbl_hide_dataframe_shape=True, tbl_hide_column_data_types=True, tbl_rows=20):
            print(rows.sort("season"))
    for grp in ("DL", "LB"):
        for k in dict.fromkeys(("V1", proposed)):
            t = (
                ranked[k]
                .filter((c("season") == 2024) & (c("group") == grp))
                .sort("v", descending=True)
                .head(10)
                .join(names, on="gsis_id", how="left")
                .sort("v", descending=True)
            )
            print(
                f"\n== Top 10 {grp}, 2024, {k} (of {t['of'][0]}):",
                "; ".join(
                    f"{i + 1}. {r['name'] or r['gsis_id']} ({int(r['n'])})"
                    for i, r in enumerate(t.iter_rows(named=True))
                ),
            )


if __name__ == "__main__":
    {
        "decisions": decisions,
        "plant": plant,
        "describe": describe,
        "look": lambda: look(*sys.argv[2:]),
    }[sys.argv[1]]()
