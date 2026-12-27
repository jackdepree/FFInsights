# Review: WAR's quarterback seat and the autopilot's kit (Opus, 2026-12-26)

## WAR (`claude/war-qb-seat-eb8aa8`, a25b12cb): sound
Rebuilt from the four saved runs in separate code: seat +1.18% on offense (+0.81 to +1.57), defense 0.00%; VOE 3 -0.009% on defense (-0.015 to -0.003). The Saturday starter reads only what is known by then, apart from depth charts with no date; without any chart it still gains 0.89%.
- **Quarterback's seat: switch.** It is one small, steady gain. The expert was tuned while looking at these seasons, so live weeks are the clean test.
- **VOE 3: switch, as a correction.** The loss is a hundredth of a percent. Only VOE's opinion beside WAR's moves; WAR's own ratings don't.
- **The expert's next-season number: don't switch.** Not shown, and the test couldn't have seen the +3% we bet on. That broke W74: the check should have stopped it.
- **Not done:** WAR has no live weekly run for 2026, so neither switch forecasts a game yet.

## The kit (`claude/autopilot-kit-8a3c9b`, a2313753): the machine works, the cards need a rule
Its 12 tests pass here. 0 of 20 noise cards passed, neither known null passed, and one real gain came back exactly. The other, F1171, stopped at "can't see it" and passed only on a second card.
- **The second card counts, once.** Its 0.9% was the middle written before F1171 was first tested (I1256's row). But the writer picked it after the stop, so the door has to close.
- **Rule from now on:** a card's effect size is the middle of its written odds, fixed when the card is committed. A stopped card is closed; no second card on the same data.
- **What that shows:** WAR's weekly forecast can only see gains near 0.9% on offense, and most ideas are smaller. All five draft cards bet on 0.25% or less, so **none is worth running**.
- **So the kit needs questions with more data behind them.** `shifts` could see a 0.6 point change in pressure, because it uses plays and not team-games. The next kind of card is play level: the same man, on and off the field.
- **The gap list** ranks its first places sensibly, but 9 of its top 20 tie, on keyword rules. "Can our data see it" should come from a real planted check.

## Second round (45da79ee and 90b15ef3), 2026-12-26

**WAR's switches are made right, but the seat has a reversal the CEO hadn't seen.** The first review scored 2020-2024 only, and Claude asked for the go on that. On 2018-19 the offense's error is 2.1% *larger* (0.8 to 3.5), nearly all 2018 (4.4%); 2019 is level. The charter blocks shipping until the CEO gives the go, so version 5 isn't merged.

- **2018 was learned from one season.** Taught by every other season instead, the seat costs nothing there (+0.10%, -2.5 to +2.7). That is a diagnosis, not a forecast.
- **Its worth climbs year by year,** from about nothing in 2018-19 to its best in 2024. Not a leak: each season's values were fit before it began. A plain quarterback record shows the same climb, so it isn't the expert's tuning. WAR's own play-value column told offenses apart less well by 2024 (0.34 with the result in 2018, 0.13 in 2024). Why is unknown.
- **A plain record ties the expert** for the listed starter: +2.55% against +2.35% in a simpler fit, difference +0.21% (-0.29 to +0.70). I1271.
- **Claude's call: keep it.** A live week learns from every earlier season, and 2020-2024 gains in all five.

**The kit: ready for play-level cards after one fix.** Its three proofs match, and 0 of 20 random-men cards passed. It must compare edge with edge and interior with interior: see F1192. It should also close near copies of a stopped card, not just exact ones.

## Third round: Shifts explored (7ecce888), 2026-12-26

**No expert from Shifts now.** The autopilot used 4 of 12 cards and stopped by its rule. Claude rebuilt the main number with separate code ([`pooled_repeat.py`](../shifts/pooled_repeat.py)).

- **One season against the next: nothing.** Rebuilt -0.01 (-0.06 to +0.04) on 1,081 pairs; the session has +0.02 (-0.04 to +0.08).
- **All his earlier seasons (two or more, same team) against this one: a little.** +0.08 (+0.02 to +0.15), 645 seasons of 288 men. Claude looked at this after seeing the first result, once, with no planted check or odds written first, so it is a lead, not a finding. The noise is so large that even a fixed trait would show a small number here.
- **What it decides:** one season's gap is never used for one man. The group result (stars' absences cost pressure) stands. The pooled gap gets one proper test, beside WAR's line value (I1270). If that fails, Shifts closes.
- **Receivers (I1295, I1299) are one result, not two,** and small: -0.02 points a dropback. It says WAR's and VOE's lists of top receivers pick men whose absence hurts. It doesn't improve either forecast by itself.
- **The kit's position fix works:** random labels now average zero on all four outcomes.

