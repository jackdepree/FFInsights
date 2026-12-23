# Practice search: player props against the closing line

A practice run on a practice copy of the data. Nothing here is a project finding.

## Edges I believe are real

| Edge | Confidence | Size (log-loss gain over the opponent) | Who it applies to |
|---|---|---|---|
| **A player whose snap share last game was above his 8-game share goes over** (the line is slow on a growing role) | **60%** | 2024 +0.08% (90% -0.06 to +0.22); 2025 wk 1-13 +0.13% (-0.02 to +0.28). Both beat 19 of 19 copies. 2025 win rate where it moves the line's chance most: 53.2% | All four stats as scored; steadiest on receptions and receiving yards. Passing and rushing flip sign between seasons |
| **A receiver facing a defense that gave up a lot to his position over 8 games goes over** | **50%** | 2025 wk 1-13 +0.22% (+0.10 to +0.34), 19 of 19, win rate 54.5% where it moves most. 2024 much weaker: +0.01% locked, +0.03% unlocked, 18 of 19, interval over zero | Receptions and receiving yards, WR/TE/RB |

Both are small. Neither 2024 interval excludes zero, and they are what is left of 24 search tries, so some luck is in them.

Not believed (under 25%): the receptions / receiving-yards line mismatch against his yards per catch (O3). It beat every copy on 2024 and lost on the gate.

## Gate (2025 weeks 1-13): 2 of 5 pass

| Try | Claim | Gain (90%, wider interval) | Copies beaten | Gate |
|---|---|---|---|---|
| o11 | Snap share up | +0.13% (-0.01 to +0.28) | 19 | **PASS** |
| b04b | Defense allowed to position (locked) | +0.22% (+0.10 to +0.34) | 19 | **PASS** |
| o03b | Yards-per-catch mismatch, second form | -0.02% (-0.08 to +0.04) | 2 | no |
| o07 | Beaten his past lines | -0.00% | 4 | no |
| o02 | Line move carries on | -0.00% | 2 | no |

## Every search try (2024): 24 scored

"Copies" is of 19. A pass needs gain above 0, more than 15 copies, and the written direction. Odds are mine, written before the run.

| # | Claim | Direction | Odds | Gain | Copies | Pass |
|---|---|---|---|---|---|---|
| B1 | QB changed, receiver | under | 20% | -0.03% | 2 | no |
| B2 | Top target out, next man | over | 18% | -0.01% | 0 | no |
| B3 | Questionable receiver plays | under | 25% | -0.03% | 0 | no |
| B4 | Defense allowed to position | over | 18% | +0.03% | 18 | yes (direction confirmed by B4b) |
| B5 | Quick catchers | over | 20% | -0.04% | 0 | no |
| B6 | RB against a defense run on a lot | over | 18% | -0.01% | 9 | no |
| B7 | Hot last three | under | 25% | -0.03% | 0 | no |
| B8 | Big favourites | rush over, pass under | 30% | +0.02% | 18 | **no: against direction** (see B8b) |
| B9 | Rookies late | over | 18% | -0.03% | 5 | no |
| B10 | New to the team | under | 25% | -0.02% | 10 | no |
| B4b | B4 locked | over | 55% | +0.01% | 18 | yes |
| O1 | Average above the line | over | 15% | -0.01% | 4 | no |
| O2 | Line move carries on | over | 30% | +0.00% | 17 | barely (almost always locked out; nothing there) |
| O3 | Yards-per-catch mismatch | over | 30% | +0.02% | 19 | yes |
| O4 | Receivers' lines against QB's | over when low | 30% | +0.00% | 15 | no |
| O5 | Median model, 2016 on | over | 30% | -0.02% | 10 | no |
| O6 | Defense beaten on lines | over | 20% | -0.01% | 14 | no |
| O7 | Player beats his past lines | over | 20% | +0.01% | 17 | yes (mostly locked out) |
| O10 | Opposing CB/S out | over | 25% | -0.03% | 5 | no |
| O11 | Snap share up | over | 20% | +0.08% | 19 | yes |
| O12 | Boom-or-bust players | under | 25% | -0.01% | 0 | no |
| O11b | Volume up (last 3 against last 8) | over | 30% | -0.03% | 3 | no |
| O3b | O3 against position average | over | 60% | +0.05% | 19 | yes |
| O7b | How far he beat past lines | over | 25% | -0.02% | 4 | no |

