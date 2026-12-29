# ruff: noqa: E501
"""The checks of RULES_2.md: half each with the average quarterback at zero, against version 3, the
first try beside. Writes `report_2.txt` and `movers_2024_2.csv` here and a preview history under
`data/interim/voe_half_each/`; publishes nothing.

    python projects/voe/half_each/checks_2.py
"""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import checks as C
import numpy as np
import polars as pl
from polars.testing import assert_frame_equal

from pcf.config import get_config
from pcf.experts.voe import data as D
from pcf.experts.voe import half_each as H
from pcf.experts.voe import half_each_zero as Z
from pcf.experts.voe import ladder as L
from pcf.experts.voe import rct
from pcf.experts.voe import run as R
from pcf.experts.voe import values as V

c = pl.col
HERE = Path(__file__).resolve().parent
OUT = get_config().zone("interim") / "voe_half_each"
KEY = C.KEY
out = C.out


def hashes() -> dict[str, str]:
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:8] for f in sorted(D.cache_dir().glob("*.parquet"))}


def books(p: pl.DataFrame, info: pl.DataFrame, inp1: L.Inputs, inp: L.Inputs) -> bool:
    ok = C.books(p)
    m = Z.average(p, info)
    a = inp1.raw[(False, False)]["qb"].join(inp.raw[(False, False)]["qb"], on=["gsis_id", "season"], suffix="_new", how="full", coalesce=True)
    a = a.join(m.select("season", "m"), on="season")
    gap = (a["x"] - a["m"] * a["n"] - a["x_new"]).abs().max()
    same_n = bool((a["n"] == a["n_new"]).all())
    rec = inp.raw[(False, False)]["receiver"].sort("gsis_id", "season")
    assert_frame_equal(rec, inp1.raw[(False, False)]["receiver"].sort("gsis_id", "season"), check_exact=False, rel_tol=0, abs_tol=1e-12)
    qbs = info.filter(c("group") == "QB").select("gsis_id", "season")
    left = a.join(qbs, on=["gsis_id", "season"], how="semi").group_by("season").agg(z=c("x_new").sum())["z"].abs().max()
    other = H.credit(p).filter(c("passer_player_id").is_not_null()).join(qbs.rename({"gsis_id": "passer_player_id"}), on=["passer_player_id", "season"], how="anti").height
    out(f"  every passer's table is the first try's less m x his chances: largest gap {gap:.1e}; chances unchanged: {same_n}; receivers' tables the first try's",
        f"  quarterbacks' summed credit after it, largest season: {left:.1e}; passer chances by men who aren't quarterbacks (same m taken off): {other}",
        "  the separate line, paid to nobody: season | m (average credit a quarterback chance) | passer chances (all) | what every passer chance gets back from nobody, -m x chances")  # fmt: skip
    all_n = a.group_by("season").agg(n=c("n").sum())
    for r in m.join(all_n, on="season").sort("season").iter_rows(named=True):
        out(f"  {r['season']} | {r['m']:+.4f} | {r['n']:,} | {-r['m'] * r['n']:+.1f}")
    return bool(ok and gap < 1e-9 and same_n and left < 1e-9)


def walk_forward(p: pl.DataFrame, on: pl.DataFrame, inp: L.Inputs) -> bool:
    used = inp.vals(*L.OFF_CFG[:3])["qb"]
    worst = 0.0
    for t in range(2017, 2025):
        past = p.filter(c("season") < t)
        info = V.player_info(inp.on.filter(c("season") < t))
        again = V.value(Z.passer_table(past, info), V.K["qb"], True).filter(c("season") < t)
        j = used.filter(c("season") < t).join(again.select("gsis_id", "season", w="v"), on=["gsis_id", "season"], how="full", coalesce=True)
        assert j["v"].null_count() == 0 and j["w"].null_count() == 0
        worst = max(worst, float((j["v"] - j["w"]).abs().max()))
    out(f"  walk-forward: for each t 2017-2024, passer values before t rebuilt from plays before t alone equal the ones used: largest gap {worst:.1e}")
    return worst < 1e-12


def games(x: pl.DataFrame, job: str, floor: float) -> pl.DataFrame:
    """Per player-season: his credit a chance in odd and even games, version 3 (`sresid`) and `new`."""
    who = H.JOB_ID[job]
    x = x.filter(c(who).is_not_null()).select(pid=who, season="season", week="week", old="sresid", new="new")
    g = x.group_by("pid", "season", "week").agg(x3=c("old").sum(), x4=c("new").sum(), n=pl.len())
    g = g.with_columns(half=(c("week").rank("ordinal").over("pid", "season") % 2).cast(pl.Int8))
    h = g.group_by("pid", "season", "half").agg(c("x3").sum(), c("x4").sum(), c("n").sum())
    h = h.filter(c("n") >= floor / 2).with_columns(r3=c("x3") / c("n"), r4=c("x4") / c("n"))
    a, b = h.filter(c("half") == 1), h.filter(c("half") == 0)
    return a.join(b, on=["pid", "season"], suffix="_e").select("pid", "season", a3="r3", b3="r3_e", a4="r4", b4="r4_e").sort("pid", "season")


