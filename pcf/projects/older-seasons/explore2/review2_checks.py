"""The strategy chat's three follow-up checks on part two (REVIEW2.md has the rules).
python review2_checks.py <part two's cache dir> > review2_checks.txt"""

# ruff: noqa: E501
import glob
import sys

import numpy as np
import polars as pl

C, c = sys.argv[1], pl.col
RAW = "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data/raw/nflverse/pbp/season={}/*.parquet"
FR = {"ARZ": "ARI", "BLT": "BAL", "CLV": "CLE", "HST": "HOU", "SL": "LA", "STL": "LA", "SD": "LAC", "OAK": "LV"}
NB = 2000


def wr(W, x, y):
    s = W.sum(1)
    mx, my = W @ x / s, W @ y / s
    with np.errstate(invalid="ignore", divide="ignore"):
        return (W @ (x * y) / s - mx * my) / np.sqrt((W @ (x * x) / s - mx**2) * (W @ (y * y) / s - my**2))


def draws(ids, uni, seed=0):
    k = len(uni)
    D = np.random.default_rng(seed).multinomial(k, np.full(k, 1 / k), size=NB).astype(float)
    return D[:, np.searchsorted(uni, ids)]


def fmt(v):
    lo, hi = np.nanpercentile(v, [5, 95])
    return f"90% {lo:+.2f} to {hi:+.2f}"


ERAS = {"old": (2006, 2015), "new": (2016, 2024)}
P = pl.read_parquet(f"{C}/pairs.parquet")
print("=== 1. Does the old era lean lower overall? 17 stats, luck stats out ===")
uni = np.unique(P["pid"].to_numpy())
pt, bt = {}, {}
stats = [s for s in P["stat"].unique(maintain_order=True) if s not in ("int_rate", "td_target")]
for s in stats:
    for e, (lo, hi) in ERAS.items():
        for m in (True, False):
            q = P.filter((c("stat") == s) & (c("season") >= lo) & (c("season") + 1 <= hi) & (c("moved") == m))
            x, y = q["x"].to_numpy(), q["y"].to_numpy()
            pt[s, e, m] = np.corrcoef(x, y)[0, 1]
            bt[s, e, m] = wr(draws(q["pid"].to_numpy(), uni), x, y)
for lab, ss in (("all 17", stats), ("without QB hits taken", [s for s in stats if s != "qb_hit_taken"]), ("without the 6 QB stats", [s for s in stats if s not in ("qb_depth", "qb_hit_taken", "sack_rate", "scramble_rate", "cpoe", "qb_yacoe")])):
    for name, f in (("movers' r", lambda d, s, e: d[s, e, True]), ("stayers' r", lambda d, s, e: d[s, e, False]), ("movers minus stayers", lambda d, s, e: d[s, e, True] - d[s, e, False])):
        g = np.mean([f(pt, s, "old") - f(pt, s, "new") for s in ss])
        b = np.mean([f(bt, s, "old") - f(bt, s, "new") for s in ss], axis=0)
        print(f"  {lab:24s} {name:22s} old - new {g:+.3f} ({fmt(b)})")

print("\n=== 2. Why did QB hits taken flip? ===")
g = []
for s in range(2006, 2025):
    d = pl.read_parquet(glob.glob(RAW.format(s))[0], columns=["season_type", "down", "qb_dropback", "qb_spike", "qb_kneel", "qb_hit", "sack", "passer_player_id", "rusher_player_id", "posteam", "home_team"])
    d = d.filter((c("season_type") == "REG") & c("down").is_not_null() & (c("qb_dropback") == 1) & (c("qb_spike").fill_null(0) != 1) & (c("qb_kneel").fill_null(0) != 1))
    f = lambda k: c(k).fill_null(0).cast(pl.Float64)
    d = d.with_columns(pid=pl.coalesce("passer_player_id", "rusher_player_id"), team=c("posteam").replace(FR), road=(c("posteam") != c("home_team")).cast(pl.Float64), h=f("qb_hit"), k=f("sack")).filter(c("pid").is_not_null())
    g.append(d.group_by("pid", "team").agg(n=pl.len().cast(pl.Float64), hit=c("h").sum(), either=pl.max_horizontal("h", "k").sum(), non=(c("h") * (1 - c("k"))).sum(), nonn=(1 - c("k")).sum(), rhit=(c("h") * c("road")).sum(), rn=c("road").sum()).with_columns(season=pl.lit(s)))
