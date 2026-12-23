"""The locked scorer: beating the closing line on player props. Don't edit it: its hash is in every log line.

    python score.py <try file> --stage search|gate [--by <session>]
    python score.py --list                      what has been tried (read this first)
    (--stage exam is refused: Opus's alone, 2026, once)
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import argparse
import hashlib
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import core


def search_pass(res: dict) -> bool:
    """The card's search bar: log loss better than the opponent's, and more than 15 of 19 copies beaten."""
    return res["gain"][0] > 0 and res["copies_beaten"] > 15


def gate_pass(res: dict) -> bool:
    """The card's gate (changed 2026-12-22): a gain above zero and all 19 copies beaten. The interval is still printed."""
    return res["gain"][0] > 0 and res["copies_beaten"] == res["copies"]


def show(res: dict, stage: str) -> None:
    f = lambda x: f"{x[0]:+6.2f}% ({x[1]:+6.2f} to {x[2]:+6.2f})"  # noqa: E731
    w = lambda x: f"{x[0]:5.1f}% ({x[1]:5.1f} to {x[2]:5.1f}) on {x[3]}"  # noqa: E731
    print(f"\n{res['lines']:,} lines in {res['weeks']} weeks; overs won {res['over_rate']:.1f}%.")
    print(f"Log-loss gain over the opponent (+ is better), 90% interval, weeks resampled: {f(res['gain'])}  [{res['gain_nats_1000']:+.2f} milli-nats a line]")
    print(f"  resampling games instead: {f(res['gain_games'])}  -> {'GAMES interval is wider: read this one' if res['games_wider'] else 'weeks interval is wider'}")
    print("  by stat: " + "; ".join(f"{k} {v[0]:+.2f}%" for k, v in res["by_stat"].items()))
    print("  by the side it leans to: " + "; ".join(f"{k} {v[0]:+.2f}%" for k, v in res["by_side"].items()))
    q = res["quarter"]
    print(f"Win rate on the quarter it likes most (break-even {core.BREAK_EVEN}%): {w(q['all'])}   [opponent's own quarter {q['opponent'][0]:.1f}%]")
    print(f"  the quarter where it moves furthest from the opponent, betting the way it moved: {w(q['lift'])}")
    print("  by stat: " + "; ".join(f"{k} {v[0]:.1f}% ({v[3]})" for k, v in q["by_stat"].items()))
    print("  by side: " + "; ".join(f"{k} {v[0]:.1f}% ({v[3]})" for k, v in q["by_side"].items()))
    print(f"Shuffled copies beaten (of {res['copies']}): {res['copies_beaten']}  (best copy {max(res['copy_gains']):+.2f}%)")
    if res["max_change"] < 1e-9:
        print("NOTE: the try's chances equal the opponent's on every line (no usable column, or weights fit to 0).")
    print(f"search bar (gain above 0, more than 15 of 19 copies): {'PASS' if search_pass(res) else 'no'}")
    print(f"gate (gain above 0, all 19 copies; the interval is shown above): {'PASS' if gate_pass(res) else 'no'}")


def listing() -> None:
    for r in core.read_log():
        if r["status"] == "ok":
            g = r["result"]
            tail = f"gain {g['gain'][0]:+.2f}% ({g['gain'][1]:+.2f} to {g['gain'][2]:+.2f}) quarter {g['quarter']['all'][0]:.1f}% copies {g['copies_beaten']}/{g['copies']}"
        else:
            tail = f"{r['status']}: {r.get('error', '').splitlines()[0][:80]}"
        print(f"{r['stage']:7s}{r['by']:12s}{r['try']:26s}{tail} | {r['idea'][:70]}")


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
    t0 = time.time()
    sha = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
    rec = {"at": datetime.now(UTC).isoformat(timespec="seconds"), "stage": a.stage, "by": a.by, "try": path.stem,
           "try_sha": sha, "idea": "", "status": "failed", "scorer": core.scorer_hash()}  # fmt: skip
    code = 1
    try:
        rec["idea"] = core.check_file(path)
        data = core.load_stage(a.stage)
        rec["data"] = data["hash"]
        out = core.run_try(path, data, int(sha, 16))
        F = core.frame(data)
        print("columns: " + "; ".join(core.blank_check(core.information(F, out), core.columns_of(out))))
        res = core.score(data, out)
        rec.update(status="ok", result=res, search_bar=search_pass(res), gate=gate_pass(res))
        show(res, a.stage)
        code = 0
    except core.Rejected as e:
        rec.update(status="rejected", error=str(e))
    except core.LookAhead as e:
        rec.update(status="lookahead", error=str(e))
    except (Exception, KeyboardInterrupt) as e:
        rec.update(status="failed", error=f"{type(e).__name__}: {e}"[:2000])
    rec["seconds"] = round(time.time() - t0, 1)
    core.append(rec)
    if rec["status"] != "ok":
        print(f"{rec['status'].upper()}: {rec['error']}")
    print(f"logged in {core.log_path()} ({rec['seconds']} s)")
    return code


if __name__ == "__main__":
    sys.exit(main())
