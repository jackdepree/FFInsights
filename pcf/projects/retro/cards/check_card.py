"""Checker for external-runner task cards (see pcf/docs/EXTERNAL_RUNNER.md).

Run from pcf/:  <python> projects/retro/cards/check_card.py <card id>
Prints CHECK PASSED or CHECK FAILED with reasons. Exit code 0 or 1.

It checks, against `main`:
- every changed or new file is inside the allowed places (the batch scripts and outputs,
  the card's result file);
- no data files (.parquet, .pkl, .feather, .npy, .npz, .db) and nothing under data/;
- nothing in old/, src/, tests/, .env or the shared tables changed;
- no script in the change mentions 2025 (the vault);
- every batch script calls `seal()` from `pcf.core.seal` (decision 0079), so a read of the
  sealed season raises at run time;
- the card's result file exists with a Status line;
- the card's script (if it exists) compiles.
"""

from __future__ import annotations

import py_compile
import re
import subprocess
import sys
from pathlib import Path

PCF = Path(__file__).resolve().parents[3]
REPO = PCF.parent
ALLOWED = (
    "pcf/projects/retro/batches/",
    "pcf/projects/retro/cards/results/",
)
FORBIDDEN_EXT = (".parquet", ".pkl", ".feather", ".npy", ".npz", ".db", ".sqlite")
SHARED = ("IDEAS.md", "HUNCHES.md", "FINDINGS.md", "KNOWLEDGE.md", "CONSISTENCY.md",
          "NIGHT_BATCHES.md", "registry.yaml", "ROADMAP.md", "RESULTS.md")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=False).stdout


def changed_files(base: str) -> list[str]:
    committed = git("diff", "--name-only", f"{base}...HEAD").split()
    working = git("diff", "--name-only", "HEAD").split()
    untracked = git("ls-files", "--others", "--exclude-standard").split()
    return sorted(set(committed + working + untracked))


def main() -> int:
    args = sys.argv[1:]
    base = "main"
    if "--base" in args:  # for testing the checker itself
        i = args.index("--base")
        base = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        print("usage: check_card.py <card id> [--base <ref>]")
        return 1
    card = args[0]
    problems: list[str] = []
    branch = git("branch", "--show-current").strip()
    if branch in ("main", "master") or not branch:
        problems.append(f"you are on '{branch or 'no branch'}': work on your own cline/ branch")
    files = changed_files(base)
    for f in files:
        name = f.rsplit("/", 1)[-1]
        if not f.startswith(ALLOWED):
            problems.append(f"not allowed to change: {f}")
        if f.lower().endswith(FORBIDDEN_EXT) or "/data/" in f or name == ".env":
            problems.append(f"data or secret file in the change: {f}")
        if name in SHARED:
            problems.append(f"shared table changed: {f}")
        if f.startswith("old/"):
            problems.append(f"old/ is read-only: {f}")
        if f.endswith(".py") and (REPO / f).exists():
            text = (REPO / f).read_text(encoding="utf-8", errors="replace")
            # range(..., 2025) stops at 2024, so it is allowed; any other 2025 or "vault" fails
            if re.search(r"vault", text, re.I) or re.search(r"2025", re.sub(r"range\([^()]*,\s*2025\s*\)", "", text)):
                problems.append(f"{f} mentions 2025 or a vault folder (the vault stays closed)")
            sealed = re.search(r"^from pcf\.core\.seal import seal\s*$", text, re.M) and re.search(
                r"^seal\(\)", text, re.M
            )
            if f.startswith("pcf/projects/retro/batches/") and not sealed:
                problems.append(f"{f} doesn't call seal() (from pcf.core.seal import seal; seal())")
            try:
                py_compile.compile(str(REPO / f), doraise=True)
            except py_compile.PyCompileError as e:
                problems.append(f"{f} doesn't compile: {e.msg.splitlines()[0]}")
    result = PCF / "projects/retro/cards/results" / f"{card}.md"
    if not result.exists():
        problems.append(f"missing result file: {result.relative_to(REPO)}")
    elif not re.search(r"^Status: (DONE|BLOCKED)", result.read_text(encoding="utf-8"), re.M):
        problems.append("the result file needs a line 'Status: DONE' or 'Status: BLOCKED'")
    print(f"branch: {branch}; files changed against main: {len(files)}")
    for f in files:
        print(f"  {f}")
    if problems:
        print("CHECK FAILED")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("CHECK PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
