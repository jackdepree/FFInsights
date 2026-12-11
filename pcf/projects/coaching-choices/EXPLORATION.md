# Coaching choices: the first look (2026-12-11)

> The CEO, 2026-12-11: "Test all three". Script [`explore/first_look.py`](explore/first_look.py), output [`explore/first_look.txt`](explore/first_look.txt). Bets, odds and pass rules were committed before the run (527f372, 4e38f1d, 0a0c1ed). Seasons 2002-2024 (situation models need three earlier seasons); the 2025 vault stays sealed.

**Go.** There is real signal: how readable a head coach's pass-or-run calls are is a strong, lasting trait of the coach.

## How it was measured

- **Situation models** (earlier seasons only, W27): gradient-boosted trees on the four seasons before, from quarter, clock, score, down, distance, field position, both teams' timeouts and the win chance. Pass or run on downs 1-3; go or kick on fourth downs.
- **A coach's surprise** in a season: how far his calls stray from what the situation model expects, after his own average is allowed for (so a pass-happy coach isn't "unpredictable" just for passing a lot). Negative: easier to read than the league; positive: harder.
- **Leverage:** `play.leverage`'s own earlier-season fits, applied to every play's situation, punts and field goals included.

## The noise ceiling

- **The situation explains a lot:** 21% of the uncertainty in pass or run (AUC 0.79), 56% in go or kick (AUC 0.95). The rest is the room for coaches to differ.
- **Within a season, a head coach's pass-or-run surprise in odd weeks matches his even weeks at r +0.53** (a season's reliability +0.70). Fourth downs: +0.10 (reliability +0.18). So a coach's fourth-down readability is mostly luck within a season; his pass-or-run readability isn't.
- **Fitting noise is small:** refitting the situation model on resampled rows moves the pass chance by 0.02, and a coach's surprise agrees across fits at r 0.98-0.99.

## A correction to the pass rules' copies (read this before the verdicts)

