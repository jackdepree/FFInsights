# Results: qb-talent's second build (I650, I560, I571, I565)

**Date:** 2026-12-10 · **Bets and pass rules, committed before any run:** [build/BUILD2_BETS.md](build/BUILD2_BETS.md) (d987e59) · **Scripts and outputs:** `build2/` (`b2_i650.py`, `b2_i560.py`, `b2_i571.py`, `b2_i565.py`, each with its `.txt` and, where there are gains, `_seasons.csv`) · **Technical calls:** [decision 0094](../../docs/decisions/0094-qb-talent-build-2.md) · **No MLflow runs** (discovery-grade tests on saved histories; nothing was registered).

## In short

- **Live run: unchanged.** qb-talent's forecasts, adapter and ledger rows are as before. A local replay of 2026 week 10 (`send=False`) still wrote both models. **Nothing here changes what the ledger records.**
- **I560 held; I650, I571 and I565 did not (I565 tied, as bet).** The only thing that ships is a small function, the carry share (`qb_talent/share.py`), used by no forecast yet.
- **Scorecard against the bets:** all four results landed inside their size ranges; three of four verdicts went with the odds I wrote (I650 30% → no; I571 45% → no; I565 70% tie → tie), and I560 (45%) held.

| Idea | Pass rule (BUILD2_BETS) | Odds | Size bet (middle, 80%) | Result | Verdict |
|---|---|---|---|---|---|
| **I650** QBR in the next-game forecast | 90% interval above 0, beats 19 copies, 6 of 9 seasons, no reversal 2010-15 | 30% | +0.2% (−0.3 to +0.8) | **−0.07% (−0.33 to +0.19)**; 3 of 9 seasons positive; copies' best +0.04% | **Tie, simpler stays (killed)** |
| **I560** carry share beside designed runs | interval above 0, beats 19 copies, two-thirds of seasons | 45% | +0.5% (−0.3 to +1.5) | **+1.03% (+0.14 to +1.86)**; 4 of 6 seasons; copies' best +0.20% | **Held (graduated, flagged small)** |
| **I571** drift sized by games left | each third 78-82% and range score above the constant drift | 45% | range score +0.1% (−0.1 to +0.4) | thirds **82.7 / 81.2 / 78.5%**; range score **+0.03%** (weeks 0.00 to +0.06) over constant drift | **Tie (killed)** |
| **I565** backtest vs season so far | re-walk ties the pinned (interval includes 0) | 70% tie | 0.0% (−0.3 to +0.2) | **+0.04% (−0.26 to +0.33)** | **Tie (closed; pinned histories stay)** |

## I650: QBR does not add to qb-talent's own forecast (`build2/b2_i650.txt`)

- **Setting:** next-game EPA a dropback, QB games with 15+ dropbacks, weighted by dropbacks, walk-forward (each season fit on earlier seasons), 90% intervals from resampled season-weeks. Base is the shipped forecast: rung 2 plus the backup-start offset. QBR is ESPN's play-weighted QBR over his last 8 QBR games before the game (94% of scored rows have one), centred on earlier seasons' mean.
- **Results:**
  - **Added as a third input** (his pool, the opponent, QBR): test 2016-2024 −0.07% (−0.33 to +0.19); earlier seasons 2010-2015 +0.22% (−0.08 to +0.49).
  - **By season,** 2016-2024: 0.0, −0.1, +0.2, −0.1, −0.4, +0.5, +0.2, −0.9, 0.0. Three of nine positive.
  - **Raw QBR** instead: −0.04%.
  - **With a had-QBR flag:** −0.23%.
  - **Instead of his pooled rate:** **−2.30% (−3.18 to −1.47)**, negative in 14 of 15 seasons.
  - **Shuffled copies** (19, within season): −0.05 to +0.04%.
