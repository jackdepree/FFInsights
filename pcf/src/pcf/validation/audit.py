# ruff: noqa: E501
"""The autopilot's audit log (`projects/autopilot/AUDIT_PLAN.md`): what the kit records about each
card run, the linked lines added later, and the report.

    python -m pcf.validation.audit [--out AUDIT.md]
    python -m pcf.validation.audit step_in  --id ID --kind judgment --why "one line"
    python -m pcf.validation.audit followup --id ID --kind rebuild --result matched [--why "..."]
    python -m pcf.validation.audit earlier_use --family F --seasons 2021 2022 --ref F1171

`results.jsonl` holds one line a card run; `events.jsonl`, beside it, holds everything said later.
Neither is ever rewritten. No personal details, file contents or secrets go in either."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import subprocess
import sys
import time
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = 2
KIT_VERSION = "2"
OPENED = ("pass", "fail", "unclear")
# what a v2 line must hold; the report marks what a line lacks
NEEDS = ("v", "code", "card_sha", "card_commit", "inputs", "seasons", "seeds", "stage", "stage_seconds", "idea", "tries_before")  # fmt: skip
STEP_KINDS = ("hand_edit", "new_builder", "judgment", "surprise")
FOLLOW_KINDS = ("rebuild", "review", "shipped", "reversed")


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def read_log(log: Path) -> list[dict]:
    if not log.is_file():
        return []
    return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()]


def append_line(log: Path, row: dict) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    lock = log.with_suffix(".lock")  # two cards ending together lost a row on Windows
    for _ in range(600):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            time.sleep(0.05)
    else:
        raise RuntimeError(f"{lock} is held; delete it if no card is running")
    try:
        with log.open("a", encoding="utf-8", newline="") as f:
            f.write(json.dumps(row) + "\n")
    finally:
        lock.unlink()


def events_path(log: Path) -> Path:
    return log.with_name("events.jsonl")


def event(log: Path, type_: str, /, **fields) -> dict:
    row = {"v": SCHEMA, "time": now(), "type": type_, **fields}
    append_line(events_path(log), row)
    return row


# ---- what ran


def text_sha(path: Path) -> str:
    """Of a text file, line endings aside."""
    return hashlib.sha1(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


def file_sha(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()[:12]


def _git(where: Path, *args: str) -> str | None:
    try:
        r = subprocess.run(
            ["git", "-C", str(where), *args], capture_output=True, text=True, timeout=60
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def code_state() -> dict:
    """The commit of the checkout this code runs from, whether its code tree differs from it (the
    log and reports aside), and a hash of the kit's own files."""
    here = Path(__file__).resolve().parent
    files = [here / f for f in ("kit.py", "on_off.py", "audit.py")]
    kit = hashlib.sha1("".join(text_sha(f) for f in files if f.is_file()).encode()).hexdigest()[:12]
    commit = _git(here, "rev-parse", "HEAD")
    top = _git(here, "rev-parse", "--show-toplevel")
    status = (
        _git(Path(top), "status", "--porcelain", "--", "pcf/src", "pcf/projects/autopilot/*.py")
        if top
        else None
    )
    return {
        "commit": commit,
        "dirty": None if status is None else bool(status),
        "kit_sha": kit,
        "kit_version": KIT_VERSION,
    }


def card_commit(path: Path) -> dict:
    """The commit that holds the card as it stands. `clean` is false for an uncommitted or edited file."""
    path = path.resolve()
    if _git(path.parent, "ls-files", "--error-unmatch", path.name) is None:
        return {"commit": None, "at": None, "clean": False}
    last = _git(path.parent, "log", "-1", "--format=%H %cI", "--", path.name)
    clean = _git(path.parent, "status", "--porcelain", "--", path.name) == ""
    commit, at = last.split(" ") if last else (None, None)
    return {"commit": commit, "at": at, "clean": clean}


def later_commits(path: Path, since: str) -> list[str]:
    """Commits touching the card after the one it ran from."""
    out = _git(path.parent, "log", "--format=%H", f"{since}..HEAD", "--", path.name)
    return out.split() if out else []


