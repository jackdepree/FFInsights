"""play-caller exploration, step 3: coverage, the interim-job variant of H263, I251 and the
consistency rows.

    PCF_DATA_DIR=... uv run python projects/play-caller/explore/extra.py
"""

import numpy as np
import polars as pl

import common as K
from pcf.data.sources import wikipedia_staff as WS
from pcf.validation.consistency import consistency

c = pl.col
P = K.plays()
ST = K.staff(P)
st = WS.coach_stints()
print("coach pages stints (oc/dc) seasons", st.filter(c("role").is_in(["oc", "dc"]))["season"].min())
print("distinct opening OCs 2006-2024", ST["oc"].drop_nulls().n_unique(),
      "| team-seasons", ST.height, "| OC named and not the head coach",
      ST.filter(c("oc").is_not_null() & (c("oc") != c("hc"))).height,
      "| head coach listed as own OC", ST.filter(c("oc") == c("hc")).height,
      "| no OC", ST.filter(c("oc").is_null()).height)

# H263 variant: an interim stint of under 8 games is not "the head job"
g = K.game_dates(P).group_by("hc", "season").len()
raw = pl.read_parquet(K.DATA / "coordinators" / "coordinators.parquet")
first = dict(g.filter(c("len") >= 8).group_by("hc").agg(c("season").min()).iter_rows())
LB = K.labels()
got = {}
for name, lab in LB.items():
    jobs = []
    for r in raw.filter(c("season") < first.get(name, 2025)).to_dicts():
        for side, cols in (("off", ("oc", "oc_final")), ("def", ("dc", "dc_final"))):
            names = " ; ".join(r[x] or "" for x in cols).replace(" and ", ";").split(";")
            if name in [K.CD.person(n) for n in names]:
                jobs.append((r["season"], side))
    if jobs:
        last = max(s for s, _ in jobs)
        sides = {s for y, s in jobs if y == last}
        if len(sides) == 1:
            got[name] = (sides.pop(), lab)
agree = sum(a == b for a, b in got.values())
print(f"H263 variant (head job = first season with 8+ games): covers {len(got)} of {len(LB)}, "
      f"agrees {agree}")

# I251 and the consistency rows: does a defense's call carry across seasons with its staff
full = {u: K.unit_values(P, u) for u in ("off", "def")}
sc = {u: K.league_scale(full[u]) for u in full}
Z = K.wide(K.standardise(full["def"], sc["def"]), "def", ["team", "season"])
j = Z.join(Z.with_columns(c("season") - 1), on=["team", "season"], suffix="_n").join(
    ST.select("team", "season", "hc", "dc"), on=["team", "season"]
).join(ST.select("team", c("season") - 1, hc_n="hc", dc_n="dc"), on=["team", "season"])
rng = np.random.default_rng(1)
for m in ("faced_proe", "blitz", "box"):
    for label, f in (("same HC and DC", (c("hc") == c("hc_n")) & (c("dc") == c("dc_n"))),
                     ("same HC, new DC", (c("hc") == c("hc_n")) & (c("dc") != c("dc_n"))),
                     ("new HC", c("hc") != c("hc_n"))):
        d = j.filter(f).drop_nulls([m, f"{m}_n"])
        a, b = d[m].to_numpy(), d[f"{m}_n"].to_numpy()
        bs = [np.corrcoef(a[i], b[i])[0, 1] for i in rng.integers(0, len(a), (2000, len(a)))]
        print(f"{m:10} {label:16} n {len(a):3} r {np.corrcoef(a, b)[0, 1]:+.2f} "
              f"(90% {np.percentile(bs, 5):+.2f} to {np.percentile(bs, 95):+.2f})")

for m, (src, col, surp) in K.MEASURES["def"].items():
    d = P.filter(c("measure") == src).group_by(c(col).alias("team"), "season", "week").agg(
        v=(c("y") - c("p")).mean())
    print("def", m, consistency(d, ["v"]).row(0, named=True))
d = P.filter(c("measure") == "proe")
rd = [K.values(d.filter(c("week") % 2 == o), "team", c("team") + "|0", True, False) for o in (1, 0)]
jj = rd[0].join(rd[1], on=["key", "season"], suffix="_e")
f = full["off"].filter(c("measure") == "read")
nx = f.join(f.with_columns(c("season") - 1), on=["team", "season"], suffix="_n")
for lab, a, b in (("read odd/even", jj["v"], jj["v_e"]), ("read season", nx["v"], nx["v_n"])):
    a, b = a.to_numpy(), b.to_numpy()
    bs = [np.corrcoef(a[i], b[i])[0, 1] for i in rng.integers(0, len(a), (2000, len(a)))]
    print(lab, round(float(np.corrcoef(a, b)[0, 1]), 2), np.round(np.percentile(bs, [5, 95]), 2))

for m, (src, col, surp) in K.MEASURES["off"].items():
    if surp:
        continue
    d = P.filter(c("measure") == src).group_by(c(col).alias("team"), "season", "week").agg(
        v=(c("y") - c("p")).mean())
    r = consistency(d, ["v"]).row(0, named=True)
    print(f"off {m}: week {r['week_r']:.2f} ({r['week_lo']:.2f} to {r['week_hi']:.2f}) "
          f"season {r['season_r']:.2f} {r['verdict']}")
for m in ("faced_proe", "blitz", "box"):
    src, col, _ = K.MEASURES["def"][m]
    d = P.filter(c("measure") == src).group_by(c(col).alias("team"), "season", "week").agg(
        v=(c("y") - c("p")).mean())
    r = consistency(d, ["v"]).row(0, named=True)
    print(f"def {m}: week {r['week_r']:.2f} ({r['week_lo']:.2f} to {r['week_hi']:.2f}) "
          f"season {r['season_r']:.2f} {r['verdict']}")
