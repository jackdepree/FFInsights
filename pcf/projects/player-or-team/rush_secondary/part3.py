# ruff: noqa: E501
"""RUSH_RULES.md Part 3: H414 and I1673. Run from pcf/: python .../part3.py plant | open"""
import glob
import os
import sys

import numpy as np
import polars as pl
from base import D, OUT

FOUR = [(2021, "CHI"), (2021, "SF"), (2024, "NYG"), (2018, "ARI")]
Z = 1.645
DRAWS = 500


def seasons():
    cols = ["season_type", "game_id", "defteam", "posteam", "play_type", "pass_attempt", "sack", "complete_pass", "interception", "pass_touchdown", "passing_yards", "yards_gained", "two_point_attempt", "score_differential"]
    out = []
    for y in range(1999, 2025):
        p = pl.read_parquet(glob.glob(f"{D}/raw/nflverse/pbp/season={y}/*.parquet")[0], columns=cols).filter((pl.col("season_type") == "REG") & pl.col("defteam").is_not_null())
        p = p.with_columns(pl.col("pass_attempt", "sack", "complete_pass", "interception", "pass_touchdown", "two_point_attempt", "passing_yards", "yards_gained").fill_null(0))
        play = p.filter((pl.col("play_type").is_in(["run", "pass"])))
        behind = play.group_by("defteam").agg(behind=(pl.col("score_differential") > 0).mean())  # offense ahead = defense behind
        p = p.filter(pl.col("two_point_attempt") == 0)
        t = p.group_by("defteam").agg(
            games=pl.col("game_id").n_unique(), att=((pl.col("pass_attempt") == 1) & (pl.col("sack") == 0)).sum(), sacks=pl.col("sack").sum(), comp=pl.col("complete_pass").sum(),
            ints=pl.col("interception").sum(), tds=pl.col("pass_touchdown").sum(), gross=pl.col("passing_yards").sum(), sy=-pl.col("yards_gained").filter(pl.col("sack") == 1).sum())
        out.append(t.join(behind, on="defteam").with_columns(season=pl.lit(y)))
    t = pl.concat(out, how="vertical_relaxed")
    t = t.with_columns(net=(pl.col("gross") - pl.col("sy")) / pl.col("games"), gpg=pl.col("gross") / pl.col("games"), srate=pl.col("sacks") / (pl.col("sacks") + pl.col("att")), cpct=pl.col("comp") / pl.col("att"), ipg=pl.col("ints") / pl.col("games"), tpg=pl.col("tds") / pl.col("games"))
    lg = lambda c: pl.col(c).mean().over("season")  # noqa: E731
    t = t.with_columns(rnet=pl.col("net") - lg("net"), rgross=pl.col("gpg") - lg("gpg"), rsack=pl.col("srate") - lg("srate"),
                       top=pl.col("net").rank("ordinal").over("season") <= 10, topsack=pl.col("srate").rank("ordinal", descending=True).over("season") <= 10,
                       poor=(pl.col("cpct") > lg("cpct")).cast(pl.Int32) + (pl.col("ipg") < lg("ipg")).cast(pl.Int32) + (pl.col("tpg") > lg("tpg")).cast(pl.Int32))
    t = t.with_columns(tell=pl.col("top") & pl.col("topsack") & (pl.col("poor") >= 2), four=pl.struct("season", "defteam").map_elements(lambda s: (s["season"], s["defteam"]) in FOUR, return_dtype=pl.Boolean))
    nxt = t.select("defteam", (pl.col("season") - 1).alias("season"), *[pl.col(c).alias(f"n_{c}") for c in ("rnet", "rgross", "rsack", "net")])
    t = t.join(nxt, on=["season", "defteam"], how="left")
    return t.with_columns(slip=pl.col("n_rnet") - pl.col("rnet"), gslip=pl.col("n_rgross") - pl.col("rgross"), fell=pl.col("n_rsack") < pl.col("rsack"))


