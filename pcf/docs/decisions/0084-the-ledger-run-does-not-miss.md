# 0084: the ledger run does not miss

**Date:** 2026-12-07 · **Decided by:** Claude (technical calls for `live-experts` round 2, step 1; for the CEO's veto) · **Applies to:** `pcf ledger run`, `ops/ledger-run.ps1`

## Context
Only 5 of the last 8 Thursday and Saturday runs wrote rows, and Saturday's took 54 minutes. Reading the logs and Windows' event log on 2026-12-07:

| Run | What happened |
|---|---|
| Nov 19 | Smart App Control blocked a scikit-learn DLL while the run imported every model, so nothing ran (the CEO turned it off on 2026-12-07) |
| Nov 21 | The PC woke at 11:59 for the task and went back to sleep at 12:02. No log |
| Dec 3 | The run folder was made, then the PC went idle at 12:03. Nothing more was written |
| Nov 22 | A manual run, 9 minutes after a restart. Cause unknown |

The wrapper script also kept all of Python's output in memory until it exited, so a run that was killed or hung left an empty log. That is why the failures looked silent. The task is also set not to start on battery and to stop if the PC is unplugged.

## Calls
1. **Every model runs in its own process, with its own time limit** (3 × its trial time, at least 5 minutes). A hang can only be stopped from outside. Only the parent writes to the ledger, so the ledger's guards (write once, nothing after kickoff, nothing from the future) are unchanged.
2. **Four at a time,** and a third or fourth starts only if the memory it is expected to need is free. This PC has 16 GB, about 2 GB were free on a normal afternoon, and a participation model needs 2.3 to 3.2 GB. Two run whatever the memory says: the first trial ran four into the limit and still finished in 25 minutes.
3. **The whole set stops after 150 minutes,** so the run still closes and pushes before Task Scheduler's 3-hour limit.
4. **The run asks Windows to stay awake** (`SetThreadExecutionState`). It can't override choosing Sleep, closing a lid or an empty battery.
5. **A heartbeat is pushed when a run starts and when it ends,** whatever happens, in `pcf-data/ledger/heartbeat/<season>/`. A start with no end is a run that died. `pcf ledger score` lists every scheduled moment as ran, failed, died or missed. Test heartbeats go to `replay/test-heartbeat/`.
6. **A failed data pull no longer costs the run:** the models use the data already on disk, and the run's record says so (`pull_error`, with the last download's time as `pulled_at`).
7. **A step of the wrapper that fails doesn't stop the later ones** (no network for `git fetch` means yesterday's code, not no run), the wind bet runs even if a model failed, and output goes to the log line by line.
8. **The task may start and keep running on battery** (`register-ledger-task.ps1`). This takes effect only when that script is run again, which changes the scheduled task and needs the CEO's yes.
9. **Catch-up is the schedule's, unchanged:** the task already starts as soon as it can after a missed time (`StartWhenAvailable`), and a late run forecasts every game whose moment has passed and that hasn't kicked off. The heartbeat records how late it started. A moment with no run before the next one is listed as missed.

10. **A model that finishes with no rows is recorded** (`no_rows` in the run's record and heartbeat, and a column of the missed-runs card). It isn't a failure: on a Tuesday most models have nothing due. But the first trial's five participation models wrote nothing, because week 14's rosters weren't published, and nothing said so.

## Why not the alternatives
- **Threads with timeouts:** Python can't stop a thread, so a hung model would still hang the run.
- **Share features between a project's variants** (it would cut CPU time by more than half): it assumes variants build identical features, and couples their failures. Running models side by side meets the budget without that assumption.
- **A retry for a crashed model:** a real failure fails twice, and a retry hides it. The next scheduled run is the retry.
