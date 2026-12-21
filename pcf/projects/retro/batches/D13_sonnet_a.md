# Night batch D13, Sonnet part A: retro 13's dreams I940, I941, I942, I944

**Run 2026-12-18 and 2026-12-21** in a session started by the build chat (the CEO's D13; the PC restarted between, see below). Odds and pass rules were committed first ([`D13_sonnet_a_bets.md`](D13_sonnet_a_bets.md), commit 10052db); I941's data corrections were committed before its test ran. Every script starts with `seal()` and stops at 2024 at the read; the 2025 vault stays closed. No MLflow runs (discovery). Least squares and fixed-seed resamples, so the five-seed interval doesn't apply. One package change: a new source module, [`src/pcf/data/sources/cfbd.py`](../../../src/pcf/data/sources/cfbd.py) (College Football Data, approved by the CEO at retro 13). Code: [`d13_sonnet_a_common.py`](d13_sonnet_a_common.py), [`d13_sonnet_a_absent.py`](d13_sonnet_a_absent.py), [`d13_sonnet_a_i940.py`](d13_sonnet_a_i940.py), [`d13_sonnet_a_i941.py`](d13_sonnet_a_i941.py), [`d13_sonnet_a_i942.py`](d13_sonnet_a_i942.py), [`d13_sonnet_a_i944.py`](d13_sonnet_a_i944.py), [`d13_sonnet_a_i980.py`](d13_sonnet_a_i980.py); output beside each (`.txt`, `_seasons.csv`).

**After the restart:** I940's and I942's outputs were complete. I942's is used as it was. I940 was rerun, because I had found that its row order was not fixed (the copies' largest gain read +0.26% and +0.76% on two runs); it now repeats exactly, and the real estimate and verdict never changed. I944 had no output and was run afterwards; I941 had not started.

## In short

- **0 of 4 pay.** All four fail their pre-registered rules.
- **I940, college share beside the pick: no.** Squared error -0.26% (90% -4.62 to +3.87), copies' best +0.22%.
- **I941, a prop line's move and snap share: no.** +0.16 points per sd of move (-0.27 to +0.67), one season (2024).
- **I942, a missing cornerback or safety: no.** +0.008 EPA a dropback per absent starter (-0.004 to +0.019), under the +0.02 bar.
- **I944, linemen out plus a stuffing front: no, narrowly.** The rushing board gains +0.27% against a 0.3% bar, and the linemen column is positive in only 3 of 6 seasons. What gain there is belongs to the opposing front, and the efficiency expert already has it.

## Verdicts against the odds

| Bet | Odds (written first) | Result | Size bet (middle, 80%) | Size result |
|---|---|---|---|---|
| I940: at least +1.0% of squared error | 30% | **No** | +2% (-0.5 to +6) | -0.26%: inside |
| I941: at least 0.5 points of share per sd | 12% | **No** | +0.3 points (-0.4 to +1.0) | +0.16: inside |
| I942: at least +0.02 EPA a dropback per absent starter | 25% | **No** | +0.02 (-0.01 to +0.05) | +0.008: inside |
| I944: at least +0.3% of the board's error | 35% | **No** | +0.3% (-0.3 to +0.9) | +0.27%: inside |
| I944 planted recoveries within a third | 85% | **Yes** | n/a | n/a |

About 1.0 expected to pay, 0 paid. All four sizes landed in range. My other side bets (I941 net of the total, I942 in each half) depended on a pass and are void.

## I940: college share (killed)

- **Join:** name plus draft year to CFBD's final season, with the school as tie-break. 91% of 555 drafted RB, WR and TE rookies matched by name and year, 76% with the school agreeing too; the run uses the 424 agreeing rows (85% of all), and the 505-row name-only set reads -0.45%. Unmatched are FCS players, school spellings (LSU) and players with no final-season stats.
- By class: 2019 -0.2%, 2020 +0.6, 2021 +4.9, 2022 -0.6, 2023 -8.6, 2024 -2.2. Share alone -0.07%, share change alone +0.27%. Real slope -0.18 opportunities a team game per sd of share.
- **Planted:** +1.0 per sd comes back as +1.00 (exact, since a linear plant in a linear fit only checks the plumbing). The sharper check: the walk-forward gain with the plant in reads +5.45%, so a real effect of that size would have passed.
- **Not run:** the crude forecaster's rookie yards (the boards have no rows for a player with no history).

