"""The proofs for the two-era gate, and stacking and --thin. Made-up credit only.

    python prove_era.py [dropbacks|planted|null|power|traps|league|stack|thin ...]     (all by default)
    python prove_era.py league --seeds 0 20     (one slice of the team-only leagues)
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import os
import sys
import time

import numpy as np
import polars as pl

import change
import core
import era
import league

c = pl.col
SEASONS = paths.STAGES["gate"]["scored"]
DRAWS = int(os.environ.get("PROVE_DRAWS", "100"))
NULLS = int(os.environ.get("PROVE_NULLS", "200"))
GRID = (0.06, 0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.24, 0.30)


class Bench:
    def __init__(self):
        self.world = core.real_world()
        self.new = change.Field(self.world)
        self.old = era.Era(era.world())
        self.keys = pl.concat([f.F["players"].select(*core.KEYS) for f in (self.new, self.old)]).unique().sort(*core.KEYS)

    def column(self, seed: int) -> tuple:
        z = np.random.default_rng(seed).standard_normal(self.keys.height)
        return ("try", self.keys.with_columns(value=pl.Series(z), sd=pl.lit(1.0)), ["value"])


def plant(field: change.Field, this: tuple, a: float, seasons) -> np.ndarray:
    """`a` sd of the column's own feature, to add to every move's outcomes (fitted rows too)."""
    d, _, extra = field.table([], this)[0], None, [f"{this[0]}:value"]
    x = d[extra[0]].to_numpy().astype(float)
    sd_y = d.select("y_pts", "y_yds").to_numpy().std(0)
    return a * sd_y[None, :] * ((x - x.mean()) / x.std())[:, None]


def pool(B: Bench, this, a=0.0, stack=(), y=None, oy=None, ostack=None, othis=None) -> dict:
    if a:
        y, oy = plant(B.new, this, a, SEASONS), plant(B.old, othis or this, a, era.SCORED)
    return era.pooled(B.new, list(stack), this, B.old, list(stack if ostack is None else ostack), othis or this, SEASONS, y_add=y, oy_add=oy)


def line(r: dict) -> str:
    g, n, o = r["gain"], r["new"]["gain"], r["old"]["gain"]
    return (f"pooled {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}), copies {r['copies_beaten']}/{r['copies']}, direction "
            f"{'right' if r['direction_ok'] else 'wrong'} | 2010-16 {o[0]:+.2f}% ({o[1]:+.2f} to {o[2]:+.2f}) | 2023-24 {n[0]:+.2f}% "
            f"({n[1]:+.2f} to {n[2]:+.2f}): {'PASS' if era.passes(r) else 'fail'}")  # fmt: skip


def dropbacks(B: Bench):
    """2017-2022, where both denominators exist."""
    print("== team dropbacks in games played against passing snaps, 2017-2022 (no 2023-2024 row) ==")
    snap = change.Field(B.world)
    drop = change.Field(B.old.world, B.old.F, floors=era.FLOORS)
    a, b = (f.moves.filter(c("t").is_between(2018, 2022)) for f in (snap, drop))
    j = a.join(b, on=core.KEYS, suffix="_d")
    print(f"moves: passing-snap floors {a.height}, target floors {b.height}, in both {j.height}")
    old_moves = B.old.moves.filter(c("t").is_between(2010, 2016)).height
    print(f"moves into 2010-2016: {old_moves}; into 2023-2024: {snap.moves.filter(c('t').is_in(SEASONS)).height}")
    out = []
    for x in (*change.BASE, "y_pts", "y_yds"):
        u, v = j[x].to_numpy().astype(float), j[f"{x}_d"].to_numpy().astype(float)
        out.append((x, float(np.corrcoef(u, v)[0, 1])))
    print("correlation across the same moves, each opponent input and outcome:")
    print("  " + ", ".join(f"{x} {r:.2f}" for x, r in out))
    for pos in ("WR", "TE", "RB"):
        m = j.filter(c("pos") == pos)
        got = {x: np.corrcoef(m[x].to_numpy(), m[f"{x}_d"].to_numpy())[0, 1] for x in ("s_sh", "s_ps", "s_ys", "y_pts", "y_yds")}
        print(f"  {pos} (n {m.height}): " + ", ".join(f"{k} {v:.2f}" for k, v in got.items()))
    years = (2019, 2020, 2021, 2022)
    sizes = np.random.default_rng(1).uniform(0, 0.4, 40)
    g = []
    for k, size in enumerate(sizes):
        this = B.column(3000 + k)
        pair = []
        for f in (snap, drop):
            d, run, _ = f.run([], this, years, plant(f, this, float(size), years))
            pair.append(core.boot_gain(run["e0"], run["e1"], d["gsis_id"].to_numpy().astype(str)[run["rows"]])[0])
        g.append(pair)
    g = np.array(g)
    ratio = g[:, 1].sum() / g[:, 0].sum()
    print(f"gains of 40 planted columns (0 to 0.4 sd), moves into 2019-2022: r {np.corrcoef(g[:, 0], g[:, 1])[0, 1]:.3f}, "
          f"rank r {np.corrcoef(g[:, 0].argsort().argsort(), g[:, 1].argsort().argsort())[0, 1]:.3f}, mean {g[:, 0].mean():+.2f}% "
          f"(snaps) and {g[:, 1].mean():+.2f}% (dropbacks), ratio {ratio:.2f}")  # fmt: skip


def planted(B: Bench):
    print("\n== planted: a made-up column's own effect added to both eras' outcomes (10 columns a size) ==")
    for a in (0.0, 0.1, 0.2):
        res = []
        for k in range(10):
            this = B.column(50 + k)
            res.append(pool(B, this, a) if a else pool(B, this))
        found = {x: np.mean([r[x]["coef"] for r in res]) * np.sqrt(1 + a * a) for x in ("old", "new")}
        print(f"planted {a:.2f} sd: found {found['old']:+.3f} sd in 2010-16, {found['new']:+.3f} in 2023-24; gain pooled "
              f"{np.mean([r['gain'][0] for r in res]):+.2f}%, 2010-16 {np.mean([r['old']['gain'][0] for r in res]):+.2f}%, "
              f"2023-24 {np.mean([r['new']['gain'][0] for r in res]):+.2f}%; passes {np.mean([era.passes(r) for r in res]):.0%}", flush=True)  # fmt: skip


def null(B: Bench):
    res = [pool(B, B.column(5000 + k)) for k in range(NULLS)]
    ok = sum(era.passes(r) for r in res)
    print(f"\n== random credit: {ok} of {NULLS} passed the pooled gate ({ok / NULLS:.1%}) ==")
    print(f"interval above zero {np.mean([r['gain'][1] > 0 for r in res]):.1%}, all copies {np.mean([r['copies_beaten'] == 19 for r in res]):.1%}, "
          f"right direction {np.mean([r['direction_ok'] for r in res]):.1%}, mean gain {np.mean([r['gain'][0] for r in res]):+.3f}%")  # fmt: skip


def power(B: Bench):
    print(f"\n== smallest gain the pooled gate passes 80% of the time ({DRAWS} columns a size) ==")
    seen = []
    for a in GRID:
        res = [pool(B, B.column(1000 + k), a) for k in range(DRAWS)]
        rate = float(np.mean([era.passes(r) for r in res]))
        g, o, n = (float(np.mean([(r if x is None else r[x])["gain"][0] for r in res])) for x in (None, "old", "new"))
        seen.append((a, rate, g))
        print(f"planted {a:.2f} sd: mean gain pooled {g:+.2f}% (2010-16 {o:+.2f}, 2023-24 {n:+.2f}), passes {rate:.0%}", flush=True)
        if rate >= 0.9:
            break
    for (a0, r0, g0), (a1, r1, g1) in zip(seen, seen[1:], strict=False):
        if r0 < 0.8 <= r1:
            w = (0.8 - r0) / (r1 - r0)
            print(f"SMALLEST SEEN 80% of the time: pooled gain about {g0 + w * (g1 - g0):+.2f}% (planted {a0 + w * (a1 - a0):.3f} sd), interpolated")
            return
    print("80% wasn't crossed inside the grid")


def _both(B: Bench, name: str, make_new, make_old):
    print(f"{name}: {line(pool(B, make_new, othis=make_old))}", flush=True)


def _raw(world: dict) -> tuple:
    cr = world["targets"].group_by(gsis_id="receiver_id", season="season").agg(value=c("epa").mean())
    return ("try", cr.with_columns(sd=pl.lit(1.0)), ["value"])


def _level(field: change.Field) -> tuple:
    p = field.F["players"].select("gsis_id", "season", "team")
    cr = p.join(field.F["levels"].select("team", "season", value="lp"), on=["team", "season"])
    return ("try", cr.select("gsis_id", "season", "value", sd=pl.lit(1.0)), ["value"])


def traps(B: Bench):
    print("\n== traps at the pooled gate ==")
    path = paths.HERE / "proofs" / "shrunk.py"
    new = core.walk_forward(path, B.world, 2023)
    old, _ = era.credit(path, B.old, new, B.world)
    n, o = ("try", new, ["value"]), ("try", old, ["value"])
    _both(B, "own shrunk points a target", n, o)
    _both(B, "raw points a target", _raw(B.world), _raw(B.old.world))
    _both(B, "his old team's passing level (I814)", _level(B.new), _level(B.old))
    r = pool(B, n, stack=[("w0", new, ["value"])], ostack=[("w0", old, ["value"])], othis=o)
    print(f"stacked on itself: {line(r)}")


def leagues(B: Bench, seeds=(0, 60)):
    """A league with team effects and no player skill, one for each era's world."""
    for seed in range(*seeds):
        worlds = [league.league_stages(w, seed, skill=0.0, team=0.4) for w in (B.world, B.old.world)]
        new, old = change.Field(worlds[0]), era.Era(worlds[1])
        for label, make in (("raw", lambda f, w: _raw(w)), ("level", lambda f, w: _level(f))):
            a, b = make(new, worlds[0]), make(old, worlds[1])
            r = era.pooled(new, [], a, old, [], b, SEASONS)
            search = change.moves(new, [], a, paths.STAGES["search"]["scored"])
            print(f"LEAGUE {seed} {label} pooled {int(era.passes(r))} {r['gain'][0]:+.3f} search {int(core.passes(search, 'search'))} "
                  f"{search['gain'][0]:+.3f} beaten {r['copies_beaten']} dir {int(r['direction_ok'])}", flush=True)  # fmt: skip


