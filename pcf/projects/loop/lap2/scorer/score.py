"""The locked scorer: what a try's columns add to our best forecast of next game's receiving yards.
Don't edit it: its hash is in every log line.

    python score.py <try file> --stage search|gate [--by <session>]
    python score.py --list                      what has been tried (read this first)
    (--stage exam is refused: Opus's alone, 2026, once)

The first run builds the frozen files (build.py) if they're missing.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import argparse
import hashlib
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import build
import core

BUDGET, GATE_TRIES = 40, 5


def show(res: dict, stage: str) -> None:
    f = lambda x: f"{x[0]:+6.2f}% ({x[1]:+6.2f} to {x[2]:+6.2f})"  # noqa: E731
    print(f"\n{res['rows']:,} player-games in {res['games']:,} games, the same rows for both forecasts.")
    print(f"Gain in range score over the opponent (+ is better), 90% interval, games drawn whole: {f(res['gain'])}")
    print(f"Typical miss (q50 against his yards): {res['miss_base']:.3f} -> {res['miss_new']:.3f} yards ({res['miss_new'] - res['miss_base']:+.3f})")
    print("  by season:   " + "; ".join(f"{k} {f(v)}" for k, v in res["by_season"].items()))
    print("  by position: " + "; ".join(f"{k} {f(v)}" for k, v in res["by_position"].items()))
    for x, s in res["sign"].items():
        way = {1: "UP (more of it, more yards)", -1: "DOWN (more of it, fewer yards)", 0: "nowhere (dropped by the model)"}[s["pushes"]]
        per = " ".join(f"{k % 100:02d}:{v:+.2f}" for k, v in s["by_season"].items())
        print(f"  {x} pushes the forecast {way}; declared {'UP' if s['declared'] > 0 else 'DOWN'}. "
              f"{s['per_sd']:+.2f} yards per 1 SD [{per}]; top fifth minus bottom fifth {s['top_minus_bottom']:+.2f} yards")
    print(f"Shuffled copies beaten (of {res['copies']}, {res['shuffle']}s swapped): {res['copies_beaten']}  (best copy {max(res['copy_gains']):+.3f}%)")
    if res["max_change"] < 1e-9:
        print("NOTE: the forecasts are identical to the opponent's (the model gave the column no weight).")
    if not res["direction_ok"]:
        print("WRONG DIRECTION (or no push): this can't pass.")
    bar = "gain above 0, all 19 copies, declared direction" if stage == "gate" else "gain above 0, more than 15 of 19 copies, declared direction"
    print(f"{stage} bar ({bar}): {'PASS' if core.passes(res, stage) else 'no'}")


def listing() -> None:
    for r in core.read_log():
        if r["status"] == "line":
            tail = f"line check: gain {r['result']['gain'][0]:+.3f}% copies {r['result']['copies_beaten']}/{r['result']['copies']}"
        elif r["status"] == "ok":
            g = r["result"]
            tail = f"gain {g['gain'][0]:+.2f}% ({g['gain'][1]:+.2f} to {g['gain'][2]:+.2f}) copies {g['copies_beaten']}/{g['copies']} {'PASS' if r['pass'] else 'no'}"
        else:
            tail = f"{r['status']}: {r.get('error', '').splitlines()[0][:80]}"
        print(f"{r['stage']:7s}{r['by']:12s}{r['try']:26s}{tail} | {r['idea'][:70]}")


def gate_allowed(sha: str) -> None:
    log = core.read_log()
    if not any(r["try_sha"] == sha and r["stage"] == "search" and r.get("pass") for r in log):
        raise core.Refused("the gate takes only a try (this exact file) that passed search")
    gone = {r["try_sha"] for r in log if r["stage"] == "gate" and r["status"] == "ok"}
    if sha not in gone and len(gone) >= GATE_TRIES:
        raise core.Refused(f"{GATE_TRIES} tries have gone to the gate already (the card's limit)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("try_file", nargs="?")
    ap.add_argument("--stage", choices=["search", "gate", "exam"])
    ap.add_argument("--by", default="-", help="your session's name, for the log")
    ap.add_argument("--list", action="store_true", help="print the log")
    a = ap.parse_args(argv)
    if a.list:
        listing()
        return 0
    if not a.try_file or not a.stage:
        ap.error("give a try file and --stage (or --list)")
    if a.stage == "exam":
        print("REFUSED: the exam is Opus's alone. It reads 2026 once, after the code is frozen; this scorer never opens 2026.")
        return 2
    path = Path(a.try_file).resolve()
    if not path.is_file():
        ap.error(f"no file {path}")
    build.main([])
    t0 = time.time()
    sha = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
    rec = {"at": datetime.now(UTC).isoformat(timespec="seconds"), "stage": a.stage, "by": a.by, "try": path.stem,
           "try_sha": sha, "idea": "", "status": "failed", "scorer": core.scorer_hash()}  # fmt: skip
    code = 1
    try:
        rec["idea"] = core.check_file(path)
        if a.stage == "gate":
            gate_allowed(sha)
        data = core.load_stage(a.stage)
        rec["data"] = data["hash"]
        values, direction, used = core.run_try(path, data, int(sha, 16))
        rec["tables"] = used
        P = core.panel(data, values)
        print("read: " + ", ".join(used))
        print("columns: " + " | ".join(core.checks(data, P)))
        res = core.evaluate(data, P, direction)
        rec.update(status="ok", result=res)
        rec["pass"] = core.passes(res, a.stage)
        show(res, a.stage)
        code = 0
    except core.Rejected as e:
        rec.update(status="rejected", error=str(e))
    except core.LookAhead as e:
        rec.update(status="lookahead", error=str(e))
    except core.Refused as e:
        rec.update(status="refused", error=str(e))
    except (Exception, KeyboardInterrupt) as e:
        rec.update(status="failed", error=f"{type(e).__name__}: {e}"[:2000])
    rec["seconds"] = round(time.time() - t0, 1)
    core.append(rec)
    if rec["status"] != "ok":
        print(f"{rec['status'].upper()}: {rec['error']}")
    scored = {r["try_sha"] for r in core.read_log() if r["status"] == "ok" and r["stage"] == "search"}
    print(f"logged in {core.log_path()} ({rec['seconds']} s). Scored search tries so far: {len(scored)} of {BUDGET}.")
    if len(scored) > BUDGET:
        print("OVER BUDGET: the card allows 40 scored tries. Stop.")
    return code


if __name__ == "__main__":
    sys.exit(main())
