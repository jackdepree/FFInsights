# ruff: noqa: E501
"""N7's I251 again, with coordinators (the CEO, 2026-12-01: "if we can get the data for the
coordinators each year, then we should get it"). N7 found a defense's faced tendency carries from
the last 8 games of season t into the first 8 of t+1 when the head coach stays (r +0.19 pass rate
over expected, +0.24 shotgun) and not when he changes. Is that the defensive coordinator or the
head coach? Odds in N7.md ("I251 with coordinators"), written before this ran.

The coordinator table is `pcf.data.sources.wikipedia_staff` (Wikipedia's team-season pages). The
DC of season t is the last one listed for t (the final staff box's, else the infobox's last
name); the DC of t+1 is the opening one. Pairs need both seasons' DC. Four groups: head coach kept
or changed, crossed with DC kept or changed. Teams resampled.

Run from pcf/:  python projects/retro/batches/n7_coord.py > projects/retro/batches/n7_coord.txt
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config

sys.path.insert(0, str(Path(__file__).parent))
import n7  # noqa: E402

c = pl.col
R = n7.R


def norm(name: str | None) -> str | None:
    """A name for matching across pages: lower case, no notes, periods, middle initials or suffixes."""
    if not name:
        return None
    s = re.sub(r"\(.*?\)", "", name).lower().replace(".", "")
    s = re.sub(r"\b(jr|sr|ii|iii)\b", "", s)
    parts = [w for w in s.split() if len(w) > 1]
    return " ".join([parts[0], parts[-1]]) if len(parts) >= 2 else (parts[0] if parts else None)


def last_name(v: str | None) -> str | None:
    """The last holder listed (notes dropped)."""
    if not v:
        return None
    items = [x for x in re.split(r";|\band\b", re.sub(r"\(.*?\)", "", v)) if x.strip() and not re.search(r"fired|interim|resign|week|replac|promot|demot|reassign|relieved|took over", x, re.I)]
    return items[-1].strip(" ,") if items else None


def coord() -> pl.DataFrame:
    t = pl.read_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet")
    return t.with_columns(
        dc_last=pl.struct("dc_final", "dc").map_elements(lambda r: last_name(r["dc_final"]) or last_name(r["dc"]), return_dtype=pl.String),
    ).with_columns(
        dc_last_n=c("dc_last").map_elements(norm, return_dtype=pl.String),
        dc_open_n=c("dc_open").map_elements(norm, return_dtype=pl.String),
    ).with_columns(c("season").cast(pl.Int32))


def pairs(d: pl.DataFrame, ts: pl.DataFrame, games: pl.DataFrame) -> pl.DataFrame:
    """N7's I251 pairs (as in n7.i251), with the DC of t (last) and t+1 (opening)."""
    rp = d.filter((c("pass") == 1) | (c("rush") == 1))
    rp = rp.with_columns(pr=c("pass_oe") - c("pass_oe").mean().over("posteam", "season"), sg=c("shotgun") - c("shotgun").mean().over("posteam", "season"))
    dg = rp.group_by("game_id", "defteam", "season").agg(pr=c("pr").mean(), sg=c("sg").mean()).rename({"defteam": "team"})
    dg = dg.join(games.select("game_id", "team", "game_no", "week"), on=["game_id", "team"])
    dg = dg.join(dg.group_by("team", "season").agg(n=pl.len()), on=["team", "season"])
    late = dg.filter(c("game_no") > c("n") - 8).group_by("team", "season").agg(pr_l=c("pr").mean(), sg_l=c("sg").mean())
    early = dg.filter(c("game_no") <= 8).group_by("team", "season").agg(pr_e=c("pr").mean(), sg_e=c("sg").mean()).with_columns(c("season") - 1)
    p = late.join(early, on=["team", "season"]).join(ts.select("team", "season", "last_coach"), on=["team", "season"])
    p = p.join(ts.select("team", (c("season") - 1).alias("season"), c("open_coach").alias("coach_n")), on=["team", "season"])
    p = p.filter(c("season") + 1 >= 2007).with_columns(hc_stay=c("last_coach") == c("coach_n"))
    k = coord()
    p = p.join(k.select("team", "season", dc_t=c("dc_last_n")), on=["team", "season"], how="left")
    p = p.join(k.select("team", (c("season") - 1).alias("season"), dc_n=c("dc_open_n")), on=["team", "season"], how="left")
    # a head coach who is his own DC: the page names no DC; those pairs drop with the missing ones
    return p.with_columns(dc_stay=c("dc_t") == c("dc_n"))


