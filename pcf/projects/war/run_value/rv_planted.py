# ruff: noqa: E501
"""The planted check (METHOD.md): made-up success on the real lineups, with a known effect, and
how much of it the fit gets back. Run: python projects/war/run_value/rv_planted.py 1|3"""

import sys

import numpy as np
import polars as pl
import rv_lib as L

from pcf.core.seal import seal

c = pl.col
SEASON, DELTA, SD_ALL, DRAWS = 2023, 0.05, 0.02, 10


def chosen_men(plays, on):
    """Ten linemen with the most run snaps in 2023, ten rotating ones (35% to 50% of their team's run plays), and the pair sharing the most run snaps."""
    o = on.filter((c("season") == SEASON) & (c("side") == "d"))
    team_n = plays.filter(c("season") == SEASON).group_by(team="defteam").agg(tn=pl.len())
    m = L.meta(o).filter(c("grp") == "DL").join(team_n, on="team").with_columns(share=c("n") / c("tn"))
    high = m.sort("n", "pid", descending=True).head(10)["pid"].to_list()
    rot = m.filter(c("share").is_between(0.35, 0.50)).sort("pid")
    rot = rot[:: max(1, rot.height // 10)].head(10)["pid"].to_list()
    d = o.filter(c("grp") == "DL").select("game_id", "play_id", "pid")
    pairs = d.join(d, on=["game_id", "play_id"], suffix="_b").filter(c("pid") < c("pid_b")).group_by("pid", "pid_b").len().sort("len", "pid", descending=True)
    return high, rot, pairs.head(5)


def defender_values(f, meta):
    x = f.filter(c("side") == "d").join(meta.filter(c("side") == "d").select("pid", "grp", "n"), on="pid")
    return x.with_columns(v=c("value") - c("value").mean().over("grp"))


def main(h):
    plays, on = L.load()
    g = pl.read_parquet(L.out_dir() / "grid_succ.parquet")
    _, lam = L.choose(g, SEASON, (h,))
    w = L.window(SEASON, h)
    p = plays.filter(c("season").is_in(w)).sort("game_id", "play_id")
    o = on.filter(c("season").is_in(w))
    x = p["x_succ"].to_numpy()
    keys = p.select("game_id", "play_id", "season")
    m = L.meta(o.with_columns(season=pl.lit(SEASON, o.schema["season"])))
    high, rot, pairs = chosen_men(plays, on)
    ix = o.join(keys.with_row_index("i"), on=["game_id", "play_id", "season"]).select("i", "pid", "side")

    def plant(pid_list, delta):
        hit = np.zeros(p.height)
        for pid in pid_list:
            hit[ix.filter((c("pid") == pid) & (c("side") == "d"))["i"].to_numpy()] -= delta
        return hit

    def run(shift, seed):
        rng = np.random.default_rng(seed)
        y = (rng.random(p.height) < np.clip(x + shift, 0.01, 0.99)).astype(float) - x
        f = L.fit(p.with_columns(sim=pl.Series(y)), o, w, "sim", lam)
        return defender_values(f, m)

    def val(v, pid):
        q = v.filter(c("pid") == pid)
        return float(q["v"][0]) if q.height else float("nan")

    print(f"== planted check, {h} season(s) ending {SEASON}, penalty {lam}, {p.height:,} run plays")
    nulls = [run(0.0, 1000 + k) for k in range(DRAWS)]
    for label, men in (("most snaps", high), ("rotating", rot)):
        got, base = [], []
        for j, pid in enumerate(men):
            shift = plant([pid], DELTA)
            got += [val(run(shift, 100 * j + k), pid) / DELTA for k in range(DRAWS)]
            base += [val(n, pid) / DELTA for n in nulls]
        snaps = m.filter(c("pid").is_in(men) & (c("side") == "d"))["n"].median()
        print(
            f"  {label}: median run snaps {snaps:.0f} | recovered {np.mean(got) - np.mean(base):.3f} of the planted effect "
            f"(sd across draws {np.std(got):.3f}) | nothing planted: mean {np.mean(base):+.3f}, sd {np.std(base):.3f}"
        )

    r = {"all": [], "most snaps": [], "rotating": []}
    for k in range(DRAWS):
        rng = np.random.default_rng(5000 + k)
        ids = ix.select("pid", "side").unique().sort("pid", "side").with_columns(true=pl.Series(rng.normal(0, SD_ALL, ix.select("pid", "side").n_unique())))
        eff = ix.join(ids, on=["pid", "side"])
        s = np.zeros(p.height)
        sign = np.where(eff["side"].to_numpy() == "d", -1.0, 1.0)
        np.add.at(s, eff["i"].to_numpy(), sign * eff["true"].to_numpy())
        v = run(s, 6000 + k).join(ids.filter(c("side") == "d").select("pid", "true"), on="pid")
        for lab, keep in (("all", c("n") >= 200 * len(w)), ("most snaps", c("pid").is_in(high)), ("rotating", c("pid").is_in(rot))):
            q = v.filter(keep & (c("grp") == "DL")) if lab != "all" else v.filter(keep)
            r[lab].append(np.corrcoef(q["v"], q["true"])[0, 1])
    print("  everyone has a true effect (sd 0.02), correlation of value with truth:", {k: round(float(np.mean(v)), 2) for k, v in r.items()})

    for row in pairs.head(1).iter_rows(named=True):
        a, b = row["pid"], row["pid_b"]
        both = row["len"]
        na, nb = (ix.filter((c("pid") == q) & (c("side") == "d")).height for q in (a, b))
        got = [run(plant([a], DELTA), 7000 + k) for k in range(DRAWS * 3)]
        base = [run(0.0, 7000 + k) for k in range(DRAWS * 3)]
        ga = np.mean([val(v, a) - val(n, a) for v, n in zip(got, base, strict=True)]) / DELTA
        gb = np.mean([val(v, b) - val(n, b) for v, n in zip(got, base, strict=True)]) / DELTA
        print(f"  closest pair: shared {both} run snaps of {na} and {nb} | planted on the first: first gets {ga:.3f}, partner gets {gb:.3f}")


if __name__ == "__main__":
    seal()
    main(int(sys.argv[1]))