- **Obvious-input check:** QBR8 correlates 0.73 with his pooled EPA rate. His rate is the obvious input, and QBR alone does worse than it by 2.3%. In the 2024 fit QBR's slope is 0.016 EPA a dropback per 10 QBR points, against 0.90 on his pool.
- **Yardstick:** D9's passing-yards board result (F637, +0.26% beside qb-talent) stands as measured; it was not re-run. This test is the EPA target, which was the idea.
- **Seeds:** least squares, one fit; no seed to vary.
- **Caveat to report (ESPN re-states values):** the history is today's values. Re-statement would leak, which would make a pass less credible, not this tie. A tie on possibly-leaky values is the stronger no.

## I560: the carry share still counts beside designed runs (`build2/b2_i560.txt`)

- **Setting:** yardstick `qb_rushing` board, next game, 2019-2024. Base: crude forecast plus qb-talent's designed runs a game. Added: his raw carry share over his previous 16 games (D9's form).
- **Results:**
  - **Five-seed gain** +1.03% (+0.14 to +1.86), range score +0.72% (+0.10 to +1.32).
  - **Seasons:** 2019 +1.58, 2020 −0.79, 2021 +3.99, 2022 −0.15, 2023 +0.70, 2024 +1.07. Four of six positive; **2021 is the largest by far (+3.99), so the pooled gain leans on it.**
  - **19 shuffled copies:** best +0.20%.
  - **Beside every expert and designed runs:** +1.65% (+0.68 to +2.57), 5 of 6 seasons.
  - **References:** share beside the crude alone +1.40% (reproduces F561); designed runs beside the crude alone +0.47% (−0.80 to +1.78), a tie.
- **Obvious-input check:** the share correlates +0.85 with designed runs a game. Designed runs alone don't clear on this board, and the share still does beside them, so the designed-run rate does not already hold it.
- **Seeds:** all five single-seed gains are identical (1.03): the lasso has no seed. The seed-mean path is kept for any future seeded fit.
- **Ships as:** `carry_share_before` in `src/pcf/experts/qb_talent/share.py` with a test. It is not wired anywhere, so the ledger is unchanged.
- **Flag:** graduated, small (2021 is the biggest season; three of the other five seasons are small gains and two are small losses).

## I571: sizing the drift by games left does not pay (`build2/b2_i571.txt`)

- **Setting:** qb-talent's rest-of-season range, QB games with 15+ dropbacks, 2016-2024 (earlier check 2012-2015). Every form's constants are fit on earlier seasons only.
- **Coverage of the 80% range, by thirds of games left** (11+, 6-10, 1-5):

| Form | 11+ | 6-10 | 1-5 | All |
|---|---|---|---|---|
| Shipped | 76.5 | 74.9 | 75.6 | 75.7 |
| A: one constant drift (N6's I244 form) | 83.3 | 80.5 | 78.2 | 80.9 |
| B1: a drift per third | 82.7 | 81.2 | 78.5 | 81.0 |
| B2: drift proportional to games left | 86.8 | 78.9 | 75.8 | 81.1 |

- **Range score** (positive = better): B1 over A +0.03% (weeks 0.00 to +0.06; seasons −0.01 to +0.07); B2 over A **−0.42%** (−0.53 to −0.32). Earlier seasons: B1 over A −0.04%.
- **Why it fails:** early weeks over-cover under any single drift because the shipped range's own noise term is largest there, not because the drift is wrong. Per-third drifts are 0.050 early to 0.070 late (the drift grows as games left shrink: the opposite of B2's assumption).
- **Side reproduction:** the constant drift (A) over shipped is +0.18% (weeks +0.04 to +0.32; **seasons −0.08 to +0.40**), N6's number again. Still a tie by the seasons interval, still not shipped; **it would change the rest-of-season q10 and q90 the ledger records** (question 2).

## I565: re-walking against the season so far ties (`build2/b2_i565.txt`)

