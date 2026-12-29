# Sharing a pass: the settled rules (2026-12-28)

Settled by the strategy chat from the design (`DESIGN.md`, 037479b8) and the challenge (`CHALLENGE.md`, 941487fa), **before any outcome was compared or any planted check was run**. Where this page and the design differ, this page wins. Anything not named here stays as designed.

## What is being decided
Does VOE share a targeted pass by **learned** shares, or by a **flat half each**? A tie, or a test that can't see the difference, means half each.

## Settled: the five must-fix items
1. **The planted check uses the sizes we expect.** Passer against receiver: 53/47 on throw and catch, 25/75 after the catch. Each player's effect drifts from season to season, so that planted values repeat about as well as the real ones. Noise is shuffled in whole team-games.
2. **Three ways of forecasting, not two:** (a) flat half with one slope; (b) flat half with separate slopes for the passer and the receiver; (c) learned shares with one slope. **(c) must beat both.** If only (b) beats (a), the finding is "weigh the passer's history differently", and the shares stay at half.
3. **The share fit gets a lasting team effect** beside team-season and a position average. Shares come from the fitted spreads (as in REML), never from the spread of shrunk player values. A player has one lasting effect plus one for each season, and both count as his.
4. **The causal designs block nothing.** Each real slope is reported beside the range the shares predict.
5. **H405 and H406 can't be won on nothing:** see below.

## Settled: the rest
- **Prices:** fit the smoothing model once, on 2016-2024 only, and use it for both parts. Use PCF's own expected yards after the catch; the cached `outcomes.parquet` carries nflverse's, fit on later seasons.
- **The average pass:** take off the season's average for a targeted pass first, then share and shrink what is left. The average is its own line in the books.
- **Throw first, then after the catch.** Centre the after-catch part by depth band on earlier seasons and move the difference to the throw. The first down goes with the after-catch part. Print the shares the other way round too. **If any share moves by 0.10 or more, learned shares can't ship.**
- **New pairs:** a passer and receiver never together in the seasons pooled. The slopes are fit on earlier new pairs. Ranges resample teams.
- **Interceptions** are shared like other throws. "All to the passer" is printed as a side line. The CEO has been asked, and can change this before anything ships.
- **Fumbles after a catch, throwaways charged to a receiver, pass interference:** recorded as open holes, not fixed here. Print the counts.
- **Replacement level** by position for pass jobs only. Runs stay as they are.
- **Counts:** the design's definitions for absences. Mid-game exits also need 5+ dropbacks before the exit.
- Screens are printed as a check: the passer's share after the catch on a screen should be near zero.

## The order of work
**Stage 1. The share fit.**
- *Plant first,* on the real map of who threw to whom: design 20% with a lasting team effect in it, and passer and receiver as above. 100 draws. It passes if the average recovered share is within 0.07 of the truth for all three, and at least 60% of draws have all three within 0.10.
- *If only the design share fails:* publish no design share, and use the passer-to-receiver split alone.
- *If the passer-to-receiver split fails too:* stop the learned shares here. Half each.
- Otherwise open the real shares, with ranges, for each season, and by position.

**Stage 2. The deciding test.**
- *Plant first,* 200 draws, with the whole pass rule. Also a null where half each is the truth: it may pass at most 5% of draws.
- *Under 60% found:* the real answer stays closed, "can't see it", and half each is the choice.
- *Pass:* on new pairs, 2019-2024, (c)'s gain over (a) has its 90% range above zero and is above zero in at least 4 of 6 seasons; its gain over (b) is above zero overall and in at least 4 of 6 seasons; and the all-pairs range is not wholly below zero.
- Beside it: movers, positions, seasons, and the gain with sacks included as VOE would ship it.

**Stage 3. The causal readings: I1625, I1626, I1627, I1650.** Run these whatever stages 1 and 2 say, because the CEO asked for causal work. Plant each first, with noise shuffled in whole team-games; under 60% found, the real answer stays closed.
- I1625 and I1626 also report the points moved by swapping a typical passer or receiver.
- The sum of the two is reported as loose. It proves nothing alone.
- I1627 says "through the depth and location of the throw". Placement and timing are not claimed.
- I1650 reads the sign only.

**Stage 4. The hunches.**
- **H405 (the CEO 25%).** Contested throws of 20+ air yards, 2022-2024. Plant 55/45: if it isn't told from 50/50 in 60% of draws, or if either man's spread has zero in its range, it closes as "can't see it". Held only if the passer's share is above half with its 80% range clear of half. *Twin, I1629:* every throw of 20+ air yards, 2016-2024.
- **H406 (the CEO 40%).** Picking catches that went a long way would pick by the result, so **the claim itself is not tested on them**. *Twin, I1628:* yards after the catch on all completions under 10 air yards. Held only if receiver over design, and design over passer, each has its 80% range above zero. H406's proposed verdict then leans on the twin and says so. If the design share failed in stage 1, H406 is "can't see it".
- The parts of both claims about ball placement, and about scheme space against tackle-breaking, are not testable with these data.

## After the runs
- The designer writes `RESULTS.md`: a row for every idea, with failures and closed answers included.
- The challenger rebuilds from the raw plays, with separate code: the real shares, the deciding gain, and any causal slope that was opened.
- **Nothing ships from this.** A new VOE version is added beside the old one, and needs the CEO's yes.
- I1660 and I1661 close as the challenger proposed: the share fit and I1650 already cover them.

## Odds before any run (strategy chat)
| Claim | Odds |
|---|---|
| The share fit gives back all three planted shares | 40% |
| The deciding test can see the expected gain | 25% |
| Learned shares ship (I1596) | 10% |
| I1625 / I1626 / I1650 can be seen | 40% / 25% / 20% |
| The mission ends at half each | 90% |

