"""The funnel pilot's locked scorer. Don't edit it: its hash is in every log line.

    python score.py <try file> --stage haiku|sonnet [--by <session>]
    python score.py <try file> --stage sonnet --beside winners_base.py [--level 0.98]
    python score.py --list                      what has been tried (read this first)
    python score.py <try file> --stage final --final-read     once per try, Opus only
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


def show(res: dict, scored: list[int]) -> None:
    pct = round(100 * res.get("level", 0.90))
    ref = "the base's forecast" if res.get("beside") else "the shipped forecast"
    def line(x):
        return f"{x[0]:+7.2f}% ({x[1]:+6.2f} to {x[2]:+6.2f})"

    g = res["gains"]
    print(f"\nGain over {ref}, percent of its squared error removed (+ is better), "
          f"{pct}% interval from resampled weeks; {res['n']:,} games played, {scored[0]}-{scored[1]}")  # fmt: skip
    print(f"{'':10s}{'targets':>27s}{'carries':>27s}{'both (opportunities)':>27s}")
    for name, v in [("ALL", g), *res["cells"].items()]:
        print(f"{name:10s}" + "".join(f"{line(v[y]):>27s}" for y in ("targets", "carries", "opps")))
    b = res["copies_beaten"]
    print(f"shuffled copies beaten (of {res['copies']}): targets {b['targets']}, carries {b['carries']}, both {b['opps']}")
    if res["max_change"] < 1e-9:
        print("NOTE: your forecast is identical to the one it is scored against on every scored row.")


def low_bar(res: dict) -> bool:
    """The design's Haiku bar: a gain above zero that beats most shuffled copies."""
    return res["gains"]["opps"][0] > 0.005 and res["copies_beaten"]["opps"] >= 10


def gate(res: dict) -> bool:
    """The second gate: the interval's lower end above zero (both targets together) and every copy beaten."""
    return res["gains"]["opps"][1] > 0 and res["copies_beaten"]["opps"] == res["copies"]


def listing() -> None:
    for r in core.read_log():
        if r["status"] == "ok":
            g = r["result"]["gains"]
            tail = (f"targets {g['targets'][0]:+.2f} carries {g['carries'][0]:+.2f} both {g['opps'][0]:+.2f} "
                    f"copies {r['result']['copies_beaten']['opps']}/{r['result']['copies']}")  # fmt: skip
        else:
            tail = f"{r['status']}: {r.get('error', '').splitlines()[0][:80]}"
        print(f"{r['stage']:7s}{r['by']:12s}{r['try']:28s}{tail} | {r['idea'][:70]}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("try_file", nargs="?")
    ap.add_argument("--stage", choices=list(paths.STAGES))
    ap.add_argument("--final-read", action="store_true", help="needed for --stage final")
    ap.add_argument("--by", default="-", help="your session's name, for the log")
    ap.add_argument("--beside", metavar="BASE_FILE",
                    help="score what the try adds to this frozen base try (e.g. winners_base.py), not to the shipped forecast")
    ap.add_argument("--level", type=float, default=0.90, help="the interval's level (default 0.90; round two's second gate uses 0.98)")
    ap.add_argument("--list", action="store_true", help="print the log")
    a = ap.parse_args(argv)
    if a.list:
        listing()
        return 0
    if not a.try_file or not a.stage:
        ap.error("give a try file and --stage (or --list)")
    if (a.stage == "final") != a.final_read:
        ap.error("the final read needs both --stage final and --final-read")
    if not 0.5 < a.level < 1:
        ap.error("--level is a fraction between 0.5 and 1")
    path = Path(a.try_file).resolve()
    if not path.is_file():
        ap.error(f"no file {path}")

    t0 = time.time()
    sha = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
    rec = {"at": datetime.now(UTC).isoformat(timespec="seconds"), "stage": a.stage, "by": a.by,
           "try": path.stem, "try_sha": sha, "idea": "", "status": "failed",
           "scorer": core.scorer_hash()}  # fmt: skip
    base_path = None
    if a.beside:
        base_path = Path(a.beside).resolve()
        if not base_path.is_file():
            ap.error(f"no base file {base_path}")
        bsha = hashlib.sha256(base_path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
        rec["beside"] = {"name": base_path.stem, "sha": bsha}
    if a.level != 0.90:
        rec["level"] = a.level
    code = 1
    try:
        rec["idea"] = core.check_file(path)
        data = core.load_stage(a.stage)
        rec["data"] = data["hash"]
        if a.stage == "final":
            core.claim_final(path.stem, sha)
        out = core.run_try(path, data, int(sha, 16))
        base_out = None
        if base_path is not None:
            core.check_file(base_path)
            base_out = core.base_output(base_path, data)
        res = core.score(data, out, base_out=base_out, level=a.level)
        rec.update(status="ok", result=res, low_bar=low_bar(res), gate=gate(res))
        show(res, data["scored"])
        print(f"second gate (interval above 0 at {round(100 * a.level)}%, all {res['copies']} copies beaten): "
              f"{'PASS' if rec['gate'] else 'no'}")  # fmt: skip
        if a.stage == "haiku":
            print(f"low bar (gain above 0 and beats 10+ of 19, both targets together): {'PASS' if rec['low_bar'] else 'no'}")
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
