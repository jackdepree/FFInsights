# Sharing a pass, and kinds of sack (the CEO, 2026-12-28)

## Sharing a pass in VOE
"To me, it seems like VOE should probably split the credit on a pass ... are we duplicating productivity? ... They should share credit because it's a teamwork system."

**Yes, today VOE duplicates it.** A +2-point completion gives the passer +2 and the receiver +2. That assumes each man alone made the whole play. It does no harm when quarterbacks are compared only with quarterbacks, but it makes passing look twice as big beside backs and defenders. It also lets a receiver keep all of his quarterback's work, even among receivers.

**A flat half each fixes the doubling, not the second problem.** Cutting every target in half leaves receivers in the same order. So (I1596):
1. The two shares always add up to the whole play.
2. **Split by part of the play,** not a flat half (WAR already does that): the throw and catch over expected, then the yards after the catch.
3. **Each part's share comes from who it follows** when passers and receivers change partners, on earlier seasons. A lead: yards after a short catch weigh 0.36 on the receiver's own past against 0.10 on his teammates' (F1265).
4. A replacement level must be chosen with it. Without one, most quarterbacks fall below zero (they keep every sack whole; [`books/BOOKS.md`](books/BOOKS.md)).

**The fallback is half each,** if the learned shares don't beat it.

## Kinds of sack
"If a sack happens under 2 seconds, or with a blitz, or when we thought there would be a pass, does that mean the sack was easier to get? And do those types of sacks carry with a player better than just a normal sack?" (H399; easier to get is H394.)

**The CEO's rule for grain:** "anything that we find that follows a player, we should keep that as the calculation, and we should find the most narrow grain and definition of each measurement possible ... if that happens to be a better predictor of the future, then we should use that. And if it doesn't, then that means it's ambiguous and a sack is just a sack."

**How it works in practice:** split one step at a time; keep a split only if it forecasts next season better than the coarser number on seasons it hasn't seen. A split that fails because there are too few sacks is "can't see it", not "no difference".

**What the data records on sacks** (counts only, no results): rushers sent, on all of them (5 or more on 438 of 1,392 in 2024); the pass's chance beforehand, on all (80%+ on 790 of 1,392). **Time is missing on 97% or more,** so "under 2 seconds" can't be read directly. Stand-ins: yards lost; time on the other pressures.

**Known:** sacks barely repeat for a rusher on a new team (0.13, F1123); hits say more about next season's sacks than sacks do (0.34 against 0.25, F1127); linemen's pressures repeat 0.63 (F9).
