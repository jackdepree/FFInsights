# ruff: noqa: E501
"""The run-defense versions V0 to V4 (METHOD.md). `python versions.py base` reproduces the published
numbers; `build` writes every version's player values to interim/voe_run_defense/.
Run from pcf/ with PYTHONPATH=src. Reads shared data, writes only under interim/voe_run_defense/."""

from __future__ import annotations

import glob
import os
import sys
from pathlib import Path

import numpy as np
import polars as pl

DATA = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/"
os.environ["PCF_DATA_DIR"] = DATA
from pcf.experts.voe import data as D  # noqa: E402
from pcf.experts.voe import rct  # noqa: E402
from pcf.experts.voe import values as V  # noqa: E402

c = pl.col
OUT = Path(DATA) / "interim" / "voe_run_defense"
SEASONS = tuple(range(2016, 2025))
K = V.K["run_d"]
TWA = ["tackle_with_assist_1_player_id", "tackle_with_assist_2_player_id"]
TFL = D.RUND_IDS
CELL = ["down", "db", "fb"]


def load():
    P = pl.read_parquet(DATA + "interim/voe/outcomes.parquet").filter(c("season") <= 2024)
    on = V.on_with_plays(P, pl.read_parquet(DATA + "interim/voe/on_field.parquet"))
    return P, on, V.player_info(on)


def cells(runs: pl.DataFrame) -> pl.DataFrame:
    need = pl.when(c("down") == 1).then(0.4).when(c("down") == 2).then(0.5).otherwise(1.0) * c(
        "ydstogo"
    )
    return runs.with_columns(
        db=c("ydstogo").cut([1, 3, 6, 9, 10]).cast(pl.String),
        fb=(c("yardline_100") - 1) // 20,
        success=(c("yards_gained") >= need).cast(pl.Float64),
    )


def twa(seasons) -> pl.DataFrame:
    files = [f for s in seasons for f in glob.glob(f"{DATA}raw/nflverse/pbp/season={s}/*.parquet")]
    x = pl.scan_parquet(files, missing_columns="insert", extra_columns="ignore")
    return x.select("game_id", c("play_id").cast(pl.Int64), *TWA).collect()


def all_runs() -> pl.DataFrame:
    """Runs 2010-2024 with success, expected success from all earlier seasons, and tackle ids."""
    r = pl.read_parquet(DATA + "interim/voe/plays.parquet").filter(
        (c("play_type") == "run") & (c("season") <= 2024)
    )
    r = cells(r).join(twa(range(2010, 2025)), on=["game_id", "play_id"], how="left")
    parts = []
    for s in SEASONS:
        past = r.filter(c("season") < s)
        by_cell = past.group_by(CELL).agg(e=c("success").mean(), k=pl.len()).filter(c("k") >= 30)
        by_down = past.group_by("down").agg(e0=c("success").mean())
        x = (
            r.filter(c("season") == s)
            .join(by_cell, on=CELL, how="left")
            .join(by_down, on="down", how="left")
        )
        parts.append(x.with_columns(exp=c("e").fill_null(c("e0"))).drop("e", "e0", "k"))
    return (
        r.filter(c("season") >= 2016)
        .select("game_id", "play_id")
        .join(pl.concat(parts), on=["game_id", "play_id"])
    )


def events(runs: pl.DataFrame, tackle_ids: list[str]) -> pl.DataFrame:
    """One row per (play, player): a tackle for loss, or else a stop (any tackle on a failed run)."""

    def long(x, cols, kind):
        return (
            pl.concat([x.select("season", "game_id", "play_id", gsis_id=c(k)) for k in cols])
            .drop_nulls("gsis_id")
            .unique()
            .with_columns(kind=pl.lit(kind))
        )

    tfl = long(runs, TFL, "tfl")
    stop = long(runs.filter(c("success") == 0), tackle_ids, "stop").join(
        tfl, on=["game_id", "play_id", "gsis_id"], how="anti"
    )
    return pl.concat([tfl, stop])


