"""The gate's second era: moves into 2010-2016, pooled with the gate's 2023-2024.

Before 2016 nobody knows who was on the field, so wherever the new era divides by a player's
passing snaps (credit, the opponent, the outcome) the old era divides by **his team's dropbacks in
the games he played** (`old_build.py`). The weights are learned from moves into 2018-2022 measured
the same way, never from a player being scored, and applied to moves into 2010-2016. 2017 is left
out: its inputs are 2016's outcomes, which the old era scores.

Only the gate runs this. A search prints nothing about it."""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import ast
import hashlib
import json
from pathlib import Path

import numpy as np
import polars as pl

import change
import core
import old_build

c = pl.col
KEYS = core.KEYS
FIRST = old_build.FIRST  # 2009, the first season a try is handed
CREDIT_LAST = 2021  # its weights are learned from moves into 2018-2022
SCORED = tuple(range(2010, 2017))
TRAIN = tuple(range(2018, 2023))
FLOORS = ("tgt", 12, 6)  # targets before and after: about the players 100 and 50 passing snaps keep
FOLDS = 10
MIN_AGREE = 0.70  # a try's credit under the two denominators, 2017-2021
NEEDS = ("man", "man_centred", "coverage", "catchable", "contested", "dropped", "created_catch",
         "offense_players", "defense_players")  # fmt: skip


class Flagged(Exception):
    """The try can't use the old era; the gate judges it on 2023-2024 alone."""


def world() -> dict:
    d = paths.OLD_BUILD
    if not (d / "manifest.json").exists():
        old_build.make()
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    out = {}
    for name, h in man.items():
        if hashlib.sha256((d / f"{name}.parquet").read_bytes()).hexdigest() != h:
            raise ValueError(f"{name} doesn't match its manifest: a frozen file changed")
        out[name.split("/")[-1]] = pl.read_parquet(d / f"{name}.parquet")
    out["players"] = core.real_world()["players"]
    return out


def volumes(w: dict) -> pl.DataFrame:
    """As `core.volumes`, with targets for a receiver's volume (his dropbacks played only count games)."""
    t = w["targets"].rename({"receiver_id": "gsis_id"})
    pos = w["snaps"].filter(c("position").is_in(core.RECEIVERS)).select("gsis_id", "season", pos="position").unique(KEYS, keep="first", maintain_order=True)
    rec = t.group_by(KEYS).agg(vol=pl.len()).join(pos, on=KEYS).select("gsis_id", "season", "pos", "vol")
    qb = w["targets"].group_by(gsis_id=c("passer_id"), season=c("season")).agg(vol=pl.len()).filter(c("vol") >= 30)
    qb = qb.with_columns(pos=pl.lit("QB")).select("gsis_id", "season", "pos", "vol")
    return pl.concat([rec.filter(~c("gsis_id").is_in(qb["gsis_id"].implode())), qb], how="vertical_relaxed").sort(*KEYS)


class Era(change.Field):
    """The old world's moves, with its target floors and its fits."""

    def __init__(self, w: dict):
        super().__init__(w, floors=FLOORS)
        self.world = w
        self.vol = volumes(w)

    def run(self, stack, this, seasons=SCORED, y_add=None, frame=None, thin=False):
        d, base, extra = self.table(stack, this, frame)
        t = d["t"].to_numpy()
        ids, inv = np.unique(d["gsis_id"].to_numpy().astype(str), return_inverse=True)
        fold = np.random.default_rng(core.SEED).integers(0, FOLDS, len(ids))[inv]
        fit, out = np.isin(t, TRAIN), np.isin(t, list(seasons))
        cuts = []
        for k in range(FOLDS):
            te = out & (fold == k)
            banned = np.isin(inv, inv[te])  # every row of a player being scored
            cuts.append((fit & ~banned, te))
        return d, change.walk(d, base, extra, ["y_pts", "y_yds"], "snaps_n", seasons, y_add, cuts=cuts), extra


def reads_what_it_cant(path: Path) -> str | None:
    """Why the file itself says it can't use the old era, if it does."""
    for n in ast.walk(ast.parse(path.read_bytes())):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in NEEDS:
            return f"it reads `{n.value}` (coverage, charting or on-field players)"
        if isinstance(n, ast.Name) and n.id == "NEW_ERA_ONLY":
            return "it says NEW_ERA_ONLY"
    return None


