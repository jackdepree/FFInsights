# Shifts: what a defender does to the same game when he sits (kickoff, 2026-12-26)

Retro 16's pitch U, picked by the CEO on 2026-12-26. Status: `idea`. Not explored yet.

**The usual way.** Public models rate a defender from who was on the field over whole seasons, or from pressures and tackles. Both leave him tied to his team and to the opponents he drew. Paid services grade each play by eye.

**Analogies.** Hockey rates players by line changes, since the same two teams are on the ice before and after. Medicine has the crossover trial: the same patient, on and off the drug.

## The data menu
| Source | What it shows | Years |
|---|---|---|
| Participation | Who was on the field each play, men in the box, number of rushers, pressure, time to throw | 2016-2024, after the season only |
| Play-by-play | Down, distance, run or pass, run side and gap, no-huddle, sacks, tackles for loss | 1999 on |
| Snap counts | Snaps by game | 2012 on (2012 is empty) |
| FTN charting | Play action, blitzers, defenders in the box | 2022 on |

**What free data can't see:** which way the protection slid, who was double-teamed, whether the quarterback changed the call at the line, and who blocked whom. A back's or tight end's route or block is only partly visible.

**The trap.** Coaches rest a man on certain downs and scores, so plays with him off are different plays. Every comparison holds the game, down, distance, score and clock.

## The CEO's hunches, word for word (2026-12-26, before any data)
Asked: when a great defensive lineman goes to the sideline for a few plays, what changes first?

> 1. Immediate: Play-Calling & Pre-Snap Adjustments (Seconds)
>
> Offenses don't wait to see if the backup is good—they attack the absence immediately.
> - Checking into the run: If an elite run-stuffer or gap-shooter exits, the quarterback will frequently audible or "kill" a pass play into an inside run right at the backup's gap.
> - Sliding protection away: On passing downs, the offensive line immediately stops sliding protection or chipping toward that side. The offense frees up the tight end or running back to run a route instead of staying in to block, giving the quarterback an extra outlet.
> - Tempo: Offenses will often go no-huddle the moment a premier lineman runs off the field, trapping the defense in its sub-package so the star can't get back in.
>
> 2. Second: The Pass Rush (Next Passing Snap)
>
> Once the ball is snapped, the pass rush suffers the most noticeable drop-off in quality.
> - Loss of "gravity": Without a double-team threat, the remaining three pass rushers suddenly face one-on-one blocks across the board instead of favorable matchups.
> - Cleaner pockets: Even if the backup has high effort, he likely lacks the counter-moves or power to collapse the pocket quickly, giving the quarterback an extra half-second to throw—which is an eternity in the NFL.
> - Forced blitzing: To manufacture the pressure they just lost, the defensive coordinator often has to send a linebacker or defensive back, leaving single coverage behind it.
>
> 3. Third: Run Defense (Dependent on Archetype)
>
> Run defense is usually the most insulated from a short breather, though it depends heavily on who left the field.
> - Pass-rush specialist exits: If a high-motor edge rusher sits down, the run defense might actually stay the same—or even improve—because the backup is often a heavier, more disciplined edge-setter.
> - Nose tackle / interior anchor exits: If a space-eating defensive tackle leaves, the drop-off is immediate. Without someone commanding double teams in the middle, offensive linemen quickly climb to the second level and wall off the linebackers, turning 2-yard gains into 6-yard chunks.

Logged as H372 to H375. The CEO's confidence, 2026-12-26, before any data: H372 30%, H373 45%, H374 35%, H375 40%. How they get tested: [`TEST_PLAN.md`](TEST_PLAN.md).

## Started, 2026-12-26
The CEO: "Yes start with shifts. I like all of your proposals, please proceed." The autopilot explores it, at most 12 cards. **H376** (pass rush travels better than run stopping) waits for the CEO's confidence, so no card touches men who changed teams until then.