def slopes(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    A = np.column_stack([np.ones(len(y)), x])
    return np.linalg.lstsq(A, y, rcond=None)[0][1:]


def prices(P2010: pl.DataFrame, tackle_ids: list[str]) -> pl.DataFrame:
    """Points saved per tackle for loss, per stop and per failed run, by season, from the six before."""
    any_tfl = pl.any_horizontal([c(k).is_not_null() for k in TFL])
    any_tk = pl.any_horizontal([c(k).is_not_null() for k in tackle_ids])
    q = P2010.with_columns(
        t=any_tfl.cast(pl.Float64),
        s=((c("success") == 0) & any_tk & ~any_tfl).cast(pl.Float64),
        f=1 - c("success"),
    )
    rows = []
    for s in SEASONS:
        tr = q.filter(c("season").is_between(s - 6, s - 1))
        y = tr["epa"].to_numpy()
        b = slopes(tr.select("t", "s").to_numpy(), y)
        f = slopes(tr.select("f").to_numpy(), y)
        rows.append((s, -b[0], -b[1], -f[0]))
    return pl.DataFrame(
        rows, schema=["season", "p_tfl", "p_stop", "p_fail"], orient="row"
    ).with_columns(c("season").cast(pl.Int32))


def rate_value(on, info, cr) -> pl.DataFrame:
    t = V.rate_xn(on, info, cr, "run", True)
    return V.value(t, K).join(t.select("gsis_id", "season", "x"), on=["gsis_id", "season"])


def stop_credit(ev: pl.DataFrame, pr: pl.DataFrame) -> pl.DataFrame:
    x = ev.join(pr, on="season").with_columns(
        p=pl.when(c("kind") == "tfl").then(c("p_tfl")).otherwise(c("p_stop"))
    )
    return x.group_by("gsis_id", "season").agg(cr=c("p").sum())


# ---------------------------------------------------------------- presence
def presence(runs: pl.DataFrame, on: pl.DataFrame) -> pl.DataFrame:
    """Success over expected on his team's runs without him minus with him, shrunk (success points)."""
    q = runs.select("game_id", "play_id", "season", team=c("defteam"), soe=c("success") - c("exp"))
    d = on.filter((c("side") == "defense") & (c("play_type") == "run")).select(
        "gsis_id", "game_id", "play_id"
    )
    d = d.join(q, on=["game_id", "play_id"])
    mapped = q.join(d.select("game_id", "play_id").unique(), on=["game_id", "play_id"], how="semi")
    tot = mapped.group_by("team", "season").agg(N=pl.len(), S=c("soe").sum())
    a = (
        d.group_by("gsis_id", "team", "season")
        .agg(on_n=pl.len(), on_s=c("soe").sum())
        .join(tot, on=["team", "season"])
    )
    a = a.with_columns(off_n=c("N") - c("on_n"), off_s=c("S") - c("on_s"))
    a = a.with_columns(
        diff=pl.when(c("off_n") > 0)
        .then(c("off_s") / c("off_n") - c("on_s") / c("on_n"))
        .otherwise(0.0),
        neff=c("on_n") * c("off_n") / (c("on_n") + c("off_n")),
    )
    g = a.group_by("gsis_id", "season").agg(
        diff=(c("diff") * c("on_n")).sum() / c("on_n").sum(), neff=c("neff").sum(),
        on_n=c("on_n").sum(), off_n=c("off_n").sum()).sort("season", "gsis_id")  # fmt: skip
    var_soe = {s: q.filter(c("season") < s)["soe"].var() for s in SEASONS[1:]}
    ks = {SEASONS[0]: 300.0}
    for s in SEASONS[1:]:
        e = g.filter((c("season") < s) & (c("on_n") >= 100) & (c("off_n") >= 100))
        tau2 = e["diff"].var() - var_soe[s] * (1 / e["neff"]).mean()
        ks[s] = var_soe[s] / tau2 if tau2 > 0 else float("inf")
    k = pl.DataFrame({"season": list(ks), "k": list(ks.values())}).with_columns(
        c("season").cast(g.schema["season"])
    )
    g = g.join(k, on="season").with_columns(
        pres=pl.when(c("k").is_finite() & (c("neff") > 0))
        .then(c("diff") * c("neff") / (c("neff") + c("k")))
        .otherwise(0.0)
    )
    return g.select("gsis_id", "season", "pres", "diff", "neff", "k")


# ---------------------------------------------------------------- the front's blend (V3)
def blend(v1: pl.DataFrame, rush: pl.DataFrame, info: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    """a x V1 + b x rush value, fit on the player's next-season raw run-tackle-for-loss rate."""
    d = v1.join(info.select("gsis_id", "season", "group"), on=["gsis_id", "season"]).filter(
        c("group").is_in(["DL", "LB"])
    )
    d = d.join(
        rush.select("gsis_id", "season", r=c("v")), on=["gsis_id", "season"], how="left"
    ).with_columns(c("r").fill_null(0.0))
    nxt = d.filter(c("n") >= 300).select("gsis_id", season=c("season") - 1, y=c("x") / c("n"))
    pairs = d.filter(c("n") >= 300).join(nxt, on=["gsis_id", "season"])
    out, w = [], {}
    for s in SEASONS:
        tr = pairs.filter(c("season") + 1 <= s)
        a, b = (
            slopes(tr.select("v", "r").to_numpy(), tr["y"].to_numpy())
            if tr.height >= 3
            else (1.0, 0.0)
        )
        w[s] = (float(a), float(b), tr.height)
        out.append(
            d.filter(c("season") == s).select("gsis_id", "season", v=a * c("v") + b * c("r"))
        )
    return pl.concat(out), w


def versions(P, on, info, tackle_ids=None, runs=None, P2010=None, verbose=False):
    """{name: gsis_id, season, v} for V0..V4, V2 without tackle-with-assist, and V3's parts."""
    ids_all = [*D.TACKLE_IDS, *TWA]
    runs = runs if runs is not None else all_runs()
    P2010 = P2010 if P2010 is not None else P2010_runs()
    info = info.with_columns(c("season").cast(pl.Int32))
    on = on.with_columns(c("season").cast(pl.Int32))
    P = P.with_columns(c("season").cast(pl.Int32))
    runs = runs.with_columns(c("season").cast(pl.Int32))
    pr = prices(P2010, ids_all)
    out = {}
    out["V0"] = rate_value(on, info, V.run_d_credit(P, all_plays=True))
    out["V1"] = rate_value(on, info, V.run_d_credit(P))
    out["V2"] = rate_value(on, info, stop_credit(events(runs, ids_all), pr))
    out["V2_no_twa"] = rate_value(
        on, info, stop_credit(events(runs, D.TACKLE_IDS), prices(P2010, D.TACKLE_IDS))
    )
    rush = V.value(
        V.rate_xn(on, info, V.credit(P, D.RUSH_IDS, D.RUSH_W), "pass", True), V.K["rush"]
    )
    front, w = blend(out["V1"], rush, info)
    front = front.join(pr.select("season", "p_tfl"), on="season").select(
        "gsis_id", "season", v3=c("v") * c("p_tfl")
    )
    g = info.select("gsis_id", "season", "group")
    j = (
        out["V2"]
        .join(g, on=["gsis_id", "season"])
        .join(front, on=["gsis_id", "season"], how="left")
    )
    j = j.join(out["V1"].select("gsis_id", "season", v1="v"), on=["gsis_id", "season"]).join(
        pr.select("season", "p_tfl"), on="season"
    )
    j = j.with_columns(
        v=pl.when(c("group") == "DB")
        .then(c("v"))
        .when(c("group").is_in(["DL", "LB"]))
        .then(c("v3"))
        .otherwise(c("v1") * c("p_tfl"))
    )
    out["V3"] = j.select("gsis_id", "season", "v", "n", "x")
    pres = presence(runs, on)
    j = (
        out["V2"]
        .join(pres, on=["gsis_id", "season"], how="left")
        .join(pr.select("season", "p_fail"), on="season")
    )
    out["V4"] = j.select(
        "gsis_id", "season", v=c("v") + c("pres").fill_null(0.0) * c("p_fail"), n="n", x="x"
    )
    # V3 as separate team columns (sensitivity)
    out["db_stops"] = out["V2"].join(
        g.filter(c("group") == "DB"), on=["gsis_id", "season"], how="semi"
    )
    out["front_rush"] = rush.join(
        g.filter(c("group").is_in(["DL", "LB"])), on=["gsis_id", "season"], how="semi"
    )
    out["rush"] = rush
    if verbose:
        print("prices (points saved per event):\n", pr)
        print(
            "V3 weights (a on V1, b on rush value, pairs):",
            {s: (round(a, 3), round(b, 3), n) for s, (a, b, n) in w.items()},
        )
        print(
            "presence k by season:",
            {
                s: round(k) if np.isfinite(k) else k
                for s, k in pres.select("season", "k").unique().sort("season").iter_rows()
            },
        )
    return out, pres


def P2010_runs() -> pl.DataFrame:
    r = pl.read_parquet(DATA + "interim/voe/plays.parquet").filter(
        (c("play_type") == "run") & (c("season") <= 2024)
    )
    return cells(r).join(twa(range(2010, 2025)), on=["game_id", "play_id"], how="left")


# ---------------------------------------------------------------- baselines
def base():
    P, on, info = load()
    tr = rct.team_rates(P)
    pooled = V.job_tables(P, on, info, near=False, by_group=False)
    grp = V.job_tables(P, on, info, near=False, by_group=True, run_d_all_plays=True)
    off = {
        j: V.value(pooled[j], V.K[j], True).select("gsis_id", "season", "v")
        for j in ("qb", "back", "receiver")
    }
    de = {j: V.value(grp[j], V.K[j]).select("gsis_id", "season", "v") for j in ("rush", "run_d")}
    for side, vals in (("offense", off), ("defense", de)):
        s = (
            rct.sums_of(on, vals)
            .filter(c("side") == side)
            .with_columns(c(pl.Float64).fill_null(0.0))
        )
        g = rct.gain(tr, s, side, list(vals))
        print(
            f"{side} published config: {100 * g.gain:+.2f}% ({100 * g.lo:+.2f} to {100 * g.hi:+.2f})"
        )


def build():
    P, on, info = load()
    out, pres = versions(P, on, info, verbose=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pl.concat(
        [
            t.select(
                "gsis_id",
                "season",
                "v",
                "n",
                c("x") if "x" in t.columns else pl.lit(None, dtype=pl.Float64).alias("x"),
                version=pl.lit(k),
            )
            for k, t in out.items()
        ],
        how="vertical_relaxed",
    ).write_parquet(OUT / "values.parquet")
    pres.write_parquet(OUT / "presence.parquet")


if __name__ == "__main__":
    {"base": base, "build": build}[sys.argv[1]]()