def stat_a(y, tell):
    return y[tell].mean() - y[~tell].mean()


def stat_b(y, tell, fell):
    return (y[tell & fell].mean() - y[tell & ~fell].mean()) - (y[~tell & fell].mean() - y[~tell & ~fell].mean())


def ran(a, i, B=2000):
    """Spread of a statistic over resampled franchises (or seasons): a is the row arrays, i the group of each row."""
    rng = np.random.default_rng(5)
    f, arr = a
    u = np.unique(i)
    where = [np.flatnonzero(i == g) for g in u]
    out = []
    for _ in range(B):
        k = np.concatenate([where[j] for j in rng.integers(0, len(u), len(u))])
        v = f(*[x[k] for x in arr])
        if np.isfinite(v):
            out.append(v)
    return np.std(out)


def data():
    t = seasons()
    c = t.filter(pl.col("top") & (pl.col("season") <= 2023) & pl.col("slip").is_not_null() & ~pl.col("four"))
    return t, c.sort("season", "defteam")


def specs(c):
    tell, fell = c["tell"].to_numpy(), c["fell"].to_numpy()
    fr = np.unique(c["defteam"].to_numpy(), return_inverse=True)[1]
    sn = c["season"].to_numpy()
    return tell, fell, fr, sn


def dealt(c):
    """Shuffled slips within the season among its top 10: nothing added, then 8 yards added."""
    tell, fell, fr, sn = specs(c)
    slip, gslip = c["slip"].to_numpy(), c["gslip"].to_numpy()
    groups = [np.flatnonzero(sn == s) for s in np.unique(sn)]
    rng = np.random.default_rng(9)
    out = []
    for _ in range(DRAWS):
        p = np.arange(len(sn))
        for g in groups:
            p[g] = rng.permutation(g)
        # the shuffled row keeps its own slip and sack move together
        y, gy, f = slip[p], gslip[p], fell[p]
        out.append((stat_a(y, tell), stat_a(y + 8 * tell, tell), stat_b(gy, tell, f), stat_b(gy + 8 * (tell & f), tell, f), y, gy, f))
    return out


def plant():
    _, c = data()
    tell, fell, fr, sn = specs(c)
    print("top-10 team-seasons with a next season:", c.height, "| tell:", int(tell.sum()), "| tell with sack rate fell:", int((tell & fell).sum()), "| tell, did not fall:", int((tell & ~fell).sum()))
    ds = dealt(c)
    res = {}
    for name, i0, i1, f, extra in (("A", 0, 1, lambda y, m: stat_a(y, m), None), ("B", 2, 3, stat_b, True)):
        null = np.array([d[i0] for d in ds])
        sd = np.nanstd(null)
        fa, found = [], []
        for d in ds[:200]:
            for k, out in ((0, fa), (8, found)):
                y, gy, ff = d[4], d[5], d[6]
                arr = [y + k * tell, tell] if name == "A" else [gy + k * (tell & ff), tell, ff]
                v = f(*arr)
                se = max(ran((f, arr), fr, 500), ran((f, arr), sn, 500), sd)
                out.append(abs(v) > Z * se if k == 0 else v - Z * se > 0)
        res[name] = (np.mean(found), np.mean(fa), sd)
        print(name, f"found {np.mean(found):.2f}, false alarms {np.mean(fa):.2f}, shuffled spread {sd:.2f} yards")
    pl.DataFrame([{"reading": k, "found": v[0], "false_alarms": v[1], "dealt_sd": v[2]} for k, v in res.items()]).write_csv(f"{OUT}/part3_planted.csv")


