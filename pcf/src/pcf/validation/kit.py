# ruff: noqa: E501
"""The autopilot's test kit: runs one test card (a YAML file) with no model in the loop.

    PYTHONPATH=src python -m pcf.validation.kit CARD.yaml [--exam] [--log FILE] [--reports DIR]

Four kinds of card. `kind: forecasts`: two saved point-in-time forecasts of one outcome (`ref` and
`new`), judged by the gain rule or the "no worse than" rule (`no_worse`). `kind: on_off` (`on_off.py`): do labelled men matter more when off the field
than the others? `kind: next_season`: one row per player-season, the outcome is next season's; does a
column, beside today's value, forecast it better? Run as a `columns` card with players resampled,
copies shuffled within season and position, a minimum of chances, and men who changed teams
reported beside. `kind: columns`: do these saved columns improve this saved forecast? The
forecast is least squares on earlier seasons (the walk in `experts/war/gate.py`), with and without
the columns. In order: (a) refuse a card with no odds, a season after 2024 or a column stamped after
kickoff; (b) plant an effect of the card's size in shuffled copies of the columns and count how
often the pass rule finds it: under 60%, stop without reading the real answer; (c) the real
comparison: gain (share of squared error removed), 90% interval, gain by season, shuffled copies;
(d) the exam seasons stay out unless `--exam`, once, after a pass; (e) one line in the results log
for every run, stops and refusals too, with what an audit needs (`audit.py`).

Two rules close the door on picking a size after the fact: a card's `effect` must equal the size of
the middle of its written odds, and once a card stops at "can't see it" no near copy of it runs: the
same target, outcome, filter and label column or added columns (`closed_key`).

Paths in a card are relative to the data folder, and each must sit in a version folder (a run id or
a content hash). See `projects/autopilot/KIT.md`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl
import yaml

from pcf.config import get_config
from pcf.experts.war import gate as G
from pcf.validation import audit, on_off
from pcf.validation.audit import read_log

c = pl.col
MAX_SEASON = 2024  # 2025 is the vault and 2026 is live: the kit never opens either
SEEN = 0.60
PLANTS = 40
COPIES = 19
VERSION = re.compile(r"^[0-9a-f]{8,}$")
VERDICTS = ("pass", "fail", "unclear", "cannot_see")
KINDS = {
    "columns": ("target", "baseline", "add", "unit"),
    "on_off": ("plays", "men", "side", "groups", "label", "outcome"),
    "next_season": ("target", "baseline", "add", "min_chances", "position"),
    "forecasts": ("target", "ref", "new", "unit"),
}
FORECAST_PLANTS = 200


class Refused(ValueError):
    """The card breaks a rule. Logged, and no test runs."""


def need(ok: bool, why: str) -> None:
    if not ok:
        raise Refused(why)


# ---- the card


def check_card(card: dict, effect_rule: bool = True) -> dict:
    """The card with defaults filled, or `Refused`. Reads no data. `effect_rule` is off only for a
    card the log shows already ran (the proof and noise cards written before the rule)."""
    kind = card.get("kind")
    need(kind in KINDS, f"the kit can't run a `{kind}` card yet")
    for k in ("id", "question", "seasons", "effect", "odds", *KINDS[kind]):
        need(k in card, f"the card has no `{k}`")
    need("closed" not in card, f"the card is closed: {card.get('closed')}")
    odds = card["odds"] or {}
    need(
        all(k in odds for k in ("claude", "middle", "range")),
        "no odds: `odds` needs claude, middle and range",
    )
    need(0 <= odds["claude"] <= 1, "odds.claude is a chance from 0 to 1")
    lo, hi = odds["range"]
    need(lo <= odds["middle"] <= hi, "odds.middle must sit inside odds.range")
    need(0 < card["effect"] < 0.5, "effect is the size worth finding, above 0 and under 0.5")
    margin = card.get("rule") == "no_worse"  # its planted size is a loss, not the odds' middle
    need(
        margin or not effect_rule or abs(card["effect"] - abs(odds["middle"])) < 1e-9,
        f"effect {card['effect']} is not the size of odds.middle ({abs(odds['middle'])})",
    )
    s = card["seasons"]
    test, exam = list(s.get("test") or []), list(s.get("exam") or [])
    need(bool(test), "no test seasons")
    if kind not in ("on_off", "forecasts"):
        need("train_from" in s, "no seasons.train_from")
    every = [s.get("train_from", min(test)), *test, *exam]
    need(
        max(every) <= MAX_SEASON,
        f"season {max(every)} is after {MAX_SEASON}: the vault and live seasons stay closed",
    )
    need(not exam or min(exam) > max(test), "exam seasons must come after every test season")
    if kind == "next_season":  # a row's outcome is the season after its own
        need(
            max(test + exam) < MAX_SEASON,
            f"season {max(test + exam)}'s outcome is after {MAX_SEASON}: it stays closed",
        )
    out = dict(card)
    out["pass"] = {"copies": COPIES, "beat": COPIES, **(card.get("pass") or {})}
    if kind == "forecasts":
        rule = card.get("rule", "gain")
        need(rule in ("gain", "no_worse"), "rule is gain or no_worse")
        need(rule == "gain" or 0 < card.get("margin", 0) < 0.5, "no_worse needs a margin")
        need(rule == "no_worse" or bool(card.get("copies")), "the gain rule needs shuffled copies")
        context = list(s.get("context") or [])
        need(
            not context or max(context) < min(test), "context seasons come before the test seasons"
        )
        if card.get("outcome_next"):
            need(
                max(test) < MAX_SEASON,
                f"season {max(test)}'s outcome is after {MAX_SEASON}: it stays closed",
            )
        out |= {"rule": rule, "seasons": {"test": test, "exam": exam, "context": context}}
        return out
    if kind == "on_off":
        out["seasons"] = {"test": test, "exam": exam}
        return on_off.check(out, need)
    need(s["train_from"] < min(test), "train_from must be before the first test season")
    need(bool(card["add"]) and bool(card["baseline"]), "no columns")
    out["seasons"] = {"train_from": s["train_from"], "test": test, "exam": exam}
    if kind == "next_season":
        need(bool(card["min_chances"]), "no minimum chances")
        out["unit"] = card["target"]["key"][-1]  # the player
        out["shuffle_within"] = ["season", card["position"]]
        card = {**card, "model": {"min_rows": 100, **(card.get("model") or {})}}
    out["model"] = {"by": None, "side_dummy": False, "min_rows": 200, **(card.get("model") or {})}
    out.setdefault("shuffle_within", ["season", "week"])
    return out


def _read(root: Path, rel: str, seen: list | None = None) -> pl.DataFrame:
    path = root / rel
    need(any(VERSION.match(p) for p in Path(rel).parts), f"{rel} is not in a version folder")
    need(path.is_file(), f"no saved file {rel}")
    if seen is not None:
        run_id = next(p for p in Path(rel).parts if VERSION.match(p))
        seen.append({"path": Path(rel).as_posix(), "run": run_id, "sha": audit.file_sha(path)})
    return pl.read_parquet(path)


def _matching(df: pl.DataFrame, where: dict | None) -> pl.DataFrame:
    for k, v in (where or {}).items():
        df = df.filter(c(k).is_in(v) if isinstance(v, list) else c(k) == v)
    return df


def _check_stamps(d: pl.DataFrame, stamp: str, value: str, what: str) -> None:
    """No row with a value may be stamped after its game's kickoff. At kickoff is allowed: PCF's
    "known by kickoff" (qb-talent stamps its rows there, for the listed starter)."""
    used = d.filter(c(value).is_not_null())
    need(used[stamp].null_count() == 0, f"{what}: values with no as_of")
    need(used["kickoff"].null_count() == 0, f"{what}: rows with no kickoff")
    late = used.filter(c(stamp) > c("kickoff")).height
    need(late == 0, f"{what}: {late} values stamped after kickoff")


def _check_covered(d: pl.DataFrame, values: pl.Series, name: str, only: dict) -> None:
    """A column with nothing in a whole season would be filled with `missing` and read as data."""
    have = d.select("season", *only).with_columns(_v=values)
    empty = _matching(have, only).group_by("season").agg(n=c("_v").count()).filter(c("n") == 0)
    need(
        empty.height == 0,
        f"{name}: no values at all in {sorted(empty['season'].to_list())}; start later",
    )


def build(
    card: dict, root: Path, seasons: Sequence[int], seen: list | None = None
) -> tuple[pl.DataFrame, list[str], list[str]]:
    """The card's rows from train_from to the last of `seasons`, with baseline and added columns."""
    t = card["target"]
    d = _read(root, t["table"], seen)
    d = _matching(d, t.get("where"))
    d = d.filter(c("season").is_between(card["seasons"]["train_from"], max(seasons)))
    for col, least in (card.get("min_chances") or {}).items():
        need(col in d.columns, f"no column {col}")
        d = d.filter(c(col) >= least)
    d = d.rename({t.get("kickoff", "kickoff"): "kickoff"})
    need(d.height > 0, "no rows")
    need(not d.select(t["key"]).is_duplicated().any(), "the target table's key repeats")
    stamp = t.get("as_of", "as_of")
    names: dict[str, list[str]] = {"baseline": [], "add": []}
    for part in names:
        for col in card[part]:
            col = {"name": col} if isinstance(col, str) else col
            name = col["name"]
            need(name not in names["baseline"] + names["add"], f"column {name} is named twice")
            if "source" in col:
                need("as_of" in col, f"{name}: a source needs an as_of column")
                src = _matching(_read(root, col["source"], seen), col.get("where"))
                left, right = list(col["on"]), list(col["on"].values())
                src = src.select(
                    *[c(r).alias(f"_k{i}") for i, r in enumerate(right)],
                    c(col.get("column", name)).alias("_v"),
                    c(col["as_of"]).alias("_stamp"),
                )
                keys = [f"_k{i}" for i in range(len(right))]
                need(
                    not src.select(keys).is_duplicated().any(),
                    f"{name}: the source has two rows for one key",
                )
                on = d.with_columns([c(x).alias(k) for x, k in zip(left, keys, strict=True)])
                only = col.get("only") or {}
                for k, v in only.items():
                    on = on.with_columns([pl.when(c(k) == v).then(c(x)).alias(x) for x in keys])
                got = on.join(src, on=keys, how="left", maintain_order="left")
                _check_stamps(got, "_stamp", "_v", name)
                _check_covered(d, got["_v"], name, only)
                d = d.with_columns(got["_v"].alias(name))
            else:
                if "product" in col:
                    a, b = col["product"]
                    d = d.with_columns((c(a) * c(b)).alias(name))
                elif "column" in col:
                    d = d.with_columns(c(col["column"]).alias(name))
                need(name in d.columns, f"no column {name} in the target table")
                _check_stamps(d, stamp, name, name)
                _check_covered(d, d[name], name, col.get("only") or {})
            if "missing" in col:
                d = d.with_columns(c(name).fill_null(col["missing"]).fill_nan(col["missing"]))
            elif part == "add":
                need(
                    d[name].null_count() == 0,
                    f"{name} has empty rows and the card names no `missing` value",
                )
            names[part].append(name)
    if card["unit"] == "week":
        d = d.with_columns(_unit=c("season") * 100 + c("week"))
    else:
        d = d.with_columns(_unit=c(card["unit"]))
    d = d.drop_nulls([t["y"], *names["baseline"], *names["add"]])
    d = d.sort([*t["key"]])
    return d, names["baseline"], names["add"]