g = pl.concat(g)
main = g.sort("n", descending=True).unique(["pid", "season"], keep="first").select("pid", "season", "team")
t = g.group_by("pid", "season").agg(c("n", "hit", "either", "non", "nonn", "rhit", "rn").sum()).join(main, on=["pid", "season"])
t = t.with_columns(reported=c("hit") / c("n"), every_sack=c("either") / c("n"), non_sack=c("non") / c("nonn"), road=c("rhit") / c("rn"))
V = ["reported", "every_sack", "non_sack", "road"]
for floor in (200, 100):
    q = t.filter((c("n") >= floor) & (c("rn") > 0) & c("pid").is_in(P["pid"].implode() if floor == 200 else t["pid"].implode()))  # a rate needs a road dropback
    p = q.join(q.select("pid", (c("season") - 1).alias("season"), team2="team", **{v + "_n": c(v) for v in V}), on=["pid", "season"])
    p = p.with_columns([(c(v) - c(v).mean().over("season")).alias(v) for v in [*V, *[v + "_n" for v in V]]]).with_columns(moved=c("team") != c("team2"))
    for v in V:
        cells = []
        b = {}
        u = np.unique(p["pid"].to_numpy())
        for e, (lo, hi) in ERAS.items():
            z = p.filter((c("season") >= lo) & (c("season") + 1 <= hi))
            m, st = z.filter(c("moved")), z.filter(~c("moved"))
            b[e] = wr(draws(m["pid"].to_numpy(), u), m[v].to_numpy(), m[v + "_n"].to_numpy())
            cells.append(f"{e}: stay {np.corrcoef(st[v], st[v + '_n'])[0, 1]:+.2f} move {np.corrcoef(m[v], m[v + '_n'])[0, 1]:+.2f} ({fmt(b[e])}; {m.height})")
        print(f"  floor {floor} {v:11s} " + " | ".join(cells) + f" | old - new {fmt(b['old'] - b['new'])}")

print("\n=== 3. Movers' lineup carry by three-season window ===")
R = pl.read_parquet(f"{C}/credit.parquet").filter(c("snaps") >= 500)
R = R.with_columns(v=c("credit") - c("credit").mean().over("src", "season", "side", "group"))
for lab, src, lo, hi in (("2013-2015 guessed", "filled chance", 2013, 2015), ("2016-2018 guessed", "filled chance", 2016, 2018), ("2016-2018 true", "true", 2016, 2018), ("2019-2021 true", "true", 2019, 2021), ("2022-2024 true", "true", 2022, 2024), ("2016-2024 true", "true", 2016, 2024)):
    z = R.filter((c("src") == src) & c("season").is_between(lo, hi)).select("gsis_id", "side", "season", "team", "v")
    p = z.join(z.select("gsis_id", "side", (c("season") - 1).alias("season"), t2="team", w="v"), on=["gsis_id", "side", "season"])
    m, st = p.filter(c("team") != c("t2")), p.filter(c("team") == c("t2"))
    ids = m["gsis_id"].to_numpy()
    print(f"  {lab:18s} movers {np.corrcoef(m['v'], m['w'])[0, 1]:+.3f} ({fmt(wr(draws(ids, np.unique(ids)), m['v'].to_numpy(), m['w'].to_numpy()))}; n {m.height})  stayers {np.corrcoef(st['v'], st['w'])[0, 1]:+.3f} (n {st.height})")
