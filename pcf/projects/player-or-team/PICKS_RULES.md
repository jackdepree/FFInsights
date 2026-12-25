# What follows a player to a new team: the rules for H343 to H346

2026-12-25, before anything is measured. The picks, the fixed lists and the readings of drop share, time to throw and screen share are in [`KICKOFF.md`](KICKOFF.md), "The CEO's picks". This fills in the rest. A change after step 2 below is written here with its date and reason.

## Who counts
- **Seasons:** pairs of back-to-back regular seasons inside 2016-2024. 2025 is never opened. A source that starts later uses the seasons it has, and the report says which.
- **Mover:** his main team (most snaps) in the second season differs from his main team in the first. A season split between two teams counts only for the team he played most for, using his numbers there. **Stayer:** same main team in both.
- **Receivers:** WR and TE with 30+ targets in both seasons. **Pass rushers:** defensive linemen, and outside linebackers who rushed on more than half of their pass-play snaps in the first season, with 150+ pass-play snaps in both.
- A stat that is a rate of something else (drops, yards per catch) uses the same players. No stat gets its own minimum after its number is seen.

## The number
For each stat, the **mover correlation**: last season on the old team against this season on the new one. Each number is first centered on its position and season (WR, TE; interior line, edge), so position alone can't make a stat look as if it travels.

**The main sample is the same players for every stat on a list**, those with all of the list's stats. If that leaves under 60 movers, each stat uses all the movers it has, and the report says so.

## The four tests
**H343 and H345 (most):** the average mover correlation of the CEO's three, minus the average of the rest of the list. **H344 and H346 (least):** the rest minus the CEO's three. Averages are of the correlations, equally weighted.
- **Held:** the 90% interval (players resampled whole, 2,000 draws) is above zero. **Failed:** it's below zero, or the gap points the wrong way and the interval's top is under 0.05. **Unclear:** anything else.
- All four are reported however they land. Four tests means about one in five chances of a lucky "held" if none were true, and the report says so.

## Beside them, not deciding
1. **The share kept:** mover correlation over stayer correlation. A stat can follow him weakly because it's noisy (stayers don't repeat it either) or because it belongs to the team. Shown only where the stayer correlation is 0.20 or more.
2. The same four gaps using the share kept. If a pick holds on one reading and not the other, say which.
3. Each position on its own, each stat's rank, and how many of the CEO's three land in the true top or bottom three.
4. Stats that are nearly the same thing (target share and share of receiving yards; pressure rate and QB hit rate): the gap with one of each pair left out.
5. Drops per catchable ball beside drop share.

## Checks before the real numbers
- **Planted:** on the real players and sample sizes, build stats where the three really do travel better by 0.10 and by 0.20, and where they don't. Report how often the test finds each, and how often it's fooled (should be about 5% on the held side).
- **Shuffled:** movers matched to another mover's next season must give correlations near zero.
- **A known number:** target share and target depth for movers should land near F1's 0.65 and 0.66 under F1's own rules (40+ targets).

## What was seen before
The receivers' new-team numbers for screen share, separation, yards per route run and the other passing-yard stats are unread, sealed in the chain test's grid model. **Don't open the sealed files:** measure from the data. Once this test prints them they're no longer unseen, so the grid model can't be scored on them again. Target share, target depth and pass rush were partly seen; each hunch's row says what.

## What it can and can't say
This finds what goes with a player, not why. A mover isn't picked at random: teams sign men for jobs they already do, which makes some stats look as if they travel. So the words are "follows him", never "is caused by him".

## The order
1. Definitions, sources and code written and committed; counts of players only.
2. The checks run and committed.
3. The real numbers, once. Then the report.
