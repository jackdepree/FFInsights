# ruff: noqa: E501
"""The autopilot keeps score of itself: how often each kind of idea has held, and Claude's odds
against what happened. Reads our own files only.

    PYTHONPATH=src python projects/autopilot/score.py > projects/autopilot/SCORE.md

**Ideas:** a row of `IDEAS.md` counts when it says "Claude's NN%: held" or "failed", or when retro
16 scored it (`retro/retro16/scores.csv`). "Unclear" and rows without written odds don't count.
**Test cards:** `results.jsonl`, last run of each card. Known answers and random-men cards are left
out; "can't see it" is listed, not scored."""

import collections
import csv
import json
import re
import sys
from pathlib import Path

import yaml

P = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
KINDS = ("combine", "column", "method", "range", "cause")
SAID = re.compile(r"Claude(?:'s)?\**\s+(\d{1,3})%\**\s*[:,]?\s*\**(held|failed|unclear)", re.I)


def kind_of(text: str, tag: str = "") -> str:
    """The charter's idea kinds, read from the row's tags, then its words; else a football claim."""
    for t in re.findall(r"`(\w+)`", tag):
        if t in KINDS:
            return t
    if re.search(r"\bwire\b|seat\b|combine|blend|join|beside our", text, re.I):
        return "combine"
    if re.search(r"\bcolumn|\binput\b|adds? beyond|sharpens", text, re.I):
        return "column"
    return "football"


def ideas() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for line in (P / "IDEAS.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| \**(I\d+)\**\s*\|", line)
        if not m or not (said := SAID.search(line)) or said[2].lower() == "unclear":
            continue
        cells = line.strip().strip("|").split("|")
        out[m[1]] = {
            "kind": kind_of(line, cells[1]),
            "odds": int(said[1]) / 100,
            "held": float(said[2].lower() == "held"),
        }
    with (P / "retro/retro16/scores.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if (
                r["id"].startswith("I")
                and r["claude"] not in ("", "-")
                and r["outcome"] in ("0", "1")
            ):
                out[r["id"]] = {
                    "kind": r["kind"],
                    "odds": float(r["claude"]) / 100,
                    "held": float(r["outcome"]),
                }
    return out


def cards() -> tuple[dict[str, dict], list[str]]:
    last = {}
    for x in (HERE / "results.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(x)
        if r["verdict"] in ("pass", "fail", "cannot_see") and r.get("gate", True):
            last[r["id"]] = r
    spec = {}
    for f in [*HERE.glob("cards/**/*.yaml")]:
        c = yaml.safe_load(f.read_text(encoding="utf-8"))
        spec[c["id"]] = c
    done, unseen = {}, []
    for i, r in last.items():
        c = spec.get(i, {})
        if (
            i.startswith("KIT-RANDOM")
            or i.startswith("KIT-NOISE")
            or (c.get("odds") or {}).get("known")
            or i.startswith("KIT-F")
        ):
            continue
        if r["verdict"] == "cannot_see":
            unseen.append(i)
        else:
            done[i] = {"odds": r["claude"], "held": float(r["verdict"] == "pass")}
    return done, unseen


def rate(rows: list[dict]) -> tuple[int, int, float]:
    """held, n, the mean odds said."""
    return int(sum(r["held"] for r in rows)), len(rows), sum(r["odds"] for r in rows) / len(rows)


def held_rates() -> tuple[dict[str, float], dict[str, tuple[int, int]]]:
    """For the gap list: share held per kind, pulled toward a third by three imaginary ideas."""
    by = collections.defaultdict(list)
    for r in ideas().values():
        by[r["kind"]].append(r)
    raw = {k: rate(v)[:2] for k, v in by.items()}
    return {k: (h + 1) / (n + 3) for k, (h, n) in raw.items()}, raw


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    rows = list(ideas().values())
    print(
        '# How Claude\'s ideas have done\n\nMade by `score.py`. "Said" is the average odds written before the test.\n'
    )
    h, n, said = rate(rows)
    brier = sum((r["odds"] - r["held"]) ** 2 for r in rows) / n
    base = sum((h / n - r["held"]) ** 2 for r in rows) / n
    print(
        f"**All ideas:** {h} of {n} held ({h / n:.0%}), said {said:.0%}. Brier score (mean squared miss of the odds, lower is better) {brier:.3f}; saying {h / n:.0%} every time would score {base:.3f}.\n"
    )
    print("## By kind\n\n| Kind | Held | Share | Said |\n|---|---|---|---|")
    for k in sorted({r["kind"] for r in rows}):
        h_, n_, s_ = rate([r for r in rows if r["kind"] == k])
        print(f"| {k} | {h_} of {n_} | {h_ / n_:.0%} | {s_:.0%} |")
    print(
        "\n## Odds against results\n\n| Odds said | Held | Share | Said on average |\n|---|---|---|---|"
    )
    for lo, hi in ((0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)):
        got = [r for r in rows if lo <= r["odds"] < hi]
        if got:
            h_, n_, s_ = rate(got)
            print(f"| {lo:.0%} to {min(hi, 1):.0%} | {h_} of {n_} | {h_ / n_:.0%} | {s_:.0%} |")
    done, unseen = cards()
    print("\n## Test cards (autopilot's own, gated runs)\n")
    if done:
        h_, n_, s_ = rate(list(done.values()))
        print(
            f"{h_} of {n_} passed, said {s_:.0%}: "
            + ", ".join(
                f"{i} {'pass' if r['held'] else 'fail'} ({r['odds']:.0%})"
                for i, r in sorted(done.items())
            )
            + ".\n"
        )
    print(f"Can't see it (not scored): {', '.join(sorted(unseen)) or 'none'}.")


if __name__ == "__main__":
    main()