def carry(p: pl.DataFrame, inp3: L.Inputs, inp: L.Inputs) -> bool:
    team = R.main_team(inp3.on)
    pos = inp3.info.select(pid="gsis_id", season="season", grp="group")
    x = H.credit(p).join(Z.average(p, inp3.info).select("season", "m"), on="season", how="left", maintain_order="left")
    credit = {"qb": x.with_columns(new=c("qb_credit") - c("m")), "receiver": x.with_columns(new=c("receiver_credit"))}
    out("\n== Check 2: carry (correlation of a man's credit a chance; 90% range of this version less version 3, players resampled)",
        "  measure | who | pairs (players) | version 3 | this version | difference")  # fmt: skip
    ok = True
    for measure in ("team to team", "game to game"):
        for job, who in (("qb", "passers"), ("receiver", "receivers")):
            floor = V.FLOOR[job]
            if measure == "team to team":
                j = C.moves(inp3.raw[(False, False)][job], inp.raw[(False, False)][job], team, floor)
            else:
                j = games(credit[job], job, floor)
            j = j.sort("pid", "season")
            parts = [(who, j, True)]
            if job == "receiver":
                jp = j.join(pos, on=["pid", "season"], how="left")
                parts += [(f"  {g}", jp.filter(c("grp") == g).sort("pid", "season"), False) for g in ("WR", "TE", "RB")]
            for label, part, gates in parts:
                n, k, r3, r4, lo, hi = C.compare(part)
                out(f"  {measure} | {label} | {n} ({k}) | {r3:.3f} | {r4:.3f} | {r4 - r3:+.3f} ({lo:+.3f} to {hi:+.3f})")
                if gates and hi < -1e-9:
                    ok = False
    return ok


def roster(inp3: L.Inputs, inp1: L.Inputs, inp: L.Inputs) -> bool:
    res = {}
    for v, x in (("3", inp3), ("first", inp1), ("new", inp)):
        sums, _ = L.compose(x, L.OFF_CFG, L.DEF_CFG)
        for side in ("offense", "defense"):
            res[v, side, "test"] = rct.gain(x.tr, sums, side, L.SHIP_COLS[side])
            res[v, side, "earlier"] = rct.gain(x.tr, sums, side, L.SHIP_COLS[side], seasons=rct.EARLIER, others=True)
    out("\n== Check 3: the roster-change test (gain over last season's team rate, 90% from teams). 2019-2024 is NOT a fresh test (RULES_2.md)")
    ok = True
    for era, label in (("test", "2019-2024"), ("earlier", "2017-2018")):
        for side in ("offense", "defense"):
            a, b, f = res["new", side, era], res["3", side, era], res["first", side, era]
            d, lo, hi = rct.versus(a, b)
            line = f"  {label}, {side}: version 3 {R.fmt(b)}; this version {R.fmt(a)}; less version 3 {100 * d:+.3f} ({100 * lo:+.3f} to {100 * hi:+.3f})"
            ok &= not hi < -1e-12
            if side == "offense":
                d, lo, hi = rct.versus(a, f)
                line += f"; less the first try {100 * d:+.3f} ({100 * lo:+.3f} to {100 * hi:+.3f})"
            out(line)
        for v, name in (("3", "version 3"), ("new", "this version")):
            a = rct.combined(res[v, "offense", era], res[v, "defense", era])
            out(f"  {label}, both sides, {name}: {R.pct(a[0])} ({100 * a[1]:+.1f} to {100 * a[2]:+.1f})")
    for v, name in (("3", "version 3"), ("first", "first try"), ("new", "this version")):
        out(f"  offense per season, {name}: " + R.per_season(res[v, "offense", "test"]))
    return ok