# ---- the test


def walk(
    d: pl.DataFrame, cols: Sequence[str], seasons: Sequence[int], y: str, model: dict
) -> pl.DataFrame:
    """Least squares on earlier seasons, one fit per group when the card names one; adds `pred`."""
    fit = dict(y=y, side=bool(model["side_dummy"]), min_rows=model.get("min_rows", 200))
    if not model["by"]:
        return G.walk_forward(d, cols, seasons, **fit)
    d = d.with_row_index("_i")
    parts = [G.walk_forward(g, cols, seasons, **fit) for g in d.partition_by(model["by"])]
    return pl.concat(parts).sort("_i").drop("_i")


def shuffle_block(
    d: pl.DataFrame, cols: Sequence[str], seed: int, within: Sequence[str]
) -> pl.DataFrame:
    """`cols` handed together to another row of the same group."""
    idx = d.with_row_index("_i").with_columns(_j=c("_i").shuffle(seed=seed).over(list(within)))[
        "_j"
    ]
    return d.with_columns([d[x].gather(idx).alias(x) for x in cols])


def gain(
    a: pl.DataFrame, b: pl.DataFrame, seasons: Sequence[int], y: str, draws: int = 2000
) -> tuple[float, float, float]:
    keep = c("season").is_in(list(seasons))
    return G.error_gain(a.filter(keep), b.filter(keep), y=y, cluster="_unit", nb=draws)


