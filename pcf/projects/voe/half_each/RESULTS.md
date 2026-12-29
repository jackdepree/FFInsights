# VOE version 4, half each on a pass: results (2026-12-28)

**Version 4 is built and it fails its gate. It is not in the registry, and it was not saved as a run.** On the roster-change test (can last season's player values, added up over this season's roster, forecast the team?), offense falls from **+11.94% to +8.61%** on 2019-2024: **−3.32 points (90% −6.21 to −0.74)**, wholly below zero. The rule written beforehand says stop. Defense is untouched.

The books are right and passers' values carry **better** than in version 3. What fails is mostly where zero sits: with sacks kept whole and completions halved, the average quarterback drops below zero. Version 3 stays as it is, and a pass is still paid twice.

Half each was never shown to be better than another share; it is `pass_share`'s fallback.

## The gates
| Check ([RULES.md](RULES.md), committed first) | Result |
|---|---|
| 1. The books | **Passes.** On all 156,659 targeted passes of 2016-2024 the two halves equal the play (gap 0). Summed: the play once +21,942 expected points; today +43,885; version 4 +21,942. No other play's credit moved |
| 2. Carry | **Passes.** Passers better, receivers identical |
| 3. Roster-change test | **Fails** (offense, 2019-2024) |
| Version 3 rebuilt from this branch | Equals the saved run `dbad2fdd`: 59,677 rows, every column |
| Version 4's other rows | 51,458 equal version 3's. Only passer and receiver rows differ |
| Player-opportunity's inputs | Unchanged: no existing source file changed, and VOE's caches are byte-for-byte the same |

## What was built
`src/pcf/experts/voe/half_each.py`, beside the old code, with `tests/experts/voe/test_half_each.py`. A targeted pass (not a sack, with a passer and a named receiver, interceptions included) counts half for each. Sacks, scrambles, quarterback runs, passes with no named target, runs, defense and the shrink constants are version 3's. No refit. Its `main()`, which would save a run, has **not been run**.

**The baseline: each gets half of the play's value over what the situation expects**, so zero means what it did and nothing is left unpaid. The other reading (take the average targeted pass, +0.14 points, off first, then halve) leaves that +0.14 paid to nobody and pushes the average passer lower still. It also fails check 3, by more (−4.64, −9.23 to −0.67; looked at after the result).

## Carry
Correlation of a man's credit a chance. Halving alone can't change a correlation, so only the passer's could move.

| | Who | Pairs (players) | Version 3 | Version 4 | Difference (90%) |
|---|---|---|---|---|---|
| Team to team | passers | 33 (22) | 0.082 | 0.167 | +0.085 (−0.001 to +0.160) |
| | receivers: WR 77, TE 21, RB 6 | 104 (81) | 0.058 | 0.058 | 0 |
| Game to game | passers | 302 (87) | 0.474 | 0.515 | **+0.041 (+0.011 to +0.068)** |
| | receivers: WR 697, TE 219, RB 141 | 1,058 (391) | 0.169 | 0.169 | 0 |

By position, receivers (identical in both): team to team WR −0.12, TE 0.24, RB 0.50; game to game 0.11, 0.14, −0.03.

## The roster-change test
| Seasons | Side | Version 3 | Version 4 | 4 less 3 (90%) |
|---|---|---|---|---|
| 2019-2024 | offense | +11.94% | +8.61% | **−3.32 (−6.21 to −0.74)** |
| 2019-2024 | defense | +4.63% | +4.63% | 0 |
| 2019-2024 | both sides | +8.28% | +6.62% | half the offense gap |
| 2017-2018 | offense | −1.32% | +1.97% | +3.29 (−4.70 to +10.69) |

Version 4's offense by season: 2019 +4.5, 2020 +27.0, 2021 +13.5, 2022 +7.8, 2023 +2.0, 2024 +1.2 (version 3: +2.9, +23.0, +23.7, +12.4, +10.4, +3.2).

### Why (looked at after the result: none of this changes the verdict)
[`after.py`](after.py), [`after.txt`](after.txt).
- **It is all in the passer's values.** Version 4's receiver values alone give version 3's number exactly (the test fits its own weight to each column). Version 4's passer values alone give the whole −3.32.
- **Most of it is where zero sits.** A passer keeps all of a sack and half of a completion, so the average passer goes from about 0 to about −0.05 expected points a play, every season. The test counts a passer with no past value as 0, which now means "better than average". With each season's passer average put back at version 3's, the gap is **−1.05 (−2.32 to +0.04)**, a tie.

## Who moves, 2024
Totals are expected points over a man's passing, rushing and catching jobs, pooled over three seasons as published. Each position's 15 biggest rises and falls are in [`report.txt`](report.txt); every man is in [`movers_2024.csv`](movers_2024.csv). **These are version 4's values, which did not pass.**

| Position | Who falls, and why | Who rises, and why |
|---|---|---|
| QB (summed +253 → −1,476) | The best passers: they lose half of what their throws gained and keep every sack. Goff −124, Lamar Jackson −99, Burrow −91, Tagovailoa −84, Josh Allen −83, Mahomes −83 | Passers whose throws lost points, so they now carry half the loss: Thompson-Robinson +13, Zappe +7, Howell +5 |
| RB (−576 → −546) | Backs who gained as catchers: White −8, Perine −7, Achane −6 | Backs who lost as catchers: Pollard +7, Hubbard +6, Sanders +5 |
| WR (+2,475 → +1,240) | Every total halves, so the order barely changes: St. Brown −54, A.J. Brown −40, Jefferson −36 | Only men below zero, halved toward it: E. Moore +14, Mingo +8 |
| TE (+721 → +368) | The same: Kittle −34, J. Smith −22, Andrews −21 | The same: Njoku +2, Dulcich +2 |

