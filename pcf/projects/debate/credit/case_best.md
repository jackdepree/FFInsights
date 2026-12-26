# Best case: split the play by stage, then by who owns it

**Claim.** Free data can't say who did what on one play. It can say, play by play, **what happened at each step**, and across plays, **whom each step follows**. Credit should be built that way, and judged on what it predicts when lineups change.

## What today's split does

- **VOE** (`voe/values.py`) gives each player one job number (QB completion over expected, receiver yards after catch over expected, back yards over expected, rushers' sacks and hits, defenders' breakups and tackles for loss). Each is set against a position or league rate, then shrunk. No teammate or opponent enters it. Linemen get none.
- **WAR** (`war/ratings.py`) gives the passer a dropback's whole EPA (expected points added: how much a play changed the points we expect) and gives the receiver the same EPA again. Linemen and defenders get a plus-minus (a regression on who was on the field) on that EPA too. So one play is paid out several times.
- The 50/50 QB-receiver split (`war/split.py`) changes only the season board, not the forecast. The team's share is a label, "never an adjustment" (`war/team_part.py`).

## The split I propose

Cut each play into stages. Each stage's value is the change in expected points it caused, so the stages add to the play.

- **Pass:** before the snap; pressure or not; the ball out (depth, accuracy); the catch; after the catch.
- **Run:** yards before first contact; after it.
- Each stage goes to the group it follows. What we can't divide stays in a named **shared** pot (the line, the unit). We publish the pot, not invented fifths.

## Question by question

**1. Who gets a sack?**
- *Wrong today:* the line's plus-minus and the QB share one lump.
- *Method:* split at the pressure. This is mediation: value the step that leads to the outcome, then what happens after it.
- *Record:* the real pressure removes 31% of a sack's uncertainty (F41). After it, a QB's part repeats 0.42 and movers keep 99%; a lineman's keeps 2% (F40). Rushers' pressures travel and forecast sacks better than sacks do (F9).
- *Assumes:* pressure is measured the same way each year. It isn't: on 2023+ data the QB's trait moved into the pressure part, and after-pressure repeat fell to 0.08 (F45). The split must be refit by provider.
- *Fair comparison:* the same QB behind new lines, the same rusher against new ones.

**2. Lineman or line?**
- *Wrong today:* a one-season plus-minus per lineman, 60% of it team (F753).
- *Method:* credit the line first. Divide only where a man goes missing.
- *Record:* a lineman's value is his line's; adding single linemen to offense loses points (F446). Losing one adds 0.49 points of pressure (F500) and costs 0.019 EPA a play (F821).
- *Assumes:* absences late in the week are close to a surprise, and the backup is the honest comparison.

**3. Line or back?**
- *Method:* before and after contact, and expectations that see the blocking.
- *Record:* the runner owns yards after contact (F11). Rushing over expected repeats 0.28 when the expectation sees the handoff, 0.11 when it doesn't (F12).
- *Honest limit:* we can't yet say who owns a stuff or an 8-yard run; planted answers were not recovered (F1285). Those go in the pot.

**4. Quarterback or receiver?**
- *Wrong today:* both get the whole play.
- *Method:* movers (one player, new surroundings) and QB changes under the same receiver.
- *Record:* receivers' yards-after-catch values travel (91% kept); QB and back values don't (F442). VOE's shipped receiver EPA per target keeps only 22% (F626). Pooled, short-catch yards after the catch are mostly the receiver's (F1265). A top receiver's points per target are 91% shared by teammates (F1143). QB depth follows him, but less under a new coordinator (F1300).
- *So:* split by stage: throw to the passer and play-caller, after-catch to the receiver.
- *Assumes:* a move is unrelated to that year's luck. Coaches choose who moves, so this is the weak point.

**5. What is a man worth to his team?** Not the same as who owns a trait.
- *Method:* absences, matched to the same team's recent form. Not plain before-and-after, which mostly measures the bounce back to normal (F555).
- *Record:* a starting QB costs 0.059 EPA a play, 3.1 points (F633).
- *So:* absences set the size of each position's WAR. Traits set the order within it.

**6. Player or scheme?** Coordinator and head-coach changes, with matched teams that didn't change (F1300, F1301). Say "goes together" wherever football never changed the thing.

## Interactions and conditions

Complex methods belong here, but not as a free network on raw EPA. That has lost (F47).

1. **Search on stage outcomes**, not EPA: pressured or not, caught or not, stuffed or not. Less else is mixed in.
2. **Search wide on early seasons** (boosted trees over player traits, box, depth, blitz). Write the top few down and lock them.
3. **Confirm on later seasons**, one test each.

What counts as found:
- it beats shuffled copies in which partners are swapped;
- it keeps its sign in seasons that didn't pick it;
- it moves when the partner is absent;
- a fake effect of the expected size, planted in real data, is recovered. If it isn't, the answer is "can't see", not "no".

Such things exist: blitz with deep throw is a true pairing (F1019); a two-way tight end draws 0.13 fewer men into the box (F1284); linebackers' tackles depend on the box and the tackle in front (H360, H356). Other pairs of calls add nothing (F1019). The hunt should be narrow and patient. Confirm a **type** of player in a **type** of situation, not one player on one play.

## How we know a split is right

Nobody sees the truth, so a split must earn it. Five locked tests:

1. **The books balance:** credit sums to the play.
2. **Movers:** it predicts his new team better than today's numbers.
3. **Absences:** the value lost matches the value credited.
4. **Placebo:** it shows nothing on plays he could not affect.
5. **A fake league** with known true credit and our noise (F815): the method must recover it.

Skill in EPA shows only in sums (F751): a 0.08-per-play difference needs hundreds of plays. So a single play's credit is a **rule**, and only the season sum is testable. So the noise on one play stays, but a player's share can be estimated across many, with a range.

## Surest, and most exposed

**Surest:**
1. Pressure splits sack credit: rushers before, the QB after (F9, F40, F41), provider caveat noted.
2. Single linemen should not get separate credit from ordinary plays; the line should, with absences to size it (F446, F500).
3. Paying QB and receiver the whole play is wrong, and the after-catch part is largely the receiver's (F442 on movers; F1265 pooled).

**Attacked hardest:** that the stage split will forecast better than the simple numbers. Whether it adds points to WAR's forecast is unproven: cleverer splits have often tied. I put it near one in four.
