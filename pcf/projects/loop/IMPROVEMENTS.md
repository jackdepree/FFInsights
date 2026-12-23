# Improving the loop

One row per thing we notice. Claude adds rows as they come up; they're decided together after lap 3, or sooner if one is costing us.

| # | Date | Seen in | What we noticed | Possible change | Status |
|---|---|---|---|---|---|
| 1 | 2026-12-22 | funnel pilot | Haiku costs five times more per token once a prompt passes 100,000 tokens; most of its requests did | Restart scouts before 100,000 tokens | in the design |
| 2 | 2026-12-22 | funnel pilot | The second wide round and the misses study cost $3.49 and gave nothing that survived | One wide pass, then stop | in the design |
| 3 | 2026-12-22 | funnel pilot | The managing Opus chat cost more that day than both searches together | One card in, one report out; measure the chat's share each lap | measuring |
| 4 | 2026-12-22 | lap 1's card | The stored prop lines mix alternate lines with the real one. Taking the median made "bet every under" look like a 60%+ winner | Before each scorer, a sanity check of the target against a known fact (here: overs should win about half) | trying in lap 1 |
| 5 | 2026-12-22 | lap 1's card | A betting line is a much harder opponent than our own forecast, so "two of three laps must hold" may drop a loop that works | Judge laps against the odds written on each card as well | to decide after lap 3 |
| 6 | 2026-12-22 | lap 1's aim | The CEO's beliefs are about football in general, not about the target. Turning one into a test is a translation that can lose its meaning | Show the CEO the translation in one line and ask "is that what you mean?" | trying in lap 1 |
| 7 | 2026-12-22 | lap 1's scorer | The card's pass rule was written before we knew what the games could show; it would have missed a real edge more than half the time | Run the power check before writing a card's pass rule and odds | trying from lap 2 |
| 8 | 2026-12-22 | lap 1's scorer | The scorer's first version couldn't see which teammates are out, which one of the CEO's beliefs needs | Check each belief against the scorer's columns before building it | trying from lap 2 |
| 9 | 2026-12-22 | lap 1's gate | A column with no 2025 values still "passed" the gate, by leaning every line toward the under | The scorer refuses a try whose column is constant or empty at a stage | for lap 2's scorer |
| 10 | 2026-12-22 | lap 1's football checks | The search's test of QB lift couldn't see a steady lift, because the receiver's average already held his QB | Opus writes the football checks' measures on the card, not the searcher | for lap 2's card |
| 11 | 2026-12-22 | lap 1's result | The betting search found nothing, while the football checks found something useful for fantasy | Aim laps at our own forecasts as well as at the line | to decide after lap 3 |
| 12 | 2026-12-22 | lap 1's audit | One try's column was 96% blank and tested nothing; found only by a hand audit | The scorer prints how much of each column is blank and refuses one with nothing to compare | done in the practice scorer |
| 13 | 2026-12-22 | lap 1's audit | We can't tell "nothing there" from "the loop can't find things" | A hidden plant: a search on data holding a made-up edge the searcher isn't told about (last lap's search cost $1.45) | **done, passed** (two of three found, no false claims; the CEO, 2026-12-22: \"Please continue the hidden test for scrimmage 2.\"). [`HIDDEN_TEST.md`](HIDDEN_TEST.md) |
| 14 | 2026-12-22 | lap 1's audit; Anthropic's automated research has a monitor read each method before it runs | Both broken tests were code that ran cleanly and asked the wrong question | A second, cheap session reads each batch of tries against its claim before scoring | for lap 2 |
| 15 | 2026-12-22 | lap 1's audit | "Two of three laps must hold" would drop a loop that works, since a betting lap has a 10% chance | Judge three things: finds the hidden plant, no false claim survives, and gains against the odds on the cards | proposed; replaces #5 |
| 16 | 2026-12-22 | lap 1's result | The line is hard to beat head on, and our own receiver forecast ignores QB lift | Lap 2 improves our receiving-yards forecast, then takes it to the line | proposed |
| 17 | 2026-12-22 | the hidden test | The scorer doesn't print which way a column pushes; "big favourites" passed the search bar backwards | Print each column's fitted sign beside the claim's direction, and fail a pass that goes the wrong way | for the next scorer |
| 18 | 2026-12-22 | the hidden test | The missed edge (short rest) was a column in the dictionary that no try used | Before its own ideas, the searcher lists every group of columns no try has touched and gives each one plain try | for the next card |