def judge(
    d: pl.DataFrame, base: list[str], add: list[str], seasons: list[int], card: dict, seed: int = 0
) -> dict:
    """The pass rule on one set of rows: the interval above zero and enough shuffled copies beaten."""
    y, model, rule = card["target"]["y"], card["model"], card["pass"]
    without = walk(d, base, seasons, y, model)
    withit = walk(d, [*base, *add], seasons, y, model)
    for s in seasons:
        need(
            withit.filter((c("season") == s) & c("pred").is_not_null()).height > 0,
            f"no forecast for {s}: too few earlier rows",
        )
    g, lo, hi = gain(without, withit, seasons, y)
    beaten, best, needed = 0, -np.inf, rule["beat"]
    for i in range(rule["copies"]):
        fake = shuffle_block(d, add, seed + i, card["shuffle_within"])
        k = gain(without, walk(fake, [*base, *add], seasons, y, model), seasons, y, draws=2)[0]
        beaten, best = beaten + (g > k), max(best, k)
    return {
        "gain": g,
        "lo": lo,
        "hi": hi,
        "beaten": beaten,
        "best_copy": float(best),
        "passed": bool(lo > 0 and beaten >= needed),
        "without": without,
        "withit": withit,
    }


def _columns(
    d: pl.DataFrame,
    base: list[str],
    add: list[str],
    seasons: list[int],
    card: dict,
) -> dict:
    r = judge(d, base, add, seasons, card)
    y = card["target"]["y"]
    r["by_season"] = {str(s): gain(r["without"], r["withit"], [s], y, draws=2)[0] for s in seasons}
    if card.get("movers"):  # reported beside, never deciding
        for name, value in (("movers", 1), ("stayers", 0)):
            keep = (d[card["movers"]] == value).fill_null(False)
            a, b = r["without"].filter(keep), r["withit"].filter(keep)
            n = b.filter(c("season").is_in(seasons)).drop_nulls("pred").height
            if n > 1:
                g, lo, hi = gain(a, b, seasons, y)
                r[name] = {"rows": n, "gain": g, "lo": lo, "hi": hi}
    return r


