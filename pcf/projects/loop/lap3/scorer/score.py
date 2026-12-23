"""Scores a try.

    python score.py TRY.py                          search: s+1 = 2019-2022
    python score.py TRY.py --gate                   gate: 2023-2024, only a file that passed search
    python score.py TRY.py --thin                   catchable-flag designs: 2023-2024, a gate look
    python score.py TRY.py --with A.py B.py         A and B join the opponent
    python score.py TRY.py --with A.py --drop-each  each piece taken out once
    --copies N  --no-league  --json OUT.json
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

import change
import core
import era
import league

c = pl.col
THIN = {"credit_last": 2023, "scored": (2023, 2024)}
GATE_LOOKS = 4  # "the finished stack and at most three single pieces"
CHECK_FROM = {"search": 2016, "gate": 2016, "thin": 2022}


def gate_allowed(sha: str, stage: str, stack: list[str]) -> None:
    log = [r for r in core.read_log() if r.get("stage") in ("search", "gate", "thin")]
    looks = {(r["sha"], tuple(r["stack"])) for r in log if r["stage"] in ("gate", "thin")}
    if (sha, tuple(stack)) in looks:
        raise core.Refused("this file and stack have already had their gate look (see the log)")
    if len(looks) >= GATE_LOOKS:
        raise core.Refused(f"all {GATE_LOOKS} gate looks are used")
    if stage == "gate" and not any(r["sha"] == sha and r["stage"] == "search" and r["passed"] for r in log):
        raise core.Refused("the gate takes only the exact file that passed search")


SPLITS = {"contested": "contested catch", "clean": "uncontested, catchable catch", "uncatchable": "uncatchable incompletion (the loss)"}


def credit_splits(path: Path, world: dict) -> dict:
    """The receiver's share of the credit on three kinds of play; printed only, never a pass rule.
    Each kind's plays are turned over (a catch into an incompletion, an uncatchable ball into a
    catch of an ordinary yards-after) and we see whose credit moves. A try's own split(data) is
    used where it gives an answer: one number (contested) or a dict with any of the three."""
    mod = core.load_try(path)
    data = core.view(world, 2023)
    own = {}
    if callable(getattr(mod, "split", None)):
        got = mod.split(data)
        own = got if isinstance(got, dict) else {"contested": got}
    t = data["targets"]
    catch = (c("complete") == 1).fill_null(False)
    masks = {
        "contested": catch & (c("contested") == 1).fill_null(False),
        "clean": catch & (c("contested") == 0).fill_null(False) & (c("catchable") == 1).fill_null(False),
        "uncatchable": (c("complete") == 0).fill_null(False) & (c("catchable") == 0).fill_null(False),
    }  # fmt: skip
    bucket = (c("air_yards").fill_null(5) // 5).clip(-2, 6).alias("ab")
    miss = t.filter(c("complete") == 0).group_by("down").agg(miss=c("epa").mean())
    made = t.filter(catch).group_by("down", bucket).agg(made=c("epa").mean(), made_yac=c("yac").mean())
    j = t.with_columns(bucket).join(miss, on="down", how="left", maintain_order="left").join(made, on=["down", "ab"], how="left", maintain_order="left")
    base = None
    out = {}
    for kind, hit in masks.items():
        n = int(t.filter(hit).height)
        if own.get(kind) is not None:
            out[kind] = {"receiver_share": float(own[kind]), "plays": n, "own": True}
            continue
        lost = kind == "uncatchable"
        yards = pl.min_horizontal(c("air_yards").fill_null(5) + c("made_yac").fill_null(0), c("yardline_100")).round()
        epa = c("made").fill_null(c("epa")) if lost else c("miss").fill_null(c("epa"))
        new = {"complete": pl.lit(int(lost)), "yards": yards if lost else pl.lit(0), "yac": yards - c("air_yards") if lost else pl.lit(None),
               "first_down": (yards >= c("ydstogo")) if lost else pl.lit(0), "created_catch": pl.lit(0), "epa": epa,
               "voe_outcome": c("voe_outcome") + epa - c("epa"), "epa_over_sit": c("epa_over_sit") + epa - c("epa")}  # fmt: skip
        if lost:
            new["catchable"] = pl.lit(1)
        alt = j.with_columns([pl.when(hit).then(v).otherwise(c(k)).cast(t[k].dtype, strict=False).alias(k) for k, v in new.items()]).select(t.columns)
        if base is None:
            base = core.tidy(core.load_try(path).credit(data), 2023)
        other = core.tidy(core.load_try(path).credit({**core.view(world, 2023), "targets": alt}), 2023)
        d = base.select("gsis_id", "season", "value").join(other.select("gsis_id", "season", v2="value"), on=core.KEYS)
        d = d.with_columns(d=((c("v2") - c("value")) if lost else (c("value") - c("v2"))).fill_null(0))
        moved = {}
        for who, name in (("receiver_id", "receiver"), ("passer_id", "passer")):
            vol = t.group_by(gsis_id=c(who), season=c("season")).agg(n=pl.len(), k=masks[kind].sum()).filter(c("k") > 0)
            x = vol.join(d, on=core.KEYS)
            moved[name] = float((x["d"] * x["n"]).sum())
        total = moved["receiver"] + moved["passer"]
        out[kind] = {"receiver_share": moved["receiver"] / total if abs(total) > 1e-9 else None, "plays": n, "own": False}
    return out


def split_lines(splits: dict) -> list[str]:
    out = ["credit splits (printed only; 2022-2023 plays, charting starts 2022 and runs to 2024):"]
    for kind, label in SPLITS.items():
        r = splits[kind]
        share = r["receiver_share"]
        txt = "no change" if share is None else f"receiver {share:.0%}, passer {1 - share:.0%}"
        if share is not None and not 0 <= share <= 1:
            txt += " (the two move opposite ways)"
        out.append(f"  {label}: {txt} ({'the try says' if r['own'] else 'by turning the play over'}, {r['plays']:,} plays)")
    if not all(r["own"] for r in splits.values()):
        out.append("  turning a play over assumes value is per target (receiver) and per throw (passer)")
    return out


def prepare(path: Path, world: dict, stage: str) -> tuple[str, str, pl.DataFrame, list[str]]:
    idea = core.check_file(path)
    st = THIN if stage == "thin" else paths.STAGES[stage]
    credit = core.walk_forward(path, world, st["credit_last"])
    core.checks(credit, world, range(CHECK_FROM[stage], st["credit_last"] + 1))
    use = bool(getattr(core.load_try(path), "USE_STAGES", False))
    return idea, core.sha_of(path), credit, change.columns(credit, use)


def score(path: Path, stage: str = "search", with_: list[Path] | None = None, drop_each: bool = False,
          copies: int = core.COPIES, leagues: bool = True, world: dict | None = None, log: bool = True) -> dict:  # fmt: skip
    t0 = time.time()
    world = world or core.real_world()
    st = THIN if stage == "thin" else paths.STAGES[stage]
    seasons = st["scored"]
    idea = core.check_file(path)
    sha = core.sha_of(path)
    stack_paths = with_ or []
    stack_shas = sorted(core.sha_of(p) for p in stack_paths)
    if stage != "search":
        gate_allowed(sha, stage, stack_shas)
    idea, sha, credit, cols = prepare(path, world, stage)
    if stage == "thin" and credit.filter((c("season") < CHECK_FROM["thin"]) & c("value").is_not_null()).height:
        raise core.Refused("--thin is for designs that need the catchable flag: this one has credit before 2022, so it goes through search")
    stack = []
    for i, p in enumerate(stack_paths):
        _, _, cr, k = prepare(p, world, stage)
        stack.append((f"w{i}", cr, k))
    this = ("try", credit, cols)
    field = change.Field(world)
    thin = stage == "thin"
    res = {"name": path.name, "idea": idea, "sha": sha, "stage": stage, "thin": thin, "stack": stack_shas,
           "checks": core.checks(credit, world, range(CHECK_FROM[stage], st["credit_last"] + 1))}  # fmt: skip
    mv = change.moves(field, stack, this, seasons, copies, thin)
    res["moves"] = mv
    res["passed"] = core.passes(mv, stage)
    old = None
    if stage == "gate":
        try:
            old = old_era([*stack_paths, path], [*stack, this], world)
            opieces = old["pieces"]
            res["pooled"] = era.pooled(field, stack, this, old["field"], opieces[:-1], opieces[-1], seasons, copies)
            res["pooled"]["agreement"] = old["agreement"]
            res["passed"] = era.passes(res["pooled"])
        except era.Flagged as e:
            res["flagged"] = str(e)
    if not thin:
        res["team_left"] = change.left(field, stack, this, seasons, copies)
        res["absences"] = change.Absences(world, field).score(stack, this, seasons, copies)
        res["off_field"] = change.off(world, field, stack, this, seasons)
    res["splits"] = credit_splits(path, world)
    if drop_each and stack:
        pieces = [*stack, this]
        names = [*[p.name for p in stack_paths], path.name]
        res["drop_each"] = {}
        for i, (name, piece) in enumerate(zip(names, pieces, strict=True)):
            rest = pieces[:i] + pieces[i + 1 :]
            if "pooled" in res:
                o = old["pieces"]
                r = era.pooled(field, rest, piece, old["field"], o[:i] + o[i + 1 :], o[i], seasons, copies)
            else:
                r = change.moves(field, rest, piece, seasons, copies, thin)
            res["drop_each"][name] = {k: r[k] for k in ("gain", "copies_beaten", "direction_ok")}
    if leagues:
        res["league"] = league.judge1(path, world, st["credit_last"])
    res["seconds"] = round(time.time() - t0, 1)
    if log:
        decided = res.get("pooled", mv)
        core.append({"sha": sha, "stage": stage, "stack": stack_shas, "passed": res["passed"], "name": path.name, "idea": idea,
                     "gain": decided["gain"], "copies_beaten": decided["copies_beaten"], "flagged": res.get("flagged"), "scorer": core.scorer_hash(),
                     "data": world["hash"], "time": time.strftime("%F %T")})  # fmt: skip
    return res


def old_era(paths_: list[Path], pieces: list, world: dict) -> dict:
    """Every piece's credit in the old world. Raises `era.Flagged` if one of them can't use it."""
    field = era.Era(era.world())
    out, agree = [], []
    for p, (tag, cr, _) in zip(paths_, pieces, strict=True):
        ocr, r = era.credit(p, field, cr, world)
        use = bool(getattr(core.load_try(p), "USE_STAGES", False))
        out.append((tag, ocr, change.columns(ocr, use)))
        agree.append(r)
    return {"field": field, "pieces": out, "agreement": min(agree)}


def _line(label: str, r: dict) -> str:
    g = r["gain"]
    s = f"{label}: gain {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f})"
    if "copies_beaten" in r:
        s += f", beats {r['copies_beaten']} of {r['copies']} copies"
    s += f", direction {'right' if r['direction_ok'] else 'wrong'}, n {r['n']}"
    s += " [" + ", ".join(f"{k} {v[0]:+.2f}" for k, v in r["by_season"].items()) + "]"
    if r.get("touched"):
        t = r["touched"]
        s += f"; touched only (n {r['touched_n']}): {t[0]:+.2f} ({t[1]:+.2f} to {t[2]:+.2f})"
    return s


def report(res: dict) -> str:
    out = [f"{res['name']} [{res['sha']}] {res['stage']}{' (THIN: two seasons, weights cross-fit by player)' if res['thin'] else ''}: {res['idea']}"]
    out += ["  " + x for x in res["checks"]]
    label = "MOVES (decides)"
    if "pooled" in res:
        p = res["pooled"]
        g = p["gain"]
        out.append(f"MOVES, BOTH ERAS (decides): gain {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f}), beats {p['copies_beaten']} of {p['copies']} copies, "
                   f"direction {'right' if p['direction_ok'] else 'wrong'}, n {p['n']}")  # fmt: skip
        out.append(_line(f"  2010-2016 (no passing snaps; credit agrees r {p['agreement']:.2f})", p["old"]))
        label = "  2023-2024"
    elif "flagged" in res:
        out.append(f"FLAGGED, judged on 2023-2024 alone: {res['flagged']}")
    out.append(_line(label, res["moves"]) + f"; points/yards apart {res['moves']['by_target'][0]:+.2f} / {res['moves']['by_target'][1]:+.2f}")
    if "team_left" in res:
        out.append(_line("team he left", res["team_left"]))
        a = res["absences"]
        out.append(_line("absences", a) + f"; {a['absences']} absences, fake-date weight {a['fake_coef']:+.4f} against {a['coef']:+.4f}")
        out.append(_line("off the field (reported only)", res["off_field"]))
    out += split_lines(res["splits"])
    for name, r in res.get("drop_each", {}).items():
        out.append(f"  what {name} adds to the rest: {r['gain'][0]:+.2f}% ({r['gain'][1]:+.2f} to {r['gain'][2]:+.2f}), beats {r['copies_beaten']}")
    for v, jobs in res.get("league", {}).items():
        for job, r in jobs.items():
            for k, x in r.items():
                if isinstance(x, dict) and "try" in x:
                    d = x["try_less_per_target"]
                    out.append(f"league {v}, {job}, true {k}: r {x['try'][0]:.2f} (points a target {x['per_target']:.2f}, a snap {x['per_snap']:.2f}; "
                               f"over a target {d[0]:+.2f}, {d[1]:+.2f} to {d[2]:+.2f})")  # fmt: skip
                elif isinstance(x, dict):
                    out.append(f"league {v}, {job}, {k}: " + ", ".join(f"r with {t} {y:.2f}" for t, y in x.items()))
    out.append(f"{'PASS' if res['passed'] else 'FAIL'} ({res['stage']}), {res['seconds']}s")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("try_file")
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--thin", action="store_true")
    ap.add_argument("--with", dest="with_", nargs="+", default=[])
    ap.add_argument("--drop-each", action="store_true")
    ap.add_argument("--copies", type=int, default=core.COPIES)
    ap.add_argument("--no-league", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    stage = "thin" if a.thin else "gate" if a.gate else "search"
    if stage != "search" and a.copies != core.COPIES:
        print("refused: the gate runs all 19 copies")
        return 1
    try:
        res = score(Path(a.try_file).resolve(), stage, [Path(p).resolve() for p in a.with_], a.drop_each, a.copies, not a.no_league)
    except (core.Rejected, core.LookAhead, core.Refused) as e:
        print(f"refused ({type(e).__name__}): {e}")
        return 1
    print(report(res))
    if a.json:
        Path(a.json).write_text(json.dumps(res, default=lambda x: x.item() if isinstance(x, np.generic) else str(x)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