def main() -> None:
    d = n7.plays()
    ts, games = n7.coaches()
    p = pairs(d, ts, games)
    R("# I251 with coordinators: a defense's faced tendency, last 8 games of t against the first 8 of t+1")
    have = p.filter(c("dc_t").is_not_null(), c("dc_n").is_not_null())
    R(f"\n## Coverage: {p.height} pairs (targets 2007-2024), {have.height} with both seasons' DC named")
    R("  by target season: " + ", ".join(f"{s + 1} {n}" for s, n in have.group_by("season").len().sort("season").iter_rows()))
    g = have.group_by("hc_stay", "dc_stay").len().sort("hc_stay", "dc_stay")
    R("  groups: " + "; ".join(f"head coach {'kept' if a else 'changed'}, DC {'kept' if b else 'changed'}: {n}" for a, b, n in g.iter_rows()))
    R("\n## r of the defense's part, late t against early t+1 (90%, teams resampled)")
    groups = {
        "HC kept, DC kept": (c("hc_stay") & c("dc_stay")),
        "HC kept, DC changed": (c("hc_stay") & ~c("dc_stay")),
        "HC changed, DC kept": (~c("hc_stay") & c("dc_stay")),
        "HC changed, DC changed": (~c("hc_stay") & ~c("dc_stay")),
        "DC kept (any head coach)": c("dc_stay"),
        "DC changed (any head coach)": ~c("dc_stay"),
        "HC kept (N7's stayers, these pairs)": c("hc_stay"),
        "HC changed (these pairs)": ~c("hc_stay"),
    }
    for x, lab in (("pr", "faced pass rate over expected"), ("sg", "faced shotgun")):
        R(f"  {lab}:")
        for name, f in groups.items():
            q = have.filter(f)
            if q.height < 12:
                R(f"    {name:38s} {q.height} pairs, too few")
                continue
            r = n7.boot_r(q, f"{x}_l", f"{x}_e")
            R(f"    {name:38s} r {r[0]:+.2f} ({r[1]:+.2f} to {r[2]:+.2f}), {q.height} pairs")
        gd = n7.boot_gap(have, f"{x}_l", f"{x}_e", "dc_stay")
        R(f"    gap, DC kept less DC changed: {gd[0]:+.2f} (90% {gd[1]:+.2f} to {gd[2]:+.2f})")
        hk = have.filter(c("hc_stay"))
        gk = n7.boot_gap(hk, f"{x}_l", f"{x}_e", "dc_stay")
        R(f"    gap within head coach kept, DC kept less changed: {gk[0]:+.2f} (90% {gk[1]:+.2f} to {gk[2]:+.2f})")
        gh = n7.boot_gap(have.filter(c("dc_stay")), f"{x}_l", f"{x}_e", "hc_stay")
        R(f"    gap within DC kept, head coach kept less changed: {gh[0]:+.2f} (90% {gh[1]:+.2f} to {gh[2]:+.2f})")
    # a two-input read: does the DC's stay add beyond the head coach's? (late t times each flag)
    R("\n## Both at once: early t+1 on late t, late t x head coach kept, late t x DC kept (least squares, teams resampled)")
    for x, lab in (("pr", "faced pass rate over expected"), ("sg", "faced shotgun")):
        q = have.drop_nulls([f"{x}_l", f"{x}_e"])
        yv, lv = q[f"{x}_e"].to_numpy(), q[f"{x}_l"].to_numpy()
        hs, ds = q["hc_stay"].to_numpy().astype(float), q["dc_stay"].to_numpy().astype(float)
        X = np.column_stack([np.ones_like(lv), lv, lv * hs, lv * ds, hs, ds])
        b0 = np.linalg.lstsq(X, yv, rcond=None)[0]
        tm = q["team"].to_numpy()
        u, inv = np.unique(tm, return_inverse=True)
        idx = [np.flatnonzero(inv == k) for k in range(len(u))]
        bs = []
        for _ in range(n7.N.DRAWS):
            ix = np.concatenate([idx[k] for k in n7.RNG.integers(0, len(u), len(u))])
            bs.append(np.linalg.lstsq(X[ix], yv[ix], rcond=None)[0])
        bs = np.array(bs)
        lo, hi = np.quantile(bs, [0.05, 0.95], axis=0)
        sd = float(np.std(lv))
        R(f"  {lab} (slopes per sd of late t): base {b0[1] * sd:+.4f}, x head coach kept {b0[2] * sd:+.4f} ({lo[2] * sd:+.4f} to {hi[2] * sd:+.4f}), x DC kept {b0[3] * sd:+.4f} ({lo[3] * sd:+.4f} to {hi[3] * sd:+.4f}); {q.height} pairs")


if __name__ == "__main__":
    main()