def _planted(
    d: pl.DataFrame,
    base: list[str],
    add: list[str],
    seasons: list[int],
    card: dict,
    mse: float,
    seed: int,
) -> pl.DataFrame:
    """Shuffled columns (no real signal), with `y` given an effect through them that should remove
    `effect` of the squared error."""
    y, model = card["target"]["y"], card["model"]
    fake = shuffle_block(d, add, seed, card["shuffle_within"])
    groups = fake[model["by"]].cast(pl.String).to_numpy() if model["by"] else np.zeros(fake.height)
    side = bool(model["side_dummy"])
    X = G._design(fake, base, side)
    A = np.column_stack([fake[x].cast(pl.Float64).to_numpy() for x in add])
    res = np.zeros_like(A)
    for g in np.unique(groups):
        m = groups == g
        res[m] = A[m] - X[m] @ np.linalg.lstsq(X[m], A[m], rcond=None)[0]
    test = fake["season"].is_in(seasons).to_numpy()
    sd = res[test].std(0)
    live = sd > 1e-9
    need(bool(live.any()), "the added columns add nothing the baseline lacks: nothing to plant")
    z = (res[:, live] / sd[live]).sum(1)
    z = z / z[test].std()
    share = card["effect"] / (1 - card["effect"])
    return fake.with_columns((c(y) + pl.Series(np.sqrt(share * mse) * z)).alias(y))


def power(
    d: pl.DataFrame, base: list[str], add: list[str], card: dict, plants: int = PLANTS
) -> float:
    """How often the pass rule finds a planted effect of the card's size. Never reads the real adds."""
    y, seasons = card["target"]["y"], card["seasons"]["test"]
    without = (
        walk(d, base, seasons, y, card["model"])
        .filter(c("season").is_in(seasons))
        .drop_nulls("pred")
    )
    need(without.height > 0, "no baseline forecast on the test seasons")
    mse = float(((without[y] - without["pred"]) ** 2).mean())
    found = 0
    for i in range(plants):
        p = _planted(d, base, add, seasons, card, mse, 10_000 + i)
        found += judge(p, base, add, seasons, card, seed=20_000 + 100 * i)["passed"]
    return found / plants


# ---- two saved forecasts


def build_forecasts(card: dict, root: Path, seen: list | None = None) -> pl.DataFrame:
    """The table's rows for the test and context seasons, with `_unit` for resampling."""
    t = card["target"]
    d = _matching(_read(root, t["table"], seen), t.get("where"))
    seasons = [*card["seasons"]["context"], *card["seasons"]["test"]]
    d = d.filter(c("season").is_in(seasons))
    d = d.rename({t.get("kickoff", "kickoff"): "kickoff"})
    need(d.height > 0, "no rows")
    need(not d.select(t["key"]).is_duplicated().any(), "the target table's key repeats")
    cols = [card["ref"], card["new"], *_copy_cols(card, d)]
    for col in cols:
        need(col in d.columns, f"no column {col}")
        _check_stamps(d, t.get("as_of", "as_of"), col, col)
    unit = card["unit"] if isinstance(card["unit"], list) else [card["unit"]]
    d = d.with_columns(_unit=pl.concat_str([c(u).cast(pl.String) for u in unit], separator="_"))
    d = d.drop_nulls([t["y"], *cols]).sort(t["key"])
    need(d.filter(c("season").is_in(card["seasons"]["test"])).height > 1, "no test rows")
    return d


