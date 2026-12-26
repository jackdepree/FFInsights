# H367: does WAR give quarterbacks too much credit?

Rules written 2026-12-25, after the CEO's 70% (Claude 65%) and before the test. The CEO: "I think we might be assigning too much credit to the qb."

**The question:** when a starter goes out, does his offense fall by as much as his season value says?

**Seen before:** across all positions, unsized values ran at about 0.4 of what a missed game costs (F743). The forward value counts 26% of a quarterback's rating (F742).

- **Data:** play-by-play 2009-2024 (receivers' names on incompletions start in 2009), regular season. Team-seasons where the main starter has 6+ starts and someone else starts 1+.
- **His value:** the board's recipe, in points a game over replacement: half of a targeted pass, all of a sack or throwaway, half of a run, fumbled snaps out.
- **Actual fall:** the offense's points added a game in his starts less in the others' starts, each game against what that opponent usually allows.
- **Luck taken out:** a season's value includes good luck, and the same luck is in his offense's points. So his starts are split in two at random. One half says how good he is. The other half gives the value and the offense's points that are compared. Averaged over 20 splits.
- **The number that decides:** the fall that shows up for each point his value says he is worth over his backup. 1 means the board is right. Range 90%, by team-season.
- **Held:** range all below 1. **Failed:** range all above 0.8. **Unclear:** anything else.
- **Beside it:** passing and running apart; the same with whole credit for passes and runs; with full credit for runs; his whole season against the fall, luck left in.
- **Can it see it?** Made-up seasons where the true share is 1 and 0.6.
- **A trap:** he gets half of a pass, but when he goes out the whole pass changes. If all of a passing game's change is his, the number reads near 2, not 1. A number above 1 would mean the board gives him too little.

**Added after the first result, before this run (a look, deciding nothing):** the deciding number compares him with his own backup, so credit that belongs to good teammates cancels out: the backup gets it too. So a second question: when a starter's value is a point higher than another team's starter, how much higher is his **backup's** value on the same team? That share is the team's, not his. And how much of the point does the offense lose without him?

---

# Results (2026-12-25)

**Failed by the rule, and it lands on the other side of 1.** 313 team-seasons, 2009-2024.

| What the board counts | Fall in the offense for each point he is worth over his backup | Value says, a game | The offense falls |
|---|---|---|---|
| **Half a pass, half a run (the board; decides)** | **2.11 (1.89 to 2.36)** | 1.6 points | 3.4 points |
| Half a pass, a whole run | 1.95 (1.74 to 2.19) | 1.7 | 3.4 |
| Both whole | 1.14 (1.03 to 1.25) | 3.0 | 3.4 |

- Passing apart 2.09 (1.79 to 2.45); running apart 2.42 (0.53 to 4.29), too wide to read. 2009-2016 2.31, 2017-2024 1.98.
- **This is mostly the trap written down before the test:** the board gives him half of a pass, and when he goes out the whole pass changes.
- Separate code, luck left in: 2.19 against 2.13.
- Made-up seasons: a true share of 0.6 was called held 7 times in 8. A true 1 was found at 1.02, and called failed or unclear, never held.
- Other starters rest or get hurt at the same time, which adds to the fall.

## The look: where the CEO's doubt does show up
Comparing him with his own backup hides good teammates, because the backup has them too. So, across teams, for each extra point one starter is worth over another:

| | The board (half and half) | Whole credit |
|---|---|---|
| **His backup is worth more too** | **0.48 (0.29 to 0.70)** | 0.49 (0.30 to 0.70) |
| The offense loses without him | 1.07 (0.66 to 1.48) | 0.59 (0.34 to 0.81) |

- **About half of what separates two starters belongs to their teams.** That is the CEO's point, and the rule's number couldn't see it.
- **Half credit gets the size about right** on average (1.07). It can't fix the order, because it halves everyone alike. A quarterback with great teammates still ranks too high.
- This was run after the first result, so it is a lead with its own test to come (I1248), not a finding.

Code: [`h367.py`](h367.py), [`h367_check.py`](h367_check.py).
