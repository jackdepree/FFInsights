# 0168: `pcf brain`, the project's memory as a tool (2026-12-31)

Decided by: Claude (technical call, open to the CEO's veto). The CEO asked for it: "how can we make our own tool calling scripts that can help you a lot right now, that will pay off in the long run if you use it a bunch."

- **Why:** the logs hold over 2,000 long rows. Since retro 16, 345 lookups by id sent back 2.98 million characters, and 252 one-off scripts were written to edit rows.
- **What:** `src/pcf/core/brain.py`, run as `python -m pcf.cli brain <command>`.
  - Reading: `show`, `find`, `start`, `changed`.
  - Writing: `next` (reserves ids), `add`, `close`.
  - Checking: `check`, `merge`.
- **Measured:** `show` sends 25% of the characters those 345 lookups did (`projects/retro/retro17/replay.txt`). That is about 0.55 million tokens in five days. The other commands' savings aren't measured.
- **Rules built in:** no idea without odds and a home; no hunch closed without the CEO's quoted reply; the tally moves with the verdict; odds stay on closed ideas.
- **Ids:** reserved in git's shared folder (`.git/pcf-ids.json`), so all worktrees on this computer see them. A cloud session wouldn't.
- **The logs stay plain markdown.** A database was the alternative; the CEO reads these files, and git shows their history.
- **Search is by words, not meaning.** It can miss a row that says the same thing differently.
- **A test runs `check` on the real logs,** so a merge that breaks a row fails the suite.