def _copy_cols(card: dict, d: pl.DataFrame) -> list[str]:
    return sorted(x for x in d.columns if card.get("copies") and x.startswith(card["copies"]))


def _gain_of(
    d: pl.DataFrame, ref: str, new: str, y: str, draws: int = 2000
) -> tuple[float, float, float]:
    a, b = d.select("_unit", y, pred=ref), d.select("_unit", y, pred=new)
    return G.error_gain(a, b, y=y, cluster="_unit", nb=draws)


def _called(card: dict, lo: float, hi: float) -> str:
    """The verdict of an interval under the card's rule (copies apart)."""
    if card["rule"] == "gain":
        return "pass" if lo > 0 else "fail"
    if hi < 0:  # reliably worse: failed even inside the margin
        return "fail"
    return "pass" if lo > -card["margin"] else "unclear"


def planted_forecasts(
    d: pl.DataFrame, card: dict, size: float, plants: int = FORECAST_PLANTS, at: list | None = None
) -> dict[str, float]:
    """Share of planted runs given each verdict, when `new` really removes `size` of `ref`'s
    squared error (negative: adds it). The truth is put on the line between the two forecasts
    (halfway is a tie). The misses are `ref`'s, with whatever lines up with `new - ref` taken out
    season by season (computed and thrown away, so the real comparison neither shows nor leaks into
    the result), and each unit's get a random sign. Shuffled copies are left out."""
    y, ref, new = card["target"]["y"], card["ref"], card["new"]
    r, n, t = (d[x].cast(pl.Float64).to_numpy() for x in (ref, new, y))
    step, miss = n - r, t - r
    dd = float(step @ step)
    if dd == 0:
        return {"pass": 0.0, "fail": 0.0, "unclear": 0.0}
    season = d["season"].to_numpy()
    for s in np.unique(season):
        q = season == s
        s_dd = float(step[q] @ step[q])
        if s_dd > 0:
            miss[q] -= float(miss[q] @ step[q]) / s_dd * step[q]
    x = float(miss @ miss) / dd
    if abs(size) < 1e-12:
        lam = 0.5
    else:
        disc = 1 - size * (1 + size * x)
        if disc < 0:  # the two forecasts differ too little for that size to exist
            return {"pass": 0.0, "fail": 0.0, "unclear": 0.0}
        lam = (1 - np.sqrt(disc)) / size
    if at is not None:  # where the truth sits: 0 is `ref`, 1 is `new`, past 1 is beyond `new`
        at.append(float(lam))
    units, idx = np.unique(d["_unit"].to_numpy(), return_inverse=True)
    rng = np.random.default_rng(10_000)
    out = {"pass": 0, "fail": 0, "unclear": 0}
    for _ in range(plants):
        fake = r + lam * step + miss * rng.choice([-1.0, 1.0], len(units))[idx]
        f = d.with_columns(pl.Series(y, fake))
        _, lo, hi = _gain_of(f, ref, new, y, draws=600)
        out[_called(card, lo, hi)] += 1
    return {k: v / plants for k, v in out.items()}


def see_forecasts(d: pl.DataFrame, card: dict, plants: int = FORECAST_PLANTS) -> tuple[float, dict]:
    """(the chance the card's question is answered right, the detail). Gain rule: how often a gain
    of `effect` is found. No-worse rule: the smaller of how often a true tie is called a tie and
    how often a planted loss of `effect` is not."""
    d = d.filter(c("season").is_in(card["seasons"]["test"]))
    if card["rule"] == "gain":
        at: list = []
        got = planted_forecasts(d, card, card["effect"], plants, at)
        return got["pass"], {"gain_found": got["pass"], "truth_at": round(at[0], 2) if at else None}
    tie, loss = (
        planted_forecasts(d, card, 0.0, plants),
        planted_forecasts(d, card, -card["effect"], plants),
    )
    detail = {
        "tie_called_tie": tie["pass"],
        "tie_called_worse": tie["fail"],
        "loss_called_tie": loss["pass"],
        "loss_called_worse": loss["fail"],
    }
    return min(tie["pass"], 1 - loss["pass"]), detail