def open_():
    t, c = data()
    tell, fell, fr, sn = specs(c)
    P = {r["reading"]: r for r in pl.read_csv(f"{OUT}/part3_planted.csv").iter_rows(named=True)}
    slip, gslip = c["slip"].to_numpy(), c["gslip"].to_numpy()

    def row(name, f, arr):
        v = f(*arr)
        se = max(ran((f, arr), fr), ran((f, arr), sn))
        se = max(se, P.get(name[0], {}).get("dealt_sd", 0))
        print(f"{name:45s} {v:+.2f} yards a game ({v - Z * se:+.2f} to {v + Z * se:+.2f})")

    print(f"tell team-seasons {int(tell.sum())}, other top-10 {int((~tell).sum())}; sack rate fell next season: tell {fell[tell].mean():.0%}, others {fell[~tell].mean():.0%}")
    for lab, m in (("tell", tell), ("other", ~tell)) if P["A"]["found"] >= 0.6 else ():
        print(f"{lab}: this season {c['rnet'].to_numpy()[m].mean():+.1f}, next {c['n_rnet'].to_numpy()[m].mean():+.1f} against the league; slip {slip[m].mean():+.1f}; gross slip {gslip[m].mean():+.1f}; fell/did not (gross) {gslip[m & fell].mean():+.1f} / {gslip[m & ~fell].mean():+.1f}")
    if P["A"]["found"] >= 0.6:
        row("A slip, tell minus others", stat_a, [slip, tell])

        def held_level(y, m, lvl):
            X = np.column_stack([np.ones(len(y)), m, lvl])
            return np.linalg.lstsq(X.astype(float), y, rcond=None)[0][1]

        row("A2 with this season's yards held", held_level, [slip, tell, c["rnet"].to_numpy()])
    if P["B"]["found"] >= 0.6:
        row("B extra slip where sacks fell (gross)", stat_b, [gslip, tell, fell])
        row("B2 same on net yards", stat_b, [slip, tell, fell])

    # I1673: the yards below the league's net average, split
    s = t.with_columns(Ab=pl.col("att") / pl.col("games"), Sb=pl.col("sy") / pl.col("games"), ypa=pl.col("gross") / pl.col("att"))
    s = s.with_columns(lA=pl.col("Ab").mean().over("season"), lS=pl.col("Sb").mean().over("season"), lypa=(pl.col("gross").sum() / pl.col("att").sum()).over("season"))
    s = s.with_columns(throws=-(pl.col("Ab") - pl.col("lA")) * pl.col("lypa"), per=-pl.col("Ab") * (pl.col("ypa") - pl.col("lypa")), sacks_y=pl.col("Sb") - pl.col("lS"))
    for lab, m in (("tell", pl.col("tell") & ~pl.col("four")), ("other top 10", pl.col("top") & ~pl.col("tell") & ~pl.col("four"))):
        x = s.filter(m & (pl.col("season") <= 2024))
        a = x.select("throws", "per", "sacks_y", "behind", "rnet").to_numpy()
        f = np.unique(x["defteam"].to_numpy(), return_inverse=True)[1]
        print(f"\n{lab} ({x.height} team-seasons): below average by {-a[:, 4].mean():.1f} net yards a game = throws faced {a[:, 0].mean():+.1f} + yards a throw {a[:, 1].mean():+.1f} + sacks {a[:, 2].mean():+.1f}; snaps with the defense behind {a[:, 3].mean():.0%}")
        d = lambda u, v: (u - v).mean()  # noqa: E731
        arr = [a[:, 0], a[:, 2]]
        se = max(ran((d, arr), f), ran((d, arr), x["season"].to_numpy()))
        v = d(*arr)
        print(f"   throws faced less sacks: {v:+.1f} ({v - Z * se:+.1f} to {v + Z * se:+.1f}); throws' share of the two {a[:, 0].mean() / (a[:, 0].mean() + a[:, 2].mean()):.0%}")
    print("\nThe CEO's four:")
    with pl.Config(tbl_cols=-1, float_precision=3, tbl_width_chars=200):
        print(s.filter("four").sort("season").select("season", "defteam", "net", "rnet", "srate", "cpct", "ipg", "tpg", "poor", "top", "topsack", "n_rnet", "slip", "fell", "throws", "per", "sacks_y", "behind"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    {"plant": plant, "open": open_}[sys.argv[1]]()
