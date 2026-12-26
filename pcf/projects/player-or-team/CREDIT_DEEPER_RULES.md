# Going deeper on credit: runs, defenders, receivers (rules)

Written 2026-12-25, before any of these tests. The CEO: "Please proceed to build tests that go deeper and don't forget to test the defense." 2016-2024 unless said; nothing from 2025 or 2026.

## A. Who earns a run (H368, the CEO 30%; I1246, I1247)
- **Plays:** backs' runs, fumbled snaps, kneels and two-point tries out. Down, distance, field position and shotgun held; the defense each season held.
- **The model:** each run is the back, the men blocking (every lineman, tight end and fullback on the field), the quarterback, the play caller, and luck. All four are fit together, so each is judged by what happens when he changes and the others stay.
- **Each one's share** is how much of the lasting difference between runs is his. The four add to 100%.
- **Decides:** yards, capped at 10, because the claim is about a normal 5-yard run. Beside it: points added.
- **Held:** the order is line, back, call, quarterback, and the line is ahead of the back in 90% of draws. **Failed:** any part of that order is reversed in 90% of draws. **Unclear:** anything else.
- **I1246 (line largest):** held if the line leads all three others in 90% of draws.
- **Mobile quarterbacks:** the same shares for the half of runs with the most mobile quarterbacks and the other half. A look.
- **I1247:** a back's gain for a quarterback one step more of a runner (designed runs and scrambles a game, from his other games), with the back, line and caller held. Held if the range is above 0 in points a carry.
- **Can it see it?** Made-up runs on the same lineups: equal shares, the CEO's shares, and no quarterback part.
- **What it can't say:** a share here is who makes a difference when he changes. If every line were equally good the line would get nothing, though no run works without one. Receivers' blocking is left out. A caller is mostly seen when he changes teams.

## B. The defense and the line (I1249's second half)
- **Defenders, the team's part,** as for receivers: a man's rate in half the games against his own in the other half and his teammates' at the position. Every defender with 200+ snaps.
  - Rushers (linemen, linebackers): hits and sacks a pass snap. Run defense (linemen, linebackers): tackles for loss and stops a run snap. Defensive backs: passes broken up or picked a pass snap.
  - **Over half his team's:** range above 0.5. **Under half:** range below 0.5. Otherwise unclear.
  - The trap: one man's tackle is another's missed chance, which pulls the team's part down.
- **What the unit loses** when a regular (60%+ of snaps before) misses a game: points allowed or scored, opponent adjusted, by position. For linemen, the same quarterback both times. **The fake date:** the game before he went out.
- **Do our numbers know who matters?** Defenders in the top third of their position's rate against the rest: is the loss bigger?

## C. Receivers who change teams (I1250)
- 40+ targets, then 30+ for a different team the next season, 2009-2024. His old team's other receivers, that season and the one before.
- Same rule as I1248: held if the error removed is all above 0 and beats 18 of 19 shuffles; failed if the range is all under +2%; unclear otherwise. Made-up careers first, with no team part and half.

## D. What a top receiver gives beyond his targets (the CEO's ranking, H369)
Not run: it waits for the CEO's confidence. The offense's loss without him, same quarterback, less the fake date, split into parts that add up to the whole:
1. **Pull on coverage:** teammates' targets on first and second down, and runs up to 9 yards.
2. **Quarterback comfort:** sacks, throwaways and scrambles, any down.
3. **Moving the chains:** targets on third and fourth down, his included.
4. **Blocking:** runs of 10 or more.
5. **His own early targets,** apart, since the question is what he gives beyond them.

**Held:** the four come back in the CEO's order (1, 2, 3, 4), with the first ahead of the second in 90% of draws. **Failed:** any part of the order reversed in 90% of draws. **Unclear:** anything else. Beside it: light boxes and deep safeties with him in and out.