def judge_forecasts(d: pl.DataFrame, card: dict) -> dict:
    y, ref, new = card["target"]["y"], card["ref"], card["new"]
    test = d.filter(c("season").is_in(card["seasons"]["test"]))
    g, lo, hi = _gain_of(test, ref, new, y)
    out: dict = {"gain": g, "lo": lo, "hi": hi, "beaten": 0, "best_copy": None}
    copies = [_gain_of(test, ref, k, y, draws=2)[0] for k in _copy_cols(card, d)]
    if copies:
        out |= {
            "beaten": int(sum(g > k for k in copies)),
            "best_copy": float(max(copies)),
            "copies": len(copies),
        }
    out["verdict"] = _called(card, lo, hi)
    if card["rule"] == "gain" and out["beaten"] < len(copies):
        out["verdict"] = "fail"

    def part(f: pl.DataFrame) -> dict:
        return dict(zip(("gain", "lo", "hi"), _gain_of(f, ref, new, y), strict=True), rows=f.height)

    out["by_season"] = {
        str(s): part(test.filter(c("season") == s))["gain"] for s in card["seasons"]["test"]
    }
    out["season_ranges"] = {
        str(s): part(d.filter(c("season") == s))
        for s in [*card["seasons"]["context"], *card["seasons"]["test"]]
    }
    if card.get("by_group"):
        out["groups"] = {
            str(k[0]): part(f)
            for k, f in sorted(test.partition_by(card["by_group"], as_dict=True).items())
        }
    return out


# ---- the run


def _stem(rel: str) -> str:
    """A path without its version folders: a rebuilt table is the same data."""
    return "/".join(x for x in Path(rel).parts if not VERSION.match(x))


def closed_key(card: dict) -> dict:
    """What makes a near copy: the target, outcome, filter and label (or added columns). Not the id,
    effect, odds, seasons, label size or held columns."""
    if card["kind"] == "forecasts":
        t = card["target"]
        return {
            "kind": "forecasts", "target": [_stem(t["table"]), json.dumps(t.get("where"), sort_keys=True)],
            "outcome": t["y"], "label": [[card["ref"], card["new"]]],
        }  # fmt: skip
    if card["kind"] == "on_off":
        return {
            "kind": "on_off", "target": [_stem(card["plays"]), card["side"]], "outcome": card["outcome"],
            "filter": card["filter"], "label": card["label"]["column"], "groups": sorted(card["groups"]),
        }  # fmt: skip
    t = card["target"]
    adds = []
    for col in card["add"]:
        col = {"name": col} if isinstance(col, str) else col
        if "source" in col:
            adds.append([_stem(col["source"]), col.get("column", col["name"])])
        else:
            adds.append(["", str(col.get("product") or col.get("column") or col["name"])])
    return {
        "kind": card["kind"], "target": [_stem(t["table"]), json.dumps(t.get("where"), sort_keys=True)],
        "outcome": t["y"], "label": sorted(adds),
    }  # fmt: skip


def near_copy(a: dict, b: dict) -> bool:
    """The same key; for position groups any overlap counts."""
    same = all(a.get(k) == b.get(k) for k in ("kind", "target", "outcome", "filter", "label"))
    return same and (a["kind"] != "on_off" or bool(set(a["groups"]) & set(b["groups"])))


def card_hash(card: dict) -> str:
    return hashlib.sha1(json.dumps(card, sort_keys=True, default=str).encode()).hexdigest()[:12]


