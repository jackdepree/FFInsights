# ruff: noqa: E501
"""QB_SEAT_RULES.md part 1: the quarterback's seat in the weekly forecast, on a WAR build's units.

    python -u projects/war/qb_seat/part1.py <war run folder> <seats.parquet>
"""

import sys
from pathlib import Path

import polars as pl

from pcf.experts.war import gate as T
from pcf.experts.war import run as W
from pcf.experts.war import seat as S

c = pl.col
SHIP = ["uv0", "std", "Pv", "Pg", "P820", "Pgu"]
WALK, TEST = range(2018, 2025), range(2020, 2025)

units = pl.read_parquet(Path(sys.argv[1]) / "units_full.parquet")
seat = pl.read_parquet(sys.argv[2])
d = S.add(units, seat, ("qb", "qb_nochart", "qb_listed"))
d = d.join(seat.select("game_id", "team", "side", "qb_id", "listed_id", "backup"), on=["game_id", "team", "side"], how="left", maintain_order="left")
d = d.with_columns(wk=c("season").cast(pl.String) + "_" + c("week").cast(pl.String))


def fit(df, cols, y="uvg", side=True):
    return T.walk_forward(df, cols, WALK, y=y, side=side)


def gain(a, b, mask=None, seasons=TEST, cluster="wk", y="uvg"):
    mask = c("side") == "o" if mask is None else mask
    keep = mask & c("season").is_in(list(seasons))
    return T.error_gain(a.filter(keep), b.filter(keep), y=y, cluster=cluster)


def pct(g):
    return f"{100 * g[0]:+.2f}% (90% {100 * g[1]:+.2f} to {100 * g[2]:+.2f})"


def seasons_of(a, b, mask=None):
    return " ".join(f"{s} {100 * gain(a, b, mask, [s])[0]:+.2f}" for s in TEST)


base = fit(d, SHIP)
new = fit(d, [*SHIP, "qb"])
g = gain(base, new)
print(f"DECIDES offense, expected starter: {pct(g)}")
print(f"  seasons {seasons_of(base, new)}; negative in {sum(gain(base, new, seasons=[s])[0] < 0 for s in TEST)} of 5")
copies = [gain(base, fit(T.shuffled(d, "qb", s), [*SHIP, "qb"]))[0] for s in range(19)]
print(f"  beats {sum(g[0] > x for x in copies)} of 19 shuffled copies (best copy {100 * max(copies):+.2f}%)")
print(f"  teams resampled: {pct(gain(base, new, cluster='team'))}")
for name, col in (("listed starter", "qb_listed"), ("no depth chart", "qb_nochart")):
    other = fit(d, [*SHIP, col])
    print(f"{name}: {pct(gain(base, other))}; seasons {seasons_of(base, other)}")
o = c("side") == "o"
for name, m in (
    ("a backup started", c("backup").fill_null(False)),
    ("the usual starter started", ~c("backup").fill_null(False)),
    ("expected = listed", c("qb_id") == c("listed_id")),
    ("expected was not the starter", (c("qb_id") != c("listed_id")).fill_null(True)),
    ("weeks 1-4", c("week") <= 4),
    ("weeks 5 on", c("week") >= 5),
):
    mask = o & m
    listed = fit(d, [*SHIP, "qb_listed"])
    n = base.filter(mask & c("season").is_in(list(TEST))).height
    print(f"  {name} ({n} games): expected {pct(gain(base, new, mask))}; listed {pct(gain(base, listed, mask))}")
print(f"defense: {pct(gain(base, new, c('side') == 'd'))}; both sides: {pct(gain(base, new, c('side').is_in(['o', 'd'])))}")
off = d.filter(o)
a, b = fit(off, SHIP, side=False), fit(off, [*SHIP, "qb"], side=False)
print(f"offense fit alone (MIXTURE's design): {pct(gain(a, b))}")
listed_off = fit(off, [*SHIP, "qb_listed"], side=False)
print(f"offense fit alone, listed starter: {pct(gain(a, listed_off))}")
# the seat swapped: WAR without its own quarterback
from pcf.experts.war import data as D, project as P, ratings as R  # noqa: E402

f = D.frames()
on = R.on_field(f)
m = R.meta(on)
G = R.centre(R.gate_raw(f.plays, on, m, D.SEASONS), "rate").select(*R.KEYS, g="rate")
all_units = P.unit_games(f.plays)
wgt = P.weigh(P.lineup(f, all_units), P.played_from_snaps(f), all_units)
pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
qbs = G.join(pos, on=["pid", "season"], how="left").filter(c("grp") == "QB")
sw = P.add(d, P.project(wgt, qbs, "g", "Pqb")).with_columns(Pno=c("Pg") - c("Pqb"))
NO = ["uv0", "std", "Pv", "Pno", "P820", "Pgu"]
base_sw = fit(sw, SHIP)
print(f"WAR's quarterback taken out of Pg (Pgu keeps his in-season rate), nothing in: {pct(gain(base_sw, fit(sw, NO)))}; qb-talent in: {pct(gain(base_sw, fit(sw, [*NO, 'qb'])))}")
for name, cols in (("today", SHIP), ("candidate", [*SHIP, "qb"])):
    r = W.ranges(d, cols).filter(c("season").is_in(list(TEST)))
    for side in ("o", "d"):
        x = r.filter(c("side") == side)
        inside = float(((x["uvg"] >= x["q10"]) & (x["uvg"] <= x["q90"])).mean())
        print(f"  coverage {name}, side {side}: q10-q90 holds {inside:.1%}, width {float((x['q90'] - x['q10']).mean()):.3f}")
    mae = fit(d, cols).filter(o & c("season").is_in(list(TEST)))
    print(f"  offense mean miss {name}: {float((mae['uvg'] - mae['pred']).abs().mean()):.5f}")

# planted: a made-up seat, offense only
fake = T.shuffled(d, "qb", 99).rename({"qb": "fake"})
z = fake.filter(o)["fake"]
sd = fake.filter(o)["uvg"].std()
p = fake.with_columns(y2=c("uvg") + pl.when(o).then(0.1 * sd * (c("fake") - z.mean()) / z.std()).otherwise(0.0))
for name, y in (("planted 0.1 sd", "y2"), ("nothing planted", "uvg")):
    a, b = fit(p, SHIP, y=y), fit(p, [*SHIP, "fake"], y=y)
    print(f"planted check, {name}: made-up seat {pct(gain(a, b, y=y))}")
