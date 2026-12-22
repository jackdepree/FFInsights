"""The winners' base: its gain over the shipped forecast, and what is lost when each winner is left out.

    python base_report.py haiku|sonnet [context]         (scores winners_base.py once, then each column set from the same walk)

The walk and look-ahead check run once; a version with a winner left out is that walk with the winner's
columns dropped (the scorer fits the same lines on the rest), so each version is scored once. Every score goes in the log.
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import hashlib
import json
import sys
from datetime import UTC, datetime

import core

BASE = paths.FUNNEL / "winners_base.py"
WINNERS = {  # winner: the columns it owns (the plain pie's t_pie, c_pie are in every version)
    "carry_split": ["c_act"],
    "pie_posmix": ["t_pos"],
    "pie_goalline": ["c_gl"],
    "pie_sharp": ["t_sharp"],
    "per_snap": ["t_ps", "c_ps"],
    "rank_share": ["t_rank"],
}


def log(stage, name, sha, data, res, idea):
    core.append({"at": datetime.now(UTC).isoformat(timespec="seconds"), "stage": stage, "by": "funnel-misses",
                 "try": name, "try_sha": sha, "idea": idea, "status": "ok", "scorer": core.scorer_hash(),
                 "data": data["hash"], "result": res, "seconds": 0})  # fmt: skip


def in_context(stage: str, data, out, sha) -> None:
    """What each winner adds beside the other five (and the plain pie): its columns scored beside a base
    that holds everything else. The same thing `score.py --beside` does, from the one walk."""
    for w, cols in WINNERS.items():
        res = core.score(data, out.select("gsis_id", "game_id", *cols), base_out=out.drop(cols))
        log(stage, f"adds_{w}", sha, data, res, f"{w} beside the other five winners and the plain pie")
        g = res["gains"]
        print(f"{stage} {w:14s} adds targets {g['targets'][0]:+.2f} carries {g['carries'][0]:+.2f} both "
              f"{g['opps'][0]:+.2f} ({g['opps'][1]:+.2f} to {g['opps'][2]:+.2f}) copies {res['copies_beaten']['opps']}/19", flush=True)  # fmt: skip


def main(stage: str, only: str = "") -> None:
    sha = hashlib.sha256(BASE.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
    data = core.load_stage(stage)
    out = core.run_try(BASE, data, int(sha, 16))
    if only == "context":
        in_context(stage, data, out, sha)
        return
    versions = {"winners_base": out, "plain_pie_only": out.select("gsis_id", "game_id", "t_pie", "c_pie")}
    for w, cols in WINNERS.items():
        versions[f"minus_{w}"] = out.drop(cols)
    for w, cols in WINNERS.items():  # one winner alone, beside the plain pie
        versions[f"pie_plus_{w}"] = out.select("gsis_id", "game_id", "t_pie", "c_pie", *cols)
    results = {}
    for name, o in versions.items():
        res = core.score(data, o, copies=core.COPIES if name == "winners_base" else 0)
        results[name] = res
        log(stage, name, sha, data, res, f"winners_base version: {name}")
        g = res["gains"]
        print(f"{stage} {name:22s} targets {g['targets'][0]:+.2f} carries {g['carries'][0]:+.2f} "
              f"both {g['opps'][0]:+.2f} ({g['opps'][1]:+.2f} to {g['opps'][2]:+.2f})", flush=True)  # fmt: skip
    (paths.FUNNEL / "proof" / f"winners_base_{stage}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
