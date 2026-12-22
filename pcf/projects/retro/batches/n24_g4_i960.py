"""N24 group 4, I960: F441's by-position view (stayers against movers) on five seeds.
Odds and pass rule: N24_g4_bets.md (committed first). The recreation is `projects/voe/explore/first_look.py`'s
`recreation`, its source text with the rating stage's two random pieces (the boosted trees' random_state and the
training-row sample) offset by the seed. Nothing else changes. 2016-2024.

Run from pcf/: PYTHONPATH=src <venv python> projects/retro/batches/n24_g4_i960.py [seed ...]
"""

# ruff: noqa: E501

from __future__ import annotations

import inspect
import math
import sys
from pathlib import Path

import numpy as np
import polars as pl

from pcf.core.seal import seal

seal()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "voe" / "explore"))
import first_look as fl  # noqa: E402

c = pl.col
SEEDS = [int(a) for a in sys.argv[1:]] or [0, 1, 2, 3, 4]
GROUPS = ["QB", "WR", "OL", "DL", "DB"]
OUT = HERE / "n24_g4_i960_seeds.csv"

src = inspect.getsource(fl.recreation)
assert src.count("random_state=s") == 1 and src.count("seed=s)") == 1
src = src.replace("def recreation(on", "def recreation_seeded(SEED, on").replace("random_state=s", "random_state=s + SEED").replace("seed=s)", "seed=s + SEED)")
ns = dict(vars(fl))
exec(src, ns)  # noqa: S102
recreation_seeded = ns["recreation_seeded"]


def corr(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.corrcoef(a, b)[0, 1]), len(a)


def gap(a1, b1, a2, b2):
    """stayed r minus moved r, with the 90% interval from each r's Fisher z."""
    r1, n1 = corr(a1, b1)
    r2, n2 = corr(a2, b2)
    z1, z2 = math.atanh(r1), math.atanh(r2)
    se = math.sqrt(1 / (n1 - 3) + 1 / (n2 - 3))
    lo, hi = math.tanh(z1 - z2 - 1.645 * se), math.tanh(z1 - z2 + 1.645 * se)  # on the z scale, shown as a difference of z mapped back
    # report the plain difference in r with a delta-method interval
    dr = r1 - r2
    se_r = math.sqrt((1 - r1**2) ** 2 / (n1 - 3) + (1 - r2**2) ** 2 / (n2 - 3))
    return dict(r_stay=r1, n_stay=n1, r_move=r2, n_move=n2, gap=dr, lo=dr - 1.645 * se_r, hi=dr + 1.645 * se_r)


def table(vals: pl.DataFrame, value: str, team_of: pl.DataFrame, n_min: int = 300, plant_moved: float | None = None, rng=None):
    a = vals.filter(c("half") == "all").join(team_of, on=["gsis_id", "season"])
    j = a.join(a.with_columns(season=c("season") - 1), on=["gsis_id", "season"], suffix="_n").filter((c("n") >= n_min) & (c("n_n") >= n_min))
    st, mv = j.filter(c("team") == c("team_n")), j.filter(c("team") != c("team_n"))
    if plant_moved is not None:  # a planted mover effect: the movers' second season is a mix of itself and noise
        nx = mv[f"{value}_n"].to_numpy()
        mv = mv.with_columns(pl.Series(f"{value}_n", plant_moved * nx + (1 - plant_moved) * rng.normal(nx.mean(), nx.std(), len(nx))))
    rows = {"ALL": gap(st[value], st[f"{value}_n"], mv[value], mv[f"{value}_n"])}
    for g in GROUPS:
        s2, m2 = st.filter(c("group") == g), mv.filter(c("group") == g)
        rows[g] = gap(s2[value], s2[f"{value}_n"], m2[value], m2[f"{value}_n"])
    return rows


if __name__ == "__main__":
    p = fl.plays()
    on = fl.on_field(p)
    team_of = on.group_by("gsis_id", "season").agg(team=c("team").mode().first())
    done = pl.read_csv(OUT) if OUT.exists() else pl.DataFrame()
    allrows = done.to_dicts() if done.height else []
    for seed in SEEDS:
        if any(r["seed"] == seed for r in allrows):
            continue
        rec = recreation_seeded(seed, on)
        ev = fl.per_snap(rec, "exp_voe").rename({"v": "ev"})
        for g, r in table(ev, "ev", team_of).items():
            allrows.append({"seed": seed, "group": g, **r})
            print(f"seed {seed} {g}: stayed r {r['r_stay']:+.2f} (n {r['n_stay']}), moved r {r['r_move']:+.2f} (n {r['n_move']}), gap {r['gap']:+.2f} ({r['lo']:+.2f} to {r['hi']:+.2f})", flush=True)
        pl.DataFrame(allrows).write_csv(OUT)
    # planted checks on the raw on-field average (no seed involved)
    raw = on.group_by("gsis_id", "season").agg(group=c("group").mode().first(), raw=c("y").mean(), n=pl.len()).with_columns(half=pl.lit("all"))
    base = table(raw, "raw", team_of)
    rng = np.random.default_rng(960)
    plant = table(raw, "raw", team_of, plant_moved=0.5, rng=rng)
    print("\nplanted check on the raw on-field average (stayers vs movers; no seed):")
    for g in ("ALL", *GROUPS):
        print(f"  {g}: as is, stayed {base[g]['r_stay']:+.2f} moved {base[g]['r_move']:+.2f} gap {base[g]['gap']:+.2f}; movers' second season half noise: moved {plant[g]['r_move']:+.2f} gap {plant[g]['gap']:+.2f}")
