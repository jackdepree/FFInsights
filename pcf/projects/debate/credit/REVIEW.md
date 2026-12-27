# The credit debate, reviewed (Opus, 2026-12-26)

The question, the rules and the CEO's words: [`RULES.md`](RULES.md). No tests were run. The cases are on two unmerged branches: `claude/debate-best-812085` (`case_best.md`, `rebuttal_best.md`, `proposals.md`) and `claude/debate-limits-d337db` (`case_limits.md`, `rebuttal_limits.md`, `verdicts.md`).

## What both sides agree on
- Credit can be found over many plays, and for some steps of a play. On one play nobody can check a split, and free data doesn't name the blocker or the man in coverage (I485).
- Some interactions are real (F1019, F1284, H360). Complex methods have mostly tied or lost at finding ones that pay (F588, F674, F47). Many tries had too little data to see a modest one.
- **WAR's player values and weekly forecast pay a targeted pass whole to the passer and whole to the receiver** (`war/ratings.py:62-80`). Only the season board splits it (`war/split.py`).
- Splitting a whole play into stages will probably not forecast better (I99, I500, I1108). The best-case side dropped it.

## What the debate turned up that we didn't know
**WAR gives running backs nothing for their catches.** A back's target is filed under WR or TE and then dropped, because he is neither (`war/ratings.py:69-90`). On the season board the passer keeps half and nobody gets the rest. Checked in the code and counted ([`dropped.py`](dropped.py), 2021-2024):
- 13,067 targets to backs, **19% of all targets**.
- About 18% of a regular back's touches, 29% for the top tenth.
- 1,792 runs by receivers are dropped the same way.

Whether counting them makes a forecast better isn't tested.

## The five proposals

| | Idea | Best case | Limits | Opus | Decision |
|---|---|---|---|---|---|
| 1 | I1523: backs get their catches | - | 85% no harm, 15% better forecast | 85%, 15% | **Test first**: a hole, not a theory |
| 2 | I1522: count hurries for pass rushers | 70% player, 20% team (against today) | 65%, 10% (against hits and sacks) | 60%, 10% | **Test**, by the limits side's rule |
| 3 | I1524: pay for a targeted pass once | 85% no change | 5% as written, 75% as changed | 75% no harm, 10% better | **Test with 1**: the sum only balances once backs count |
| 4 | I1525: run stops above what the box and down give | 30% | 20% (against his raw rate) | 15% | Test after 1-3 |
| 5 | I1526: a wide search for conditions | 35% finds one, 10% helps VOE | rejected as written; 5% helps VOE | 10% finds one, 4% helps VOE | Only as changed: one bar for the whole list, conditions known before the snap |

The odds in a row aren't all for the same claim: the limits side changed the pass rules. Score each side on the claim it wrote.

## The CEO's two doubts
- **"no way to parse through the noise of each play":** they are right for many plays together and for some steps. For one play no test can tell us.
- **"we can not use complex methods to discover complex interactions":** not settled. Number 5 is the fairest attempt we have designed, and the odds on it are low.

## Was the debate worth it?
It found one hole in WAR that no test or review had caught, corrected both sides on the code, and killed the best-case side's own main idea before any test was spent on it. The new hole came from the limits side, in round 3, when it was told to propose something for offense. Next time, ask both sides to read the code for what a model leaves out. Score the odds once the tests are in.

## The first three tests, reviewed (Opus, 2026-12-26)
Write-up and rules: `TESTS.md`, `TESTS_RULES.md` on `claude/debate-tests-bb9063` (not merged yet).

| Idea | The session's result | After my check |
|---|---|---|
| **I1523, backs' catches** | Weekly error +0.03% (-0.03 to +0.10), a tie; the roster-change test can't see it (+0.49 points, -0.39 to +1.40) | Stands. No forecast gain. 2018 reads 3.4% worse, below zero with season-weeks resampled (-4.6 to -2.3), which is how version 6 was judged: so it shouldn't go into the weekly forecast. Player values are a separate choice |
| **I1524, one payment** | Can't see it | Stands. The -14 points on roster changes is mostly 2022, from a sizing rule that switched itself off (F1523) |
| **I1522, hurries** | Passes, +2.75% (+1.16 to +4.44) | **Overturned: not settled** (I first wrote "a tie", which was too strong). The test pooled defensive ends with tackles. With each man set against his own position: **+0.60% (-0.40 to +1.63)**; ends +0.78 (-0.94 to +2.35), inside men +1.19 (-0.25 to +2.48). About half or more of the first gain was who plays end ([`hurry_positions.py`](hurry_positions.py)). The session's recheck, original target with an end marker in both forecasts: **+1.41% (+0.27 to +2.57)**; rates taken against position each season: +0.64% (-0.41 to +1.73). The answer turns on a choice made after seeing results. A 3% gain would be found 70% of the time; one near 1% mostly wouldn't |

- **The same trap as F1192:** edge and inside men mixed. Any test on "linemen" must hold the position.
- **A side reading, not a verdict:** the back credited whole reads +3.85 points on roster changes (+2.20 to +5.45), better than half. It leans toward the CEO's view that a checkdown is mostly the back's (H387), but it was seen after the fact.
- **Scoring the odds:** hurries, best case 70%, limits 65%, Opus 60%: not settled, so not scored. Backs do no harm (85%): held on the weekly error only. One payment does no harm (75% to 85%): no verdict.

**WAR version 6** (opponent for defenses only) checked from the saved files and merged into local main: offense and every player's value equal version 5's; defense +9.60% (+7.50 to +11.59), 2021-2024. A game margin built from it only ties (+0.27%, -1.08 to +1.59).
