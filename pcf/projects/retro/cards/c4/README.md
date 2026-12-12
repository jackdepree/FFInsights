# Batch C4 (two of retro 11's dreams: sacks and the line, and coaches and the codes): task cards for the external runner

Follow `pcf/docs/EXTERNAL_RUNNER.md`; read all of it first. Written by Claude Code (the build chat), 2026-12-12.

**Branch.** The main FFInsights folder may not be on `main`. Before the first card:
1. From `pcf/`, run `git branch --show-current` and write the name down. You switch back to it at the end.
2. Run `git status --short`. If it prints anything, STOP: `BLOCKED: the main folder has uncommitted changes`.
3. Run `git switch -c cline/c4 main`.

Do the cards in this order, one at a time:

1. `I734.md`: a QB's scramble rate plus his new line's rating, for next season's sacks.
2. `I731.md`: does the team's part of the v2 codes follow a coordinator who moves?

**Running a script:** run it plainly, as `<python> projects/retro/batches/<script>.py`. The script's `Out(...).save()` writes the `.txt` itself. Don't also pipe it to `Out-File`: in batch C3 that wrote to the same file twice and raised an error.

## What this batch is for

**The goal.** Both cards are retro 11's dreams (batch D11) that join two levels:
- **I734:** a QB's own habit and his line's rating.
- **I731:** the team's part of the player codes and the coordinator.

Each gives one number and a PASS or FAIL against a rule written before the run.

**Why a weak model can do it.** Each card reuses tested helpers (`d10_common.py`, `owners.py`, `n10b_i410.py`) and saved files. Each starts with counts it must reproduce. Claude checked those counts on 2026-12-12, before any result was read.

## Assumptions

- The data under `C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data` is the same as on 2026-12-12. The reproduce checks test this.
- `pcf/.venv` has every package. Install nothing.
- Seasons run to 2024 only. **Line-play's between-seasons file holds later rows**, so card I734 shows the one safe way to read it.

## Limitations

- **Small samples:** 159 QB pairs, and 44 coordinator movers. A FAIL here is often "too few to tell", and that is a fine answer.
- **Discovery only:** nothing ships. Shared tables are Claude Code's to edit.

## Block conditions (for every card)

Write `Status: BLOCKED` with the reason, stop that card, and go to the next one, in any of these cases:
- **A reproduce count differs** from the card's.
- **An import fails,** or a named file doesn't exist.
- **A run passes 30 minutes.**
- **`check_card.py` keeps failing.**
- **A step would need you to** edit outside `projects/retro/batches/` and `projects/retro/cards/results/`, read the 2025 season, or write 2025 or "vault" in a script.

## Success (for the batch)

For each card: a committed script, its `.txt` and `_seasons.csv`, a result file with `Status: DONE`, and `CHECK PASSED`. A FAIL is a success; only BLOCKED is unfinished.

When both cards are done or blocked, switch back to the branch you wrote down, and tell the CEO: "Batch C4 is on branch `cline/c4`."

**Never read a folder or file whose name contains `vault`, and never load the 2025 season.** Data: `C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data` (read only).
