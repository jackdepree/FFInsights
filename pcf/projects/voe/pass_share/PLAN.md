# Sharing a pass in VOE: the plan for two sessions (2026-12-28)

**The problem.** A +2 point completion gives the passer +2 and the receiver +2, so VOE counts it twice. Background: [`war/SHARE_AND_KINDS.md`](../../war/SHARE_AND_KINDS.md), [`war/books/BOOKS.md`](../../war/books/BOOKS.md).

**The CEO, 2026-12-28:** "Please start the sonnets sessions for voe, please let them explore causal methods and inference and record their results. Please come up with at least two ideas that relate to causal methods and include them into the plan of the sonnet sessions."

## The CEO's splits (H405, H406)
> "On a deep ball into tight coverage, split the credit roughly 55% to the quarterback and 45% to the receiver as a baseline, then shift the share based on ball placement versus catch difficulty. On a short catch taken 40 yards, assign roughly 65% of the credit to the receiver, 20% to the play design (and downfield blockers), and 15% to the quarterback as a baseline, then adjust based on whether the play succeeded through scheme space or individual tackle-breaking."

**Neither is tested until the CEO's confidence is written in its row.** Until then they may be used only as one fixed candidate in the design, not scored on their own.

## What we want
1. The shares of one pass always add up to the whole play: passer, receiver, and a third part for the design, the blockers and luck.
2. The throw and catch are shared apart from the yards after the catch.
3. **The bar:** a flat half each. The learned shares replace it only if they forecast next season's passer and receiver values better. If they tie, half each is used.
4. VOE and WAR stay distinct. This changes VOE only.

## Causal ideas to put in the plan
Forecasting asks what repeats. These ask **who made it happen**: change one man, hold the rest, and see how much of the play moves.

**I1625: the quarterback goes out, the receivers stay.** When a starter misses games through injury, the same receivers catch from someone else. For each receiver, compare each part of the pass with and without the starter, set against the gap between the two passers' ratings from before. How far a part moves for each point of that gap is the passer's share of it.
- *Must read zero:* the same team's yards a carry before contact, and the part's trend in the games before the injury.
- *Threats:* benchings (leave them out: he was benched because it was going badly), the line getting hurt too, a simpler game plan for the backup.

**I1626: the receiver goes out, the quarterback stays.** The mirror image: same passer, same season, his receiver missing or off the field. How far each part moves for each point of the gap between receivers is the receiver's share.
- *The check that makes the pair worth more than either:* the two shares come from separate events. **If they add up to about 1, the split is believable. Well under 1 leaves room for the design and the blockers (the CEO's 20%). Well over 1 means one of the designs is wrong.**
- *Threats:* coverage shifts to the men who are left; the routes he ran go to somebody else.

**I1627: how much of the passer's effect on yards after the catch runs through the throw itself?** Split it into the part that goes through depth, timing and catchable placement, and the part left over. This is a mediation question, and it speaks to the CEO's "scheme space or individual tackle-breaking".
- *Threat:* what sets the depth of a throw also sets the space after it, and we can't see all of that. Say how strong an unseen cause would have to be to undo the answer.

The sessions may add their own causal ideas, at most two each.

## What we already know
- Yards after a short catch over expected lean to the receiver: weight 0.36 on his own past against 0.10 on his teammates' (F1265). Movers alone couldn't settle it.
- Matched absences work as a design for quarterbacks (F633) and for sized player values (F743). On and off in the same game worked for linemen (F1190).
- Double machine learning, causal forests and a wide search only see effects about three times the size we expect here.
- Tight coverage, catchable balls and drops are charted from 2022 only (`ftn_charting`: `is_contested_ball`, `is_catchable_ball`, `is_drop`). Contested catch rate doesn't repeat (F643), and open catches don't follow a receiver to a new team (F1014). So the deep, tight case will be thin.

## How the two sessions work
1. **At the same time, without seeing each other:** the designer writes `DESIGN.md`. The challenger writes `TRAPS.md`: what VOE's code does with a pass today, and every way a sharing scheme or these causal designs could fool us.
2. **The challenge:** the challenger reads the design and writes `CHALLENGE.md`. Each objection says what is wrong, how big it could be, and the smallest change that fixes it.
3. **The strategy chat settles it** and writes the final rules. They are committed before any outcome is opened.
4. **The designer runs the tests.** The challenger rebuilds the deciding numbers with separate code.
5. **Both record everything,** including what failed and what couldn't be seen, in `RESULTS.md` with a row for each idea.

## Rules for both
- Seasons 2016-2024. 2025 is closed, and no test reads 2026.
- Before the rules are settled, look only at counts, column names and how much data each design has. No outcome compared between groups.
- Plant the expected size first. If it is found less than 60% of the time, the real answer stays closed: "can't see it".
- Show passers, receivers, tight ends and backs apart; show each season; show men who changed teams.
- One try each. A second look after seeing the result is labelled as one.
- Nothing in `src/` changes, and nothing is merged or pushed.

## What depends on VOE (the build chat's search, checked here, 2026-12-28)
- **`player_opportunity/season.py` runs VOE's own code** (`epa_xn`, `value`, the `K` constants) and reads its cached `plays.parquet`. So a new VOE version **adds new functions and constants beside the old ones**, and leaves that cache alone. Otherwise player-opportunity's numbers change without anyone noticing.
- **WAR reads VOE's saved values** (`voe/job_values`). A new VOE version reaches WAR only when WAR is pointed at it.
- By the build chat's search, no other shipped build reads VOE's saved values.