def run(
    path: Path,
    log: Path,
    reports: Path | None = None,
    root: Path | None = None,
    exam: bool = False,
    gate: bool = True,
    plants: int = PLANTS,
    why: str | None = None,
    require_commit: bool = False,
) -> dict:
    """Run one card, log it, write its report, and return the log row. `gate=False` skips the
    planted check; only the kit's own false-pass measurement uses it, and the log says so."""
    t0 = time.time()
    root = root or get_config().zone("outputs").parent
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    row = {"time": datetime.now(UTC).isoformat(timespec="seconds"), "id": str(raw.get("id")), "card": Path(path).name,
           "hash": card_hash(raw), "exam": exam, "gate": gate}  # fmt: skip
    past = read_log(log)
    committed = audit.card_commit(Path(path))
    odds = raw.get("odds") or {}
    used: list[dict] = []
    stages: dict[str, float] = {}
    row |= {
        "v": audit.SCHEMA, "code": audit.code_state(), "card_sha": audit.text_sha(Path(path)),
        "card_path": Path(path).resolve().as_posix().split("/pcf/", 1)[-1], "card_commit": committed,
        "inputs": used, "seeds": {"plant": 10_000, "copy": 0, "bootstrap": 2}, "stage": "check",
        "stage_seconds": stages, "see_expected": raw.get("see_expected"), "why_rerun": why,
        "idea": {"row": raw.get("row"), "kind": raw.get("idea_kind"), "origin": raw.get("origin"),
                 "claude": odds.get("claude"), "middle": odds.get("middle"), "range": odds.get("range")},
        "tokens": None, "session_cost": None,
    }  # fmt: skip

    def timed(stage: str, f):
        row["stage"], start = stage, time.time()
        try:
            return f()
        finally:
            stages[stage] = round(time.time() - start, 1)

    ran = any(r.get("hash") == row["hash"] and r["verdict"] in VERDICTS for r in past)
    try:
        card = check_card(raw, effect_rule=not ran)
        need(not require_commit or committed["clean"], "the card is not committed as it stands")
        row["key"] = closed_key(card)
        seasons = card["seasons"]["test"]
        row |= {"seasons": list(seasons), "family": audit.family_of(row["key"], raw.get("family"))}
        row["tries_before"] = audit.tries_before(
            past, read_log(audit.events_path(log)), row["family"], seasons
        )
        if exam:
            need(bool(card["seasons"]["exam"]), "the card names no exam seasons")
            need(
                not any(
                    r["id"] == card["id"] and r.get("exam") and r["verdict"] != "refused"
                    for r in past
                ),
                "this card's exam was already read",
            )
            need(
                any(
                    r.get("hash") == row["hash"]
                    and not r["exam"]
                    and r["gate"]
                    and r["verdict"] == "pass"
                    for r in past
                ),
                "the exam is read only after this exact card passed",
            )
            seasons = card["seasons"]["exam"]
            row["seasons"] = list(seasons)
        else:
            shut = [
                r["id"]
                for r in past
                if gate  # off only in the false-pass count, which reruns a stopped card
                and "key" in r
                and near_copy(r["key"], row["key"])
                and r["verdict"] in ("cannot_see", "closed")
            ]
            need(
                not shut,
                f'closed: {shut[:1]} already stopped at "can\'t see it" on this target, '
                "outcome, filter and label",
            )
        row |= {"claude": card["odds"]["claude"], "effect": card["effect"]}
        if card["kind"] == "forecasts":
            d = timed("build", lambda: build_forecasts(card, root, used))
            row["rows"] = d.filter(c("season").is_in(seasons)).height
            row["seasons_read"] = sorted(d["season"].unique().to_list())
            row["seeds"] = {"plant": 10_000, "bootstrap": 2}
            find = lambda: see_forecasts(d, card)  # noqa: E731
            test = lambda: judge_forecasts(d, card)  # noqa: E731
        elif card["kind"] == "on_off":
            data = timed("build", lambda: on_off.build(card, root, seasons, need))
            used += [
                {"path": Path(card[k]).as_posix(), "sha": audit.file_sha(root / card[k])}
                for k in ("plays", "men")
            ]
            row["rows"] = data.rows
            find = lambda: (on_off.power(data, card, plants), None)  # noqa: E731
            test = lambda: on_off.judge(data, card)  # noqa: E731
        else:
            d, base, add = timed("build", lambda: build(card, root, seasons, used))
            row["rows"] = d.height
            row["seasons_read"] = sorted(d["season"].unique().to_list())
            find = lambda: (power(d, base, add, card, plants), None)  # noqa: E731
            test = lambda: _columns(d, base, add, seasons, card)  # noqa: E731
        if gate and not exam:
            row["power"], detail = timed("see", find)
            if detail:
                row["see"] = detail
            if card["kind"] == "forecasts" and card.get("by_group"):
                row["power_by_group"] = {
                    str(k[0]): see_forecasts(f, card)[0]
                    for k, f in sorted(d.partition_by(card["by_group"], as_dict=True).items())
                }
        if row.get("power", 1.0) < SEEN:
            row["verdict"] = "cannot_see"
        else:
            r = timed("score", test)
            row |= {k: r[k] for k in ("gain", "lo", "hi", "beaten", "best_copy", "by_season")}
            extra = ("own", "other", "movers", "stayers", "groups", "season_ranges", "copies")
            row |= {k: r[k] for k in extra if k in r}
            row["verdict"] = r.get("verdict") or ("pass" if r["passed"] else "fail")
    except Refused as e:
        row |= {"verdict": "refused", "why": str(e)}
        card = raw
    row["seconds"] = round(time.time() - t0, 1)
    audit.append_line(log, row)
    if reports is not None:
        reports.mkdir(parents=True, exist_ok=True)
        name = f"{row['id']}{'-exam' if exam else ''}.md"
        (reports / name).write_text(report(card, row), encoding="utf-8", newline="")
    return row


