# Play lab: running plays, version 1

**Status:** started by the CEO, 2026-12-30. An experiment in the lab, not an expert model. Nothing here feeds a forecast.

## The CEO, word for word (2026-12-30)

> what have we learned from the initial play lab findings, and how can we start to build the running plays? Because I think it's going to be pretty similar. Obviously, it's not a pocket, so the offensive line has different goals. Like they're going to be moving upfield right away because they want to pass the line of scrimmage and block the next linebacker. So we're going to need to incorporate the box and everything else that's related to a run. So could you start another Sonnet session to do play lab, but for the running plays? And we're going to need to build the running back vision and decision model too. So what do you need from me and how can I help? And I love watching the plays that you're sending me, the 6 plays and the 20 plays. I would appreciate if I had more buttons to click. Like, I mean, you don't have to go crazy with anything, but it helps me give you more data. So if you think there's another button, like you're saying, oh, is this believable? Did the tackle give up too much room? Is the quarterback moving correctly? Those are really good. So like anything like that, if those are easy to build, those buttons, then give me some more buttons and I can click them, and it's really easy for me to give grades basically on these plays.

Earlier accounts to build from: `projects/maps/run/CEO_ACCOUNT.md` (blockers matched to defenders, one lost block can ruin a run, a great back has vision and balance) and `TRAITS.md` (body, quickness, decision making, and how good and bad running backs read a play).

## What the passing lab taught us
1. **Look before tuning.** Each big fault (men shoved at 14 yd/s, the pocket's shape, the middle caving in) was found by watching or reading every man's position. The average numbers hid them.
2. **Fitting the totals isn't matching football.** Version 1.2 fitted four-man rushes and missed five- and six-man rushes by about 9 points. Keep some real numbers unopened.
3. **One speed for every block is wrong.** Edge and inside men need their own.
4. **Bodies jam.** A free linebacker took 4.6 s to arrive through traffic and 1.8 s with no bodies. Runs are mostly traffic, so test this first.
5. **Nobody is robotic by accident.** Men who miss must not freeze, and nobody reacts to what he can't see yet.
6. **It has not yet told us anything new about real football.** Copying another team's sack times beat it on the Ravens and tied it on the Broncos.

## Version 1, in this order
1. **The box and the blocks.** Five linemen and a tight end against 6, 7 or 8 in the box. Two runs only: inside zone and a gap run with a pulling guard. Linemen fire upfield; a double team can release one man to a linebacker. Linebackers read, then fill. A safety sits deep. No quarterback run.
2. **The runner's eyes and choices.** He takes the handoff, looks at the lanes he could see, guesses how wide each will be when he gets there, and picks one. Vision = how good that guess is and how often he looks again. Balance = the chance he stays up through a hit. Compare him with three simple backs on the same blocking: one who always hits the called lane, one who picks at random, one who sees everything. If the smart back doesn't land between random and perfect, the decision model is broken.
3. **The pages** (below), before any tuning to real yards.
4. **Then real numbers**, from free play data, 2018-2024 only. Tune on stuffs (0 or fewer yards), 4+ and 10+, by box of 6, 7 and 8. Keep the short-yardage plays and the median gain unopened until the rules for them are committed.

## The page: more buttons
Six plays first, then 20. One tap each, answered per play:
| Question | Buttons |
|---|---|
| Believable? | yes, unsure, no |
| Did the line get upfield the right amount? | too little, right, too much |
| Did the linebackers fill the right way? | too slow, right, too fast |
| Did the back pick the right lane? | yes, close, no |
| When did the back make his cut? | early, right, late |
| Were the tackles right? | too easy, right, too hard |
| Who decided this play? | line, back, defense |
| What looks worst? | line, linebackers, back, tackling, nothing |

Plus a notes box and "Copy all answers". Skipping any button is fine.

## Causal use, once it looks like football
Swap one thing and replay the same play with the same luck: one lost block, one more man in the box, a better-seeing back. That asks H332 (equal credit to line, back and play caller), H337 (one lost block) and H338 (vision and balance) **inside the lab only**. It says what our rules imply, never what is true of the NFL, and closes no hunch.

## Limits
Free data can't show who blocked whom or where a back was first touched on one play. No tracking data. Lab results are not evidence for VOE or WAR until they predict real numbers they were not tuned to.

## Odds (Claude, before any code)
| Bet | Odds | Middle (80% range) |
|---|---|---|
| I1830: the CEO calls 4 or more of the first 6 run plays believable | 30% | 3 (1 to 5) |
| I1831: the smart back lands between random and perfect at the first try | 65% | 40% of the way (10 to 75) |
| I1832: once tuned, the unopened run numbers are within 3 points on average | 20% | 5 points (2 to 10) |

## Ids
Ideas I1830-I1859, findings F1880-F1899, decision 0162. The passing lab takes ideas I1860-I1879.
