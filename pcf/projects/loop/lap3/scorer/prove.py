"""The scorer's proofs, on made-up credit or shipped values only. PROOF.md reports them.

    python prove.py [planted|power|null|traps|league|refuse|speed|pay ...]     (all by default)
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import polars as pl

import change
import core
import league
import pay
import score

c = pl.col
STAGES = ("search", "gate")
DRAWS = int(os.environ.get("PROVE_DRAWS", "40"))
NULLS = int(os.environ.get("PROVE_NULLS", "200"))
GRID = (0.05, 0.1, 0.15, 0.2, 0.3, 0.45)  # planted effect, in sd of the outcome per sd of the column


def frame_of(world, z: np.ndarray, keys: pl.DataFrame) -> pl.DataFrame:
    return keys.with_columns(value=pl.Series(z), sd=pl.lit(1.0))


class Bench:
    def __init__(self):
        self.world = core.real_world()
        self.field = change.Field(self.world)
        self.ab = change.Absences(self.world, self.field)
        self.keys = self.field.F["players"].select(*core.KEYS).sort(*core.KEYS)

    def column(self, seed: int) -> pl.DataFrame:
        return frame_of(self.world, np.random.default_rng(seed).standard_normal(self.keys.height), self.keys)

    def plant(self, stage: str, cr: pl.DataFrame, a: float, seasons):
        """Outcomes with `a` sd of the column's own feature added; returns (result, found, planted)."""
        this = ("try", cr, ["value"])
        if stage == "moves":
            d, run, extra = self.field.run([], this, seasons)
        elif stage == "left":
            base, gone = change.left_table(self.field)
            f = change.left_feature(self.field, gone, cr, ["value"], "try")
            d = base.join(f, on=["team", "season"], how="left", maintain_order="left").with_columns(c("try:value").fill_null(0))
            extra = ["try:value"]
        else:
            d, run, extra = self.ab.run(self.ab.real, [], this, seasons)
        x = d[extra[0]].to_numpy().astype(float)
        # a sits where the feature lives: absences in the games that have one
        sd_x = x[x != 0].std() if stage == "absences" else x.std()
        sign = 1.0 if stage == "moves" else -1.0
        self.per_sd = sd_x / x.std()  # turns a weight per sd of the column into one per sd of the planted feature
        sd_y = d.select("y_pts", "y_yds").to_numpy().std(0)
        add = sign * a * sd_y[None, :] * ((x - x.mean()) / sd_x)[:, None]
        return this, add

    def run(self, stage: str, this, add, seasons, copies=core.COPIES) -> dict:
        if stage == "moves":
            return change.moves(self.field, [], this, seasons, copies, y_add=add)
        if stage == "left":
            return change.left(self.field, [], this, seasons, copies, y_add=add)
        return self.ab.score([], this, seasons, copies, y_add=add)


def planted(B: Bench):
    print("\n== planted: a made-up column's own effect added to the real outcomes ==")
    for st in STAGES:
        seasons = paths.STAGES[st]["scored"]
        for stage in ("moves", "left", "absences"):
            for a in (0.0, 0.2):
                res = []
                for k in range(10):
                    this, add = B.plant(stage, B.column(50 + k), a, seasons)
                    r = B.run(stage, this, add, seasons, 19)
                    res.append((r["gain"][0], r["copies_beaten"], core.passes(r, st), r["coef"] * B.per_sd))
                g, beat, ok, co = (np.mean([x[i] for x in res]) for i in range(4))
                print(f"{st:6s} {stage:8s} planted {a:.2f} sd: found {abs(co) * np.sqrt(1 + a * a):.3f} sd (signed weight {co:+.3f}), "
                      f"gain {g:+.2f}%, copies beaten {beat:.1f} of 19, passes {ok:.0%}")  # fmt: skip


def power(B: Bench):
    print(f"\n== smallest gain each stage passes 80% of the time ({DRAWS} made-up columns a step) ==")
    for st in STAGES:
        seasons = paths.STAGES[st]["scored"]
        for stage in ("moves", "left", "absences"):
            found = None
            for a in GRID:
                res = []
                for k in range(DRAWS):
                    this, add = B.plant(stage, B.column(1000 + k), a, seasons)
                    r = B.run(stage, this, add, seasons)
                    res.append((r["gain"][0], core.passes(r, st)))
                rate, g = np.mean([x[1] for x in res]), np.mean([x[0] for x in res])
                print(f"{st:6s} {stage:8s} planted {a:.2f} sd: mean gain {g:+.2f}%, passes {rate:.0%}", flush=True)
                if rate >= 0.8:
                    found = (a, g)
                    break
            print(f"{st:6s} {stage:8s} SMALLEST SEEN: " + (f"gain about {found[1]:+.2f}% (planted {found[0]} sd)" if found else f"not reached by {GRID[-1]} sd"))


