"""Old against new forecasts, row by row (the files `consumers.py` saved).

    python compare.py qb <old> <new>
    python compare.py oq <old> <new>
    python compare.py stab <old> <new>

A gain is the share of the old forecast's weighted squared error that the new one removes (positive
favours the new), with a 90% interval from resampled players or teams.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import polars as pl

c = pl.col
PRED = Path(__file__).resolve().parents[3] / "data" / "interim" / "expectation_audit" / "pred"


def gain(y, w, old, new, ids, draws: int = 2000) -> str:
    """1 - SSE(new)/SSE(old) with a 90% interval over resampled `ids`."""
    m = np.isfinite(y) & np.isfinite(old) & np.isfinite(new) & np.isfinite(w)
    y, w, old, new = y[m], w[m], old[m], new[m]
    _, ix = np.unique(np.asarray(ids)[m], return_inverse=True)
    a = np.bincount(ix, w * (y - old) ** 2)
    b = np.bincount(ix, w * (y - new) ** 2)
    rng = np.random.default_rng(0)
    pick = rng.integers(0, len(a), (draws, len(a)))
    lo, hi = np.quantile(1 - b[pick].sum(1) / a[pick].sum(1), [0.05, 0.95])
    moved = float(np.average(np.abs(new - old), weights=w))
    spread = float(np.sqrt(np.average((y - old) ** 2, weights=w)))
    return (
        f"{1 - b.sum() / a.sum():+.3%} (90% {lo:+.3%} to {hi:+.3%}); n {m.sum()}; "
        f"mean move {moved / spread:.2%} of the old error's size"
    )


def read(name: str) -> pl.DataFrame:
    return pl.read_parquet(PRED / f"{name}.parquet")


def pair(name: str, old: str, new: str, keys: list[str], part: str = "") -> pl.DataFrame:
    tail = f"_{part}" if part else ""
    a = read(f"{name}_{old}{tail}")
    b = read(f"{name}_{new}{tail}")
    assert a.height == b.height, (name, a.height, b.height)
    return a.join(b, on=keys, suffix="_new", how="inner", validate="1:1")


def qb(old: str, new: str) -> None:
    j = pair("qb", old, new, ["season", "id"], "season")
    print("next season (context rungs use receivers' yards after catch over expected)")
    for r in ("r1", "r2", "r4"):
        print(
            f"  {r}:",
            gain(*(j[x].to_numpy() for x in ("y", "w", r, f"{r}_new")), j["id"].to_numpy()),
        )
    m = np.isfinite(j["r1"].to_numpy()) & np.isfinite(j["r2"].to_numpy())
    f = j.filter(pl.Series(m))
    for lab, col in (("old", "r2"), ("new", "r2_new")):
        print(
            f"  the context rung against rung 1, {lab}:",
            gain(*(f[x].to_numpy() for x in ("y", "w", "r1", col)), f["id"].to_numpy()),
        )
    for part in ("next", "rest"):
        j = pair("qb", old, new, ["season", "week", "game_id", "id", "posteam"], part)
        for r in ("r1", "r2", "r3"):
            same = np.allclose(j[r].to_numpy(), j[f"{r}_new"].to_numpy(), equal_nan=True)
            print(f"in season, {part} {r}: identical {same}")


def oq(old: str, new: str) -> None:
    keys = ["gsis_id", "game_id", "quantity"]
    j = read(f"oq_{old}").join(read(f"oq_{new}"), on=keys, suffix="_new", validate="1:1")
    print("rows", j.height, "| same outcomes:", np.allclose(j["y"].to_numpy(), j["y_new"].to_numpy()))
    ids = j["gsis_id"].to_numpy()
    a, b = j["loss"].to_numpy(), j["loss_new"].to_numpy()
    _, ix = np.unique(ids, return_inverse=True)
    sa, sb = np.bincount(ix, a), np.bincount(ix, b)
    pick = np.random.default_rng(0).integers(0, len(sa), (2000, len(sa)))
    lo, hi = np.quantile(1 - sb[pick].sum(1) / sa[pick].sum(1), [0.05, 0.95])
    print(f"range score: {a.mean():.5f} -> {b.mean():.5f}; gain {1 - sb.sum() / sa.sum():+.3%} (90% {lo:+.3%} to {hi:+.3%})")
    y = j["y"].to_numpy()
    for lab, t in (("old", ""), ("new", "_new")):
        inside = (y >= j[f"q10{t}"].to_numpy()) & (y <= j[f"q90{t}"].to_numpy())
        print(f"  {lab}: q10-q90 holds {inside.mean():.1%}")
    print("mean forecast move (points):", float(np.abs(j["mean_new"] - j["mean"]).mean()))


def corr_move(y, w, old, new, ids, draws: int = 2000) -> str:
    """Weighted correlation of each forecast with a raw target neither was built from."""
    m = np.isfinite(y) & np.isfinite(old) & np.isfinite(new) & np.isfinite(w)
    y, w, old, new = y[m], w[m], old[m], new[m]
    _, ix = np.unique(np.asarray(ids)[m], return_inverse=True)
    groups = [np.flatnonzero(ix == i) for i in range(ix.max() + 1)]

    def r(x, rows):
        cov = np.cov(x[rows], y[rows], aweights=w[rows])
        return cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1])

    rng = np.random.default_rng(0)
    every = np.arange(len(y))
    diffs = []
    for _ in range(draws):
        rows = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        diffs.append(r(new, rows) - r(old, rows))
    lo, hi = np.quantile(diffs, [0.05, 0.95])
    return f"r old {r(old, every):.4f}, new {r(new, every):.4f} (difference 90% {lo:+.4f} to {hi:+.4f}); n {m.sum()}"


def raw_targets() -> dict[str, pl.DataFrame]:
    """What happened, with no expectation in it: yards after the catch per catch, and pass rate."""
    from pcf.data.clean import standard
    from pcf.data.sources.nflverse import scan

    p = scan("pbp", list(range(2006, 2025))).filter(c("season_type") == "REG").select(
        "season", "week", "posteam", "receiver_player_id", "complete_pass", "yards_after_catch", "pass", "rush"
    ).collect()  # fmt: skip
    p = p.with_columns(c("season").cast(pl.Int64), c("week").cast(pl.Int64))
    yac = (
        p.filter(c("complete_pass") == 1, c("yards_after_catch").is_not_null())
        .group_by(gsis_id="receiver_player_id", season="season")
        .agg(raw=c("yards_after_catch").mean())
    )
    plays = standard.standard_teams(
        p.filter(((c("pass") == 1) | (c("rush") == 1)) & c("posteam").is_not_null()), "posteam"
    )
    season = plays.group_by(gsis_id="posteam", season="season").agg(raw=c("pass").mean())
    game = plays.group_by(gsis_id="posteam", season="season", week="week").agg(raw=c("pass").mean())
    return {"yac": yac, "pass_season": season, "pass_game": game}


def stab(old: str, new: str) -> None:
    raw = raw_targets()
    for part in ("next", "teams_next", "in", "teams_in"):
        a = read(f"stab_{old}_{part}")
        b = read(f"stab_{new}_{part}")
        keys = ["measure", "gsis_id", "season"] + (["week", "gi"] if "gi" in a.columns else [])
        for name in sorted(a["measure"].unique()):
            x, z = a.filter(c("measure") == name), b.filter(c("measure") == name)
            s0, s1 = x["shipped"][0], z["shipped"][0]
            cols = [*keys, "w", "y", "avg"]
            j = x.select(*cols, old=c(s0)).join(
                z.select(*cols, new=c(s1)), on=keys, suffix="_new", validate="1:1"
            )
            same_y = np.allclose(j["y"].to_numpy(), j["y_new"].to_numpy(), equal_nan=True)
            moved = not np.allclose(j["old"].to_numpy(), j["new"].to_numpy(), equal_nan=True)
            if not moved and same_y and s0 == s1:
                continue
            ids = j["gsis_id"].to_numpy()
            yo, yn, w = j["y"].to_numpy(), j["y_new"].to_numpy(), j["w"].to_numpy()
            print(f"{part} {name}: ships {s0} -> {s1}; rows {x.height}, {z.height}, matched {j.height}")
            if same_y:
                print("   same target:", gain(yo, w, j["old"].to_numpy(), j["new"].to_numpy(), ids))
                continue
            for lab, y, f, avg in (("old", yo, "old", "avg"), ("new", yn, "new", "avg_new")):
                print(f"   {lab} against its own average:", gain(y, w, j[avg].to_numpy(), j[f].to_numpy(), ids))
            table = None
            if name == "yac_oe":
                table = raw["yac"]
            elif name.endswith("proe"):
                table = raw["pass_game" if "in" == part[-2:] else "pass_season"]
            if table is None:
                continue
            t = j.with_columns(c("season").cast(pl.Int64))
            if "week" in table.columns:
                t = t.with_columns(after=c("week").cast(pl.Int64) + 1).sort("after")
                got = t.join_asof(
                    table.rename({"week": "after"}).sort("after"), on="after",
                    by=["gsis_id", "season"], strategy="forward", check_sortedness=False,
                )  # fmt: skip
            else:
                got = t.with_columns(season=c("season") + 1).join(
                    table, on=["gsis_id", "season"], how="left", maintain_order="left"
                )
            print(
                "   common raw target:",
                corr_move(got["raw"].to_numpy(), got["w"].to_numpy(), got["old"].to_numpy(),
                          got["new"].to_numpy(), got["gsis_id"].to_numpy()),
            )  # fmt: skip


if __name__ == "__main__":
    {"qb": qb, "stab": stab, "oq": oq}[sys.argv[1]](sys.argv[2], sys.argv[3])
