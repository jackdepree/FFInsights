# Proposals from the best-case side

Ranked by how much each would strengthen VOE or WAR. Four, not five. No tests were run.

**Citation fix.** Rounds 1 and 2 wrote F821 and F815. They are I821 and I815, rows in IDEAS. I821: a missing starting lineman costs -0.019 EPA a play; real, doesn't pay; the weakest-link part failed. I815: the synthetic league, now WAR's test bench.

## 1. VOE and WAR count hurries, not just sacks and hits

1. **Football:** a rusher who keeps hurrying the passer is rushing well, though no sack or hit is written down.
2. **Credit question:** which rushers earned the pressure?
3. **Method:** add PFR hurries to the pass-rush credit, weight fitted on earlier seasons. Assumes PFR's charting is steady across teams and seasons.
4. **Data:** PFR weekly defense, 2018-2024, already in use. No approval needed.
5. **Smallest effect (60%):** not known. Plant a hurry skill first. About 950 rusher season pairs (F1127).
6. **Wrong if:** next season's sacks and hits a dropback are not forecast better (range above zero), or the defense roster sum gets worse.
7. **Changes:** VOE rush value; WAR's rusher term (I820).
8. **Odds 70%.** +6% less error on the player (80% +2% to +10%). Team defense moving too: 20%.

**Nearest dead:** F302 (team pressures add nothing beside sacks and hits), F735 (pressure plus-minus adds nothing weekly). **Different:** hurries are a new column inside one man's credit. F9 and F921 make the player result likely.

## 2. VOE run stops over what his situation gives him

1. **Football:** a linebacker gets more stops with eight in the box (H360, +9.5%) and with a good tackle in front (H356, +3.6%).
2. **Credit question:** how much of his stops are his?
3. **Method:** expected stops from box count, down, distance and front teammates ranked on earlier seasons; credit is stops above that. Assumes box and teammates aren't chosen because of him.
4. **Data:** play-by-play and participation, 2016-2024. After the season only.
5. **Smallest effect (60%):** not known. The mover check is weak (H376). Plant H356's size first.
6. **Wrong if:** it doesn't forecast movers' next-season stop rate better than today's position average.
7. **Changes:** VOE run defense for defensive backs and linebackers; WAR reads it.
8. **Odds 30%.** +1% less error (80% -1% to +4%).

**Nearest dead:** F123 (teammates' conditions add little to a player's forecast), I1237 (run defense rebuild lost). **Different:** conditions adjust the expectation snap by snap, and are not extra forecast inputs or new events. A new target.

## 3. WAR counts a targeted pass once, everywhere

1. **Football:** one completion can't be worth its full points twice.
2. **Credit question:** do the books add up?
3. **Method:** carry decision 0100's 50/50 into player values, forward value and saved history; refit the multipliers. No causal claim: the share is a stated convention.
4. **Data:** none new, 2016-2024.
5. **How to find out:** check that each targeted play's credit sums to its EPA, and compare weekly error before and after.
6. **Wrong if:** weekly error moves by more than 0.1% either way, or a play fails the sum.
7. **Changes:** WAR's published values; a new version.
8. **Odds 85%.** Change in error 0.00% (80% -0.05% to +0.05%).

**Already known:** repeat-share tied 50/50; only the board column is split (0100); depth split failed (H364). The forward split was never run. 0100 expects the multipliers to absorb it. That may not be exact: they are shrunk toward 1, and sacks stay whole for the passer.

**Nearest dead:** H364, F1013. **Different:** no better share is claimed. The new target is that books balance. Planted check: give one play a double payment and the sum check must catch it.

## 4. A wide search for what changes a man's own events

1. **Football:** some teammates and looks help a man make plays; others take them away.
2. **Credit question:** under what conditions is the event less his?
3. **Method:** compare each man with himself in the same season, then boosted trees or a causal forest over teammates on the field, box, rushers, down and distance. Find on 2016-2020, lock ten, confirm on 2021-2024. Assumes no hidden play-call reason.
4. **Data:** participation and play-by-play, 2016-2024; several hundred thousand player-snaps by rough arithmetic.
5. **How to find out:** it must first rediscover H356, H360 and planted pairs. If not: "can't see".
6. **Wrong if:** nothing new confirms beyond shuffled copies.
7. **Changes:** confirmed conditions enter proposal 2's expectation, for rush too.
8. **Odds 35%** that one new condition confirms; 10% it improves VOE. +0.3% better fit (80% 0% to 1%).

**Nearest dead:** F588, F674, H92, I433, H211. **Different:** those scored play EPA, team results or role types. This scores a named man's own stops, sacks and hits, against himself. Compare on the same teammates, so the replacement isn't mistaken for the effect (H378).
