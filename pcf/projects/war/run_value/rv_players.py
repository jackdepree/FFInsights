# ruff: noqa: E501
"""How much of the value is the team's, whether it repeats, and the look at players (METHOD.md).
Run from pcf/: python projects/war/run_value/rv_players.py"""

import numpy as np
import polars as pl
import rv_lib as L

from pcf.core.seal import seal
from pcf.experts.war import sizing as S

c = pl.col
MIN_SNAPS = 200
MEN = {"00-0032424": "D.J. Reader", "00-0036621": "Nick Bolton", "00-0035718": "Quinnen Williams"}
GROUPS = L.DEF_GROUPS


def repeat_r(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def with_next(v):
    """(pid, season, v, v2, grp, moved): this season's value beside next season's."""
    n = v.select("pid", season=c("season") - 1, v2="value", team2="team")
    return v.join(n, on=["pid", "season"]).with_columns(moved=c("team") != c("team2"))


def boot_r(d, draws=500, seed=4):
    ids, inv = np.unique(d["pid"].to_numpy(), return_inverse=True)
    v, w = d["value"].to_numpy(), d["v2"].to_numpy()
    idx = [np.flatnonzero(inv == i) for i in range(len(ids))]
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(draws):
        p = np.concatenate([idx[i] for i in rng.integers(0, len(ids), len(ids))])
        bs.append(repeat_r(v[p], w[p]))
    return repeat_r(v, w), float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))


def percentile(df, col):
    """Percentile (0-100) within season and group."""
    return df.with_columns(p=(((c(col).rank("average").over("season", "grp") - 1) / (pl.len().over("season", "grp") - 1)) * 100).round(0))


def main():
    plays, on = L.load()
    meta = L.meta(on).filter(c("side") == "d")
    vals = {y: pl.read_parquet(L.out_dir() / f"values_{y}.parquet") for y in ("succ", "epa")}
    import ideas_rebuild as I

    v1 = I.values(I.tables(I.P1))["run_d"].select(pid="gsis_id", season=c("season").cast(pl.Int32), v1="v")

    def reader(y, r):
        return L.pick(vals[y], y, r).filter(c("n") >= MIN_SNAPS).sort("season", "pid")

    print("=== team share: share of a season's spread between teams (teams shuffled, 95th percentile), mean over seasons")
    tfl = meta.join(v1, on=["pid", "season"]).filter((c("n") >= MIN_SNAPS) & c("grp").is_in(GROUPS)).rename({"v1": "value"})
    for lab, v in (("success, one season", reader("succ", "one")), ("success, chosen", reader("succ", "chosen")), ("epa, one season", reader("epa", "one")), ("V1 runs-only TFL", tfl)):
        out = []
        for g in GROUPS:
            r = [S.between_team(v.filter(c("season") == s), g, "value") for s in L.SEASONS]
            out.append(f"{g} {np.mean([a for a, _ in r]):.0%} ({np.mean([b for _, b in r]):.0%})")
        print(f"  {lab:20s}", " | ".join(out))

    o = on.filter(c("side") == "d").select("game_id", "play_id", "season", "pid", "grp", "team")
    for g in GROUPS:
        d = o.filter(c("grp") == g)
        big = meta.filter((c("grp") == g) & (c("n") >= MIN_SNAPS)).select("pid", "season", "n")
        pairs = d.join(d.select("game_id", "play_id", "team", other="pid"), on=["game_id", "play_id", "team"]).filter(c("pid") != c("other"))
        top = pairs.group_by("pid", "season", "other").len().join(big, on=["pid", "season"]).with_columns(sh=c("len") / c("n")).group_by("pid", "season").agg(sh=c("sh").max())
        q = top["sh"].to_numpy()
        print(f"  {g}: closest same-position partner on the field for a median {np.median(q):.0%} of his run snaps (90th percentile {np.quantile(q, 0.9):.0%})")

    print("\n=== repeats: next season's correlation, 200+ run snaps in both (90%, players resampled)")
    for lab, v in (("success, one season", reader("succ", "one")), ("epa, one season", reader("epa", "one")), ("V1 runs-only TFL", tfl)):
        d = with_next(v.select("pid", "season", "grp", "team", "value"))
        for g in (None, *GROUPS):
            q = d if g is None else d.filter(c("grp") == g)
            parts = [("all", q), ("stayers", q.filter(~c("moved"))), ("movers", q.filter(c("moved")))]
            print(f"  {lab:20s} {g or 'all':3s} " + " | ".join(f"{n} {boot_r(x)[0]:+.2f} ({boot_r(x)[1]:+.2f} to {boot_r(x)[2]:+.2f}) n={x.height}" for n, x in parts))

    print("\n=== link of the run value with V1, same season, 200+ run snaps")
    for g in GROUPS:
        q = reader("succ", "chosen").filter(c("grp") == g).join(v1, on=["pid", "season"])
        print(f"  {g}: r {repeat_r(q['value'], q['v1']):+.2f} (n {q.height})")

    names = names_of()
    base = meta.filter((c("n") >= MIN_SNAPS) & c("grp").is_in(GROUPS)).select("pid", "season", "grp", "n")
    tables = {}
    for lab, y, r in (("chosen", "succ", "chosen"), ("one", "succ", "one"), ("three", "succ", "three"), ("epa", "epa", "chosen")):
        tables[lab] = percentile(reader(y, r).select("pid", "season", "grp", "value"), "value").select("pid", "season", **{lab: "p"})
    tfl_p = percentile(base.join(v1, on=["pid", "season"]), "v1").select("pid", "season", tfl="p")
    look = base
    for t in (*tables.values(), tfl_p):
        look = look.join(t, on=["pid", "season"], how="left")
    print("\n=== percentile within position group, 200+ run snaps (value: chosen, one season, three seasons, EPA; TFL = V1)")
    for pid, name in MEN.items():
        print(f"  {name}")
        for row in look.filter(c("pid") == pid).sort("season").iter_rows(named=True):
            print(f"    {row['season']} {row['grp']} run snaps {row['n']:4d}: value {row['chosen']:.0f} | one {row['one']:.0f} | three {row['three']:.0f} | epa {row['epa']:.0f} | TFL {row['tfl']:.0f}")
        low = meta.filter((c("pid") == pid) & (c("n") < MIN_SNAPS)).sort("season")
        if low.height:
            print("    under 200 run snaps:", ", ".join(f"{r['season']} ({r['n']})" for r in low.iter_rows(named=True)))

    print("\n=== top 10, 2024, 200+ run snaps (value in points of run success over expected a run; + = fewer successes)")
    top = reader("succ", "chosen").filter(c("season") == 2024).join(look.filter(c("season") == 2024).select("pid", "tfl", "one"), on="pid")
    for g in ("DL", "LB"):
        print(f"  {g}")
        for i, row in enumerate(top.filter(c("grp") == g).sort("value", descending=True).head(10).iter_rows(named=True), 1):
            print(f"    {i:2d}. {names.get(row['pid'], row['pid']):24s} {row['team']}  {100 * row['value']:+.2f}  run snaps {row['n']:4d}  one-season pctile {row['one']:.0f}  TFL pctile {row['tfl']:.0f}")


def names_of():
    f = L.data_dir() / "raw" / "nflverse" / "weekly_rosters" / "season=2024" / "*.parquet"
    t = pl.read_parquet(f, columns=["gsis_id", "full_name"])
    return dict(t.drop_nulls().unique("gsis_id").iter_rows())


if __name__ == "__main__":
    seal()
    main()
