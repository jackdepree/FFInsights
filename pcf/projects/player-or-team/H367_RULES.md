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