---

# Additions after the CEO's answers (2026-12-28, 18:34)
Written while stage 1's planted check was running and **before any real answer was opened** (the designer's branch at 713b2855). They don't change what stages 1 and 2 decide.

> "When a backup quarterback takes over, the passing game shifts simultaneously toward shorter throws, more screens, and fewer reads—which acts as a major structural confounder in a simple starter-versus-backup causal test. Because play-callers immediately shrink the playbook to protect the backup, a naive comparison of the same receivers with and without the starter attributes scheme simplification directly to the quarterback's individual talent. In causal terms, the coach's play-calling response is a post-treatment mediator: the backup QB causes the coach to call simpler plays, which in turn changes the receivers' target depth, volume, and efficiency. The receiver should definitely share the blame—and on a catchable pass that bounces off his hands, the fault belongs primarily to the receiver (typically 80%–90%), not the quarterback. Yes—on a standard completion, the receiver should take 90% to 100% of the negative value from a lost fumble, while the quarterback keeps his full credit for generating the catch-point EPA."

## 1. The shrunken playbook (I1625)
The CEO is right that this is a step between the quarterback and the result. The design already removes the part every backup gets alike (its free intercept). What is left is the part that grows with the size of the drop-off: a worse backup gets a smaller playbook.

I1625 is therefore read **two ways, both reported, each planted first:**
- **Everything:** as designed. It includes what the coach changed because of the quarterback.
- **Same kind of throw:** the same comparison within bands of throw depth (behind the line, 0-9, 10-19, 20+) and target position. With charting (2022-2024), screens are also held apart, as a side line.

How to read them:
- The distance between the two is the part that runs through the kind of throw. It is a coach's choice and a quarterback's choice mixed together, because a quarterback also picks where to throw. **So neither reading is "his talent" alone,** and we don't call them limits.
- **I1650 is the best check we have on this,** because in a mid-game exit the plan was built for the starter. If it can be seen, it is reported directly beside both.
- Fewer reads can't be held the same before 2022. Say so.
- **Don't print how screens, reads or depth change with a backup.** That is H407, which waits for the CEO's confidence.

## 2. Interceptions, settled by the CEO
**The receiver shares them.** The "all to the passer" line is still printed.

## 3. A ball off the receiver's hands
The CEO's rule: the fault is 80% to 90% the receiver's. We use **85% receiver, 15% passer** on a charted drop, interceptions included. This is a rule of credit, not a claim to test.
- Drops are charted from 2022 only: 51 of 1,235 interceptions in 2022-2024 were charted as drops.
- So it can't enter stages 1 and 2, which need the same rule in every season. **Report it as a side line:** the ten receivers and ten passers it moves most, and the gain or loss in forecasting 2023 and 2024.

## 4. A lost fumble after the catch
The CEO's rule: 90% to 100% of the cost to the receiver, and the passer's credit untouched. We charge **all of it to the man who fumbled** (599 of the 620 were the receiver) and none to the passer. The cost is the play's real EPA less its value as a kept catch.
- This closes a hole: today nobody pays.
- Side line only, for the new VOE version. It doesn't enter stages 1 and 2.

## 5. H407, the playbook shrinks for a backup (the CEO 50%, given 2026-12-28 before any test)
Run it in stage 4, after I1625 is read. It replaces the "don't print" line above from that point on.
- **Who:** the usual passer out for health against his own games, same team-season, by the design's definitions. Benchings are shown beside, not pooled.
- **Three parts, each over the situation** (down, distance, field, score, time): air yards a throw, 2016-2024; the share of his passes that are screens, 2022-2024; the share thrown to the first read (`read_thrown`), 2022-2024. Check first, from counts, what `read_thrown` holds and how often it is blank. If "first read" can't be told from it, the third part is "can't see it".
- **Planted first, each part:** 0.3 yards shorter, +1.5 points of screens, +3 points of first reads. Ranges resample teams. Under 60% found, that part stays closed.
- **Held:** all three have their 90% range on the CEO's side of zero. **Failed:** any part's range is wholly on the other side, or a part that could be seen is shown to be under a third of its planted size. **Anything else: unclear,** naming the parts that were shown.
- The throws' length was seen before (F390, −0.20 yards), so it is a repeat, not new support. Say so.

## 6. What carries comes first (the CEO, 2026-12-28)
> "With all of these beliefs and splits, we want to prioritize the ones that carry from team to team and from game to game more than the plain rule."

Added before any real answer was opened. It makes a win harder, never easier. "The plain rule" is a flat half each for a pass, and the whole sack to the passer for a sack.

**Two measures for every split,** each against the plain rule on the same men and games:
1. **Team to team:** how well a man's value a play before a move lines up with his value a play after it, for men who changed teams.
2. **Game to game:** how well his value a play in odd games lines up with even games of the same season.

Both use correlation, because a smaller share makes smaller numbers and would look steadier for no reason. Ranges resample players. Passers and receivers are shown apart, with positions beside.

**Team to team counts first.** A split can look steady from game to game only because the man keeps the same coach, line and teammates.

**What it changes:**
- **The deciding test (stage 2)** gets one more condition. Learned shares ship only if they also carry at least as well as half each from team to team, and from game to game, for passers and for receivers (the middle estimate at or above zero difference). The planted check runs the whole rule, this condition included.
- **The credit rules** (drops 85/15, fumbles, and later the sack splits) are compared the same way. One that carries better than the plain rule, with its 80% range above zero on team to team, goes first in line for the new version. One that ties or can't be seen stays a side line.
- **Steady isn't the same as right.** A split that carries but doesn't forecast isn't shipped for carrying alone.