def who_moves(inp3: L.Inputs, h3: pl.DataFrame, h1: pl.DataFrame, h: pl.DataFrame) -> None:
    who = C.names()
    OUT.mkdir(parents=True, exist_ok=True)
    C.HERE = OUT  # checks.movers writes its csv beside itself; the first try's must stay
    C.movers(h3, h, who)
    shutil.copy(OUT / "movers_2024.csv", HERE / "movers_2024_2.csv")

    n = inp3.raw[(False, False)]["qb"].filter(c("season") == 2024).select("gsis_id", "n")
    out("\n  football check: 2024 quarterback top 10 by total points, and each man's 2024 pass plays")
    for name, hh in (("version 3", h3), ("first try", h1), ("this version", h)):
        t = C.totals(hh).filter(c("group") == "QB").join(n, on="gsis_id", how="left").with_columns(c("n").fill_null(0))
        t = t.sort("total", descending=True).head(10)
        cells = ", ".join(f"{who.get(r['gsis_id'], r['gsis_id'])} {r['total']:+.1f} ({r['n']})" for r in t.iter_rows(named=True))
        out(f"  {name}: {t.filter(c('n') < 200).height} of 10 under 200: {cells}")

    out("\n  the average value a chance by position, 2024 (weighted by chances): version 3, first try, this version")
    for job, groups in (("qb", ("QB",)), ("receiver", ("WR", "TE", "RB"))):
        a = h3.filter((c("job") == job) & (c("season") == 2024)).select("gsis_id", "group", "chances", v3="value")
        for hh, k in ((h1, "v1"), (h, "v2")):
            a = a.join(hh.filter((c("job") == job) & (c("season") == 2024)).select("gsis_id", **{k: "value"}), on="gsis_id")
        for g in groups:
            x = a.filter(c("group") == g)
            w = x["chances"].to_numpy()
            out(f"    {job} job, {g}: " + ", ".join(f"{np.average(x[k].to_numpy(), weights=w):+.4f}" for k in ("v3", "v1", "v2")))


def replacement(p: pl.DataFrame, info: pl.DataFrame) -> None:
    m = Z.average(p, info).select("season", "m")
    two = p.filter((c("pass") == 1) & H.targeted()).join(m, on="season", how="left", maintain_order="left")
    pos = info.select("gsis_id", "season", grp="group").unique(["gsis_id", "season"], keep="first", maintain_order=True)
    two = two.join(pos.rename({"gsis_id": "receiver_player_id"}), on=["receiver_player_id", "season"], how="left")
    out("\n== Check 5: replacement level for the pass jobs (credit a target; men under 200 targets thrown / 50 caught in the three seasons before; all men in brackets)",
        "  season | QB | WR | TE | RB")  # fmt: skip
    for s in range(2019, 2025):
        w = two.filter(c("season").is_between(s - 3, s - 1)).with_columns(qb=0.5 * c("sresid") - c("m"), rec=0.5 * c("sresid"))
        cells = []
        for who, floor, col, part in (("passer_player_id", 200, "qb", w), *[("receiver_player_id", 50, "rec", w.filter(c("grp") == g)) for g in ("WR", "TE", "RB")]):
            men = part.group_by(who).agg(v=c(col).sum(), n=pl.len())
            low = men.filter(c("n") < floor)
            cells.append(f"{low['v'].sum() / low['n'].sum():+.3f} ({part[col].mean():+.3f})")
        out(f"  {s} | " + " | ".join(cells))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    before = hashes()
    d = D.load()
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    assert p["season"].max() == 2024
    inp3 = L.Inputs(p, d["on_field"])
    inp1 = H.Inputs(p, d["on_field"])
    inp = Z.Inputs(p, d["on_field"])
    h3, h1, h = (H.history(x, d["known"]) for x in (inp3, inp1, inp))
    h.write_parquet(OUT / "history_v4z_preview.parquet")

    saved = pl.read_parquet(get_config().zone("outputs") / "voe" / C.V3 / "history.parquet")
    out("== Also required")
    assert_frame_equal(h3.select(saved.columns).sort(KEY), saved.sort(KEY), check_exact=False, rel_tol=0, abs_tol=1e-12)
    out(f"  version 3 rebuilt from this branch equals the saved run {C.V3[:8]}: {saved.height:,} rows, every column (to 1e-12)")
    other = c("job") != "qb"
    assert_frame_equal(h.filter(other).sort(KEY), h1.filter(other).sort(KEY), check_exact=False, rel_tol=0, abs_tol=1e-12)
    others = ~c("job").is_in(["qb", "receiver"])
    assert_frame_equal(h.filter(others).sort(KEY), h3.filter(others).sort(KEY), check_exact=False, rel_tol=0, abs_tol=1e-12)
    out(f"  rows other than passer equal the first try's ({h.filter(other).height:,}); receiver values are the first try's; rows other than passer and receiver equal version 3's")
    forward = walk_forward(p, d["on_field"], inp)

    out("")
    ok = {"1": books(p, inp.info, inp1, inp)}
    ok["2"] = carry(p, inp3, inp)
    ok["3"] = roster(inp3, inp1, inp)
    who_moves(inp3, h3, h1, h)
    replacement(p, inp.info)
    after = hashes()
    out("\n== VOE's caches, sha256 before and after: " + ("unchanged " if before == after else "CHANGED ") + ", ".join(f"{k} {v}" for k, v in after.items()))
    out("== Gates: " + ", ".join(f"check {k} {'passes' if v else 'FAILS'}" for k, v in ok.items()) + f"; walk-forward {'clean' if forward else 'LEAKS'}")
    (HERE / "report_2.txt").write_text("\n".join(C.LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
