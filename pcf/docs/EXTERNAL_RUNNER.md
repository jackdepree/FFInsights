# External runner guide (for Cline and other outside models)

This guide is for an AI model running **outside Claude Code** (for example Cline in VS Code on a free model). Its job is to carry out **one task card at a time**, exactly as written. It does not design anything, judge anything or edit shared files. Claude Code reviews the work afterwards and logs the verdicts.

Read this whole file before every task.

## The one rule above all

**Do exactly what the card says, and nothing else. If anything is unclear, missing or failing, STOP and write `BLOCKED` in the result file with the reason.** A blocked card costs nothing. A wrong number logged as a result costs a lot.

## Where you work

- **Your branch:** before your first card, run `git switch -c cline/<batch>` from `main` (for example `cline/n3`). Commit only to that branch. **Never push, never merge, never switch to `main`.**
- **Your working folder:** `C:\Users\jacka\Documents\GitHub\FFInsights\pcf`, the main checkout only. Never `cd` into, or switch branches in, any folder under `.claude/` (those are other sessions' worktrees). Run every command from `pcf/`.
- **The cards:** `pcf/projects/retro/cards/<batch>/<card>.md`.
- **You may create or edit only:**
  - the script the card names, in `pcf/projects/retro/batches/`;
  - that script's output files, named in the card (`.txt` and `_seasons.csv` in the same folder);
  - the card's result file, `pcf/projects/retro/cards/results/<card>.md`.
- **Never touch:**
  - `old/` (read-only, always);
  - `pcf/.env` (secrets: never open, print or copy it);
  - `pcf/src/` (the package), `pcf/tests/`;
  - the shared tables: `IDEAS.md`, `HUNCHES.md`, `FINDINGS.md`, `KNOWLEDGE.md`, `CONSISTENCY.md`, `NIGHT_BATCHES.md`, `registry.yaml`, `ROADMAP.md`, any `RESULTS.md`, any decision file;
  - anything under `pcf/data/` (read through the package only; never write data files, never commit `.parquet`, `.csv` data extracts or `.pkl` files).

## The setup, every time

In a terminal, from `pcf/`:

```powershell
$env:PYTHONUTF8 = "1"; $env:MLFLOW_DISABLE_AGENT_HINT = "1"; $env:PCF_DATA_DIR = "C:\Users\jacka\Documents\GitHub\FFInsights\pcf\data"; $env:PYTHONPATH = "src"
```

- Python is `C:\Users\jacka\Documents\GitHub\FFInsights\pcf\.venv\Scripts\python.exe`.
- **A script that uses `Out(...)`** (from `n17_common` or `d10_common`) writes its own `.txt` when it calls `out.save()`. Run it plainly, as `<python> projects/retro/batches/<script>.py`, and don't pipe it: piping writes the same file twice and raises an error (batch C3).
- **Any other script:** run it as `<python> projects/retro/batches/<script>.py | Out-File -Encoding utf8 projects/retro/batches/<script>.txt`. A plain `>` in PowerShell writes UTF-16, which git treats as binary.
- Never run `pcf.exe`. Never change Windows security settings (Smart App Control).
- Don't install packages. If an import fails, STOP (`BLOCKED: missing package X`).

## The 2025 vault

**Never read the 2025 season.** Every load must pass a `seasons=` list that stops at 2024 at most. Never write the number 2025 in a script. The checker fails any script that contains it.

**Seal every script** (decision 0079). The first lines after the imports must be:

```python
from pcf.core.seal import seal
seal()
```

After `seal()`, any read that returns a row of the sealed season (a `season` column or a `game_id` from that year) stops the script with `SealedSeason`. Filter at the read, never after it: `pl.scan_parquet(path).filter(pl.col("season") <= 2024).collect()` (write the last season as a constant, e.g. `LAST = 2024`). If a read raises `SealedSeason`, fix the read; never remove `seal()`. The checker fails any batch script without it.

## How to write the script

1. Copy the pattern of `pcf/projects/retro/batches/n1_momentum.py`: a docstring with the idea, the odds and the pass rule (copied word for word from the card), then the code, then a `main()` that prints the results.
2. Use the card's named functions. Don't write your own version of a scoring function the package already has.
3. Print, for each test: the gain in percent, its 90% interval, the best of the shuffled copies (if the card asks for copies), and the gain per season. Save the per-season table as `<script>_seasons.csv`.
4. Keep it under about 200 lines. If it's growing past that, you've probably left the card: STOP and re-read it.
5. If a run takes more than 30 minutes, stop it and write `BLOCKED: too slow` with how far it got.

## The result file

Write `pcf/projects/retro/cards/results/<card>.md` with exactly these headings:

```markdown
# <card id>: result
Status: DONE | BLOCKED
Commit: <short hash of the commit before this card, from `git log -1 --format=%h`; never "Pending">
## What I ran
<the command(s), one line each>
## Numbers
<copy the printed results, unchanged>
## The pass rule, applied
<the card's pass rule, then the numbers it looks at, then PASS or FAIL. Nothing else.>
## Anything odd
<warnings, surprises, rows dropped, anything you weren't sure of. "None" if none.>
```

Don't interpret beyond the pass rule. Don't suggest new ideas. Claude Code does that at review.

## Finish every card with the checker

```powershell
<python> projects/retro/cards/check_card.py <card id>
```

- It must print `CHECK PASSED`. If it prints `CHECK FAILED`, fix only what it names, inside your allowed files, and run it again. If you can't fix it, STOP and write `BLOCKED` with the checker's output.
- Then commit, on your branch only: `git add <your files>` (name them one by one; never `git add -A`) and `git commit -m "<card id>: <DONE or BLOCKED>"`.
- Then go to the next card in the batch's `README.md` order, or stop if there is none.

## When you're done

Switch the main folder back to the branch it was on before you started (`git switch -`, or the name you noted with `git branch --show-current` before your first card). Then tell the CEO the branch name. The CEO gives it to Claude Code, which reviews each script and result, checks the numbers against the pass rules, logs the verdicts in the shared tables and merges.