def credit(path: Path, era: Era, new_credit: pl.DataFrame, new_world: dict) -> tuple[pl.DataFrame, float]:
    """The try's walk-forward credit in the old world (handed 2009 up to the season it credits), and
    how well it agrees with its passing-snap credit on 2017-2021."""
    why = reads_what_it_cant(path)
    if why:
        raise Flagged(why)
    try:
        cr = core.walk_forward(path, era.world, CREDIT_LAST, first=FIRST)
        t = era.world["targets"]
        at = {"targets": t, "snaps": t.select(gsis_id="receiver_id", season="season", position="rec_position")}
        core.checks(cr, at, range(FIRST, SCORED[-1]), floor=FLOORS[1])
    except core.LookAhead:
        raise
    except Exception as e:  # noqa: BLE001
        raise Flagged(f"it fails on the old seasons ({type(e).__name__}: {str(e)[:200]})") from e
    s = new_world["snaps"].filter(c("season").is_between(2017, CREDIT_LAST) & c("position").is_in(core.RECEIVERS))
    who = s.group_by(KEYS).len().filter(c("len") >= change.FLOOR_BEFORE)
    j = who.join(new_credit.select(*KEYS, a="value"), on=KEYS).join(cr.select(*KEYS, b="value"), on=KEYS).drop_nulls(["a", "b"])
    r = float(np.corrcoef(j["a"].to_numpy(), j["b"].to_numpy())[0, 1])
    if not r >= MIN_AGREE:
        raise Flagged(f"its credit changes too much without passing snaps (r {r:.2f} on 2017-2021, needs {MIN_AGREE:.2f})")
    return cr, r


def _scaled(run: dict) -> tuple[np.ndarray, np.ndarray]:
    """An era's squared errors over its own mean error without the try, per target: unit-free,
    so the pooled gain is the two gains weighted by rows."""
    unit = run["e0"].mean(0)
    return run["e0"] / unit, run["e1"] / unit


def pooled(new: change.Field, stack, this, old: Era, ostack, othis, seasons, copies: int = core.COPIES,
           y_add=None, oy_add=None) -> dict:  # fmt: skip
    def one(stack_n, this_n, stack_o, this_o):
        eras = {}
        for name, field, st, th, seas, add in (("new", new, stack_n, this_n, seasons, y_add), ("old", old, stack_o, this_o, SCORED, oy_add)):
            d, run, extra = field.run(st, th, seas, add)
            eras[name] = (d, run, extra, d["gsis_id"].to_numpy().astype(str)[run["rows"]])
        e = [_scaled(v[1]) for v in eras.values()]
        groups = np.concatenate([v[3] for v in eras.values()])  # a player drawn whole, across eras
        return core.boot_gain(np.concatenate([x[0] for x in e]), np.concatenate([x[1] for x in e]), groups), eras

    gain, eras = one(stack, this, ostack, othis)
    res = {"gain": gain}
    for name, (d, run, extra, _) in eras.items():
        res[name] = change.score(d, run, extra, 1, "gsis_id")
    n = res["new"]["n"] + res["old"]["n"]
    res["n"] = n
    res["coef"] = (res["new"]["coef"] * res["new"]["n"] + res["old"]["coef"] * res["old"]["n"]) / n
    res["direction_ok"] = bool(res["coef"] > 0)
    gains = []
    for k in range(copies):
        swap = {}
        for name, field, piece in (("new", new, this), ("old", old, othis)):
            tag, cr, cols = piece
            swap[name] = (tag, core.swapped(cr.select(*KEYS, *cols), field.vol, core.SEED + 100 + k), cols)
        gains.append(one(stack, swap["new"], ostack, swap["old"])[0][0])
    res["copies"] = copies
    res["copies_beaten"] = int(sum(gain[0] > g + 1e-9 for g in gains))
    return res


def passes(res: dict) -> bool:
    """Both eras pooled: the 90% interval above zero, all 19 copies, the right direction; and
    neither era's own interval entirely below zero."""
    reversed_ = any(res[x]["gain"][2] < 0 for x in ("new", "old"))
    return bool(res["gain"][1] > 0 and res["copies_beaten"] >= res["copies"] and res["direction_ok"] and not reversed_)
