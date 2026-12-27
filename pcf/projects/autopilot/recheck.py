# ruff: noqa: E501
"""Rerun settled VOE and WAR numbers whose code and saved inputs still exist, and flag any that no
longer match the findings table. Code only, about 5 minutes, 4 scripts at a time. It changes no
verdict and no finding.

    PCF_DATA_DIR=<data> PYTHONPATH=src python -X utf8 projects/autopilot/recheck.py

The old scripts write beside themselves, so they run from a copy of projects/ in a temporary folder.
Writes RECHECK.md. A number matches when it is within half a unit of the ledger's last digit."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
PCF = HERE.parents[1]
DATA = Path(os.environ["PCF_DATA_DIR"])
WAR = DATA / "outputs/war"

RUNS = {
    "seat": [
        "war/qb_seat/check.py",
        str(DATA),
        str(WAR / "2322a292573149e093044bb225794c3f"),
        str(WAR / "5d09b4c8172542b59b8edde1d1ac6235"),
    ],
    "mixture": ["player-or-team/mixture.py"],
    "receivers": ["player-or-team/receivers.py", "player"],
    "rec_team": ["player-or-team/receivers.py", "team"],
    "rec_war": ["player-or-team/receivers.py", "war"],
    "war_gate": ["player-or-team/ideas_rebuild.py", "war"],
    "run_voe": ["player-or-team/ideas_rebuild.py", "voe"],
    "run_count": ["player-or-team/run_defense_rebuild.py", "count"],
    "run_gate": ["player-or-team/run_defense_rebuild.py", "gate"],
    "qbruns": ["player-or-team/qb_runs_check.py"],
    "i591": ["retro/batches/n24_g1_i591.py"],
    "i510": ["retro/batches/n25_i510a.py"],
    "i613": ["retro/batches/n24_g4_i613.py"],
    "d9_601": ["retro/batches/d9_i601.py"],
    "d9_610": ["retro/batches/d9_i610.py"],
    "coverage": ["retro/batches/n17_coverage.py"],
    "n17_voe": ["retro/batches/n17_voe.py"],
}

# finding, run, what the number is, (text on the line, which hit), the ledger's numbers in order
CHECKS = [
    (
        "F1174",
        "seat",
        "quarterback expert in the seat, offense, expected starter",
        ("PART 1 offense", 0),
        ["+1.18", "+0.79", "+1.58"],
    ),
    ("F1174", "seat", "the same with the listed starter", ("listed starter: +", 0), ["+1.60"]),
    (
        "F1175",
        "seat",
        "expected starter is the listed one, % of team-games",
        ("expected starter is", 0),
        ["93.2", "4,222"],
    ),
    (
        "F1176",
        "seat",
        "WAR on the corrected VOE, both sides",
        ("PART 2", 0),
        ["-0.005", "-0.009", "-0.001"],
    ),
    (
        "F1177",
        "seat",
        "qb-talent's next season against WAR's own",
        ("PART 3", 0),
        ["-2.0", "-6.5", "+2.2", "213"],
    ),
    (
        "F1171",
        "mixture",
        "quarterback expert, offense (decides)",
        ("beside everything shipped (decides)", 0),
        ["+1.56", "+1.08", "+2.03"],
    ),
    ("F1171", "mixture", "backup starts", ("a backup starts", 0), ["+4.20"]),
    ("F1171", "mixture", "usual starter", ("the usual starter", 0), ["+0.91"]),
    (
        "F1172",
        "mixture",
        "two line experts, both sides",
        ("both sides (decides)", 0),
        ["+0.16", "-0.15", "+0.46"],
    ),
    (
        "F1172",
        "mixture",
        "two line experts, offense",
        ("  offense: +0.16", 0),
        ["+0.16", "+0.01", "+0.32"],
    ),
    (
        "F1170",
        "mixture",
        "weights that bend with what we know of the lineup",
        ("weights that bend with the clues", 0),
        ["+0.04", "-0.16", "+0.23"],
    ),
    (
        "F1135",
        "receivers",
        "next season's points a target without interceptions",
        ("DECIDES points a target", 0),
        ["+0.70", "-0.33", "+1.79"],
    ),
    (
        "F1135",
        "rec_team",
        "VOE's offense test, new over shipped",
        ("2019-2024 new", 0),
        ["-0.19", "-2.85", "+2.45"],
    ),
    (
        "F1135",
        "rec_war",
        "WAR's weekly error",
        ("new weekly error removed", 0),
        ["+0.05", "-0.01", "+0.12"],
    ),
    (
        "F729",
        "war_gate",
        "gate WAR beyond VOE",
        ("published gate WAR beyond VOE", 0),
        ["+0.069", "+0.049", "+0.087"],
    ),
    (
        "F1129",
        "run_voe",
        "VOE's defense test, runs only",
        ("2019-2024 runs only", 0),
        ["+4.56", "+1.15", "+7.96"],
    ),
    ("F1129", "run_voe", "VOE's defense test, as published", ("2019-2024 published", 0), ["+6.14"]),
    (
        "F1134",
        "run_count",
        "defense test, snaps counted right",
        ("defense test, counted right, published", 0),
        ["+6.21"],
    ),
    (
        "F1134",
        "run_count",
        "offense test, snaps counted right",
        ("offense test, counted right", 0),
        ["+11.94"],
    ),
    (
        "F1133",
        "run_gate",
        "WAR's weekly error with the run-only plus-minus",
        ("chosen weekly squared error removed", 0),
        ["-0.03"],
    ),
    (
        "F1139",
        "qbruns",
        "next season's points a play with runs (separate rebuild)",
        ("separate rebuild", 0),
        ["+1.13"],
    ),
    (
        "F886",
        "i591",
        "job value beside shrunk pooled EPA, pooled",
        ("  pooled: -0.00", 0),
        ["-0.00", "-0.85", "+0.91"],
    ),
    (
        "F901",
        "i510",
        "lineman-absence column, fixed slope",
        ("with the term", 0),
        ["+4.08", "+1.28", "+6.68"],
    ),
    (
        "F906",
        "i613",
        "ranges from earlier misses, % held",
        ("by job and tercile of chances (the verdict): pooled", 0),
        ["78.2"],
    ),
    (
        "F631",
        "d9_601",
        "replacements' value beside Elo, the margin",
        ("PASS RULE: replacement value beside Elo", 0),
        ["-1.56"],
    ),
    (
        "F638",
        "d9_610",
        "VOE job sums beside crude, next game's yards",
        ("VOE job sums   beside crude", 0),
        ["+0.534"],
    ),
    (
        "F591",
        "coverage",
        "targets over expected repeat; movers keep (% kept)",
        ("targets over expected: repeats", 0),
        ["0.80", "96"],
    ),
    (
        "F441",
        "n17_voe",
        "pass rush values repeat; movers keep %",
        ("rush over position group: repeat", 0),
        ["0.72", "94"],
    ),
    (
        "F592",
        "n17_voe",
        "VOE's 80% ranges hold the player's next rate, %",
        ("pooled over the five shipped jobs", 0),
        ["69"],
    ),
]

CODE = "VOE's code changed after the finding (66653948 and 5886c22e: run defense on run plays only, snaps counted by game and play), so this rerun can't rebuild the old arm"
REBUILD = "the ledger quotes the first run; this is a separate rebuild, and only the resampled interval or the second decimal differs"
WHY = {
    "F1129": CODE,
    "F1134": CODE,
    "F592": CODE + " (likely cause, not isolated)",
    "F906": "VOE's code changed after the finding (likely cause, not isolated)",
    "F1174": REBUILD,
    "F1177": REBUILD,
    "F1139": REBUILD,
    "F1135": "the interval moves from run to run of the same code (its resampling isn't pinned). The offense test reads VOE's shipped sums, which likely moved with the run-defense fix",
    "F901": "the same code change moved the shipped sums it is added to (offense +11.85% to +11.94%)",
    "F591": "movers kept 97% today against 96%; not traced",
}

NOT_RERUN = [
    (
        "F731, F738-F742, F744",
        "come out of a full WAR build; no script reruns one of them alone, and WAR's code is being changed in another session",
    ),
    ("F730, F740, F741", "the same: WAR's build report"),
    (
        "F35, F46-F48",
        "VOE's exploration looks: they cache fitted models and fit nets, too slow for this pass",
    ),
    ("F440-F455", "VOE's build report: needs a full VOE build"),
    (
        "F940",
        "n25_i613.py compares against a rebuilt history passed as an argument; that file wasn't kept",
    ),
    ("F942", "same column as F901, which is rerun"),
    ("F1128", "ideas_rebuild.py links needs the first session's scratch folder"),
    (
        "F1132, F1133 (player level)",
        "need the run-credit session's intermediate files; only the weekly gate is rerun",
    ),
    ("F585-F588", "team-strength's exploration: not tried in this pass"),
]


def run(tree: Path, name: str) -> tuple[str, int, str]:
    script, *args = RUNS[name]
    env = os.environ | {
        "PYTHONPATH": str(PCF / "src"),
        "SCRATCH": str(tree),
        "MLFLOW_TRACKING_URI": (tree / "mlruns").as_uri(),
    }
    try:
        p = subprocess.run(
            [sys.executable, "-X", "utf8", str(tree / "projects" / script), *args],
            env=env,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=600,
            cwd=PCF,
        )
    except subprocess.TimeoutExpired:
        return name, 1, "took over 10 minutes"
    return name, p.returncode, p.stdout if p.returncode == 0 else p.stderr


def numbers(line: str) -> list[float]:
    return [float(x.replace(",", "")) for x in re.findall(r"[-+]?\d+(?:,\d{3})*(?:\.\d+)?", line)]


def compare(out: str, anchor: tuple[str, int], want: list[str]) -> tuple[str, str]:
    """('matches' | 'interval moved' | 'DIFFERS' | 'no line', the line)."""
    lines = [x for x in out.splitlines() if anchor[0] in x]
    if not lines:
        return "no line", ""
    line = lines[anchor[1]].split("(N24:")[0].strip()  # N24's line quotes the old number too
    got = numbers(line[line.find(anchor[0].strip()) :])
    found = []
    for w in want:
        digits = len(w.split(".")[1]) if "." in w else 0
        value = float(w.replace(",", ""))
        found.append(any(abs(g - value) <= 0.5 * 10**-digits + 1e-9 for g in got))
    status = "matches" if all(found) else "interval moved" if found[0] else "DIFFERS"
    return status, line


def cell(text: str) -> str:
    return text.replace("|", "\\|")[:150]


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        shutil.copytree(
            PCF / "projects", tree / "projects", ignore=shutil.ignore_patterns("__pycache__")
        )
        with ThreadPoolExecutor(4) as pool:
            outs = {
                name: (code, text) for name, code, text in pool.map(lambda n: run(tree, n), RUNS)
            }
    rows = []
    for finding, name, what, anchor, want in CHECKS:
        code, text = outs[name]
        status, line = (
            compare(text, anchor, want)
            if code == 0
            else ("script failed", text.strip().splitlines()[-1] if text.strip() else "")
        )
        rows.append((finding, what, status, " / ".join(want), line, RUNS[name][0]))
    bad = [r for r in rows if r[2] != "matches"]
    ids = {r[0] for r in rows}
    out = [
        f"# Recheck of old VOE and WAR findings ({date.today()})",
        "",
        f"{len(rows)} numbers in {len(ids)} findings rerun from the saved code and inputs: **{len(rows) - len(bad)} match, {len(bad)} don't** (in {len({r[0] for r in bad})} findings). Flags only; no verdict or finding is changed.",
        "",
        "A rerun reads today's saved inputs, so a flag can mean the input moved (a newer VOE version) as much as the number being wrong.",
        "",
        "## Flagged",
        "",
        "| Finding | Number | Ledger | Today's line | Script | Why, as far as known |",
        "|---|---|---|---|---|---|",
    ]
    out += [
        f"| {f} | {w} ({s}) | {e} | `{cell(line)}` | `{sc}` | {WHY.get(f, 'not traced')} |"
        for f, w, s, e, line, sc in bad
    ]
    out += ["", "## Matched", "", "| Finding | Number | Ledger |", "|---|---|---|"]
    out += [f"| {f} | {w} | {e} |" for f, w, s, e, _, _ in rows if s == "matches"]
    out += ["", "## Not rerun", "", "| Findings | Why |", "|---|---|"]
    out += [f"| {a} | {b} |" for a, b in NOT_RERUN]
    (HERE / "RECHECK.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(out[2])
    for f, w, s, e, line, _ in bad:
        print(f"{f} [{s}] {w}: ledger {e} | {line[:160]}")


if __name__ == "__main__":
    main()
