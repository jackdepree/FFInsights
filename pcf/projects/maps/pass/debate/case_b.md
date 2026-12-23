# Pass play, case B: settled after the snap, but only part of it is anyone's

**Labels:** [E] a finding says it; [R] football reasoning; [G] my guess. F = `FINDINGS.md`, H = `HUNCHES.md`. No tests were run; the only new numbers are row counts.

## The case in four lines
The call sets the shape of a pass. The play itself is settled by what people do after the snap. But most of that doesn't repeat, so "made after the snap" is true of one play and mostly false of what we can forecast. What does repeat sits in a few habits: how the QB handles the rush and leaves the play, and where a receiver gets used.

## Where 100 dropbacks go (2024, counts only)
21,030 dropbacks (regular season and playoffs; no spikes or two-point tries): **88 end in a throw** (throwaways included), **7 in a sack, 5 in a scramble**. 31 carry a pressure flag. Median time to throw 2.5 s (middle half 1.9 to 3.1 s).

## The chain

| Step | Who owns it | What we know | How strong |
|---|---|---|---|
| 1. The call: pass, play action, quick game, screen | Offense's coaches; the QB in part | Quick-pass rate repeats 0.70 (F28). Play action adds about 2.6 completion points, not depth (F389). Backups get 1.7 points fewer passes and throws 0.2 yards shorter (F390) | Solid as description |
| 2. The answer: rushers, coverage, box | Defensive coordinator | A defense's calls are consistent (0.46 to 0.53, F387); the tendencies it faces follow the coordinator (F391) | Solid on who calls it; weak on what it does |
| 3. The clock: does pressure arrive? | Shared: offense more than defense; rushers own their pressures, linemen don't | Offense alone adds 2.8% to the next-game pressure forecast, the defense 1.07% more (F313). The QB's own part adds 1.6% (F305). Defensive linemen who move keep 81% of their pressure repeat (F9). A lineman's number is his line's (F10, F114, F502) | Strong for linemen; partial for rushers |
| 4. The fork: throw, escape, throw away, sack | **The QB** | See claim 1 | Strong for sacks and scrambles |
| 5. The target and depth | QB, receiver, and the design | Target share and depth travel with receivers (F1, F640); depth is also the QB's (F21) | Strong |
| 6. Open or not | Receiver in part; defense barely visible | Separation travels (F995), but is seen only when he's thrown to (F996) | Medium |
| 7. Ball arrives and is caught | QB's accuracy and receiver's hands, mixed | Bad throws follow the QB (F186); a receiver's catches over expected are a modest skill (F14); contested catches don't repeat (F643) | Weak |
| 8. After the catch | Receiver in part | Yards-after-catch share: movers keep 75% (F641); for the QB it is large and not his (F186) | Medium |
| 9. Touchdown, interception | Mostly the play | Receiver TD rate is near noise (F642); a QB's interceptions don't follow him (F186) | Strong |

## Why "after the snap", and why that isn't enough
- [E] Before the snap, even with coverage, we remove only 4.2% of the squared error on pressure, 1.2% on sacks, 4.6% on completion; 17 to 19% on time to throw and depth (F25). Knowing pressure happened takes the sack share from 1.2% to 16.8% (F27); in log loss it is 31% against 3% before the snap (F41).
- [E] Feeding each step's *expected* value into the next adds nothing before the snap (F29).
- [R] So the information arrives during the play. That does **not** show people's actions cause it: the leftover also holds luck, alignment we don't chart, and player quality those models weren't given.
- [E] The plan still moves the clock. With a starting lineman announced out, time to throw drops 0.024 s and quick passes rise 1.25 points, while EPA holds (F656); announced absences move pressure +0.02 points a man against +0.85 unannounced (F590, found by looking). [R] Coaches can spend the call to protect a weakness, so a flat result can hide a real one.

## The three claims I'd stake it on

**1. The QB owns the fork.** [E] QBs who change teams keep their scramble rate (repeats 0.81, keeps 103%, F186). Sacks per dropback follow the QB far more than a lineman (H82: QB movers keep 60%, 18 to 106%, in the build's version; a lineman's team 20%). Linemen keep 0 to 26% of their sack numbers (F42). Scrambling and time to throw follow the QB across coaching changes (F565, suggestive).
**Wrong if:** on 2023-2026 QB movers, sacks plus scrambles per pressure keep under a third, or a charter's QB-fault sacks don't repeat for QBs.