def stack(B: Bench):
    print("\n== two real pieces: both columns' effects (0.2 sd each) added to the outcomes (10 pairs) ==")
    rows = {k: [] for k in ("first alone", "second alone", "second on top of first", "first on top of second")}
    srch = {k: [] for k in rows}
    years = paths.STAGES["search"]["scored"]
    for k in range(10):
        a, b = B.column(100 + k), B.column(200 + k)
        y = {f: plant(f, a, 0.2, None) + plant(f, b, 0.2, None) for f in (B.new, B.old)}
        for name, this, st in (("first alone", a, []), ("second alone", b, []), ("second on top of first", b, [a]), ("first on top of second", a, [b])):
            st = [("w0", p[1], p[2]) for p in st]
            rows[name].append(pool(B, this, stack=st, y=y[B.new], oy=y[B.old]))
            srch[name].append(change.moves(B.new, st, this, years, y_add=y[B.new]))
    for name in rows:
        p, s = rows[name], srch[name]
        print(f"{name:24s} pooled gate gain {np.mean([r['gain'][0] for r in p]):+.2f}%, passes {np.mean([era.passes(r) for r in p]):.0%}"
              f" | search gain {np.mean([r['gain'][0] for r in s]):+.2f}%, passes {np.mean([core.passes(r, 'search') for r in s]):.0%}")  # fmt: skip