## Fourth round (d9db6877), 2026-12-26

- **Shifts is parked.** The pooled test can't see a 0.3% gain (0 of 40), so its answer wasn't opened. That is "can't tell", not "false".
- **The bundle couldn't be seen either** (2%). WAR's 32 teams a week are too few rows for gains this small, joined or not. Bundles need bigger pieces or a target with more rows, such as weekly player forecasts.
- **Recheck: nothing alarming.** 17 of 29 old numbers match. Of the 12 that don't, eight sit after a VOE fix (six of them only likely so), three are a second script a hair off the first, and one isn't traced. F1129's and F1134's "before" numbers can no longer be rebuilt.
- **WAR's misses paid.** The study read 2018-2020 and pointed at the opponent. Claude tested it on 2021-2024: +5.38% (F1180). The gap was plain once someone looked: the forecast never knew who a unit was playing.
- **I1277** (the opponent's receivers out) is still open.

## Fifth round (4bea9087) and WAR version 6 (81519235), 2026-12-26

**WAR version 6 is right, and Claude's first number was too kind to the offense.** Rechecked from the saved runs: defense +9.60%, offense -0.12%, both +4.95%. Claude's test compared against a refit that was worse than what ships. A tie goes to the simpler model, so **Claude's call is to keep the opponent for defenses and leave offenses on version 5.** That needs the CEO's word: they asked for both.

**H378 passes its rule and still doesn't show its claim.** The rule, which Claude wrote, counted the replacement among "the others". Compared with themselves, the same teammates lose 0.015 points (-0.087 to +0.058), not 0.086. Proposed unclear, not held. A test of "helps the others" must follow the same men.

**The next-season card works but is weak.** It passed two settled findings and 0 of 20 random columns; no settled "no gain" claim could be shown as a fail, since all five were too small to see. Eight of ten VOE cards couldn't see their size. One season of a value that repeats 0.3 is mostly noise.

**What this says about the autopilot:** the sizes left in VOE and WAR are mostly below what one season or one week can show. The wins came from missing football (the quarterback, the opponent), not from one more column. Next: look for what the models leave out, and pool two or three seasons before asking about coverage and run defense.

## Batch one and the checkdown tests, reviewed (Opus, 2026-12-27)

Branches `claude/autopilot-batch-one-48ce22` (29a686b3) and `claude/screens-checkdowns-5c1ba4` (3a4e6702), neither merged yet.

**Both stand.** Rules were committed before the answers in each.

- **Rechecked for batch one:** I1271 and I1290's defense scored again from the saved forecasts in separate code: the same numbers, every season. 456 kit and layout tests pass.
- **The plain quarterback record** ([`seat_review.py`](seat_review.py); needs that branch's builder): an earlier check had called it a tie, so it was tried other ways, after the answer. Centred on the week's starters it still loses 0.79% (0.53 to 1.05). With no quarterback at all the forecast loses 1.20% (0.83 to 1.59). So the plain record brings back about four tenths of what the expert brings.
- **Rechecked for the checkdown tests:** its separate rebuild was rerun and gives the same output. The planted checks weren't rebuilt.
- **H388's limit:** the charge is shared equally, so teammates get nearly the same one. The test speaks to that version only, and can't see a gain of +0.01.
- **Claude's odds were too high.** The strategy chat gave I1271 70% and I1290 65%, both on one earlier look. An idea resting on one unrepeated check starts at 40% or less from here.
- **To fix before the next batch:** the visibility check must never plant a truth beyond the new forecast itself. A card where that makes the size impossible stops as "can't see it".