**2. A receiver owns where he's used, not how each target turns out.** [E] Share and depth travel (F1: 0.65 and 0.66 for movers against 0.74 and 0.77 for stayers); separation travels better than yards a target (movers 0.55 against 0.20, F503). The result of a target is partly the passer: 0.57 yards a target per yard of gap between old and new QB (F986; the QB with their play-caller and line), and a backup costs receivers 8.1% of their yards (F989). No split of a pass's credit beat simple stats for movers in 22 designs (F1013).
**Wrong if:** some per-target efficiency measure keeps 60% or more on 100+ new movers.

**3. Leaving the script is a trait; doing well off it isn't.** [E] Scrambling is a QB trait (above). For receivers and tight ends, designed and first-read targets repeat game to game at 0.61, later reads, checkdowns and scramble-drill targets at 0.29 (H142), (backs: 0.32 and 0.32), and last season's efficiency tracks the second kind no more than the first (H143, failed). Designed QB runs show a like pattern: runs a game repeat 0.92 for stayers (movers keep 42%), EPA a carry has no spread (F183). [G] So a QB's *rate* of off-script dropbacks will carry to a new team, and his EPA *on* them will not.
**Wrong if:** off-script EPA per dropback repeats as well as first-read EPA, for QBs who move.

## Where our findings disagree
1. **The sack trait moved.** What happens after a pressure was the QB's (repeats 0.42 to 0.45, F33, F40). On the 2023+ pressure provider it repeats 0.08 and the trait sits in the pressure itself (F45). Whole sacks per dropback hold in both. My claim 1 rests on the whole rate for this reason.
2. **Receiver value on a move:** 91% kept in one form (F442), 22% in the shipped one (F626).
3. **Quick passing:** an offense's quick-pass rate doesn't forecast pressure (F31); its time to throw does (+2.8%, F32).
4. **Coverage players:** targets against a defender don't repeat over the receiver's usual share (0.03, F450), yet targets over his group's rate per pass snap repeat 0.80 and travel (F591). Different measures; which one means coverage is unsettled. A missing corner or safety shows no clear cost (F926).
5. **Open catches:** separation follows a receiver (F995), open catches don't (F1014).
6. **Interceptions:** not the QB's (F186), weakly the defensive back's (F19).
7. **The new passer:** a QB's lift reaches his receivers (F986), but the new QB's preseason rating adds nothing to a moved receiver's yards a target (F651). [R] Perhaps a preseason rating misses whatever the lift is.

## What free data can't show
- [E] Who blocked whom (F507). Participation arrives only after the season; FTN one to two weeks late, from 2022.
- [E] Open receivers who weren't thrown to (F996); routes of anyone but the target; per-play separation (only weekly averages); press (F1009).
- [E] The clock on sacks: time to throw is present on only 2 to 3% of sacks (2023-2025 counts), so we never see how long a sacked QB had.
- [R] The QB's eyes. FTN's read code is a charter's judgement, and it drifts: scramble-drill codes went from 1,364 dropbacks (2022) to 2,422 (2025), QB-fault sacks from 839 to 477. [G] Some of that is the charter, not football.

## Where to use the data next
In order. None of these has been run.

1. **Fork ownership with a second witness.** For each dropback 2022-2025: pressure, then sack / scramble / throwaway / throw. Who keeps each rate on a move: QB, linemen, coordinator? Use FTN's QB-fault sack, out-of-pocket and throwaway flags beside both pressure providers. This also settles disagreement 1.
2. **On script against off script** (claim 3). First check the read codes for drift season by season (compare shares within a season only). Then, per QB: off-script rate and EPA on it, stayers and movers, beside the plain sack and scramble rates, with shuffled copies.
3. **What the plan absorbs.** Announced against unannounced absences (lineman, then top receiver): do time to throw, play action and depth shift while EPA holds? Announcement timing is the nearest thing we have to a natural experiment on the call.
4. **Don't** build a link-by-link pass simulator for forecasting yet (F29, F1013). Use the chain to decide whom to credit, and what to carry over for a mover or a backup.
