# Who owns a sack (brainstorm, 2026-12-28)

**Why now.** VOE gives the passer every sack whole. Sharing completions and not sacks sends most passers below zero (`war/books/BOOKS.md`: from +13.8 wins to −26.4).

## The CEO's splits, in their words
> "For a quick sack, I think it depends on shotgun or under center. For a shotgun play call, I am 30% confident that 60% of the blame goes to the oline and 30% goes to the quarterback and the 10% goes to the play caller. When the qb is under center I am 20% confident that 80% of the sack credit goes to the oline and 10% to the quarter back and 10% to the play caller. Those percentages were for a quick sack. After four seconds, I would shift about 40% more blame onto the quarterback for both under center and shotgun alignments."

> "Free Rusher (Unblocked Blitz): Quarterback: 45% | Offensive Line: 35% | Play Call: 15% | Receivers: 5%. Why: An unblocked blitzer is almost always a protection identification error, not a physical blocking loss. Before the snap, the quarterback and center are jointly responsible for setting the "Mike" point and sliding the protection toward overload looks. How to shift the split: Give the bulk of the blame to the QB if he failed to recognize an obvious pre-snap mugged linebacker or failed to throw his built-in "hot" route (which is the receivers' 5% share—running the hot adjustment cleanly). Shift the bulk of the blame to the Offensive Line (or RB) if the protection call was right, but a guard turned the wrong way on a twist or a running back missed his blitz pickup assignment. The play call takes 15% if the offense called a pure play-action dropback with no hot answers into a zero-blitz tendency."

> "Scramble Gone Wrong (Leaving a Clean Pocket): Quarterback: 85% | Receivers: 10% | Offensive Line: 5% | Play Call: 0%. Why: When a quarterback bails out of a clean, well-formed pocket early ("ghost pressure") and runs straight into a stagnant pass rusher who had already been washed past the arc, the quarterback manufactured the sack himself. The minor shares: The receivers take 10% if the quarterback initially hesitated because his primary reads were covered, and the offensive line takes 5% because once a QB leaves the launch point, blockers can no longer see where he is to maintain leverage."

| Sack | Quarterback | Line | Play call | Receivers | Row |
|---|---|---|---|---|---|
| Quick, shotgun | 30 | 60 | 10 | 0 | H408 |
| Quick, under center | 10 | 80 | 10 | 0 | H409 |
| After 4 seconds, shotgun (our reading: the 40 points come from the line) | 70 | 20 | 10 | 0 | H410 |
| After 4 seconds, under center (same reading) | 50 | 40 | 10 | 0 | H410 |
| Free rusher | 45 | 35 | 15 | 5 | H411 |
| Left a clean pocket | 85 | 5 | 0 | 10 | H412 |

They also named players: "Sam Darnold leads the NFL in self-inflicted sacks among full-time starters (11 QB-fault sacks, or 3.4% of his dropbacks), while rookie Fernando Mendoza holds the highest rate of turning pressure into sacks (36.0%). On the flip side, Deshaun Watson and Justin Herbert absorb the highest volume of sacks that actually belong to their offensive lines". **Not checked:** these are this season's numbers, and no test reads 2026.

## What our data can pick out (row counts only, regular season)
| Needed | What we have |
|---|---|
| Shotgun or under center | Yes, charted 2022-2024: 3,389 shotgun sacks, 543 under center. Formation is also there from 2016 |
| **How long he held the ball** | **No.** Time to throw is blank on sacks: 73 filled of 4,021 in 2022-2024, none before 2023. "Quick" and "four seconds" can't be told apart |
| Free rusher | Not marked. Blitzers and rushers are counted, but not who went unblocked |
| Left the pocket | Yes, charted 2022-2024. "Clean" only roughly, from the pressure flag, and that is blank on sacks before 2023 |
| The charters' own view | `is_qb_fault_sack`, filled on all 4,021 sacks 2022-2024. Its values have not been looked at |

So the kinds of sack that matter most to the CEO need **a person watching**. Three extra answers on each sack in the CEO's charting would do it: seconds held (under 2.5, 2.5 to 4, over 4), whether the rusher was blocked, and whether the pocket was clean.

## What we already know, against and for
- Sacks per dropback follow the quarterback more than the line (F20), and a lineman who moves keeps little of his sack rate (F42).
- An earlier split: the pressure is about half the quarterback's, and what happens after the pressure is his (F33, F40). On the new provider's charting since 2023 that second part doesn't repeat (F45), so it isn't settled.
- These lean against a line share as large as 60% to 80%, taken over **all** sacks. Quick sacks could still differ: nobody has separated them.

## The order, by what should carry (the CEO's priority, 2026-12-28)
"We want to prioritize the ones that carry from team to team and from game to game more than the plain rule." The plain rule here: the whole sack to the passer. The order is a judgement from past findings; the splits haven't been tested.
1. **H412, leaving a clean pocket.** Mostly the quarterback's, and his sacks go with him to a new team (F20). Two of its three pieces are in our data.
2. **H408 and H409, shotgun against under center.** Testable by formation, without "quick". The line's part should go to **the line as a unit:** a lineman who moves keeps only 0% to 26% of his sack numbers (F42).
3. **H410, holding the ball.** Probably carries well, but it needs charting by hand.
4. **H411, the free rusher.** Needs charting by hand, and a mistake in calling the protection may belong to that week's plan more than to any man.

## Can we get time to sack? (checked 2026-12-28)
The CEO: "Is there any way we can add time to sack into our data?"

| Way | Verdict |
|---|---|
| Our play-by-play participation file | No. Time to throw is filled on 99% of passes that aren't sacks, 2022-2024, and on 73 of 4,021 sacks |
| The game clock in play-by-play | No. It gives the clock at the snap, not when the play ended |
| Pro Football Reference pocket time | By quarterback and season only, seconds until a throw or the pocket collapses. It doesn't say whether sacks count. Already cached; a weak backdrop, not a sack's time |
| Next Gen Stats | They measure it, and publish single examples and averages. We found no file to download |
| Big Data Bowl tracking (Kaggle) | Likely holds it for part of 2022, from memory, not confirmed. Experiments only by the CEO's rule, and they lean against Kaggle |
| Guess it from yards lost, rushers and formation | Not yet. A guess can't be checked without some real times |
| **A stopwatch on film** | **Yes.** Our own data, free, and it can be used live |

**How many sacks are needed.** A rough sum, not a test: 200 timed sacks might give about 80 quick ones and 60 long ones. Comparing how often the charters called each the quarterback's fault (`is_qb_fault_sack`), a gap is good to about ±17 points, so the CEO's 40 points would stand out. The 200 must be picked at random from 2022-2024, not from memorable plays.
- It would test H410 against the charters' judgement. It wouldn't show that a split carries from team to team: that needs far more sacks.
- If the 200 work, they can also check whether a guess from the other columns is any good, which could then fill in the rest.
- Not started. H410 also waits for the CEO's confidence.
