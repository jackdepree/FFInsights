# How much credit should a quarterback's legs get? (I1244, H364 to H366)

Rules written 2026-12-25, after the CEO's odds (25%, 25%, 65%) and before any test.

The CEO, on Daniels third and Hurts tenth: "I think we might be assigning too much credit to the qb. I wonder what ways we can tests if the qb actually increases the efficiency just as much as a rb; or how does a run by a qb compare to a run by a running back? If running the ball is bad in general for points or winning, but just gives play credit to a qb should it really increase their war?"

**Too much credit** is recorded as H367. Its test waits for the CEO's confidence.

## I1244: a quarterback's run against a running back's
- **Data:** 2016-2024 regular season; kneels and two-point tries out. A back is anyone who isn't a quarterback, receiver or tight end. Sneaks (a quarterback's designed run with 1 yard to go) apart.
- **The number that decides:** points a run, a quarterback's designed run less a back's, same team and season, same down, distance and field position. Range 90%, by team-season.
- **Held:** range above zero. **Failed:** range all under +0.03. **Unclear:** anything else.
- **Beside it:** the same in win chance; sneaks; scrambles against a back's run, and against all the other dropbacks in the same spot; and how much of a season's points from running, and from passing, shows up in his offense the next season.
- Claude: 85%, middle +0.10. Seen before: designed runs beat other runs by +0.11 (F183).

## H364: credit split by depth
- **Table:** under 2 air yards 15% to the quarterback; 2-9 45%; 10-19 50%; 20+ 65%. No depth recorded: 50%.
- Each man's season under the table, and under 50/50, forecasts the same thing: his next season's points a target (receivers, 50+ targets) or a dropback (quarterbacks, 200+). 2009-2024 throws, forecasts 2013-2024 from earlier seasons only.
- **The number that decides:** the average of the two gains (quarterbacks, receivers), range by resampling players.
- **Held:** range above zero and better than 19 random tables. **Failed:** range all under +0.5%. **Unclear:** anything else.
- **Can it see it?** Made-up seasons where the table is true.
- **Beside it:** receivers whose main quarterback changed; the jump-ball row, 2022-2024, as a look.

## H365: most of the lift is what his legs open up
- **Runner score:** a quarterback's own runs (scrambles and designed) as a share of his plays, from his other games that season and the season before, 100+ plays.
- **Same team and season, games with different starters**, 2006-2024. How three things change with the starter's runner score, in points a game over the situation's average: his own runs; the backs' runs; passes and sacks. His accuracy (completions over expected, other games) held.
- **The number that decides:** the backs' and passing change as a share of the total. **Held:** range above 50%. **Failed:** range all under 50%. **Unclear:** anything else, or a total that doesn't clear zero.
- **Beside it:** the same team across neighboring seasons.

## H366: less man coverage against a running quarterback
- 2018-2024 dropbacks with coverage charted. **Running quarterback:** runner score in the top quarter of that season's starters.
- **The number that decides:** the same defense's man rate against them less against the rest, that season; down, distance, field position and offense personnel held. Range by quarterback.
- **Held:** range below zero, and lower than all 19 shuffles of who is a runner. **Failed:** range all above -1 point. **Unclear:** anything else.

## The board
The CEO said yes, so the season value counts his runs. Today he gets half of a targeted pass and would get all of a run, while his blockers get nothing. The board is shown with his runs at full and at half credit; H367 decides which is right.
