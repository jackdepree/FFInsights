# ruff: noqa: E501
"""The team test (NEW_IDEAS.md step 2) for the top-five ideas that held: the ingredient put into the
value, then VOE's roster-change test and WAR's weekly gate against the published ones. The published
baselines are reproduced first; a part stops if its baseline doesn't come back. Writes team.csv and
team_weights.csv."""

from __future__ import annotations

import numpy as np
import polars as pl

import common as C
from ideas import BY_ID, INGREDIENTS

from pcf.experts.voe import ladder as L
from pcf.experts.voe import rct

c = pl.col
DEF_JOBS = ("rush", "run_d")


def held() -> list[str]:
    r = pl.read_csv(C.HERE / "results.csv")
    return r.filter(c("holds") & (c("rule_rank") <= 5))["idea"].to_list()


def ingredient_all(d: C.Data, idea) -> tuple[pl.DataFrame, float]:
    """(gsis_id, season, pos, a, floored) for every player with any of it; a snap rate comes shrunk."""
    if idea.ingredient == "rush_value":
        x = d.published.filter(c("job") == "rush").select("gsis_id", c("season").cast(pl.Int32), a="value", n=c("chances").cast(pl.Float64))
        floor, k = C.JOB_FLOOR["rush"], 0.0
    else:
        num, den, floor, first = INGREDIENTS[idea.ingredient]
        x = C.rates(d.players.filter(c("season") >= first), num, den, 1e-9).select("gsis_id", "season", a="v", n="n")
        k = float(floor)
    x = x.join(d.groups, on=["gsis_id", "season"]).filter(c("pos").is_in(list(idea.positions)))
    mean = x.filter(c("n") >= floor).group_by("pos", "season").agg(m=c("a").mean())
    x = x.join(mean, on=["pos", "season"])
    return x.select("gsis_id", "season", "pos", a=(c("n") * c("a") + k * c("m")) / (c("n") + k) - c("m")), floor


def adds(d: C.Data, idea) -> tuple[pl.DataFrame, pl.DataFrame]:
    """(gsis_id, season, add) to the job value, and the weights b by season and position."""
    job = idea.jobs[0]
    a, _ = ingredient_all(d, idea)
    pairs = C.pair_table(d, idea, job).drop("A").join(a.select("gsis_id", "season", A="a"), on=["gsis_id", "season"])
    weights = []
    for s in C.SEASONS:
        for pos in sorted(pairs["pos"].unique().to_list()):
            x = pairs.filter((c("pos") == pos) & (c("season") + 1 <= s))
            b = 0.0
            if x.height >= 30:
                x = x.with_columns((c(k) - c(k).mean().over("season")).alias(k) for k in ("V", "A", "Y"))
                b = float(np.linalg.lstsq(x.select("V", "A").to_numpy(), x["Y"].to_numpy(), rcond=None)[0][1])
            weights.append({"idea": idea.id, "season": s, "pos": pos, "b": b, "pairs": x.height})
    w = pl.DataFrame(weights).with_columns(c("season").cast(pl.Int32))
    out = a.join(w, on=["season", "pos"]).select("gsis_id", "season", add=c("a") * c("b"))
    return out, w


def with_adds(values: pl.DataFrame, add: pl.DataFrame, col: str = "v", scale: str | None = None) -> pl.DataFrame:
    x = values.join(add.with_columns(c("season").cast(values.schema["season"])), on=["gsis_id", "season"], how="left")
    extra = c("add").fill_null(0) * (c(scale) if scale else 1.0)
    return x.with_columns((c(col) + extra).alias(col)).drop("add")


# ---------------------------------------------------------------- VOE's roster-change test
def defense_sums(inp: L.Inputs, extra: dict | None = None) -> pl.DataFrame:
    s = inp.sums(*L.DEF_CFG, extra=extra)
    return s.filter(c("side") == "defense").with_columns(c("season").cast(pl.Int32)).with_columns(c(pl.Float64).fill_null(0.0))


def voe_test(d: C.Data, adds_: dict, rows: list) -> None:
    p = pl.read_parquet(C.DATA / "interim" / "voe" / "outcomes.parquet").filter(c("season") <= 2024)
    inp = L.Inputs(p, pl.read_parquet(C.DATA / "interim" / "voe" / "on_field.parquet"))
    off = inp.sums(*L.OFF_CFG).filter(c("side") == "offense").with_columns(c("season").cast(pl.Int32)).with_columns(c(pl.Float64).fill_null(0.0))
    base_off = rct.gain(inp.tr, off, "offense", L.SHIP_COLS["offense"])
    old = defense_sums(inp)
    base = rct.gain(inp.tr, old, "defense", L.SHIP_COLS["defense"])
    print(f"VOE baseline: offense {100 * base_off.gain:+.2f}% (published +11.85), defense {100 * base.gain:+.2f}% (published +6.14)")
    if abs(100 * base_off.gain - 11.85) > 0.01 or abs(100 * base.gain - 6.14) > 0.01:
        print("VOE baseline not reproduced: part stopped")
        return
    early = rct.gain(inp.tr, old, "defense", L.SHIP_COLS["defense"], seasons=rct.EARLIER, others=True)
    vals = inp.vals(*L.DEF_CFG[:3])
    for job in DEF_JOBS:  # the ladder's values are the published ones
        j = vals[job].with_columns(c("season").cast(pl.Int32)).join(d.published.filter(c("job") == job).with_columns(c("season").cast(pl.Int32)), on=["gsis_id", "season"])
        print(f"  {job}: largest gap from the published value {(j['v'] - j['value']).abs().max():.1e} ({j.height} rows)")
    for idea_id, add in adds_.items():
        job = BY_ID[idea_id].jobs[0]
        new = defense_sums(inp, {job: with_adds(vals[job], add)})
        for label, kw, b in (("2019-2024", {}, base), ("2017-2018", {"seasons": rct.EARLIER, "others": True}, early)):
            g = rct.gain(inp.tr, new, "defense", L.SHIP_COLS["defense"], **kw)
            diff, lo, hi = rct.versus(g, b)
            rows.append({"idea": idea_id, "test": "voe roster-change, defense", "seasons": label, "old": 100 * b.gain, "new": 100 * g.gain,
                         "gain": 100 * diff, "lo": 100 * lo, "hi": 100 * hi, "unit": "points of last season's error"})  # fmt: skip


