# Results: game simulator, v1 (`game-simulator`)

**Date:** 2026-12-26 · **Brief:** [BRIEF.md](BRIEF.md) · **Rules and odds:** [BUILD_RULES.md](BUILD_RULES.md) · **MLflow experiment:** `game-simulator` · **Champion:** none registered · **Technical calls:** [0120](../../docs/decisions/0120-game-simulator-v1-build.md)

## In short
The simulator is in the package and answers "from here" questions and plays whole games. It is **close, not realistic**: 11.4 clear misses of 41 on the unseen 2006-2011 (the brief's bar was 8 or fewer; round one had 22). None of the four fixes passed on 2012-2018, so the engine is round two's.

**Against the frame.** The brief expected the margins to come into line: they didn't in what ships. The fix narrows them to the real size but breaks the late game. It expected a half's ending to be fixed by copying exact time: it wasn't at all. Comebacks are right, as expected.

**Scorecard:** MLflow experiment `game-simulator` · **Vault:** not opened (the CEO's word; the command is ready) · **Versions tried:** 10 settings on 2012-2018, plus round one's two

| Check | Result |
|---|---|
| Beats baselines | Yes against round one (11.4 against 22). Ranges: totals better than the league's plain spread, margins level with Elo's curve |
| Calibration and range coverage | 10-90 ranges hold 83-86% of margins and 78-79% of totals |
| Leakage | Pass: scrambling or deleting later games changes nothing earlier; pools use earlier seasons only; the gateway scan is clean |
| Football sanity (CEO review date) | **Not done** |
| CEO spot-check | **Not done** |

## The brief's tests

| Test | Result | |
|---|---|---|
| Ships: passes what round two passed on 2006-2011 | 11.4 clear of 41, round one 22 | **pass** |
| Ships: 2019-2024 no more than round two's 12 | 11.4 of the 40 round two counted; 12.4 of all 41 | **pass** on the like count, over by 0.4 on 41. The engine is round two's, so this half says little |
| Realistic: 8 or fewer on 2006-2011, none in comebacks or late game | 11.4; late game 1.0 | **fail** |
| Kind of answer: a check must be clean to ship unwarned | Comebacks clean; Scores 4.4, Drives 2.0, Big plays 3.0, Late game 1.0, Halftime 1.0 (of 2006-2011) | Comebacks ships; the rest ship with warnings |
| 2025 vault, once | not opened | **waiting** |

| Check (measures) | 2006-2011: A / base / final | 2019-2024: final | 2006-2011 final's average miss |
|---|---|---|---|
| All (41) | 22.0 / 22.0 / **11.4** | **12.4** | 2.52 luck units (A 3.49, base 3.73) |
| Scores (6) | 4 / 5 / 4.4 | 4.0 | |
| Comebacks (10) | 0 / 0 / 0 | 0 | |
| Drives (10) | 8 / 7 / 2.0 | 6.0 | |
| Big plays and turnovers (8) | 5 / 5 / 3.0 | 1.0 | |
| Late game (6) | 4 / 4 / 1.0 | 0.4 | |
| Halftime (1) | | 1.0 | |

(A and base halftime are inside their totals. A luck unit is how much the real number moves when the same number of real games is redrawn; a clear miss is more than 3 away. Means over five seeds.)

## The four fixes, on 2012-2018 (from 7.6 clear of 41, average 2.21)

| Fix | Best result | Why it failed | Halftime number (real -0.099) |
|---|---|---|---|
| Copied team strength out (I1136), 4 settings | 8.4, average 1.69 | late game 0 to 2 clear, big plays 0.2 to 1.0; margins 12.66 to 11.59 (real 11.47) | +0.001 to -0.078 |
| Softer tilt with a pull-back (I1137) | **6.8, average 1.70** | late game 0 to 2, big plays 0.2 to 1.0 | -0.093 |
| Exact clock from 3, 4 or 5 minutes before the half (I1138) | 9.0 | drives worse; drives dying at the half unchanged | |
| A cell inside the own 5 (I1131) | 8.6, average 2.24 | big plays worse; it does fix the pass share there (46.1% against 46.3%, from 55.8%) | |

**I1137 is a near miss.** It beats the shipped engine on clear misses and average and closes the halftime gap; only the "no check worse" half of the keep rule stops it. Shipping it instead is a veto the CEO or build chat can make; it was not run on the held-out windows.

## Range against Elo's simple curve
Range score (the penalty for a forecast range; lower is better), simulator against simple. Negative is better.

| Seasons | Margin | Total |
|---|---|---|
| 2006-2011 | +0.10% (-0.15 to +0.37) | -1.53% (-2.32 to -0.79) |
| 2012-2018 | +0.30% (+0.04 to +0.57) | -1.57% (-2.48 to -0.68) |
| 2019-2024 | +0.10% (-0.23 to +0.44) | -2.28% (-3.35 to -1.15) |

**By season.** The total's range is better in 16 of 19 seasons (worse in 2007, 2015, 2017); the margin's is within 1.1% either way every season. The simple total curve knows nothing about the two teams, so the total result is a low bar.

**Gains per season**, what round two's setup changed beside round one (real / round one / final):

| Season | Total points | Average margin | Margins of 17+ |
|---|---|---|---|
| 2006 | 41.3 / 41.3 / 41.2 | 11.4 / 11.8 / 12.8 | .250 / .277 / .308 |
| 2007 | 43.4 / 41.1 / 41.3 | 12.5 / 11.8 / 12.4 | .316 / .273 / .291 |
| 2008 | 44.1 / 41.5 / 42.5 | 12.2 / 11.9 / 12.9 | .320 / .276 / .321 |
| 2009 | 42.9 / 41.4 / 41.9 | 13.0 / 11.9 / 13.3 | .324 / .276 / .342 |
| 2010 | 44.1 / 41.8 / 42.0 | 11.8 / 12.2 / 13.5 | .281 / .291 / .356 |
| 2011 | 44.4 / 41.9 / 42.8 | 12.1 / 12.3 / 13.4 | .273 / .296 / .354 |
| 2019 | 45.6 / 45.0 / 44.2 | 11.6 / 11.2 / 12.3 | .273 / .248 / .297 |
| 2020 | 49.6 / 44.9 / 46.8 | 11.1 / 11.6 / 12.3 | .250 / .257 / .304 |
| 2021 | 46.0 / 45.4 / 46.0 | 12.2 / 11.4 / 12.7 | .287 / .255 / .326 |
| 2022 | 43.8 / 45.3 / 45.4 | 9.7 / 11.7 / 12.5 | .181 / .267 / .317 |
| 2023 | 43.5 / 45.0 / 42.7 | 11.3 / 11.6 / 11.5 | .276 / .261 / .272 |
| 2024 | 45.8 / 45.8 / 44.8 | 11.2 / 11.1 / 11.7 | .279 / .246 / .280 |

Totals are closer than round one's in most seasons; margins are wider than round one's in every season, which helps 2007-2009 and hurts the rest.

## What the checks can see (planted)
- **Good or bad day:** 0.05 points a play is the smallest planted day that moves any measure 3 luck units (average margin). The halftime number needs 0.08. Claude's guess 0.05: right.
- **Planted mistakes:** more turnovers are caught by Drives (2.2 to 8.0 clear) and Big plays (0.2 to 4.0); a broken late clock by Late game (0 to 1.0, average 1.6 to 5.9). Both caught.
- **2000-2005 clock check:** passes; 1999 doesn't, so the fresh window starts in 2006.
- **Round two repeated:** exactly, on build seed 0 (6 clear of 40).

## Football looks (95% intervals)

| Look | Found | Verdict (Claude's odds) |
|---|---|---|
| I1125 no-huddle and two-minute menu | Offense: formations 26% fewer (24 to 28), personnel 38%; last 2:00, 24% and 32%. Defense coverage mix: no-huddle +0.2%, last 2:00 +22% | Offense held (70%); defense failed (45%) |
| I1126 after a sack or hit | Time to throw 0.021 s shorter (0.001 to 0.040); depth and checkdowns nothing | Too small to use (15%) |
| I1127 long drives and late protection | +0.6 points of pressure per 10 more offense plays (-0.2 to +1.5) | Not shown; underpowered (20%) |
| I1128 runs before play action | -0.4 points of completion per run (-1.3 to +0.6) | Failed (15%) |
| I1130 false starts | Road and late: nothing. Bunching in a drive: 12.4% against 11.3% shuffled | Road-late failed (55%); bunching held (25%) |

## Hunch verdicts
No new hunch. H324 (blowouts are mostly a much better team that day) was already closed as failed in round two. This build adds that a planted day under 0.05 points a play would not show, so "no sign of a day" means "none that big". Nothing to propose.

## Terms
Luck unit, clear miss, halftime number, tilt, good or bad day: in [`GLOSSARY.md`](../../docs/GLOSSARY.md).

## Findings

| # | Finding | Confidence |
|---|---|---|
| F1200 | Copied plays bring their game's team strength; taking it out narrows margins to the real size (and hurts the late game) | strong on 2012-2018 |
| F1202 | Comebacks come out right on unseen seasons; totals and halftime don't | strong |
| F1203 | The total's range beats the league's plain spread; the margin's only matches Elo | suggestive (weak baseline) |
| F1204 | A good or bad day under 0.05 points a play can't be seen | strong for these checks |
| F1205 | No-huddle shrinks an offense's menu | strong |

## The ladder
| Rung | Method | Result against the rung below | Takeaway |
|---|---|---|---|
| A | copied plays, no teams | 22.0 clear of 41 on 2006-2011 | the copy alone gets comebacks right |
| base | two teams, tilted | 22.0 | a tilt alone adds nothing to realism |
| final | round two: finer late cells, decayed seasons, team ratings | 11.4 | late game, drives and big plays come from these |
| fixes | four, one at a time | none kept | margins and the late game pull against each other |

## Where it misses
2006-2011 and 2019-2024, clear misses or near, simulated against real:
- **Halftime:** +0.040 against -0.065, and -0.022 against -0.112. No give-back.
- **Margins:** about 1 point wide (13.06 against 12.15; 12.17 against 11.17); 17+ finals .329 against .294 and .299 against .258; too few finals by exactly 7 (.067 against .098; .059 against .081).
- **Totals:** 41.9 against 43.4 on 2006-2011 (45.0 on 2019-2024 is near); spread too narrow on both (13.13 against 14.0; 12.97 against 13.77).
- **Drives:** too many die at the half (.072 against .067; .074 against .070). 2019-2024 also: too few touchdown drives, too many punts, drives too short, 22.1 a game against 21.8.
- **Big plays:** bunched too little by team (0.93 against 1.03).
- **Late game, 2006-2011:** trailing no-huddle .094 against .125.

One lead for the big plays and totals: 45% of fake run and pass touchdowns are copied from a play with fewer yards than the spot (I1300).

## The case against
- It may be a good copy that teaches little: it is made of real plays, so matching real games is partly built in. Comebacks were right before any team input.
- "Better than round one" is a low bar, and round two's engine had already seen 2019-2024.
- The one unseen window, 2006-2011, is older football, so some misses there may be the era's. That cuts both ways: it could also flatter.
- The total's range beats a curve that knows nothing about the teams. No market comparison was made, and realistic games did not forecast better before.
- 41 measures at a 3-unit bar, five seeds: a count moves by about 1 with the seed alone, so 11.4 and 12 are not distinct.
- The keep rule's "no check worse" rejected a setup that was better overall; a different, equally reasonable rule would ship I1137.

**To check:** open the 2025 vault (one season, so wide), and score I1137 on 2006-2011 marked as seen.

## Pitfalls
- A player-level cut confounded starters with backups (I1127's first run showed +1.9, then nothing).
- Five workers needed about 4.5 GB; four is the safe number beside another session.
- The fake-game text printed short touchdowns until this build.

## Not looked at
Players, props, coaches' habits, weather, the market, play calls as their own step, a saved walk-forward history for higher layers, the football sanity read of many games.

**Backlog ideas not run, and why:** I255 pace from environment, I443 and I521 ball carrier and run matchup, I587 VOE sums (each needs player inputs, out of v1); I780-I783 (belong to other forecasters, and v1 copies call and result together); I920 (tests a forecast, not realism); I414 referee crews (a data source not loaded here).

## Could be improved
1. Finer late-game cells by margin, then I1137 again (I1301).
2. Touchdown yards to the spot (I1300).
3. Ratings by unit or player once an expert history is wired in.

## Don't redo
- An exact clock further out before the half.
- An own-5 cell on its own.
- Stripping strength with no change to the late cells.

## Interface card
| | |
|---|---|
| **Inputs** | past play-by-play through the gateway; `elo/margin` v1 (refit on earlier seasons before 2016); team ratings from earlier weeks |
| **Outputs** | `outputs/game-simulator/`: fake plays, a game table, from-here answers |
| **Level of detail** | play and game, any matchup |
| **Interval** | on demand, seasons 2006 on |
| **Cadence** | in_season |
| **Known at** | before kickoff |
| **How to use it** | game-state questions and a test bench. Print the warnings: totals low and narrow, blowouts too often, no halftime give-back. Not for bets |
| **Feeds** | nothing yet |

```powershell
python -m pcf.composites.game_simulator build
```
```powershell
python -m pcf.composites.game_simulator fromhere --season 2024 --home BUF --away KC --half 2 --clock 120 --off away --score 23,17 --timeouts 2,1
```

Three from-here answers for KC at BUF, 2024:

| Spot | BUF wins | Note |
|---|---|---|
| KC ball at own 25, 2:00 left, BUF up 23-17, timeouts 2-1 | 74% | 67% end 23-17 |
| BUF 4th and 1 at KC's 45, 15:00 left, KC up 13-10 | 41% | |
| Opening kickoff | 60% | 10th to 90th margin -14 to +21 |

## Five fake games
Five 2024 matchups drawn at random, each played once: [`GAMES_BUILD.md`](GAMES_BUILD.md). NYG at SEA 7-31, NE at JAX 28-20, ATL at TB 19-16, CIN at BAL 23-30, LAC at LV 9-6.

## Bets scored
Claude's odds, written before the runs.

| Bet | Odds | Result |
|---|---|---|
| I1136 kept | 65% (brief 60%) | failed |
| I1136 narrows the average margin 0.5 (0.2 to 1.0) | | 1.07: above the range |
| Its added setting kept | 35% | failed |
| Late game back to 0 with that setting | 75% | failed (2.0) |
| I1137 kept | 40% | failed; 0.8 fewer clear, on the middle |
| I1138 kept | 30% (brief 50%) | failed; 0% of the gap, at the bottom of 0-70% |
| I1131 kept | 60% (brief 50%) | failed; pass share within 0.2 points (bet 2), below the 0.5-4 range |
| I1139, 8 or fewer | 35% (brief 40%) | failed; 11.4, inside 7-15 |
| The engine ships | 85% | yes; 11.4 or 12.4 against a bet of 10 (8-13) |
| Comebacks clean | 40% | yes |
| Late game clean | 45% | no |
| Halftime clean | 50% | no |
| Big plays clean | 35% | no |
| Scores clean | 10% | no |
| Drives clean | 5% | no |
| Both planted mistakes caught | 90% | yes |
| Smallest day 0.05 (0.03-0.08) | | 0.05 |
| Margin range 0.7% worse (-0.3 to 2.5) | | 0.1%: inside |
| Total range 0.8% worse (-0.5 to 3) | | 1.5-2.3% better: outside |

## Unverified
- No football read of the fake games by anyone who knows football.
- The vault command has never run.
- I1137 on held-out seasons.
- The data-leakage tests cover 2014 and 2018, not every season.

## Open questions for the CEO
1. Open the 2025 vault?
2. Keep round two's engine, or ship I1137 (closer margins and halftime, worse late game)?
3. Read the five games: what looks wrong?