def family_of(key: dict | None, named: str | None = None) -> str | None:
    """Cards that score the same target share a family, so tries can be counted across tables."""
    if named:
        return named
    if not key:
        return None
    target = str(key.get("target", [""])[0])
    if any(x in target for x in ("war-units", "war-out", "matchup", "outputs/war/")):
        return "war-weekly"
    return f"{target}:{key.get('outcome')}"


def tries_before(past: list[dict], events: list[dict], family: str, seasons: Sequence[int]) -> dict:
    """Answers opened earlier on this family with any season in common: in the log, and by hand."""
    seen, got = set(seasons), 0
    for r in past:
        if r.get("verdict") in OPENED and r.get("gate", True) and "key" in r:
            old = r.get("seasons") or [int(s) for s in r.get("by_season", {})]
            fam = r.get("family") or family_of(r["key"])
            got += fam == family and bool(seen & set(old))
    outside = sum(
        1
        for e in events
        if e["type"] == "earlier_use"
        and e.get("family") == family
        and seen & set(e.get("seasons", []))
    )
    return {"family": family, "in_log": got, "outside_log": outside}


# ---- the report


def _card_files(home: Path) -> dict[str, Path]:
    return {p.name: p for p in sorted((home / "cards").rglob("*.yaml"))}


def check(
    rows: list[dict], events: list[dict], home: Path, data: Path | None = None
) -> list[tuple[str, str]]:
    """(card id, broken rule) for every v2 line."""
    files, flags, seen = _card_files(home), [], set()
    followed = {
        e.get("id") for e in events if e["type"] == "followup" and e.get("kind") == "rebuild"
    }
    for r in rows:
        i = r.get("id", "?")
        if r.get("v", 1) < 2:
            seen.add(i)
            continue
        miss = [k for k in NEEDS if k not in r and r.get("verdict") != "refused"]
        if miss:
            flags.append((i, f"missing fields: {', '.join(miss)}"))
        if (r.get("code") or {}).get("dirty"):
            flags.append((i, "ran with uncommitted code"))
        cc = r.get("card_commit") or {}
        if not cc.get("clean"):
            flags.append(
                (i, "the card was not committed, or differed from its commit, when it ran")
            )
        elif cc.get("at") and datetime.fromisoformat(cc["at"]) > datetime.fromisoformat(r["time"]):
            flags.append((i, "the card's commit is later than its run"))
        path = files.get(r.get("card", ""))
        path = Path(r["card_path"]) if not path and r.get("card_path") else path
        if path and path.is_file() and r.get("card_sha"):
            if text_sha(path) != r["card_sha"]:
                flags.append(
                    (i, "card changed after it ran (its file differs from what was scored)")
                )
            elif cc.get("commit") and later_commits(path, cc["commit"]):
                flags.append((i, "card changed after it ran (committed again since)"))
        if i in seen and r.get("verdict") != "refused" and not r.get("why_rerun"):
            flags.append((i, "rerun with no reason given"))
        at = (r.get("see") or {}).get("truth_at")
        if at is not None and at > 1.5:
            flags.append(
                (
                    i,
                    f"the planted size needs the truth {at:.1f} times as far as the new forecast goes: the visibility check flatters this card",
                )
            )
        if (
            r.get("verdict") in OPENED
            and r.get("gate")
            and not r.get("exam")
            and r.get("power") is None
        ):
            flags.append((i, "answer opened with no visibility check"))
        if max(r.get("seasons") or [0]) > 2024:
            flags.append((i, "read a closed season"))
        if data:
            for x in r.get("inputs", []):
                f = data / x["path"]
                if f.is_file() and file_sha(f) != x["sha"]:
                    flags.append((i, f"input changed since the run: {x['path']}"))
        if r.get("verdict") == "pass" and i not in followed:
            flags.append((i, "passed, with no rebuild recorded yet"))
        seen.add(i)
    return flags


def _old_commit_times(rows: list[dict], home: Path) -> tuple[int, int, int]:
    """For lines before v2: was the card file committed before the run? (yes, no, can't tell)."""
    files, first = _card_files(home), {}
    yes = no = unknown = 0
    for r in rows:
        p = files.get(r.get("card", ""))
        if r.get("v", 1) >= 2 or r.get("verdict") not in OPENED:
            continue
        if p and p not in first:
            out = _git(p.parent, "log", "--follow", "--format=%cI", "--", p.name)
            first[p] = datetime.fromisoformat(out.splitlines()[-1]) if out else None
        at = first.get(p)
        if at is None:
            unknown += 1
        elif at <= datetime.fromisoformat(r["time"]):
            yes += 1
        else:
            no += 1
    return yes, no, unknown