- **Setting:** every dropback's EPA over its situation cell, but the cell mean is built from the earlier weeks of its own season only, shrunk to last season's full-season cell mean with a prior of 50 plays. The whole walk (rating, rungs, offsets) re-ran on that cache.
- **Results:**
  - **How much the target moves:** a dropback's EPA over expected changes by 0.095 EPA on average (it is a mean absolute change; the mean shift is −0.0035).
  - **The forecast moves little:** rung 2's next-game forecast moves by a median 0.0089 EPA a dropback (90th percentile 0.026), which matches the 0.008 live-experts round 2 saw between live and backtest forecasts. The rest-of-season forecast moves 0.0070.
  - **Same-target comparison (the fair one),** re-walked rung 2 over pinned rung 2, scored on the pinned target: test +0.04% (−0.26 to +0.33), earlier +0.15% (−0.08 to +0.38). **Ties.** Rest of season: −0.39% (−0.82 to +0.03), a tie.
  - **Scored on the re-walked target** the re-walked forecast gains +0.60% (+0.29 to +0.90), which only says a forecast built on a baseline fits a target built on the same baseline: not a skill gain.
  - **Ladder:** rung 2 over rung 1 +2.34% pinned, +2.41% re-walked; **rung 3 over rung 2 +0.55% (−0.07 to +1.14) pinned, +0.65% (+0.03 to +1.23) re-walked**: a tie becomes barely clear. Rung 3 (the rating with the opponent) is not the shipped next-game forecast; it is not shipped and not tested further here.
- **Value:** not re-walked separately (it reads the same rate; the forecast moved by under 0.01 EPA a dropback).
- **Two small differences from live:** the re-walk reads strictly earlier weeks, while live reads all games before kickoff (including earlier games the same week); the live view already uses only what was known, so **the live forecast was never the problem**: the pinned backtest history is. It stays as saved.

## Findings (to log at merge; numbered from F670)

| # | Finding | Level | Strength | Source |
|---|---|---|---|---|
| F670 | ESPN's QBR over a QB's last 8 games adds nothing to qb-talent's own next-game EPA a dropback (−0.07%, −0.33 to +0.19; 3 of 9 seasons; copies' best +0.04%); in place of his pooled rate it loses 2.3%. F637's +0.26% on passing yards doesn't carry to the EPA target | player (QB) | strong (no gain) | I650, `build2/b2_i650.txt` |
| F671 | A QB's carry share adds +1.03% (+0.14 to +1.86) to next game's QB rushing yards beside the crude forecast **and** qb-talent's designed runs a game (4 of 6 seasons; 2021 the largest; copies' best +0.20%); designed runs alone tie (+0.47%) and correlate 0.85 with the share | player (QB) | suggestive (flagged small) | I560, `build2/b2_i560.txt` |
| F672 | Sizing qb-talent's rest-of-season drift by games left ties one constant drift (+0.03%); a drift proportional to games left loses 0.42%; the per-third drifts grow as games left shrink (0.050 early, 0.070 late) | player (QB) | strong (no gain) | I571, `build2/b2_i571.txt` |
| F673 | Re-walking qb-talent against the season so far ties the pinned history on the same target (+0.04%, −0.26 to +0.33); forecasts move by a median 0.009 EPA a dropback; the ladder's order is unchanged (rung 3 over rung 2: +0.55% tie → +0.65%, low end +0.03) | player (QB) | suggestive | I565, `build2/b2_i565.txt` |

## Technical calls (decision 0094, for veto)

1. QBR in the forecast tied: the simpler forecast stays. 2. The carry share ships as code, not wired in. 3. I571 and I565 don't ship. 4. No seeds to vary in these fits (least squares and a lasso). 5. I560's season rule read as two-thirds (4 of 6) because the rushing board covers six seasons, not nine. 6. I565 scored on the same target for both forecasts. 7. I571 compared against I244's constant drift as well as the shipped range.

## The case against

