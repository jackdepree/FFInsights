# ruff: noqa: E501
"""The five checks of RULES.md, version 4 against version 3. Writes to `data/interim/voe_half_each/`
and `report.txt` here; publishes nothing.

    python projects/voe/half_each/checks.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl
from polars.testing import assert_frame_equal

from pcf.config import get_config
from pcf.experts.voe import data as D
from pcf.experts.voe import half_each as H
from pcf.experts.voe import ladder as L
from pcf.experts.voe import rct
from pcf.experts.voe import run as R
from pcf.experts.voe import values as V

c = pl.col
HERE = Path(__file__).resolve().parent
OUT = get_config().zone("interim") / "voe_half_each"
V3 = "dbad2fdd4a5d4363808b90ba7ce8955f"
OFF_JOBS = ["qb", "back", "receiver"]
KEY = ["gsis_id", "season", "job"]
LINES: list[str] = []


def out(*text: str) -> None:
    for t in text:
        LINES.append(t)
        print(t, flush=True)


def names() -> dict:
    files = sorted((get_config().zone("tables") / "play" / "pbp").rglob("*.parquet"))
    cols = ["passer", "receiver", "rusher"]
    parts = []
    for f in files:
        if any(f"season={s}" in str(f) for s in (2025, 2026)):
            continue
        p = pl.read_parquet(f, columns=[f"{x}_player_{y}" for x in cols for y in ("id", "name")])
        parts += [p.select(id=c(f"{x}_player_id"), name=c(f"{x}_player_name")) for x in cols]
    u = pl.concat(parts).drop_nulls().unique("id", keep="last", maintain_order=True)
    return dict(u.iter_rows())


# ---------------------------------------------------------------- check 1
def books(p: pl.DataFrame) -> bool:
    x = H.credit(p)
    two = x.filter(H.targeted())
    gap = (two["qb_credit"] + two["receiver_credit"] - two["sresid"]).abs().max()
    rest = x.filter(~H.targeted())
    moved = 0
    for job, who in H.JOB_ID.items():
        r = rest.filter(c(who).is_not_null())
        moved += int((r[f"{job}_credit"] != r["sresid"]).sum())
    out("\n== Check 1: the books",
        f"  targeted passes {two.height:,}; largest gap between the two halves and the play: {gap:.1e}; other credit that moved: {moved} plays",
        "  summed raw credit of the two jobs on targeted passes, expected points over the situation:",
        "  season | the play once | today (both whole) | version 4 (passer + receiver)")  # fmt: skip
    for r in two.group_by("season").agg(play=c("sresid").sum(), v4=(c("qb_credit") + c("receiver_credit")).sum()).sort("season").iter_rows(named=True):
        out(f"  {r['season']} | {r['play']:+.1f} | {2 * r['play']:+.1f} | {r['v4']:+.1f}")
    s = two["sresid"].sum()
    out(f"  all | {s:+.1f} | {2 * s:+.1f} | {(two['qb_credit'] + two['receiver_credit']).sum():+.1f}; an average targeted pass {two['sresid'].mean():+.4f}")
    return bool(gap < 1e-12 and moved == 0)


# ---------------------------------------------------------------- check 2
def corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(a, b)[0, 1])


def compare(j: pl.DataFrame, draws: int = 2000, seed: int = 0) -> tuple[int, int, float, float, float, float]:
    """`j`: pid, a3, b3, a4, b4 (the two ends under each version). Players resampled together."""
    ids = j["pid"].to_numpy()
    u = np.unique(ids)
    idx = [np.flatnonzero(ids == k) for k in u]
    a3, b3, a4, b4 = (j[k].to_numpy() for k in ("a3", "b3", "a4", "b4"))
    r3, r4 = corr(a3, b3), corr(a4, b4)
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(draws):
        pick = np.concatenate([idx[k] for k in rng.integers(0, len(u), len(u))])
        d.append(corr(a4[pick], b4[pick]) - corr(a3[pick], b3[pick]))
    lo, hi = np.percentile(d, [5, 95])
    return j.height, len(u), r3, r4, float(lo), float(hi)


def moves(t3: pl.DataFrame, t4: pl.DataFrame, team: pl.DataFrame, floor: float) -> pl.DataFrame:
    a = R.pairs_of(t3, team, floor).filter("moved")
    b = R.pairs_of(t4, team, floor).filter("moved")
    return a.join(b, on=["pid", "season"], suffix="4").select(
        "pid", "season", a3="rate", b3="rate_n", a4="rate4", b4="rate_n4"
    )


def games(p: pl.DataFrame, job: str, floor: float) -> pl.DataFrame:
    """Per player-season: his credit a chance in odd and in even games, under each version."""
    x = H.credit(p)
    who = H.JOB_ID[job]
    x = x.filter(c(who).is_not_null()).select(
        pid=who, season="season", week="week", old="sresid", new=f"{job}_credit"
    )
    g = x.group_by("pid", "season", "week").agg(x3=c("old").sum(), x4=c("new").sum(), n=pl.len())
    g = g.with_columns(half=(c("week").rank("ordinal").over("pid", "season") % 2).cast(pl.Int8))
    h = g.group_by("pid", "season", "half").agg(c("x3").sum(), c("x4").sum(), c("n").sum())
    h = h.filter(c("n") >= floor / 2).with_columns(r3=c("x3") / c("n"), r4=c("x4") / c("n"))
    a, b = h.filter(c("half") == 1), h.filter(c("half") == 0)
    return a.join(b, on=["pid", "season"], suffix="_e").select(
        "pid", "season", a3="r3", b3="r3_e", a4="r4", b4="r4_e"
    ).sort("pid", "season")  # fmt: skip


def carry(inp3: L.Inputs, inp4: L.Inputs) -> bool:
    team = R.main_team(inp3.on)
    pos = inp3.info.select(pid="gsis_id", season="season", grp="group")
    out("\n== Check 2: carry (correlation of a man's credit a chance; 90% range of version 4 less version 3, players resampled)",
        "  measure | who | pairs (players) | version 3 | version 4 | difference")  # fmt: skip
    ok = True
    for measure in ("team to team", "game to game"):
        for job, who in (("qb", "passers"), ("receiver", "receivers")):
            floor = V.FLOOR[job]
            if measure == "team to team":
                j = moves(inp3.raw[(False, False)][job], inp4.raw[(False, False)][job], team, floor)
            else:
                j = games(inp3.p, job, floor)
            j = j.sort("pid", "season")
            parts = [(who, j, True)]
            if job == "receiver":
                jp = j.join(pos, on=["pid", "season"], how="left")
                parts += [(f"  {g}", jp.filter(c("grp") == g).sort("pid", "season"), False) for g in ("WR", "TE", "RB")]
            for label, part, gates in parts:
                n, k, r3, r4, lo, hi = compare(part)
                d = r4 - r3
                out(f"  {measure} | {label} | {n} ({k}) | {r3:.3f} | {r4:.3f} | {d:+.3f} ({lo:+.3f} to {hi:+.3f})")
                if gates and hi < -1e-9:
                    ok = False
    return ok


# ---------------------------------------------------------------- check 3
def roster(inp3: L.Inputs, inp4: L.Inputs) -> bool:
    res = {}
    for v, inp in (("3", inp3), ("4", inp4)):
        sums, _ = L.compose(inp, L.OFF_CFG, L.DEF_CFG)
        for side in ("offense", "defense"):
            res[v, side, "test"] = rct.gain(inp.tr, sums, side, L.SHIP_COLS[side])
            res[v, side, "earlier"] = rct.gain(inp.tr, sums, side, L.SHIP_COLS[side], seasons=rct.EARLIER, others=True)
    out("\n== Check 3: the roster-change test (gain over last season's team rate, 90% from teams)")
    ok = True
    for era, label in (("test", "2019-2024"), ("earlier", "2017-2018")):
        for side in ("offense", "defense"):
            a, b = res["4", side, era], res["3", side, era]
            d, lo, hi = rct.versus(a, b)
            out(f"  {label}, {side}: version 3 {R.fmt(b)}; version 4 {R.fmt(a)}; 4 less 3, points of last season's error {100 * d:+.3f} ({100 * lo:+.3f} to {100 * hi:+.3f})")
            ok &= not hi < -1e-12
        a = rct.combined(res["4", "offense", era], res["4", "defense", era])
        b = rct.combined(res["3", "offense", era], res["3", "defense", era])
        out(f"  {label}, both sides: version 3 {R.pct(b[0])} ({100 * b[1]:+.1f} to {100 * b[2]:+.1f}); version 4 {R.pct(a[0])} ({100 * a[1]:+.1f} to {100 * a[2]:+.1f})")
    a, b = res["4", "offense", "test"], res["3", "offense", "test"]
    out("  offense per season, version 3: " + R.per_season(b), "  offense per season, version 4: " + R.per_season(a))
    return ok


# ---------------------------------------------------------------- check 4
def totals(h: pl.DataFrame, season: int = 2024) -> pl.DataFrame:
    x = h.filter((c("season") == season) & c("job").is_in(OFF_JOBS))
    return x.group_by("gsis_id").agg(
        total=(c("points") * c("chances")).sum(), group=c("group").first(), team=c("team").first()
    )


def movers(h3: pl.DataFrame, h4: pl.DataFrame, who: dict) -> None:
    t = totals(h3).join(totals(h4).select("gsis_id", new="total"), on="gsis_id")
    t = t.with_columns(change=c("new") - c("total"), name=c("gsis_id").replace_strict(who, default=c("gsis_id")))
    t = t.with_columns(
        rank3=c("total").rank("ordinal", descending=True).over("group"),
        rank4=c("new").rank("ordinal", descending=True).over("group"),
    )
    t.sort("group", "rank4").write_csv(HERE / "movers_2024.csv", float_precision=3)
    out("\n== Check 4: who moves, 2024 (total expected points of his offense jobs, pooled three seasons; rank within position)")
    for g in ("QB", "RB", "WR", "TE"):
        x = t.filter(c("group") == g)
        out(f"\n  {g}: {x.height} players; summed total {x['total'].sum():+.0f} -> {x['new'].sum():+.0f}")
        for label, rows in (("rises", x.filter(c("change") > 0).sort("change", descending=True).head(15)),
                            ("falls", x.filter(c("change") < 0).sort("change").head(15))):  # fmt: skip
            out(f"    biggest {label} (points, version 3 -> 4; rank):")
            for r in rows.iter_rows(named=True):
                out(f"      {r['name']} {r['team']}: {r['total']:+.1f} -> {r['new']:+.1f} ({r['change']:+.1f}); {r['rank3']} -> {r['rank4']}")
        out("    top 10, version 3 | version 4:")
        a = x.sort("rank3").head(10).iter_rows(named=True)
        b = x.sort("rank4").head(10).iter_rows(named=True)
        for i, (p, q) in enumerate(zip(a, b, strict=True), 1):
            out(f"      {i}. {p['name']} {p['total']:+.1f} | {q['name']} {q['new']:+.1f}")


def averages(p: pl.DataFrame, inp3: L.Inputs, h3: pl.DataFrame, h4: pl.DataFrame) -> None:
    """Position averages (a chance, weighted by chances, 2024) and the other baseline as a side line."""
    two = p.filter((c("pass") == 1) & H.targeted())
    m = two.group_by("season").agg(m=c("sresid").mean())
    less = p.join(m, on="season", how="left").with_columns(
        sresid=pl.when((c("pass") == 1) & H.targeted()).then(c("sresid") - c("m")).otherwise(c("sresid"))
    )
    other = H.pass_tables(less)
    out("\n  the average value a chance by position, 2024 (weighted by chances): version 3, version 4, and the other reading (not built)")
    for job, groups in (("qb", ("QB",)), ("receiver", ("WR", "TE", "RB"))):
        o = V.value(other[job], V.K[job], True).select("gsis_id", season=c("season").cast(pl.Int32), alt="v")
        a = h3.filter((c("job") == job) & (c("season") == 2024)).select("gsis_id", "season", "group", "chances", v3="value")
        a = a.join(h4.filter(c("job") == job).select("gsis_id", "season", v4="value"), on=["gsis_id", "season"])
        a = a.join(o, on=["gsis_id", "season"], how="left")
        for g in groups:
            x = a.filter(c("group") == g)
            w = x["chances"].to_numpy()
            out(f"    {job} job, {g}: " + ", ".join(f"{np.average(x[k].to_numpy(), weights=w):+.4f}" for k in ("v3", "v4", "alt")))


# ---------------------------------------------------------------- check 5
def replacement(p: pl.DataFrame, info: pl.DataFrame) -> None:
    two = p.filter((c("pass") == 1) & H.targeted())
    two = two.with_columns(m=c("sresid").mean().over("season"))
    pos = info.select("gsis_id", "season", grp="group").unique(["gsis_id", "season"], keep="first", maintain_order=True)
    two = two.join(pos.rename({"gsis_id": "receiver_player_id"}), on=["receiver_player_id", "season"], how="left")
    out("\n== Check 5: replacement level for the pass jobs (a target, expected points; men under 200 targets thrown / 50 caught in the three seasons before)",
        "  season | basis | QB (all) | WR (all) | TE (all) | RB (all)")  # fmt: skip
    for s in range(2019, 2025):
        for basis, v in (("version 4", 0.5 * c("sresid")), ("season's average off", 0.5 * (c("sresid") - c("m")))):
            w = two.filter(c("season").is_between(s - 3, s - 1)).with_columns(v=v)
            cells = []
            for job, who, floor, part in (("QB", "passer_player_id", 200, w), *[(g, "receiver_player_id", 50, w.filter(c("grp") == g)) for g in ("WR", "TE", "RB")]):
                men = part.group_by(who).agg(v=c("v").sum(), n=pl.len())
                low = men.filter(c("n") < floor)
                cells.append(f"{low['v'].sum() / low['n'].sum():+.3f} ({part['v'].mean():+.3f})")
            out(f"  {s} | {basis} | " + " | ".join(cells))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = D.load()
    p = pl.read_parquet(D.cache_dir() / "outcomes.parquet")
    assert p["season"].max() == 2024
    inp3 = L.Inputs(p, d["on_field"])
    inp4 = H.Inputs(p, d["on_field"])
    h3 = H.history(inp3, d["known"])
    h4 = H.history(inp4, d["known"])
    h3.write_parquet(OUT / "history_v3_rebuilt.parquet")
    h4.write_parquet(OUT / "history_v4_preview.parquet")

    saved = pl.read_parquet(get_config().zone("outputs") / "voe" / V3 / "history.parquet")
    out("== Also required")
    assert_frame_equal(h3.select(saved.columns).sort(KEY), saved.sort(KEY), check_exact=False, rel_tol=0, abs_tol=1e-12)
    out(f"  version 3 rebuilt from this branch equals the saved run {V3[:8]}: {saved.height:,} rows, every column (to 1e-12)")
    others = ~c("job").is_in(["qb", "receiver"])
    assert_frame_equal(h4.filter(others).sort(KEY), h3.filter(others).sort(KEY), check_exact=False, rel_tol=0, abs_tol=1e-12)
    a, b = h3.filter(~others).sort(KEY), h4.filter(~others).sort(KEY)
    assert_frame_equal(a.select(*KEY, "chances", "team", "group"), b.select(*KEY, "chances", "team", "group"))
    ratio = a.join(b.select(*KEY, new="value"), on=KEY).filter((c("job") == "receiver") & (c("value").abs() > 1e-9))
    r = (ratio["new"] / ratio["value"]).to_numpy()
    out(f"  version 4's other rows ({h4.filter(others).height:,}) equal version 3's; passer and receiver rows keep their chances",
        f"  receiver value, version 4 over version 3: {r.min():.6f} to {r.max():.6f} ({ratio.height:,} rows)")  # fmt: skip

    ok = {"1": books(p)}
    ok["2"] = carry(inp3, inp4)
    ok["3"] = roster(inp3, inp4)
    movers(h3, h4, names())
    averages(p, inp3, h3, h4)
    replacement(p, inp3.info)
    out("\n== Gates: " + ", ".join(f"check {k} {'passes' if v else 'FAILS'}" for k, v in ok.items()))
    (HERE / "report.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
