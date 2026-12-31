"""The whole build. Run from pcf/, in two stages, the gate (fake men only) before any score:

    python -m pcf.experts.play_caller.run gate  --out <folder>
    python -m pcf.experts.play_caller.run score --out <folder>

`<folder>` holds the scored plays (`cache/`), `gate.json` and every output. The CEO's labels
(`projects/play-caller/hc_labels.csv`) are read only as a check and to plant effects."""

# ruff: noqa: E501
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
import polars as pl

from pcf import config
from pcf.core import tracking
from pcf.experts.coaching_choices import data as CD
from pcf.experts.play_caller import blitz as B
from pcf.experts.play_caller import data as D
from pcf.experts.play_caller import gate as G
from pcf.experts.play_caller import ladder as L
from pcf.experts.play_caller.rows import Rows, Table, fake, fake_elsewhere, shuffle_modifiers

c = pl.col
ID = "play-caller"
TEST = list(range(2019, 2025))
EARLIER = list(range(2012, 2019))
EARLIER_CHARTED = [2017, 2018]  # blitz and box
COPIES = 19
THIN = 3  # team-seasons of history under this: capped at weak
DEF_SAMPLE = 150
WIDTH = 0.30
DHC_CHECK = 0.70
POWER_STRENGTHS = (0.0, 0.1, 0.2, 0.3, 0.45, 0.7, 1.0)
EXPECTED_PI = {"off": 0.35, "def": 0.75}  # the brief's "what we expect"
BLITZ_STRENGTHS = (0.0, 0.1, 0.2, 0.4)


def say(*a):
    print(*a, flush=True)


def ceo_labels() -> dict[str, str]:
    path = config.get_config().pcf_dir / "projects" / ID / "hc_labels.csv"
    with path.open(encoding="utf-8") as f:
        return {CD.person(r["head_coach"]): r["label_off_or_def"] for r in csv.DictReader(f)
                if r["label_off_or_def"] in ("off", "def")}  # fmt: skip


def load(out: Path) -> dict:
    cache = out / "cache"
    if not (cache / "scored.parquet").exists():
        cache.mkdir(parents=True, exist_ok=True)
        p = D.load_plays()
        D.scored(p).write_parquet(cache / "scored.parquet")
        D.game_coaches(p).write_parquet(cache / "games.parquet")
    plays = pl.read_parquet(cache / "scored.parquet")
    games = pl.read_parquet(cache / "games.parquet")
    coords = pl.read_parquet(
        config.get_config().zone("interim") / "coordinators" / "coordinators.parquet"
    )
    staff = D.staff_table(games, coords)
    jobs = D.past_jobs(coords)
    z = {u: D.z_table(plays, u) for u in D.UNITS}
    tables = {u: Table(u, staff, z[u], jobs) for u in D.UNITS}
    walk = {u: tables[u].rows(True) for u in D.UNITS}
    every = {u: tables[u].rows(False) for u in D.UNITS}
    every = {u: every[u].take(every[u].mask(own=False).any(1)) for u in D.UNITS}
    return {"plays": plays, "games": games, "staff": staff, "jobs": jobs, "z": z,
            "tables": tables, "walk": walk, "all": every}  # fmt: skip


def labelled(rows: Rows, labels: dict, side: str) -> np.ndarray:
    return np.array([labels.get(h) == side for h in rows.hc])