- **I560 is one yardstick test on six seasons.** 2021 is the largest season by far, 2020 and 2022 are negative, the copies' best is +0.20% but the interval's low end is +0.14%, and F630 found that the share measured against the QBs' average ties. It is real in the sense that designed runs don't hold it (they correlate 0.85 with it and still leave +1.0%), but the crude forecaster's lasso is not the model any product will use.
- **I650 tried one shape.** A linear slope on an 8-game weighted QBR. QBR's real content (the credit split, garbage-time discount) might help in a different form (a sack-and-receiver-adjusted piece, say), but F630-style "ties beside the obvious input" is the usual outcome, and QBR's re-stated values can only flatter it.
- **I571 and I565 tied on one-sided evidence:** their tests could not show a gain smaller than about 0.3% of the squared error, which is what these ranges would bring even if real.
- **A tie shipped nothing:** the live record, 2026's, is the real test of everything here (nothing in this branch can change it).

## Suggested spot-check for the CEO

I560's 2021: walk through the 2021 rushing board's rows where the carry share moved the forecast most and the same rows' designed-run rates, to see whether the share carries information the designed runs don't (for example QBs whose carries are mostly scrambles).

## New ideas (from I710; W28's bar is 30%+ and a changed shipped output)

| # | Idea | Odds | Size (middle, 80%) | Home |
|---|---|---|---|---|
| I710 | Add the carry share to the QB rushing forecast the products will use (player-opportunity's QB rushing, when it has one) | 55% it clears there too | +1% (0 to +2%) of squared error | **qb-talent's carry share has no consumer yet; home: player-opportunity's next build** (its QB rushing row) |
| I711 | Ship I244's constant drift into the ledger's rest-of-season range | 40% it holds on 2026's live weeks | range score +0.2% (−0.1 to +0.4) | **Not planned until the CEO says the ledger's ranges may change** (question 2) |
| I712 | Rung 3 (his rating with the opponent) as the next-game forecast on the re-walked baseline | 20% | +0.5% (−0.2 to +1.2) | **Not planned:** under 30% and it would not change a shipped output on its own (W28) |
| I713 | QBR's credit split (the part that is sack-and-receiver-adjusted) as an input | 10% | 0% (−0.3 to +0.3) | **Not planned:** under 30%; QBR tied twice on its summary |

## Ideas not run

None of the four were skipped. Nothing else in `IDEAS.md` fit qb-talent's data and code in a session beyond what the brief named.

## Questions for the CEO

1. **Does the carry share go anywhere yet?** It passes, but no forecast uses it. Options: (a) leave it as code until player-opportunity's next build (I710); (b) add it now to the ledger as a new quantity (a new record; the first week it could appear is the next scheduled run after merge); (c) drop it. I would take (a).
2. **Do you want the rest-of-season range widened (I244's constant drift)?** It improves coverage from 75.7% to 80.9% and the range score by 0.18% (a tie by the seasons interval). It would change the q10 and q90 the ledger records for `rest_epa_per_dropback` from the next run. A technical tie goes to the shipped range; the choice is yours because it changes what the ledger records.
3. **QBR is closed for qb-talent** (two ties: passing yards beside it, EPA inside it). Any objection to closing I650 as killed?

## Rows for the build chat to log at merge

- **IDEAS:** I650 → Killed (tie; F670). I560 → Graduated, flagged small (F671). I571 → Killed (F672). I565 → Killed (tie; F673). New: I710 (open, home player-opportunity's next build), I711, I712, I713 (not planned, reasons above).
- **FINDINGS:** F670-F673; F637 (note: doesn't carry to qb-talent's own target), F561 and F630 (note: F671: beside designed runs the share still counts).
- **KNOWLEDGE / CONSISTENCY / HUNCHES:** no new measure kept; no hunch verdicts.
- **NIGHT_BATCHES:** qb-talent's next build has run (second build); no idea left homed there.
- **Registry:** qb-talent's summary carries one line for this build (done on this branch).

## The CEO's answers (2026-12-10)

- **Merged as proposed** ("Merge as proposed").
- **The carry share stays as code until player-opportunity's next build** (I710): "Yes the carry share can stay as code until player opportunity's next build."
- **The ledger's rest-of-season range stays as shipped** (I711 not planned): "We can leave the ledger's rest of season range the same."