def report(card: dict, row: dict) -> str:
    on = card.get("kind") == "on_off"
    pc = (lambda x: f"{x:+.4f}") if on else (lambda x: f"{100 * x:+.2f}%")
    words = {
        "pass": "**It helps.** The interval is above zero and the shuffled copies were beaten.",
        "fail": "**Not shown.** It missed the pass rule.",
        "unclear": "**Unclear.** The range allows both a tie and a loss past the margin.",
        "cannot_see": "**Can't see it.** The test misses a planted effect of this size too often, so the real answer was not opened. The card is closed.",
        "refused": f"**Refused:** {row.get('why')}.",
    }
    if on:
        words["pass"] = (
            "**Held.** The gap is past zero the claimed way and beat the shuffled copies."
        )
    if card.get("kind") == "forecasts" and card.get("rule") == "no_worse":
        words["pass"] = "**Held.** No worse than the reference by the card's margin."
        words["fail"] = "**Failed.** The whole range is below zero."
    lines = [
        f"# {row['id']}{' (exam seasons)' if row['exam'] else ''}",
        "",
        str(card.get("question", "")),
        "",
        words[row["verdict"]],
        "",
    ]
    if "see" in row and "tie_called_tie" in row["see"]:
        v = row["see"]
        lines.append(
            f"- Visibility: a true tie was called a tie {v['tie_called_tie']:.0%} of the time; a planted {card['effect']:.1%} loss was wrongly called a tie {v['loss_called_tie']:.0%} of the time (both need {SEEN:.0%} right)."
        )
    elif "power" in row:
        lines.append(
            f"- Planted effect of size {pc(card['effect'])} found {row['power']:.0%} of the time (needs {SEEN:.0%})."
        )
    if "gain" in row:
        what = "Labelled men minus the others, off minus on" if on else "Squared error removed"
        n = row.get("copies", (card.get("pass") or {}).get("copies", COPIES))
        beat = (
            ""
            if row["best_copy"] is None
            else f"; beat {row['beaten']} of {n} shuffled copies (most extreme copy {pc(row['best_copy'])})"
        )
        lines.append(f"- {what}: {pc(row['gain'])} (90% {pc(row['lo'])} to {pc(row['hi'])}){beat}.")
        ranges = row.get("season_ranges")
        if ranges:
            test = (card.get("seasons") or {}).get("test", [])
            lines += [
                "",
                "| Season | Deciding? | Gain | 90% range | Rows |",
                "|---|---|---|---|---|",
            ]
            lines += [
                f"| {s} | {'yes' if int(s) in test else 'no'} | {pc(v['gain'])} | {pc(v['lo'])} to {pc(v['hi'])} | {v['rows']} |"
                for s, v in ranges.items()
            ]
            lines.append("")
        else:
            lines.append(
                "- By season: "
                + ", ".join(f"{s} {pc(v)}" for s, v in row["by_season"].items())
                + "."
            )
        for name, v in (row.get("groups") or {}).items():
            seen_at = row.get("power_by_group", {}).get(name)
            seen_at = "" if seen_at is None else f"; its own visibility {seen_at:.0%}"
            lines.append(
                f"- {name} only ({v['rows']} rows): {pc(v['gain'])} ({pc(v['lo'])} to {pc(v['hi'])}){seen_at}."
            )
        if "own" in row:
            lines.append(
                f"- Labelled men's own gap {pc(row['own'])}; the others' {pc(row['other'])}."
            )
    for name in ("movers", "stayers"):
        if name in row:
            m = row[name]
            lines.append(
                f"- Beside, {name} only ({m['rows']} rows): {pc(m['gain'])} ({pc(m['lo'])} to {pc(m['hi'])})."
            )
    if card.get("odds"):
        o = card["odds"]
        lines.append(
            f"- Odds written first: {o.get('claude', 0):.0%}, middle {pc(o.get('middle', 0))}"
            + (" (a known answer: not a prediction)." if o.get("known") else ".")
        )
    lines.append(f"- {row.get('rows', 0):,} rows, {row['seconds']} s, card {row['hash']}.")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    home = (
        Path(__file__).resolve().parents[3] / "projects" / "autopilot"
    )  # this checkout's, not the data folder's
    a = argparse.ArgumentParser(description="Run test cards.")
    a.add_argument("cards", nargs="+", type=Path)
    a.add_argument(
        "--exam", action="store_true", help="read the card's exam seasons, once, after a pass"
    )
    a.add_argument("--log", type=Path, default=home / "results.jsonl")
    a.add_argument("--reports", type=Path, default=home / "reports")
    a.add_argument("--why", help="why a card is being run again; the audit log keeps it")
    a.add_argument(
        "--uncommitted",
        action="store_true",
        help="run a card that isn't committed (logged as such)",
    )
    args = a.parse_args(argv)
    for path in args.cards:
        row = run(
            path,
            args.log,
            args.reports,
            exam=args.exam,
            why=args.why,
            require_commit=not args.uncommitted,
        )
        print(
            f"{row['id']}: {row['verdict']}"
            + (f" {row['gain']:+.4f}" if "gain" in row else "")
            + f" ({row['seconds']} s)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
