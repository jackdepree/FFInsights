"""The proofs behind PROOF.md, on made-up columns only (no row of the card is touched).

    python prove.py planted|random|line [--jobs 4]    one batch (appends to its own results file)
    python prove.py report                            the tables

A planted effect: a made-up column z (SD 1) is drawn, and a*z yards are added to the outcomes the
opponent is fit and scored on. The scorer is then handed z and has to find it.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import polars as pl

import core
import line_check

c = pl.col
OUT = paths.HOME / "proofs"  # one results file a batch, so batches can run side by side
KINDS = ("player_game", "team_game", "player_trait", "team_season")
EFFECTS = (0.3, 0.5, 0.7, 1.0, 1.4, 2.0)  # yards per 1 SD of the column
SEEDS = 24
RANDOM_SEEDS = 50
CACHE: dict = {}


def stage(name: str) -> dict:
    if name not in CACHE:
        CACHE[name] = core.load_stage(name)
    return CACHE[name]


def made_up(rows: pl.DataFrame, kind: str, seed: int) -> pl.DataFrame:
    """A made-up column z: fresh every player-game, every team-game, or one value per player or team-season."""
    by = {"player_game": ["gsis_id", "game_id"], "team_game": ["game_id", "team"],
          "player_trait": ["gsis_id"], "team_season": ["team", "season"]}[kind]  # fmt: skip
    units = rows.select(by).unique().sort(by)
    z = np.random.default_rng([seed, KINDS.index(kind)]).standard_normal(units.height)
    return rows.select("gsis_id", "game_id", *[x for x in by if x not in core.KEYS]).join(
        units.with_columns(z=pl.Series(z)), on=by, how="left"
    ).select("gsis_id", "game_id", "z")  # fmt: skip


def opponent(name: str):
    key = f"base-{name}"
    if key not in CACHE:
        data = stage(name)
        P = core.panel(data, made_up(data["rows"], "player_game", 0))
        CACHE[key] = core.walk(data, P, None)["pred"]
    return CACHE[key]


def planted(job: tuple) -> dict:
    name, kind, a, seed = job
    data = stage(name)
    P = core.panel(data, made_up(data["rows"], kind, seed))
    truth = P["feats"].select(core.KEYS).join(data["outcomes"].select(*core.KEYS, "y"), on=core.KEYS, how="left",
                                              maintain_order="left")["y"].to_numpy().astype(float)  # fmt: skip
    z = P["X"][:, 0]
    y = truth + a * z
    res = core.evaluate(data, P, {"z": 1}, y=y)
    # the best anyone could do with z: the opponent's forecasts from the real outcomes, moved by a*z
    base = core.rows_scored(data, P, core.walk(data, P, None, y)["pred"], y)
    move = P["feats"].select(core.KEYS).with_columns(pl.Series("m", a * z))
    best = opponent(name).join(move, on=core.KEYS, how="left")
    best = best.with_columns(c("mean") + c("m"), c("q10") + c("m"), c("q50") + c("m"), c("q90") + c("m")).drop("m")
    oracle = core.rows_scored(data, P, best, y)
    return {
        "batch": "planted", "stage": name, "kind": kind, "a": a, "seed": seed,
        "gain": res["gain"], "oracle": float(100 * (1 - oracle["rs"].sum() / base["rs"].sum())),
        "coef": res["sign"]["z"]["per_sd"], "miss": res["miss_new"] - res["miss_base"],
        "beaten": res["copies_beaten"], "dir": res["direction_ok"], "pass": core.passes(res, name),
        "wrong_way_pass": core.passes(core.evaluate(data, P, {"z": -1}, copies=0, y=y) | {"copies_beaten": 19, "copies": 19}, name),
    }  # fmt: skip


def random_column(job: tuple) -> dict:
    name, kind, _, seed = job
    data = stage(name)
    P = core.panel(data, made_up(data["rows"], kind, 1000 + seed))
    res = core.evaluate(data, P, {"z": 1})
    return {"batch": "random", "stage": name, "kind": kind, "seed": seed, "gain": res["gain"],
            "beaten": res["copies_beaten"], "dir": res["direction_ok"], "shuffle": res["shuffle"],
            "pass": core.passes(res, name)}  # fmt: skip


def line(job: tuple) -> dict:
    _, kind, a, seed = job
    data = stage("line")
    values = made_up(data["rows"], kind, seed)
    move = values.select(*core.KEYS, m=a * c("z"))
    oc = data["outcomes"].join(move, on=core.KEYS, how="left", maintain_order="left")
    lines = data["lines"].join(move, on=core.KEYS, how="left", maintain_order="left")
    lines = lines.with_columns(y=c("y") + c("m")).filter(c("y") != c("close"))
    lines = lines.with_columns(over=(c("y") > c("close")).cast(data["lines"].schema["over"])).drop("m")
    fake = data | {"outcomes": oc.with_columns(y=c("y") + c("m").fill_null(0)).drop("m"), "lines": lines}
    table, signs = line_check.shifts(fake, values)
    res = line_check.line_score(table, {"z": 1}, signs)
    return {"batch": "line", "kind": kind, "a": a, "seed": seed, "gain": res["gain"], "beaten": res["copies_beaten"],
            "yards": res["yards_per_yard"], "top": res["top quarter of shifts"][0], "dir": res["direction_ok"]}  # fmt: skip


def jobs(batch: str) -> list[tuple]:
    if batch == "planted":
        return [(s, k, a, i) for s in ("search", "gate") for k in ("player_game", "team_game", "player_trait")
                for a in EFFECTS for i in range(SEEDS)]  # fmt: skip
    if batch == "random":
        return [(s, k, 0.0, i) for s in ("search", "gate") for k in KINDS for i in range(RANDOM_SEEDS)]
    return [("line", k, a, i) for k in ("player_game", "team_game") for a in (0.0, 1.0, 2.0, 4.0, 8.0)
            for i in range(40 if a == 0 else 12)]  # fmt: skip


def report() -> None:
    d = [json.loads(x) for f in sorted(OUT.glob("results_*.jsonl")) for x in f.read_text(encoding="utf-8").splitlines()]
    d = list({(r["batch"], r.get("stage"), r["kind"], r.get("a"), r["seed"]): r for r in d}.values())

    def rows(batch):
        return [r for r in d if r["batch"] == batch]

    print("\nPLANTED: stage kind yards | n | gain% | oracle% | found/oracle | coef | miss yd | passes | wrong-way passes")
    for key in sorted({(r["stage"], r["kind"], r["a"]) for r in rows("planted")}):
        g = [r for r in rows("planted") if (r["stage"], r["kind"], r["a"]) == key]
        gain, orc = np.mean([r["gain"][0] for r in g]), np.mean([r["oracle"] for r in g])
        print(f"{key[0]:6s} {key[1]:12s} {key[2]:.1f} | {len(g)} | {gain:+.3f} | {orc:+.3f} | {gain / orc:5.2f} | "
              f"{np.mean([r['coef'] for r in g]):+.2f} | {np.mean([r['miss'] for r in g]):+.3f} | "
              f"{np.mean([r['pass'] for r in g]):.0%} | {sum(r['wrong_way_pass'] for r in g)}")  # fmt: skip
    print("\nRANDOM: stage kind | n | gain above 0 | 16+ copies | 19 copies | right way | passes | mean gain%")
    for st in ("search", "gate"):
        for k in (*KINDS, None):
            g = [r for r in rows("random") if r["stage"] == st and k in (r["kind"], None)]
            if g:
                print(f"{st:6s} {k or 'ALL':12s} | {len(g)} | {np.mean([r['gain'][0] > 0 for r in g]):.0%} | "
                      f"{np.mean([r['beaten'] >= 16 for r in g]):.0%} | {np.mean([r['beaten'] == 19 for r in g]):.0%} | "
                      f"{np.mean([r['dir'] for r in g]):.0%} | {np.mean([r['pass'] for r in g]):.0%} | "
                      f"{np.mean([r['gain'][0] for r in g]):+.4f}")  # fmt: skip
    print("\nLINE: kind yards | n | log-loss gain% | interval above 0 | mean copies beaten | all 19 | yards per yard | top-quarter win%")
    for key in sorted({(r["kind"], r["a"]) for r in rows("line")}):
        g = [r for r in rows("line") if (r["kind"], r["a"]) == key]
        print(f"{key[0]:12s} {key[1]:.0f} | {len(g)} | {np.mean([r['gain'][0] for r in g]):+.3f} | "
              f"{np.mean([r['gain'][1] > 0 for r in g]):.0%} | {np.mean([r['beaten'] for r in g]):.1f} | "
              f"{np.mean([r['beaten'] == 19 for r in g]):.0%} | {np.mean([r['yards'][0] for r in g]):+.2f} | "
              f"{np.mean([r['top'] for r in g]):.1f}")  # fmt: skip


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batch", choices=["planted", "random", "line", "report"])
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    if a.batch == "report":
        report()
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    fn = {"planted": planted, "random": random_column, "line": line}[a.batch]
    todo = jobs(a.batch)[: a.limit]
    with ProcessPoolExecutor(a.jobs) as pool, (OUT / f"results_{a.batch}.jsonl").open("a", encoding="utf-8") as f:
        for i, done in enumerate(as_completed([pool.submit(fn, j) for j in todo]), 1):
            f.write(json.dumps(done.result()) + "\n")
            f.flush()
            if i % 50 == 0 or i == len(todo):
                print(f"{a.batch}: {i}/{len(todo)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
