# Play lab version 1.2: real speeds and quick pressure

**Status:** set by the strategy chat, 2026-12-29, after [`REVIEW_V1_1.md`](REVIEW_V1_1.md). It replaces part A of [`V2_BRIEF.md`](V2_BRIEF.md); the sealed Ravens test and its scoring there still hold.

## The CEO, word for word (2026-12-29)
Asked where pressure in under two seconds usually comes from:

> For NFL tracking data, pressures that arrive in under 2.0 seconds break down to roughly 65% to 75% unblocked rushers and 25% to 35% beaten blockers.
>
> Why It Skews So Heavily Toward Unblocked Rushers
>
> • The physics of a two-second window. A quarterback in shotgun takes about 1.2 to 1.5 seconds just to reach the top of a three-step drop. Even an elite edge rusher who wins at the snap usually needs 2.1 to 2.5 seconds to turn the corner and close the distance—which is why both ESPN and Next Gen Stats set their standard "quick pressure" and win-rate cutoffs at 2.5 seconds rather than 2.0 seconds.
> • Where the 65%–75% unblocked share comes from. Getting into the quarterback's lap inside two seconds almost always requires an unimpeded lane. These pressures are typically caused by:
> 	• Overload and simulated blitzes that outnumber the protection scheme to one side.
> 	• Protection busts, such as a running back missing a blitz pickup or a guard and center miscommunicating a slide.
> 	• Intentional play design, such as play-action bootlegs or naked keepers that leave the backside edge unblocked by design, or RPOs and screens where an interior lineman is left free.
> • Where the 25%–35% beaten-blocker share comes from. When a blocked rusher actually generates pressure under two seconds, it is rarely a long edge arc. It happens almost exclusively on interior quick wins—a defensive tackle shooting an A- or B-gap with an explosive first step, a guard getting knocked flat on his back by a bull rush, or a well-timed twist/stunt where a blocker gets picked off at the snap.
> When in a standard pocket, quarterbacks typically set up 7 to 9 yards behind the line of scrimmage, while heavy pressure or a blitz usually forces them back to 9 to 12+ yards.
> • Standard pocket: 7–8 yards from under center (5-step drop) and 8–9 yards out of shotgun.
> • ** Blitz / early pressure:** 9–12+ yards as the quarterback drifts back to buy time, though escaping an edge rusher sometimes forces a quick step up to 5–6 yards.

These numbers are the CEO's; free data can't check who was unblocked. What we hold agrees in direction: real pressure on throws under 2.0 s is 2.9% with three rushers, 5.7% with four, 15.1% with five and 17.3% with six (`RESULTS.md`).

## What changes
1. **Speeds and bursts from the combine,** both sides, by role. Set before tuning and never searched. There is no free 10-yard split, so say how the 40 time was turned into burst and top speed. A test: each role's 40 yards in the lab lands near its combine median. Backpedalling linemen are slower than running ones; keep that.
2. **An unblocked rusher.** One new knob, `bust`: the chance a play has a rusher nobody takes at the snap (a missed pickup or slide, or an overload). He runs free until someone sees him and reacts. With five or six rushers it applies to each extra man too; write that rule before tuning.
3. **An interior quick win.** One new knob, `snap`: a chance at first contact that an interior rusher beats his man at once and keeps his speed. Edge rushers don't get it.
4. **The drop.** Already 8 yards, inside the CEO's range. Leave it. Note whether a pressured QB drifts to 9 to 12.

Not modelled: bootlegs, RPOs, screens. **Real throws under 2.0 s include them,** so the target is partly a different kind of play. Before tuning, also compute the four-man numbers without throws aimed behind the line (`air_yards` under 0), a stand-in for screens. Choose which version is the target before any sim number is seen, and report both.

## Tuning
- Four-man numbers and the Commanders' sack times, as in 1.1, two error bars.
- **New rule:** pressure on throws under 2.0 s must be above 2%. Zero no longer counts as a fit.
- **The CEO's split** (65 to 75% unblocked among pressures under 2.0 s) is over all rush sizes, so check it on the real mix of three to six rushers, not on four-man rushes alone. **Report it; don't tune to it.** If the lab lands there by itself, that is a small piece of evidence.
- Two new knobs need a reason to stay: run the closest settings with each one switched off, one at a time, and say what each does.

## Then, only if something fits
1. Version 1.1's four fixes hold on the kept settings: speed, step (under 1 point at three to six rushers), sight, no running through.
2. The three, five and six-man numbers: reported, not fresh.
3. **Open the sealed Ravens file once,** after the kept settings are committed, scored as in `V2_BRIEF.md`.
4. 20 new random plays (new seed), checked at desktop and phone width, with a bet on the CEO's count (I1766 moves here).

If nothing fits, stop, leave the file sealed, and say what is missing. Real weights and the other traits stay in version 2.

**Ids:** ideas I1768-I1779, findings F1810-F1819. Odds, a middle and an 80% range before every number. 2025 and 2026 stay closed.