The pass rules compared each result with 19 copies that shuffled a coach's calls **within tenths of the situation model's chance**. That kept how his pass rate bends across those tenths, which is the very trait H222 asks about, so the copies repeated as much as the real thing (pass or run: real +0.57, copies' best +0.58). **A signal-free copy draws every call from the situation model with the coach's own average** (a coach exactly as readable as the league). That is reported beside the letter below. The fix came after seeing the first run, so verdicts give both, and the CEO closes the hunch.

| | Real repeat (next season) | Pass rules' copies, best | Signal-free copies, best |
|---|---|---|---|
| Pass or run, head coaches | **+0.57** (+0.52 to +0.61) | +0.58 | +0.08 |
| Pass or run, offensive coordinators | **+0.56** (+0.48 to +0.63) | +0.56 | +0.15 |
| Go or kick, head coaches | +0.11 (+0.05 to +0.18) | +0.12 | +0.07 |
| Go or kick, offensive coordinators | +0.10 (+0.02 to +0.19) | +0.14 | +0.06 |
| Man coverage, defensive coordinators | +0.18 (+0.00 to +0.33) | +0.21 | +0.23 |
| 5+ pass rushers, defensive coordinators | **+0.27** (+0.16 to +0.38) | +0.34 | +0.14 |

## What we expected, and what went against it

**The frame (a poker player's tell):** readability real but weak, fourth downs too few, the plain go rate the most stable, readability costing little.

**What went against it: pass-or-run readability is a strong trait, and it belongs to the head coach.**
- It repeats at r +0.57 from one season to the next, against +0.08 for signal-free copies, and its spread across coaches is twice the copies' (sd 25.5 against 12.9 thousandths of a unit of surprise a call).
- **Whose trait:** the same team with a new head coach repeats at only +0.06 (-0.06 to +0.18, 168 pairs); a head coach on a new team repeats at +0.65 (+0.14 to +0.89, only 11 pairs). Offensive coordinators carry part of it (same team, new coordinator +0.32; a coordinator on a new team +0.39, 29 pairs). **It follows the head coach, not the roster.**
- **Easiest to read** (5+ seasons): Norv Turner, Jason Garrett, Mike Smith, Jon Gruden, Bruce Arians. **Hardest:** Adam Gase, Mike Holmgren, Herm Edwards, Bill Belichick, Mike McCarthy.

**What matched (one line each):**
- **Fourth-down readability is barely a trait:** +0.11, just above signal-free copies (+0.07); within a season it's mostly luck.
- **H223: the plain go rate is the most stable fourth-down measure** (r +0.52); over expected +0.46, leverage-weighted +0.42, high-stakes only +0.10. Weighted minus plain: -0.10 (-0.16 to -0.03), my middle exactly. The plain rate carries the game's course (r +0.30 with the share of fourth downs played trailing), which repeats on its own.
- **H224: a choice's future swing doesn't move winning.** The leverage model's next-snap swing barely depends on the call (pass minus run -0.0012 against an average snap's 0.036). Beside the pregame win chance: -0.04% of held-out log loss (-0.13 to +0.05). Below the margin, the margin beyond the spread +0.19 points per sd (+0.01 to +0.37), gone beside the pass and go rates over expected (-0.12).
- **I746, bold play:** the signs point the right way (behind +0.09, ahead -0.02) but held out it loses (-0.09%).
- **I745: readability costs nothing measurable:** next season's EPA a snap +0.003 per sd of surprise (-0.002 to +0.008).
- **I747, defenses:** a coordinator's rush-number readability repeats (+0.27 against signal-free +0.14); man coverage doesn't (+0.18 against +0.23).

## Verdicts (proposed; the CEO closes hunches)

| | Claim | The CEO | Claude | By the letter | With signal-free copies |
|---|---|---|---|---|---|
| **H222** | Some coaches predictable, some not, on go-for-it and on pass or run | 40% | 20% | **Failed** (the copies were wrong) | **Held:** pass or run strongly (+0.57 against +0.08), fourth downs narrowly (+0.11 against +0.07) |
| **H223** | The leverage-weighted feature beats the plain go rate on stability | 25% | 20% | **Failed:** -0.10 (-0.16 to -0.03) | the same |
| **H224** | Choices that add (or remove) future swing win more | 25% | 35% | **Failed:** -0.04% (-0.13 to +0.05) | the same |
| I745 | Readable play-callers lose EPA | | 25% | **Killed** | the same |
| I746 | Bold play behind, timid play ahead | | 30% | **Killed** | the same |
| I747 | Readable defensive coordinators | | 40% | **Failed by its copies** | **Held in part:** rush numbers yes, man coverage no (Claude closes it as graduated in part, flagged) |

**Real? and pays?** H222 is real (by the corrected copies, and the within-season reliability +0.70 doesn't depend on copies at all). Whether it pays is untested: readability didn't move EPA (I745), and its use is a better forecast of the calls themselves (I748, below).

## The case against

- **The copies were fixed after the first run.** The signal-free copy is the standard one (draw from the model), and the within-season split and the whose-trait check don't use copies; but the pass rule as written failed, and that stands on the record.
- **"Surprise" may be the situation model's blind spot, not the coach's choice.** The model doesn't see the quarterback, personnel or the opponent. A coach who keeps the same quarterback looks consistent for the quarterback's sake. Against it: the same team with a new head coach (and mostly the same roster) repeats at only +0.06, and 11 head coaches on new teams repeat at +0.65.
- **Readability isn't randomness.** A coach whose pass rate swings with the score more than the league's reads as "easy" because his calls are extreme, not because a defense can guess them on any one snap. The measure is "how much the situation decides his call", which the defense knows too, but it isn't the defense's own guess.
- **Head coach labels:** pbp names the head coach; who called plays is unknown. The offensive coordinator's share (+0.32 on a new coordinator) may be the real play-caller on some teams.

## The backlog look

- **I400** (the CEO's: play-calling tendencies within down bins, carried with the play-caller) fits this data, but its home is `game-script`'s build; not rerun here.
- **I731** (D11: the team-season part follows the play-caller) is close to the whose-trait check above; it stays in D11.

## New idea

- **I748** (Claude, 70%): a coach's own situational slopes (his surprise, as a coach-specific bend of the situation model, shrunk toward the league) improve held-out forecasts of his calls beyond the league model plus his average, and carry to his next team. This is what makes H222 pay: a calling policy for the game simulator. Home: coaching-choices' brief.

## Questions for the CEO

See the closing message: H222's close, and the direction for the brief (the always-explore-causality rule: the head-coach change is already a natural experiment here).