## I941: the prop line's move (killed)

- 1,966 player-games with a main receiving line, an own-line sd and a participation forecast; 68% moved. Copies from -0.51 to +0.34; previous week's move +0.08; net of the game total's move +0.16; weeks 1-9 and 10 on agree (+0.15, +0.16).
- **Planted +2 points to the top quartile:** found (+2.00), and the slope goes to +0.52 against copies' best +0.35. So the test only just sees an effect of the size the rule asks for: the null means "under about 0.67".
- **The line does know something our crude receiving forecast doesn't:** fit on weeks 1-9, +0.69 yards per sd and +0.30% (+0.04 to +0.55) on weeks 10 on, which is just under the 0.3% bar before rounding. That is the market knowing more (F58's lesson), in one season, and it isn't counted.
- **Data walls found** ([bets file](D13_sonnet_a_bets.md), corrections): the archive is mostly a ladder of alternate thresholds; only the .5 main line moves. ESPN's `last_updated` is after kickoff on 94% of rows, so the "current" line can't be proven to be the pre-kickoff close; it behaves like one (over rates .53 after a move up, .50 after a move down).

## I942: a missing cornerback or safety (killed)

- 4,734 team-games, 0.53 absent starters on average (top three defensive backs by last season's snaps). Placebos at fake dates reach +0.015. 2016-2019 -0.001, 2020-2024 +0.013; by season from -0.056 (2019) to +0.046 (2024). Known before kickoff (status not active) -0.0005. Yards a dropback -0.06. The passing board -0.07% (copies +0.13%).
- **Planted +0.04:** recovered as +0.040 in the real games; at fake dates it is not found (+0.008 against +0.008). The interval's top is +0.019, so a cost of 0.02 or more a starter is unlikely.
- The starter definition is by last season's snaps, so a first-year starter is missed and a benched veteran counts.

## I944: linemen out and the stuffing front (killed)

- 4,222 team-games. Within a team-season, a lineman out costs -1.6 rushing yards (-3.5 to +0.45) and each sd of the opposing front's stuff rate -3.3 (-4.9 to -1.7).
- Rushing board: both +0.27% (+0.15 to +0.38; copies +0.04%); linemen alone +0.01%, stuff rate alone +0.27%. By season (both): +0.31, +0.50, -0.03, +0.00, +0.13, +0.71. Team board +0.19% (-0.06 to +0.44), beside Elo +0.15%.
- **Planted:** -4 a lineman and -3 per sd come back exactly in the team-game fit; on the team board the plant reads +0.68% against +0.19% real.
- **Added after the first run, marked so:** the opposing defense's yards a carry over its last 8 games adds +0.38% alone, more than the stuff rate, and beside the efficiency expert it adds +0.03% (not clear; I980). So nothing new for the board.

## The case against

- **I940's null is about this stand-in for the draft prior and this one college measure.** Pick already prices most of college production; a breakout age or a per-route rate might not be.
- **I941 is one season, one book, and timing I can't verify.** It can't say anything about lines moving "before the injury report".
- **I942's starter list is crude** and the interval is wide enough to hold a small real cost (under 0.02).
- **I944 missed by 0.03 points.** It fails as written; the near miss is carried by the front's side, which I980 shows is old news. The linemen result (no board gain) is the cleaner one.
- **No rung beyond least squares was tried,** and none of these has an interaction. They're discovery tests.

## Technical calls (for the CEO to veto)

1. I940 uses a small least-squares stand-in for draft-slot's prior, and a bootstrap over rookies instead of an interval over six classes.
2. I940 keeps the school-agreeing rows (424) as the main set.
3. I941 reads only the .5 main line, and replaces the crude-board part with a half-season fit on the crude forecast's miss.
4. I942 and I944 take starters from last season's snaps; "absent" is under 5 snaps while on the roster table.
5. College Football Data's raw pull (30 calls, 2014-2023) is in this worktree's gitignored `data/raw/cfbd/`, not the main data folder. `cfbd.pull` fetches it again in about a minute.

## Open for the CEO

- Nothing to decide. The one data-source follow-up: if college data gets another use, the school-name alias table is the first fix.

**Tally for the retro's by-model scoring (Sonnet, part A): 4 run, 0 paid.**