**Top 10, version 3 → version 4**

| # | QB v3 | QB v4 | RB v3 | RB v4 | WR (same order both) | TE v3 | TE v4 |
|---|---|---|---|---|---|---|---|
| 1 | L. Jackson | J. Allen | Henry | Henry | St. Brown | Kittle | Kittle |
| 2 | J. Allen | L. Jackson | Gibbs | Gibbs | A.J. Brown | J. Smith | J. Smith |
| 3 | Goff | Goff | Irving | Irving | Jefferson | Andrews | Andrews |
| 4 | Purdy | Purdy | Cook | Cook | Chase | Kelce | Kelce |
| 5 | Tagovailoa | Love | Achane | B. Robinson | T. Hill | McBride | McBride |
| 6 | Hurts | Tagovailoa | Perine | Conner | Lamb | H. Henry | Taysom Hill |
| 7 | Mahomes | Hurts | B. Robinson | Achane | D. Smith | Freiermuth | H. Henry |
| 8 | Love | Milton | Conner | McCaffrey | Nacua | Kraft | Freiermuth |
| 9 | Mayfield | Mariota | J. Hill | Barkley | McLaurin | LaPorta | Kraft |
| 10 | Burrow | McKee | McCaffrey | Perine | Collins | Kmet | LaPorta |

**The quarterback list fails the football check.** Milton, Mariota and McKee make the top 10 on few pass plays (29 to 140, pooled; Mariota partly on his runs) because near zero now beats most starters; Mahomes drops from 7th to 38th and Burrow from 10th to 67th.

**Position averages** (value a chance, 2024, weighted by chances):

| Job | Position | Version 3 | Version 4 | Other reading |
|---|---|---|---|---|
| passer | QB | −0.005 | −0.059 | −0.107 |
| receiver | WR | +0.143 | +0.072 | +0.023 |
| receiver | TE | +0.111 | +0.055 | +0.012 |
| receiver | RB | −0.012 | −0.006 | −0.043 |

## Replacement level for the pass jobs
Expected points a target, 2024 (men under 200 passes thrown or 50 targets caught in 2021-2023; in brackets, everyone).

| Basis | QB | WR | TE | RB |
|---|---|---|---|---|
| Version 4 (zero = the situation) | −0.021 (+0.061) | −0.007 (+0.087) | +0.045 (+0.068) | −0.042 (−0.026) |
| Season's average targeted pass off | −0.082 (+0.000) | −0.068 (+0.026) | −0.016 (+0.007) | −0.103 (−0.087) |
| `pass_share/RESULTS.md` | −0.083 (0.000) | −0.070 (+0.026) | −0.017 (+0.008) | −0.105 (−0.088) |

With the average off, this agrees with `pass_share` to 0.002 (its prices come from a differently fit smoothing model). The gap between replacement and everyone is what matters and is the same on both bases. All seasons are in `report.txt`.

## If WAR were pointed at version 4 (not run, WAR unchanged)
WAR stays on version 3. It reads `points` × `chances` for VOE's passer, back and receiver jobs.
- **Its own values wouldn't move:** season points, replacement and forward value come from WAR's own plays and its own split. Nothing gets halved twice.
- **The weekly forecast (version 7, in use) reads VOE as one column.** Receivers would halve and passers would fall by their sacks' share, which changes the mix inside that column. Its weights would need refitting and re-testing.
- **The board's VOE comparison column, and any flag comparing WAR with it, would change:** most starting quarterbacks would read near or below zero.
- Version 8 (the candidate) drops VOE from the forecast, so only the comparison column would change there.

## Still open (not in this version)
| | Plays | Now |
|---|---|---|
| Sacks | 11,271 | Wholly the passer's; who owns a sack is a separate question |
| Charted drops, split 85/15 | 1,952 (2022-2024) | A side line: didn't clearly carry better |
| Lost fumbles after a catch, charged to the fumbler | 620 | A side line: nobody is charged today |
| Pass interference | 3,300 | No one is credited |
| Throwaways charged to a receiver | 378 (2022-2024) | Counted as targets, so version 4 would halve them |

## The case against
- **The stop may be judging the zero point, not the split.** With the passers' average held, the gap is a tie (−1.05). That was looked at after the result and is not a tested version.
- **The earlier seasons go the other way** (+3.29, very wide), and the loss on 2019-2024 comes mostly from 2021-2023. Six seasons of 32 teams is a small test.
- **The test treats "no value" as zero.** A version of the test that filled a missing man with his position's average would not punish a shifted zero. It is the test VOE is judged on, so it was used as written.
- **The books are on raw credit.** Published values are shrunk (passer 200 plays, receiver 60 targets) and pooled, so a passer's and receiver's published points still don't add to the play.
- **The separate rebuild was written by the same session,** and reads VOE's same two caches.

**Expected and missed** (RULES.md): the passer's carry would move under 0.05 (it moved +0.085 team to team); the roster-change test would tie (it lost).

## Rebuild
From `pcf/` with `PYTHONPATH=src` and `PCF_DATA_DIR` set: `checks.py` (all five, writes `report.txt`, `movers_2024.csv`), `check.py` (books, carry and the stop with separate code, output `check.txt`: −3.32, −6.18 to −0.36 on its own resampling), `after.py` (the looks after the result). Previews of both versions are in `data/interim/voe_half_each/`.

## For the CEO and the strategy chat
1. **Keep version 3 for now, or try half each once more with passers measured against the passer average** (I1700), as VOE already measures defenders against their position? It moves only where zero sits, the halves still add to the play, and it would face the same checks. The idea came from seeing this result, so its odds are marked that way.
2. Sacks: the reason zero moves is that sacks stay whole while completions are shared. Is that the football answer you want, or should the sack question come first?