# ---------------------------------------------------------------- WAR's weekly gate
def war_test(adds_: dict, rows: list) -> None:
    from pcf.core.seal import seal
    from pcf.experts.war import data as D
    from pcf.experts.war import gate as T
    from pcf.experts.war import project as P
    from pcf.experts.war import ratings as R

    seal()
    f = D.frames()
    on = R.on_field(f)
    m = R.meta(on)
    g = R.centre(R.gate_raw(f.plays, on, m, D.SEASONS), "rate").select(*R.KEYS, g="rate")
    all_units = P.unit_games(f.plays)
    weights = P.weigh(P.lineup(f, all_units), P.played_from_snaps(f), all_units)

    def units_for(voe: pl.DataFrame) -> pl.DataFrame:
        u = P.add(all_units, P.project(weights, R.voe(voe, m), "v", "Pv"))
        u = P.add(u, P.project(weights, g, "g", "Pg"))
        return u.filter(c("season").is_in(list(range(2017, 2025))) & c("uv0").is_not_null())

    old = units_for(f.voe)
    gate = T.partial(old, ["uv0", "std", "Pv"], "Pg")
    print(f"WAR baseline: gate partial r {gate[0]:+.3f} ({gate[1]:+.3f} to {gate[2]:+.3f}), published +0.069")
    if round(gate[0], 3) != 0.069:
        print("WAR baseline not reproduced: part stopped")
        return
    cols = ["uv0", "std", "Pv", "Pg"]
    walk = tuple(range(2018, 2025))
    old_fc = T.walk_forward(old, cols, walk)
    ratio = (
        f.voe.filter(c("job").is_in(list(DEF_JOBS)) & (c("points").abs() > 1e-9)).join(
            C.published().filter(c("job").is_in(list(DEF_JOBS))).with_columns(c("season").cast(f.voe.schema["season"])), on=["gsis_id", "season", "job"])
        .filter(c("value").abs() > 1e-6).group_by("season", "job").agg(r=(c("points") / c("value")).median(), spread=(c("points") / c("value")).std())
    )  # fmt: skip
    print(f"  points per value by season: largest spread {ratio['spread'].max():.1e}")
    for idea_id, add in adds_.items():
        job = BY_ID[idea_id].jobs[0]
        mine = f.voe.filter(c("job") == job).join(ratio.filter(c("job") == job).select("season", "r"), on="season")
        mine = with_adds(mine, add, col="points", scale="r").drop("r")
        new = units_for(pl.concat([f.voe.filter(c("job") != job), mine.select(f.voe.columns)]))
        new_fc = T.walk_forward(new, cols, walk)
        for label, seasons in (("2018-2024", walk), ("2018-2019", (2018, 2019)), ("2020-2024", tuple(range(2020, 2025)))):
            q = c("season").is_in(list(seasons))
            err = T.error_gain(old_fc.filter(q), new_fc.filter(q))
            rows.append({"idea": idea_id, "test": "war weekly gate, squared error removed", "seasons": label, "old": None, "new": None,
                         "gain": 100 * err[0], "lo": 100 * err[1], "hi": 100 * err[2], "unit": "% of squared error"})  # fmt: skip
        after = T.partial(new, ["uv0", "std", "Pv"], "Pg")
        rows.append({"idea": idea_id, "test": "gate WAR's partial r beyond the new projection", "seasons": "2017-2024", "old": gate[0], "new": after[0],
                     "gain": after[0] - gate[0], "lo": after[1], "hi": after[2], "unit": "partial r (lo, hi are the new one's)"})  # fmt: skip


def main() -> None:
    d = C.Data()
    ids = held()
    print("top five that held:", ids)
    got = {i: adds(d, BY_ID[i]) for i in ids}
    pl.concat([w for _, w in got.values()]).write_csv(C.HERE / "team_weights.csv", float_precision=5)
    add = {i: a for i, (a, _) in got.items()}
    rows: list = []
    voe_test(d, add, rows)
    war_test(add, rows)
    out = pl.DataFrame(rows, infer_schema_length=None)
    out.write_csv(C.HERE / "team.csv", float_precision=5)
    with pl.Config(tbl_rows=30, tbl_cols=12, tbl_width_chars=220, fmt_str_lengths=60):
        print(out)


if __name__ == "__main__":
    main()