def null(B: Bench):
    print(f"\n== random credit: how often it passes ({NULLS} made-up columns) ==")
    for st in STAGES:
        seasons = paths.STAGES[st]["scored"]
        for stage in ("moves", "left", "absences"):
            n = NULLS if stage == "moves" else NULLS // 2
            ok = [core.passes(B.run(stage, ("try", B.column(5000 + k), ["value"]), None, seasons), st) for k in range(n)]
            print(f"{st:6s} {stage:8s}: {sum(ok)} of {n} passed ({np.mean(ok):.1%})", flush=True)


def _moves_line(r: dict, st: str) -> str:
    g = r["gain"]
    return (f"gain {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}), copies {r['copies_beaten']}/{r['copies']}, "
            f"direction {'right' if r['direction_ok'] else 'wrong'}: {'PASS' if core.passes(r, st) else 'fail'}")  # fmt: skip


def traps(B: Bench):
    print("\n== traps ==")
    shrunk = core.walk_forward(paths.HERE / "proofs" / "shrunk.py", B.world, 2023)
    V = B.field.F["levels"]
    teams = B.field.F["players"].select("gsis_id", "season", "team").join(V.select("team", "season", value="lp"), on=["team", "season"]).select("gsis_id", "season", "value", sd=pl.lit(1.0))
    raw_real = B.world["targets"].group_by(gsis_id="receiver_id", season="season").agg(value=c("epa").mean()).with_columns(sd=pl.lit(1.0))
    for st in STAGES:
        seasons = paths.STAGES[st]["scored"]
        for label, cr in (("own shrunk points a target (regression to the mean)", shrunk), ("his old team's passing level (I814)", teams), ("raw points a target, unshrunk", raw_real)):
            r = change.moves(B.field, [], ("try", cr, ["value"]), seasons)
            print(f"{st:6s} {label}: {_moves_line(r, st)}")
        r = change.moves(B.field, [("w0", shrunk, ["value"])], ("try", shrunk, ["value"]), seasons)
        print(f"{st:6s} stacked on itself: {_moves_line(r, st)}")
    print("-- a league with team effects and no player skill: any credit that passes read the team --")
    tally: dict = {}
    for seed in range(20):
        L = league.league_stages(B.world, seed, skill=0.0, team=0.4)
        field = change.Field(L)
        raw = L["targets"].group_by(gsis_id="receiver_id", season="season").agg(value=c("epa").mean()).with_columns(sd=pl.lit(1.0))
        lv = field.F["players"].select("gsis_id", "season", "team").join(field.F["levels"].select("team", "season", value="lp"), on=["team", "season"]).select("gsis_id", "season", "value", sd=pl.lit(1.0))
        for st in STAGES:
            for label, cr in (("raw points a target", raw), ("old team's level", lv)):
                r = change.moves(field, [], ("try", cr, ["value"]), paths.STAGES[st]["scored"])
                tally.setdefault((st, label), []).append((core.passes(r, st), r["gain"][0]))
    for (st, label), v in tally.items():
        print(f"{st:6s} team-only league, {label}: passed {sum(x[0] for x in v)} of {len(v)}, mean gain {np.mean([x[1] for x in v]):+.2f}%")


def leagues(B: Bench):
    print("\n== judge 1: a planted match with the truth comes back at its size ==")
    for version in ("v", "stages"):
        L = league.make(B.world, version, 0)
        for r_true in (0.0, 0.3, 0.6):
            out = {}
            for job in ("receivers", "quarterbacks"):
                name = L["truth_names"]["rec" if job == "receivers" else "qb"]
                t = L["truth"].select("gsis_id", "season", z=c(name)).filter(c("season") <= 2021)
                who = L["targets"].select(gsis_id="receiver_id" if job == "receivers" else "passer_id", season="season").unique()
                t = t.join(who, on=core.KEYS).with_columns(z=(c("z") - c("z").mean().over("season")) / c("z").std().over("season")).sort(*core.KEYS)
                e = np.random.default_rng(9).standard_normal(t.height)
                cr = t.with_columns(value=r_true * c("z") + np.sqrt(1 - r_true**2) * pl.Series(e), sd=pl.lit(1.0)).drop("z")
                x = league.match(L, cr, 2021)[job][name]["try"]
                out[job] = f"{x[0]:+.2f} ({x[1]:+.2f} to {x[2]:+.2f})"
            print(f"league {version:6s} planted r {r_true:.1f}: receivers {out['receivers']}, quarterbacks {out['quarterbacks']}")


