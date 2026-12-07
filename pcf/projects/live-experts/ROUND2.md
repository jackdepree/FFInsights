# live-experts round 2: build report

Branch `claude/live-experts-round-2-40886c`. Brief: [BRIEF.md](BRIEF.md), "Round 2 (2026-12-07)". Nothing here runs live until it is merged and pushed.

## Step 1: the run doesn't miss

**What changed** ([decision 0084](../../docs/decisions/0084-the-ledger-run-does-not-miss.md))
- Every model runs in its own process with its own time limit (3 × its trial time, at least 5 minutes), four at a time. A crash or an overrun is logged and skipped.
- A heartbeat is pushed to `pcf-data/ledger/heartbeat/2026/` when a run starts and when it ends. `pcf ledger score` now lists every scheduled run as ran, nothing due, models failed, failed, died or missed.
- The run asks Windows to stay awake. A failed data pull runs on the data on disk. A failed wrapper step no longer stops the later ones, and the log is written line by line.
- A model that finishes with no rows is recorded.

**Why runs were lost** (from the logs and Windows' event log): Smart App Control once (Nov 19), the PC going back to sleep twice (Nov 21, Dec 3), and one unknown (Nov 22). The empty logs came from the wrapper holding all output until Python exited.

**Tests**

| Test | Result |
|---|---|
| Nothing missed silently | **Pass.** A planted crash (`elo/margin`) and a planted hang (`elo/total`) on the real runner: the run finished in 5.1 minutes, wrote the other three models, logged both reasons and pushed the heartbeat. Also in `tests/validation/test_runner.py` |
| Within the budget (step 1's models) | The 45 live models in **25.2 minutes**, against 54 on Saturday Dec 5, none failed. Without the pull (about a minute) |
| Full pytest | 1043 passed |

- **There are 45 live models, not the brief's 48:** pace has 21 (12 forecasts and 9 yardsticks), not 24.
- **Participation wrote no rows in that trial,** because nflverse hasn't published week 14's rosters yet (it was Monday). It now shows as `no_rows`.
- **Memory is the tight part.** With about 2 GB free at the start, four participation models ran the PC to its limit. A third and fourth job now wait for memory.

**One thing for the CEO (needs a yes):** the scheduled task is set not to start on battery, and to stop if the PC is unplugged. `register-ledger-task.ps1` now turns both off, but only when it is run again. I haven't run it.

**The case against**
- The two sleep failures are inferred from the event log's times. Keeping the PC awake may not be the whole story, and a user choosing Sleep or closing the lid still stops a run.
- Nothing here wakes a PC that is shut down. A missed run is now counted, not prevented.
- 25 minutes was measured on one afternoon's free memory. A busier PC runs fewer at once and takes longer.

**Suggested spot-check:** the planted run's heartbeat in `pcf-data/replay/test-heartbeat/2026/`: two models failed with their reasons, the other three written.
