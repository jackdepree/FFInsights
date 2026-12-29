# How RULES.md was read where it could be read two ways

Written before the answer of the stage named. Each takes the reading that makes a win harder, or says why neither does.

## Stage 1 (before any real share)
1. **The planted pass is judged per part, and both parts must pass.**
2. **"The passer-to-receiver split"** is passer / (passer + receiver). It passes if its average is within 0.07 of the truth and at least 60% of draws are within 0.10.
3. **The after-catch part is fit on completions only** (it is zero elsewhere by construction, and I1628 names completions). The throw-and-catch part is fit on all targets.
4. **"The other way round"** is the first down's step left in the throw part (CHALLENGE.md objection 7). "Any share moves 0.10" covers every share, both parts, on all seasons and on each window the deciding test uses.
5. **Planted total spread and how much of it lasts** are set so the planted full-credit season means match the real ones in spread and in season-to-season repeat (average of passers, 200+ targets, and receivers, 50+). Passers and receivers share one pair of numbers per part.
6. **Noise** is the real part values with whole team-games reordered inside each season.
7. **Ranges on real shares:** refit on 100 simulations from the fitted spreads (parametric bootstrap).

## Stage 2 (before any real forecast)
8. **The plant first uses the true shares.** That is the most the test could ever see, so under 60% closes the answer. At 60% or more it is rerun with shares estimated in each synthetic season, and so is the null, before anything real is opened.
9. **A pair counts only if both men have pooled history**, so rookies are out.
10. **The outcome forecast** is the pair's mean after the season's average targeted pass is taken off.
21. **What carries** (RULES additions, point 6): a man's value a play is the mean of his credit over his targets. Seasons 2019-2024, each with the shares learned before it. Team to team: the season before a change of main team against the season after. Game to game: his odd against his even games. At least 10 targets on each side; the correlation is weighted by the harmonic mean of the two counts. The same rows are used for both rules.

## Stage 3 (before any real causal slope)
11. **Ratings** are each part from the three seasons before (weights 1, .5, .25), shrunk with 200 targets (passer) or 60 (receiver). A man with no history gets the average of low-volume players before. 2016 absences are left out: nothing earlier to rate from.
12. **A design is read for each part apart,** and its plant is judged per part: a part under 60% stays closed while the other may open.
13. **The planted effect** is size x the man's real rating, plus a drifting rest, on whole team-game noise. After the catch it sits on completions only.
14. **I1625 controls:** the other games' pass defense of each opponent, home, and usual linemen missing. Its zero checks are the team's yards before contact a carry (2018 on) and the starter's own last four games against the four before.
15. **I1650's zero check** can't use yards before contact (it isn't recorded by half a game). It uses the team's EPA a run, after less before.
16. **I1627:** completions 2017-2024 (2016 has no earlier passer). "Usual" is the season's mean for the down, distance band and field band. The passer is rated on the three seasons before with other receivers, shrunk with 200 catches. Held: air yards (1-yard steps), location, time to throw (quarter-second steps, with its own step for not recorded).
17. **I1627's plant** is a total effect of 0.44 with 55% through depth. It is found if the total's 90% range and the share's 90% range both exclude zero.
18. **I1627's zero check** takes receiver-seasons whose next season's main passer was not yet theirs, and asks whether that passer's rating moves this season's catches, with the current passer's rating held.
20. **I1625 is read two ways** (RULES additions). "Same kind of throw" keeps the same receivers and compares each one's targets within a depth band (behind the line, 0-9, 10-19, 20+, not recorded); position is fixed with the receiver. A receiver-band is used when both passers threw it. The screen side line (2022-2024) gives screens their own kind. How the mix changes with a backup is never counted or printed (H407).

## Stage 4 (before any real hunch or twin)
19. **"Told from 50/50"** is a likelihood-ratio test at the 80% level on the share fit. **"A man's spread has zero in its range"** is the same test for dropping his two terms.

## Stage 3, after the plants (no causal slope opened)
22. **A null that fires too often also closes a reading.** The design allows a planted zero to be "found" about 10% of the time; I1625 (everything, throw and catch) was found 20% of the time at zero and 60% with the effect, so it stays closed.
23. **H407 runs although I1625 closed.** "After I1625 is read" is taken as: after its verdict, here "can't see it".
24. **H407's first read** is `read_thrown` = "1" among throws with a value. Designed throws (DES), second reads, checkdowns and scramble drills are not first reads, which is the harder reading for the hunch. Blank: 379 throws in 2022, none after.

## Written down AFTER the answer was seen (2026-12-28, found by the challenger's rebuild)
25. **The first down at expected yards.** The after-catch part is the price at the real yards after the catch less the price at the expected yards. At the expected yards, the first down counts only if the **catch point** reached the line (`common.py`, `price`). DESIGN.md's words, "the first-down flag set from each", read as catch point plus expected yards. The other wording moves the shares: throw and catch .43 / .46 / .12 and after the catch .25 / .67 / .08 (passer / receiver / design, the challenger's build), against .52 / .38 / .10 and .16 / .81 / .03. This reading was not chosen before the run.