# ------------------------------------------------------------------ stage 1
def run_gate(out: Path) -> None:
    d = load(out)
    labels = ceo_labels()
    res: dict = {"sides": {}, "power": {}}
    for u in D.UNITS:
        rows = d["all"][u]
        isdef = labelled(rows, labels, "def")
        res["sides"][u] = {}
        make = fake_elsewhere(d["tables"][u], rows, walk=False)
        for rung in ("R1", "R2", "R3"):
            t = time.time()
            g = G.gate(rows, u, rung, isdef, make=make)
            res["sides"][u][rung] = g
            say(u, rung, json.dumps(g), f"({time.time() - t:.0f}s)")
    res["midseason"] = G.midseason(d["plays"], d["games"], d["tables"]["off"])
    say("midseason", res["midseason"])
    for u in D.UNITS:
        walk_rows = d["walk"][u]
        make = fake_elsewhere(d["tables"][u], walk_rows, walk=True)
        res["power"][u] = G.power(walk_rows, TEST, EXPECTED_PI[u], POWER_STRENGTHS, make=make)
        for row in res["power"][u]:
            say("power", u, row)
    br = B.table_rows(d["tables"]["def"])
    res["blitz_planted"] = [B.planted(br, TEST, s) for s in BLITZ_STRENGTHS]
    say("blitz planted", res["blitz_planted"])
    (out / "gate.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ stage 2
def pack(t: tuple) -> dict:
    return {"gain": t[0], "q05": t[1], "q95": t[2]}


def compare(w: L.Walk, upper: str, lower: str, keep: np.ndarray | None = None) -> dict:
    a, b = w.err(upper), w.err(lower)
    keep = np.ones(len(a), bool) if keep is None else keep
    out = pack(L.gain_interval(a[keep], b[keep], w.rows.team[keep]))
    out["n"] = int(keep.sum())
    return out


def season_gains(w: L.Walk, unit: str, window: str) -> list[dict]:
    out = []
    pairs = [("R1", "R0"), ("R2", "R1"), ("R3", "R2"), ("R2", "R0"), ("R3", "R0")]
    for s in np.unique(w.rows.season):
        at = w.rows.season == s
        for up, low in pairs:
            out.append({"unit": unit, "window": window, "season": int(s), "comparison": f"{up} over {low}",
                        "gain_pct": L.gain(w.err(up)[at], w.err(low)[at]), "n": int(at.sum())})  # fmt: skip
    return out


def verdict(g: dict) -> str:
    return "above" if g["q05"] > 0 else "below" if g["q95"] < 0 else "tie"


def ladder_side(d: dict, unit: str, gains: list, say_) -> dict:
    rows = d["walk"][unit]
    test = L.walk(rows, TEST)
    early = L.walk(rows, EARLIER)
    gains += season_gains(test, unit, "test") + season_gains(early, unit, "earlier")
    out = {"n_test": len(test.rows), "n_earlier": len(early.rows),
           "lambda": test.lam, "error": {r: float(np.nanmean(test.err(r))) for r in L.RUNGS},
           "error_earlier": {r: float(np.nanmean(early.err(r))) for r in L.RUNGS}}  # fmt: skip
    pairs = [("R1", "R0"), ("R2", "R1"), ("R3", "R2"), ("R2", "R0"), ("R3", "R0")]
    out["test"] = {f"{a}_{b}": compare(test, a, b) for a, b in pairs}
    out["earlier"] = {f"{a}_{b}": compare(early, a, b) for a, b in pairs}
    out["no_tree"] = {f"{a}_{b}": compare(test, a, b, keep=~test.rows.tree) for a, b in pairs[:2]}
    out["tree_pairs"] = int(test.rows.tree.sum())
    rng = np.random.default_rng(19)
    real1 = out["test"]["R1_R0"]["gain"]
    copies1, copies2 = [], []
    for _ in range(COPIES):
        w = L.walk(fake(rows, rng), TEST, rungs=("R0", "R1"))
        copies1.append(L.gain(w.err("R1"), w.err("R0")))
        w = L.walk(shuffle_modifiers(rows, rng), TEST, rungs=("R1", "R2"))
        copies2.append(L.gain(w.err("R2"), w.err("R1")))
    out["copies"] = {"R1": [min(copies1), max(copies1)], "R2": [min(copies2), max(copies2)]}
    out["beats_copies"] = {"R1": bool(real1 > max(copies1)),
                           "R2": bool(out["test"]["R2_R1"]["gain"] > max(copies2))}  # fmt: skip
    if unit == "def":  # the charted measures and the faced pass rate apart
        out["measures"] = {}
        for name, keep, seasons in (("faced_proe", [2], EARLIER), ("charted", [0, 1], EARLIER_CHARTED),
                                    ("charted_test", [0, 1], TEST), ("faced_test", [2], TEST)):  # fmt: skip
            usable = rows.mask(keep=keep).any(1)
            before = [int((usable & (rows.season < s)).sum()) for s in seasons]
            now = [int((usable & (rows.season == s)).sum()) for s in seasons]
            if not any(b >= L.MIN_TRAIN and n for b, n in zip(before, now, strict=True)):
                out["measures"][name] = {"n": 0, "note": "too few earlier seasons to fit",
                                         "rows": now, "rows_before": before}  # fmt: skip
                continue
            w = L.walk(rows, seasons, rungs=("R0", "R1"), keep=keep)
            out["measures"][name] = compare(w, "R1", "R0")
    out["per_measure"] = {}
    for j, m in enumerate(D.MEASURES[unit]):
        w = L.walk(rows, TEST, rungs=("R0", "R1"), keep=[j])
        out["per_measure"][m] = compare(w, "R1", "R0")
    say_(unit, json.dumps(out, indent=1, default=float))
    out["_test"], out["_early"] = test, early
    return out


def ladder_verdicts(res: dict, gate: dict, unit: str) -> dict:
    """Which rung each side ships, by the brief's rules."""
    g = gate["sides"][unit]
    out = {}
    passed = []
    for rung, below in (("R1", "R0"), ("R2", "R1"), ("R3", "R2")):
        key = f"{rung}_{below}"
        above = res["test"][key]["q05"] > 0
        copies = res["beats_copies"].get(rung, True)
        reversal = verdict(res["earlier"][key]) == "below"
        ok = above and copies and not reversal and g[rung]["pass"]
        out[rung] = {"interval_above_zero": above, "beats_copies": copies, "reversal": reversal,
                     "gate": g[rung]["pass"], "passes": bool(ok)}  # fmt: skip
        passed.append(ok)
    ships = "R0"
    for rung, ok in zip(("R1", "R2", "R3"), passed, strict=True):
        if not ok:
            break
        ships = rung
    out["ships"] = ships
    return out


def habit_label(
    share: L.Shares, gate: dict, ships: str, res: dict, n_testable: int, unit: str
) -> dict:
    """The side's label by the brief's label rules (the build chat, 2026-12-31): a side that only
    ties R0 is "weak", one worse than R0 is "no signal". `alt` is the R1 row's stricter reading."""
    rung = "R1" if ships == "R0" else ships
    g = gate["sides"][unit][rung]
    lo, hi = g["band"]
    overlaps = not (share.side_q10 > hi or share.side_q90 < lo)
    width = share.side_q90 - share.side_q10
    base = {"rung": rung, "share": share.side, "q10": share.side_q10, "q90": share.side_q90,
            "band": g["band"], "gate": g["pass"], "overlaps_band": bool(overlaps), "width": float(width)}  # fmt: skip
    if not g["pass"] or overlaps or np.isnan(width):
        return base | {"label": "no signal", "alt": "no signal"}
    if ships == "R0":
        if verdict(res["test"]["R1_R0"]) == "below":  # worse than R0 isn't a tie
            return base | {"label": "no signal", "alt": "no signal"}
        return base | {"label": "weak", "alt": "no signal"}
    early = verdict(res["earlier"][f"{ships}_R0"])
    strong = width <= WIDTH and early == "above" and (unit != "def" or n_testable >= DEF_SAMPLE)
    label = "strong" if strong else "weak"
    return base | {"label": label, "alt": label}


def boot_mean(p_fn, teams: np.ndarray, draws: int = 1000, seed: int = 262):
    vals = [p_fn(i) for i in L.team_draws(teams, draws, seed)]
    vals = np.array([v for v in vals if not np.isnan(v)])
    return float(np.quantile(vals, 0.1)), float(np.quantile(vals, 0.9))


def who_calls(
    rows: Rows, gate: dict, unit: str, share: L.Shares, labels: dict, jobs: dict, first_hc: dict
) -> dict:
    g = gate["sides"][unit]["R3"]
    lo, hi = g["band"]
    overlaps = not (share.side_q10 > hi or share.side_q90 < lo)
    width = share.side_q90 - share.side_q10
    out = {"share": share.side, "q10": share.side_q10, "q90": share.side_q90, "band": g["band"],
           "gate": g["pass"], "overlaps_band": bool(overlaps)}  # fmt: skip
    check = None
    if unit == "off":
        # defensive head coaches: the CEO's label, or the past-jobs rule where the CEO gave none
        isdef = np.array([labels.get(h) == "def" or (h not in labels and D.side_of(h, first_hc, jobs) == "def")
                          for h in rows.hc])  # fmt: skip
        ceo_only = labelled(rows, labels, "def")
        LL = L.loglik(rows, rows.mask(own=False))
        for name, pick in (("ceo_or_jobs", isdef), ("ceo_only", ceo_only)):

            def stat(i, pick=pick):
                j = i[pick[i]]
                return L.posterior(LL, L.fit_pi(LL[i]))[j].mean() if len(j) else np.nan

            q10, q90 = boot_mean(stat, rows.team)
            out[name] = {"n": int(pick.sum()), "coaches": len(set(rows.hc[pick])),
                         "share": float(share.share[pick].mean()), "q10": q10, "q90": q90}  # fmt: skip
        check = bool(out["ceo_or_jobs"]["share"] >= DHC_CHECK and out["ceo_or_jobs"]["q10"] > hi)
        out["dhc_check"] = check
    if not g["pass"] or overlaps:  # the brief: a failed gate ships "no signal" at best
        label = "no signal"
    else:
        label = "checked" if check and width <= WIDTH else "weak"
    out["label"] = label
    return out


def carry(d: dict) -> dict:
    """I894: the offense's season-to-season carry, a new head coach against a new OC under the
    same one (and both kept)."""
    staff = {(r["team"], r["season"]): r for r in d["staff"].to_dicts()}
    z = d["z"]["off"]
    ms = list(D.MEASURES["off"])
    pairs = {"new_hc": [], "new_oc": [], "kept": []}
    for (t, s), r in sorted(staff.items()):
        p = staff.get((t, s - 1))
        if p is None or (t, s) not in z or (t, s - 1) not in z or r["n_hc"] != 1 or p["n_hc"] != 1:
            continue
        if r["hc"] != p["hc"]:
            kind = "new_hc"
        elif r["oc"] is None or p["oc"] is None:
            continue
        else:
            kind = "new_oc" if r["oc"] != p["oc"] else "kept"
        pairs[kind].append((t, z[(t, s - 1)], z[(t, s)]))
    out = {"n": {k: len(v) for k, v in pairs.items()}, "measures": {}}
    teams = sorted({x[0] for v in pairs.values() for x in v})

    def r_of(kind, j, pick):
        a = np.array([[x[1][j], x[2][j]] for t in pick for x in pairs[kind] if x[0] == t])
        a = a[~np.isnan(a).any(1)]
        return np.corrcoef(a[:, 0], a[:, 1])[0, 1]

    rng = np.random.default_rng(894)
    draws = [rng.choice(teams, len(teams)) for _ in range(1000)]
    gaps = []
    for m in ("proe", "read"):
        j = ms.index(m)
        v = {k: float(r_of(k, j, teams)) for k in pairs}
        g = np.array([r_of("new_oc", j, p) - r_of("new_hc", j, p) for p in draws])
        v["gap"], v["q05"], v["q95"] = (
            v["new_oc"] - v["new_hc"],
            *map(float, np.quantile(g, [0.05, 0.95])),
        )
        out["measures"][m] = v
        gaps.append(g)
    mean = np.mean(gaps, 0)
    out["gap"] = float(np.mean([out["measures"][m]["gap"] for m in ("proe", "read")]))
    out["q05"], out["q95"] = map(float, np.quantile(mean, [0.05, 0.95]))
    return out


def i893(res: dict) -> dict:
    """R2's walk-forward share by the head coach's past-jobs side, offense 2019-2024."""
    w = res["_test"]
    share, side, team = w.share["R2"], w.rows.side, w.rows.team

    def diff(i):
        a, b = share[i][side[i] == 1], share[i][side[i] == -1]
        return (
            np.nanmean(a) - np.nanmean(b)
            if (~np.isnan(a)).any() and (~np.isnan(b)).any()
            else np.nan
        )

    q = boot_mean(diff, team, seed=893)
    return {"def_side": float(np.nanmean(share[side == 1])), "off_side": float(np.nanmean(share[side == -1])),
            "n_def": int((side == 1).sum()), "n_off": int((side == -1).sum()),
            "difference": float(diff(np.arange(len(share)))), "q10": q[0], "q90": q[1]}  # fmt: skip


def history_frame(res: dict, unit: str) -> pl.DataFrame:
    """Walk-forward forecasts of each measure per rung, without the season's actual."""
    ms = list(D.MEASURES[unit])
    out = []
    for w in (res["_early"], res["_test"]):
        for r in L.RUNGS:
            for j, m in enumerate(ms):
                keep = w.mask[:, j]
                p, q = w.pred[r][keep, j], w.resid[r][keep, j]
                seas = w.rows.season[keep]
                out.append(pl.DataFrame({
                    "season": seas, "team": w.rows.team[keep], "unit": unit, "hc": w.rows.hc[keep],
                    "coordinator": w.rows.coord[keep], "rung": r, "measure": m, "mean": p,
                    "q10": p + q[:, 0], "q50": p + q[:, 1], "q90": p + q[:, 2],
                }))  # fmt: skip
    t = pl.concat(out).unique(["season", "team", "unit", "rung", "measure"], keep="first")
    return t.with_columns(
        train_end=pl.datetime(c("season"), 3, 1, time_zone="UTC"),
        as_of=pl.datetime(c("season"), 9, 1, time_zone="UTC"),
        cadence=pl.lit("retrospective"),
    ).sort("unit", "rung", "season", "team", "measure")


def coverage(res: dict) -> dict:
    """The share of actual z values inside each rung's 80% range on the test seasons."""
    w = res["_test"]
    out = {}
    for r in L.RUNGS:
        lo, hi = w.pred[r] + w.resid[r][..., 0], w.pred[r] + w.resid[r][..., 2]
        inside = (L.nan0(w.rows.z) >= lo) & (L.nan0(w.rows.z) <= hi)
        out[r] = float(inside[w.mask].mean())
    return out


def leak_checks(d: dict, unit: str) -> dict:
    """Deleting the season and later, or scrambling a season's calls, can't move its forecasts."""
    rows = d["walk"][unit]
    full = L.walk(rows, TEST)
    table = d["tables"][unit]
    rng = np.random.default_rng(4)
    moved = {"delete_later": 0.0, "scramble_target": 0.0}
    for s in TEST:
        cut = d["staff"].filter(c("season") <= s)
        z = {k: v for k, v in d["z"][unit].items() if k[1] <= s}
        scram = {k: (rng.normal(size=v.shape) if k[1] == s else v) for k, v in d["z"][unit].items()}
        for name, staff, zz in (("delete_later", cut, z), ("scramble_target", d["staff"], scram)):
            t = Table(unit, staff, zz, table.jobs)
            w = L.walk(t.rows(True), [s])
            at = full.rows.season == s
            order_a = np.argsort(full.rows.team[at])
            order_b = np.argsort(w.rows.team)
            for r in L.RUNGS:
                a, b = full.pred[r][at][order_a], w.pred[r][order_b]
                m = full.mask[at][order_a]
                moved[name] = max(moved[name], float(np.abs(a - b)[m].max()))
    return moved


def shares_table(d: dict, unit: str, rung: str, share: L.Shares, label: str) -> pl.DataFrame:
    every = d["tables"][unit].rows(False)
    testable = every.mask(own=False).any(1)
    rows = every.take(testable)
    thin = np.minimum(rows.nh.max(1), rows.nc.max(1)) < THIN
    unit_label = ["weak" if t and label == "strong" else label for t in thin]
    a = pl.DataFrame({
        "season": rows.season, "team": rows.team, "unit": unit, "hc": rows.hc, "coordinator": rows.coord,
        "method": rung, "share_coordinator": share.share, "q10": share.q10, "q90": share.q90,
        "label": unit_label, "thin_flag": thin,
    })  # fmt: skip
    rest = every.take(~testable)
    b = pl.DataFrame({
        "season": rest.season, "team": rest.team, "unit": unit, "hc": rest.hc, "coordinator": rest.coord,
        "method": rung, "share_coordinator": [None] * len(rest), "q10": [None] * len(rest),
        "q90": [None] * len(rest), "label": ["untestable"] * len(rest), "thin_flag": [False] * len(rest),
    }, schema=a.schema)  # fmt: skip
    return (
        pl.concat([a, b])
        .with_columns(c("share_coordinator", "q10", "q90").fill_nan(None))
        .sort("season", "team")
    )


def run_score(out: Path) -> None:
    d = load(out)
    gate = json.loads((out / "gate.json").read_text(encoding="utf-8"))
    labels = ceo_labels()
    log: list[str] = []

    def say_(*a):
        line = " ".join(str(x) for x in a)
        log.append(line)
        say(line)

    gains: list[dict] = []
    summary: dict = {}
    hist, shares, who = [], [], []
    for u in D.UNITS:
        res = ladder_side(d, u, gains, say_)
        v = ladder_verdicts(res, gate, u)
        rows = d["all"][u]
        sh = {r: L.shares(rows, r, lam=L.choose_lambda(rows, rows.mask(own=False)) if r == "R2" else 10.0)
              for r in ("R1", "R2", "R3")}  # fmt: skip
        walk_rows = d["walk"][u]
        walk_rows = walk_rows.take(walk_rows.mask(own=False).any(1))
        early_only = {r: L._mean(L.fit_shares(walk_rows, walk_rows.mask(own=False), r,
                                              L.choose_lambda(walk_rows, walk_rows.mask(own=False)))[0])
                      for r in ("R1", "R2", "R3")}  # fmt: skip
        n_testable = len(rows)
        rung = "R1" if v["ships"] == "R0" else v["ships"]
        habit = habit_label(sh[rung], gate, v["ships"], res, n_testable, u)
        first_hc = d["tables"][u].first_hc
        wc = who_calls(rows, gate, u, sh["R3"], labels, d["jobs"], first_hc)
        sides = {}
        for r in ("R1", "R2", "R3"):
            x = habit_label(sh[r], gate, r, res, n_testable, u)
            sides[r] = {k: x[k] for k in ("share", "q10", "q90", "band", "overlaps_band", "gate")}
        by_side = {}
        for s in ("off", "def"):
            pick = labelled(rows, labels, s)
            by_side[s] = {"n": int(pick.sum()), **{r: L._mean(sh[r].share[pick]) for r in sh}}
        summary[u] = {
            "n_testable": n_testable, "n_untestable": len(d["tables"][u].rows(False)) - n_testable,
            "n_thin": int((np.minimum(rows.nh.max(1), rows.nc.max(1)) < THIN).sum()),
            "tree_pairs_all": int(rows.tree.sum()),
            "verdicts": v, "habit": habit, "shares_by_rung": sides, "share_earlier_only": early_only,
            "share_by_ceo_side": by_side, "who_calls": wc, "coverage_80": coverage(res),
            "leakage_max_move": leak_checks(d, u),
            "ladder": {k: res[k] for k in res if not k.startswith("_")},
        }  # fmt: skip
        if u == "off":
            summary["I893"] = i893(res)
            summary["H262"] = h262(rows, sh["R3"])
        hist.append(history_frame(res, u))
        shares.append(shares_table(d, u, rung, sh[rung], habit["label"]))
        if wc["label"] != "no signal":
            t = shares_table(d, u, "R3", sh["R3"], wc["label"])
            who.append(t.with_columns(passed_dhc_check=pl.lit(wc.get("dhc_check"))))
        say_(u, "verdicts", json.dumps(v))
        say_(u, "habit", json.dumps(habit))
        say_(u, "who", json.dumps(wc))
    br = B.table_rows(d["tables"]["def"])
    w = B.walk(br, TEST)
    summary["I892"] = B.read(w)
    summary["I892"]["by_season"] = [
        {"season": s, "gain": L.gain(w["dc"][w["season"] == s], w["team"][w["season"] == s]),
         "n": int((w["season"] == s).sum())} for s in TEST
    ]  # fmt: skip
    for s in summary["I892"]["by_season"]:
        gains.append({"unit": "def", "window": "test", "season": s["season"], "comparison": "I892 dc over team",
                      "gain_pct": s["gain"], "n": s["n"]})  # fmt: skip
    summary["I894"] = carry(d)
    folder = record(out, gate, summary, gains, hist, shares, who)
    say_(
        json.dumps(
            {k: summary[k] for k in ("I892", "I893", "I894", "H262")}, indent=1, default=float
        )
    )
    for u in D.UNITS:
        say_(u, json.dumps({k: v for k, v in summary[u].items() if k != "ladder"}, default=float))
    say_(f"outputs in {folder}")
    (folder / "checks.txt").write_text("\n".join(log), encoding="utf-8")


TAKEAWAYS = {
    "R0": "the unit's own last season, one slope: the floor",
    "R1": "keeps R0's own season and adds both men's histories, one set of weights a side",
    "R2": "applies R1's blend; lets the two weights move with side, tenure and history length",
    "R3": "applies R1's two histories; one class per unit-season instead of a blend",
}


def record(out: Path, gate: dict, summary: dict, gains: list, hist, shares, who) -> Path:
    """One MLflow attempt in this worktree's store, and the outputs in a folder of its run id."""
    tracking.use_store(out.parent / "mlflow")
    history = pl.concat(hist)
    with tracking.attempt(
        ID, train_end=history["train_end"].max(), name="play-caller v1", params={"copies": COPIES}
    ) as run:
        for u in D.UNITS:
            test = summary[u]["ladder"]["test"]
            earlier = summary[u]["ladder"]["earlier"]
            for rung, key in (("R0", None), ("R1", "R1_R0"), ("R2", "R2_R1"), ("R3", "R3_R2")):
                with tracking.rung(f"{u}-{rung}", params={"side": u}) as step:
                    tracking.log_metrics({"error": summary[u]["ladder"]["error"][rung]})
                    if key:
                        tracking.log_metrics({"gain_pct": test[key]["gain"],
                                              "gain_q05": test[key]["q05"],
                                              "earlier_pct": earlier[key]["gain"]})  # fmt: skip
                    step.takeaways(TAKEAWAYS[rung])
        tracking.log_checks(
            {f"{u}_{k}": bool(v < 1e-9)
             for u in D.UNITS for k, v in summary[u]["leakage_max_move"].items()}
        )  # fmt: skip
        folder = out.parent / run.info.run_id
        folder.mkdir(parents=True, exist_ok=True)
        history.write_parquet(folder / "history.parquet")
        pl.concat(shares).write_parquet(folder / "shares.parquet")
        if who:
            pl.concat(who).write_parquet(folder / "whocalls.parquet")
        pl.DataFrame(gains).write_parquet(folder / "gains.parquet")
        (folder / "gate.json").write_text(json.dumps(gate, indent=1), encoding="utf-8")
        (folder / "summary.json").write_text(
            json.dumps(summary, indent=1, default=float), encoding="utf-8"
        )
    return folder


def h262(rows: Rows, share: L.Shares) -> dict:
    """The share of offensive coordinators who called most of their testable seasons (latent)."""
    names = np.unique(rows.coord)
    mean = np.array([share.share[rows.coord == n].mean() for n in names])
    LL = L.loglik(rows, rows.mask(own=False))
    ids = [np.flatnonzero(rows.coord == n) for n in names]
    rng = np.random.default_rng(262)
    boots = []
    for _ in range(1000):
        pick = rng.integers(0, len(ids), len(ids))
        idx = np.concatenate([ids[i] for i in pick])
        p = L.posterior(LL, L.fit_pi(LL[idx]))
        boots.append(np.mean([p[ids[i]].mean() > 0.5 for i in pick]))
    return {"coordinators": len(names), "share_who_called": float(np.mean(mean > 0.5)),
            "q05": float(np.quantile(boots, 0.05)), "q95": float(np.quantile(boots, 0.95))}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser(prog="play_caller")
    ap.add_argument("stage", choices=["gate", "score"])
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    {"gate": run_gate, "score": run_score}[a.stage](a.out)


if __name__ == "__main__":
    main()