**Refused runs, not counted as tries:** B8b, O8 (back after missed games, under) and O9 (teammates out, over). Each came out all zero because no week's earlier lines ever pointed the written way. So all three are against their direction or empty, and B8b is how I know B8's pass had the wrong sign. That is information I got without spending a try.

## Odd things in the scorer and data

- **No weight sign is printed**, so "a result against the direction isn't a pass" can't be checked from the output. B8 passed the bar (18 copies) with the opposite sign. The direction lock below is my workaround; printing each column's fitted sign would fix it.
- **A column that is 0 for other stats still moves them:** it is standardised over all lines, so 0 becomes a non-zero value. This is why "by stat" shows small gains or losses for stats a claim never touches (e.g. rushing in O10, passing in B1).
- The "lines not 0" count covers every week the try was called, not only the scored lines.
- README section 2 says to run `score.py --list` first. I didn't, since the brief rules out logs. I also didn't open the notes other sessions left in the shared folder.

---

## Plan lines (written before each try ran)

A column is built so that a **positive** fitted weight means the claim holds. Odds = my chance of passing the search bar with the claimed direction (a random column passes about 20%).

| # | Claim (column) | Push | Odds |
|---|---|---|---|
| B1 | Receiving lines when the expected QB isn't the last-8 top passer (flag) | under | 20% |
| B2 | Next target man when the top one is out (flag) | over | 18% |
| B3 | Questionable receiver who plays, receiving lines (flag) | under | 25% |
| B4 | Opponent allowed to his position, last 8, vs that week's average, receiving lines | over | 18% |
| B5 | Quick catcher: z(catch rate) - z(air per target) + z(YAC per catch) | over | 20% |
| B6 | RB rushing line, opponent's carries allowed vs average | over | 18% |
| B7 | Hot last three: (r3 - r8) / sd8 | under | 25% |
| B8 | Favourite by 7+: +1 on rushing, -1 on passing and receiving lines | rush over, pass under | 30% |
| B9 | Rookie, week 10 on (flag) | over | 18% |
| B10 | Joined this team this season (flag) | under | 25% |

**Direction lock** (from try 11 on). The scorer doesn't print a weight's sign. So the column is passed through only in weeks where, on all *earlier* weeks' lines, its covariance with "went over" (within week and stat) has the claimed sign; else 0. A pass with the lock is a pass in the written direction.

| # | Claim (column) | Push | Odds |
|---|---|---|---|
| B4b | B4 with the direction lock (second form) | over | 55% |
| B8b | B8 with the direction lock (second form) | rush over, pass under | 65% |
| O1 | His 8-game average sits above the line: (r8 - close) / close | over | 15% |
| O2 | The line move carries on: (close - open) / close | over | 30% |
| O3 | Receptions and receiving-yards lines disagree with his own yards per catch: bet the one that looks low | over | 30% |
| O4 | Receivers' yard lines sum high against the QB's line: the receivers are high, the QB low | over when low | 30% |
| O5 | A median model fit on 2016 to last season says more than the line | over | 30% |
| O6 | A defense whose opponents have been beating their lines at this position keeps allowing it | over | 20% |
| O7 | A player who has beaten his own past lines keeps doing it | over | 20% |
| O8 | A player back after missing team games is priced too high | under | 30% |
| O9 | Teammates out free up targets or carries the line hasn't added | over | 20% |
| O10 | Opposing corners and safeties out: passing and receiving lines too low | over | 25% |
| O11 | Snap share rose last game against his 8-game share | over | 20% |
| O12 | Boom-or-bust players (sd8 / r8 high) are priced too high | under | 25% |
| O11b | O11 second form: last-three volume (targets, carries, attempts) against last eight | over | 30% |
| O3b | O3 second form: the yards-per-catch mismatch measured against that week's position average | over | 60% |
| O7b | O7 second form: how far (not whether) he has beaten his past lines | over | 25% |

## Gate list (fixed before any gate run)

Best five **claims** by search gain, one file each, direction checked: o11 (+0.08), o03b (+0.05), b04b (B4, +0.01 locked; +0.03 unlocked), o07 (+0.01), o02 (+0.00). O3's first form is left out as the same claim as o03b. B8 is left out: its pass went against the written direction.
