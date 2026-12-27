# Verdicts from the limits side

No tests were run.

## 1. Count hurries. **Change.**
Sound: more events of one trait.
- **Changed:** next season's sacks and hits a dropback, forecast from this season's hits and sacks (I820's rate), with and without PFR hurries. Report linemen, edge rushers and inside linebackers apart, because pressure rates partly show who rushes (F9's caveat). Beating past sacks alone doesn't count.
- **Tested in part:** hurries alone predict sacks and hits a season later, 0.44 and 0.47 (F921). Hits already add beside sacks (F1127). Team pressures added nothing (F302, F735).
- **Check:** plant a hurry skill of the expected size. "Defense sum gets worse" needs a number; as written a tie passes.
- **My odds 65%.** Player error down 3% (80% 0% to 6%). Team defense improves too: 10%.

## 2. Stops over what the situation gives. **Change.**
A wrong idea can pass: a linebacker's raw stop rate likely beats a position average already.
- **Changed:** adjusted rate against his own raw rate, all players and movers. Expected stops use only the box, down, distance and field position. A safety's own walk into the box is part of the box count, so report defensive backs apart.
- **Tested in part:** the box lift is the whole defense's (H360), the tackle in front isn't clearly about a good one (H356), light-box stops were unclear on 225 pairs, 47 movers (H359), and unadjusted stops didn't earn a place (I1237, I1238). Splitting stops by role tied (I461).
- **Check:** test box charting by provider.
- **My odds it beats the raw rate: 20%.** +0.3% (80% -1.5% to +2%). Beating a position average: 60%, which proves little.

## 3. Count a targeted pass once. **Change.**
Right aim, but "books balance" fails as written:
- A running back's catch: the split drops back receivers (`war/split.py:75-78`), so the passer gets half and nobody gets the rest.
- QB runs count half, with no one getting the other half (`split.py:65`).
- Linemen and defenders are paid the same play again through plus-minus.
- "Wrong if error moves more than 0.1% either way" would reject an improvement.

**Changed:** carry 50/50 into values, forecast and history, backs included. Require passer and receiver weights to sum to one on every target. Fail only if weekly error is worse by over 0.1%.
- **Tested in part:** season board only (decision 0100). H367: against his own backup whole credit fits better (1.14 against 2.11); across teams half gets the size about right (1.07). Halving isn't clearly truer.
- **My odds as written: 5%** (the sum fails). Changed version passes: 75%. Error 0.00% (80% -0.10% to +0.15%).

## 4. Wide search for conditions. **Reject as written.**
- Ten locked conditions, each confirmed alone, will often pass one by luck: about 40% at a one-sided 5% bar if independent.
- Rediscovering H360 is mechanical: an extra man changes everyone's stops.
- A teammate's sack removes his chance of one. Box and rush counts respond to the play.
- **Tested in part:** F588, F674, H92, I433, H211.

**Changed, if run:** one bar for the whole list (the best found against the best of the shuffles), conditions known before the snap, and nothing that includes his own alignment.
- **My odds something "confirms" as written: 60%.** A real condition that improves VOE: 5%. +0.0% (80% -0.3% to +0.4%).

## My proposal: give running backs their catches
1. **Football:** a back who catches passes is doing part of his job. WAR doesn't see it.
2. **Credit question:** what did the back earn on a throw to him?
3. **Method:** count his targets with his runs, half each with the passer; replacement level from all backs' touches. The half is a stated convention. Assumes it is as fair for backs as for receivers.
4. **Data:** play-by-play and participation, 2016-2024.
5. **How to find out:** WAR's weekly error and the roster-change test. First plant catching skill of the size backs show, and see whether either can find it.
6. **Wrong if:** weekly error is worse by over 0.1%, or the offense roster-change result falls. Calling it a forecast gain needs a range above zero.
7. **Changes:** RB and QB values in WAR. Today back receivers are filed under WR or TE and then dropped (`war/ratings.py:69-90`).
8. **Odds:** passes the no-harm rule 85%; clear forecast gain 15%. +0.3 points on the roster-change test (80% -1 to +2). The order of backs changes noticeably: 70%.

A back's targets keep 60% across a move against 25% for yards a carry (F657), so this adds a steadier part. That is use, not catching skill (F14). I found no test of it.

## The CEO's two doubts

**"There is no way to parse through the noise."** You're right that it can be done across many plays, and by step: after a pressure the result followed the quarterback (F40, old charting). On one play, no test can check anyone's split, and free data doesn't name the blocker or coverage man (I485). Small effects mostly need more plays than players have (F751, H233).

**"Complex methods can't discover complex interactions."** They can find some: blitz with a deep throw is a real pairing (F1019), and a small net beat a lasso in one fantasy test (H274). In VOE and team tests they have mostly tied or lost (F588, F674, F47). Search narrowly and plant the effect first.