def report(log: Path, data: Path | None = None) -> str:
    home = log.parent
    rows, events = read_log(log), read_log(events_path(log))
    new = [r for r in rows if r.get("v", 1) >= 2]
    old = [r for r in rows if r.get("v", 1) < 2]
    out = [
        "# The autopilot's audit report",
        "",
        f"Printed by `python -m pcf.validation.audit` on {now()[:10]}. {len(rows)} run lines ({len(old)} from before the audit log, {len(new)} with it), {len(events)} event lines.",
        "",
    ]

    out += ["## Broken rules and gaps (lines with the audit log)", ""]
    flags = check(rows, events, home, data)
    out += [f"- **{i}**: {why}" for i, why in flags] or ["- None."]

    out += ["", "## Old lines: what they lack", ""]
    lack = collections.Counter(k for r in old for k in NEEDS if k not in r)
    out.append(
        "- " + (", ".join(f"`{k}` on {n}" for k, n in sorted(lack.items())) or "nothing") + "."
    )
    yes, no, unk = _old_commit_times(rows, home)
    out.append(
        f"- Rules set first, recovered from git for old opened answers: card committed before the run {yes}, only after {no}, can't tell {unk}. A later commit doesn't show the card was changed; it can't show it wasn't."
    )
    out.append(
        f"- Old lines that are random-men or noise runs with the check off: {sum(not r.get('gate', True) for r in old)}."
    )

    out += [
        "",
        "## Where cards stop",
        "",
        "| Verdict | Old lines | New lines | Seconds (all) |",
        "|---|---|---|---|",
    ]
    for v in ("pass", "fail", "unclear", "cannot_see", "closed", "refused"):
        o, n = (
            [r for r in old if r.get("verdict") == v and r.get("gate", True)],
            [r for r in new if r.get("verdict") == v],
        )
        if o or n:
            out.append(
                f"| {v} | {len(o)} | {len(n)} | {sum(r.get('seconds', 0) for r in o + n):.0f} |"
            )
    whys = collections.Counter(r.get("why", "") for r in rows if r.get("verdict") == "refused")
    if whys:
        out += ["", "Refusals: " + "; ".join(f"{w} ({n})" for w, n in whys.most_common()) + "."]
    stage = collections.Counter()
    for r in new:
        stage.update(r.get("stage_seconds") or {})
    if stage:
        out += [
            "",
            "Seconds by stage (new lines): "
            + ", ".join(f"{k} {v:.0f}" for k, v in stage.items())
            + ".",
        ]

    out += [
        "",
        "## Seeing the effect: expected against measured",
        "",
        "| Card | Expected | Measured | Verdict |",
        "|---|---|---|---|",
    ]
    for r in new:
        if r.get("power") is not None:
            e = r.get("see_expected")
            out.append(
                f"| {r['id']} | {'not written' if e is None else f'{e:.0%}'} | {r['power']:.0%} | {r['verdict']} |"
            )

    out += [
        "",
        "## How many tries (new lines)",
        "",
        "| Card | Family | Opened before, in the log | Outside it (a floor) |",
        "|---|---|---|---|",
    ]
    for r in new:
        t = r.get("tries_before")
        if t and r.get("verdict") in OPENED:
            outside = max(
                t["outside_log"],
                tries_before([], events, t["family"], r.get("seasons") or [])["outside_log"],
            )
            out.append(f"| {r['id']} | {t['family']} | {t['in_log']} | {outside} |")

    out += [
        "",
        "## Odds against results",
        "",
        "| Card | Kind | From | Odds | Middle | Result (90%) | Verdict |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in new:
        if r.get("verdict") in OPENED or r.get("verdict") == "cannot_see":
            d = r.get("idea") or {}
            got = (
                f"{100 * r['gain']:+.2f}% ({100 * r['lo']:+.2f} to {100 * r['hi']:+.2f})"
                if "gain" in r
                else "not opened"
            )
            mid = d.get("middle")
            out.append(
                f"| {r['id']} | {d.get('kind') or '?'} | {d.get('origin') or '?'} | {d.get('claude', 0):.0%} | {'' if mid is None else f'{100 * mid:+.2f}%'} | {got} | {r['verdict']} |"
            )
    old_done = [
        r
        for r in old
        if r.get("verdict") in ("pass", "fail")
        and r.get("gate", True)
        and "claude" in r
        and not r["id"].startswith(("KIT-F", "KIT-R", "KIT-N"))
    ]
    if old_done:
        last = {r["id"]: r for r in old_done}
        out += [
            "",
            f"Old lines (last run of each real card): {sum(r['verdict'] == 'pass' for r in last.values())} of {len(last)} passed, odds averaged {sum(r['claude'] for r in last.values()) / len(last):.0%}. Kind and source were not recorded.",
        ]

    out += ["", "## What a person or Claude stepped in for", ""]
    steps = [e for e in events if e["type"] == "step_in"]
    out += [
        f"- {', '.join(f'{k} {n}' for k, n in collections.Counter(e['kind'] for e in steps).items()) or 'Nothing logged'}."
    ]
    out += [f"  - {e.get('id', '')} ({e['kind']}): {e['why']}" for e in steps]

    out += ["", "## What happened next", ""]
    follow = [e for e in events if e["type"] == "followup"]
    out += [
        f"- {e.get('id')} {e['kind']}: {e['result']}" + (f" ({e['why']})" if e.get("why") else "")
        for e in follow
    ] or ["- Nothing recorded yet."]
    sees = [e for e in events if e["type"] == "see"]
    if sees:
        out += ["", "## Visibility checks before a card", ""]
        out += [
            f"- {e.get('id') or e.get('table')}: size {100 * e['effect']:.2f}% found {e['power']:.0%} of the time ({e['rows']:,} rows, seasons {e['seasons'][0]}-{e['seasons'][-1]})."
            for e in sees
        ]

    out += [
        "",
        "## Not measured",
        "",
        "- Tokens and session cost: nothing the kit can call measures them per card. Left empty.",
        "- Steps nobody logged, and looks at an answer made outside the kit.",
    ]
    return "\n".join(out) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    home = Path(__file__).resolve().parents[3] / "projects" / "autopilot"
    a = argparse.ArgumentParser(description="The autopilot's audit log.")
    a.add_argument(
        "what",
        nargs="?",
        default="report",
        choices=["report", "step_in", "followup", "earlier_use"],
    )
    a.add_argument("--log", type=Path, default=home / "results.jsonl")
    a.add_argument("--out", type=Path, default=home / "AUDIT.md")
    for f in ("id", "kind", "why", "result", "family", "ref"):
        a.add_argument(f"--{f}")
    a.add_argument("--seasons", type=int, nargs="+")
    x = a.parse_args(argv)
    if x.what == "report":
        data = os.environ.get("PCF_DATA_DIR")
        x.out.write_text(
            report(x.log, Path(data) if data else None), encoding="utf-8", newline="\n"
        )
        print(f"wrote {x.out}")
    elif x.what == "step_in":
        if x.kind not in STEP_KINDS or not x.why:
            a.error(f"step_in needs --kind of {STEP_KINDS} and --why")
        event(x.log, "step_in", id=x.id, kind=x.kind, why=x.why)
    elif x.what == "followup":
        if x.kind not in FOLLOW_KINDS or not x.result or not x.id:
            a.error(f"followup needs --id, --kind of {FOLLOW_KINDS} and --result")
        last = [r for r in read_log(x.log) if r.get("id") == x.id]
        if not last:
            a.error(f"no run of {x.id} in the log")
        event(
            x.log,
            "followup",
            id=x.id,
            kind=x.kind,
            result=x.result,
            why=x.why,
            hash=last[-1]["hash"],
            run_time=last[-1]["time"],
        )
    else:
        if not (x.family and x.seasons and x.ref):
            a.error("earlier_use needs --family, --seasons and --ref")
        event(x.log, "earlier_use", family=x.family, seasons=x.seasons, ref=x.ref)
    return 0


if __name__ == "__main__":
    sys.exit(main())