def refuse(B: Bench):
    print("\n== refusals ==")
    for name in ("lookahead", "blank", "constant", "missing", "reads", "future"):
        path = paths.HERE / "proofs" / f"{name}.py"
        try:
            core.check_file(path)
            cr = core.walk_forward(path, B.world, 2021)
            core.checks(cr, B.world, range(2016, 2022))
            print(f"{name}: NOT REFUSED")
        except (core.Rejected, core.LookAhead) as e:
            print(f"{name}: refused ({type(e).__name__}): {e}")
    try:
        with tempfile.TemporaryDirectory() as d:  # a made-up 2025 row
            pl.DataFrame({"season": [2025]}).write_parquet(Path(d) / "probe.parquet")
            pl.read_parquet(Path(d) / "probe.parquet")
        print("a 2025 read: NOT REFUSED")
    except Exception as e:  # noqa: BLE001
        print(f"a 2025 read: refused ({type(e).__name__})")
    for label, stage in (("a gate look for a file that never passed search", "gate"),):
        try:
            score.gate_allowed("0" * 12, stage, [])
            print(f"{label}: NOT REFUSED")
        except core.Refused as e:
            print(f"{label}: refused: {e}")


def pay_power(B: Bench):
    """Judge 3 has no search: the smallest planted effect it passes (interval above zero, all 19
    copies, right direction) 80% of the time."""
    print("\n== judge 3: a made-up column's effect added to what each forecast is scored on (30 columns a step) ==")
    D = pay.load(B.world)
    vol = core.volumes(B.world)
    keys = vol.select(*core.KEYS)
    sh = pay.lineup_shares(D["on"])
    D["shares"] = sh
    resid_sd = float((D["units"]["actual"] - D["units"]["mean"]).std())
    rate_sd = float(D["rates"].filter(c("side") == "offense")["rate"].std())
    ok = lambda r: r["gain"][1] > 0 and r["copies_beaten"] >= r["copies"] and r["direction_ok"]  # noqa: E731
    for name, grid in (("war_weekly", (0.2, 0.3, 0.45)), ("voe_sum", (0.3, 0.6, 1.0))):
        for a in grid:
            got = []
            for k in range(30):
                z = np.random.default_rng(2000 + k).standard_normal(keys.height)
                vals = keys.with_columns(value=pl.Series(z))
                if name == "war_weekly":
                    s = sh.join(vals.select("gsis_id", season=c("season") + 1, v="value"), on=["gsis_id", "season"]).group_by("team", "season", "week").agg(x=(c("share") * c("v")).sum())
                    d = D["units"].sort("season", "week", "team").join(s, on=["team", "season", "week"], how="left", maintain_order="left")
                    x = d["x"].fill_null(0).to_numpy()
                    r = pay.war_gain(D, vals, core.COPIES, vol, y_add=a * resid_sd * (x - x.mean()) / x.std())
                else:
                    f = pay._sum(D["on"], vals.rename({"value": "v"}), "x")
                    rates = D["rates"].join(f, on=["team", "season", "side"], how="left", maintain_order="left")
                    x = rates["x"]
                    rates = rates.with_columns(rate=c("rate") + a * rate_sd * ((c("x") - x.mean()) / x.std()).fill_null(0)).drop("x")
                    r = pay.voe_gain({**D, "rates": rates}, vals, core.COPIES, vol)
                got.append((r["gain"][0], ok(r)))
            rate = np.mean([g[1] for g in got])
            print(f"{name}: planted {a:.2f} sd: mean gain {np.mean([g[0] for g in got]):+.2f}%, passes {rate:.0%}", flush=True)
            if rate >= 0.8:
                break


def speed(B: Bench):
    print("\n== seconds a try (made-up shrunk credit) ==")
    p = paths.HERE / "proofs" / "shrunk.py"
    for stage in ("search", "gate"):
        t = time.time()
        if stage == "gate":
            credit = core.walk_forward(p, B.world, 2023)
            seasons = paths.STAGES[stage]["scored"]
            this = ("try", credit, ["value"])
            change.moves(B.field, [], this, seasons)
            change.left(B.field, [], this, seasons)
            B.ab.score([], this, seasons)
            change.off(B.world, B.field, [], this, seasons)
            score.credit_splits(p, B.world)
            league.judge1(p, B.world, 2023)
        else:
            score.score(p, "search", world=B.world, log=False)
        print(f"{stage}: {time.time() - t:.1f}s")


ALL = {"planted": planted, "null": null, "traps": traps, "league": leagues, "refuse": refuse, "speed": speed, "power": power, "pay": pay_power}

if __name__ == "__main__":
    B = Bench()
    for name in sys.argv[1:] or list(ALL):
        t = time.time()
        ALL[name](B)
        print(f"[{name}: {time.time() - t:.0f}s]", flush=True)