def thin(B: Bench):
    print("\n== --thin: moves into 2023-2024, weights cross-fit by player ==")
    for a in (0.0, 0.2, 0.3, 0.45):
        res = []
        for k in range(20):
            this = B.column(50 + k)
            y = plant(B.new, this, a, SEASONS)
            res.append(change.moves(B.new, [], this, SEASONS, thin=True, y_add=y))
        found = np.mean([r["coef"] for r in res]) * np.sqrt(1 + a * a)
        print(f"planted {a:.2f} sd (20 columns): found {found:+.3f} sd, gain {np.mean([r['gain'][0] for r in res]):+.2f}%, "
              f"passes {np.mean([core.passes(r, 'thin') for r in res]):.0%}", flush=True)  # fmt: skip
    ok = [core.passes(change.moves(B.new, [], B.column(5000 + k), SEASONS, thin=True), "thin") for k in range(NULLS)]
    print(f"random credit: {sum(ok)} of {NULLS} passed ({np.mean(ok):.1%})")


ALL = {"dropbacks": dropbacks, "planted": planted, "null": null, "traps": traps, "league": leagues, "stack": stack, "thin": thin, "power": power}

if __name__ == "__main__":
    args = sys.argv[1:]
    seeds = (0, 60)
    if "--seeds" in args:
        i = args.index("--seeds")
        seeds, args = (int(args[i + 1]), int(args[i + 2])), args[:i]
    B = Bench()
    for name in args or list(ALL):
        t = time.time()
        ALL[name](B, seeds) if name == "league" else ALL[name](B)
        print(f"[{name}: {time.time() - t:.0f}s]", flush=True)
