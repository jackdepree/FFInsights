# Batch C3 (two small follow-ups on receivers' depth of target): task cards for the external runner

Follow `pcf/docs/EXTERNAL_RUNNER.md`; read all of it first. Written by Claude Code (the build chat), 2026-12-12.

**Branch.** The main FFInsights folder may not be on `main`. Before the first card:
1. From `pcf/`, run `git branch --show-current` and write the name down. You switch back to it at the end.
2. Run `git status --short`. If it prints anything, STOP: `BLOCKED: the main folder has uncommitted changes`.
3. Run `git switch -c cline/c3 main`. This makes your branch from `main`.

Do the cards in this order, one at a time:

1. `I736.md`: do receivers move to teams that already throw deep? This is the easier card.
2. `I690.md`: a rookie receiver's early-season depth, pulled toward a combine-based guess.

Each card starts from a copy of a script already on `main` and changes only what the card says.

## What this batch is for

**The goal.** Both ideas test one fact we rely on: a wide receiver's **depth of target** (average air yards per target, `adot`) belongs to the player.
- N18 found that it travels when he changes teams (F640: movers keep 82% of stayers' repeat).
- D10 found that a rookie's combine height, weight and forty predict it (F655).
- I736 attacks the first finding. I690 tries to use the second one in season.

**Why a weak model can do it.** Each card copies a short script that already runs on `main` and adds one step. The numbers it must reproduce first are written in the card, so a wrong copy shows up before any new number is read.

## Assumptions

- The data under `C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data` is the same as when N18 and D10 ran. The reproduce checks in each card test this.
- `pcf/.venv` has every package the scripts need: `polars`, `numpy`, and the `pcf` package via `PYTHONPATH=src`. Install nothing.
- Seasons run to 2024 only. The scripts on `main` already stop at 2024 (`LAST = 2024`).

## Limitations

- **Discovery only:** these cards produce numbers and PASS/FAIL against rules written before the run. They don't change any model, table or forecast.
- **Shared tables are off limits:** you don't log results in `IDEAS.md` or `FINDINGS.md`; Claude Code does that at review.
- **No new design:** if a step seems wrong or impossible, STOP and write BLOCKED. Don't redesign the test.

## Block conditions (for every card)

Write `Status: BLOCKED` with the reason and stop that card, in any of these cases. Then go to the next card.

- **A reproduce check doesn't match** the number in the card.
- **An import fails,** or a file the card names doesn't exist.
- **A run takes more than 30 minutes.**
- **`check_card.py` keeps failing** and you can't fix it inside your allowed files.
- **A step would need you to:**
  - edit a file outside `projects/retro/batches/` and `projects/retro/cards/results/`;
  - read the 2025 season;
  - write the number 2025 or the word "vault" in a script.

## Success (for the batch)

For each card:
- a committed script, its `.txt` output and its `_seasons.csv`;
- a result file with `Status: DONE`;
- `CHECK PASSED` from `check_card.py`.

A card that FAILs its pass rule is still a success: a failed idea is a closed path. Only a BLOCKED card is unfinished.

When both cards are done or blocked, switch back to the branch you wrote down, and tell the CEO: "Batch C3 is on branch `cline/c3`."

**Never read a folder or file whose name contains `vault`, and never load the 2025 season.** Data: `C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data` (read only).
