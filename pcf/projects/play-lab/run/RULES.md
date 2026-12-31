# Play lab, running plays, version 1: rules (written before any run)

Committed before any run, 2026-12-30. The brief is [`../RUN_BRIEF.md`](../RUN_BRIEF.md).
Invented players, our own rules. Nothing here is evidence about the NFL, and nothing is tuned to real yards.
No real run data is opened. No 2025 or 2026 data.

**Marks:** **CEO** = the CEO said it. **Data** = free data already on disk. **Guess** = ours.

## The field and the men
Yards and seconds. The line of scrimmage is y = 0, the offense moves toward +y. Every play is built going
right; half are mirrored on screen.

| Rule | Value | Mark |
|---|---|---|
| Offense | LT, LG, C, RG, RT, TE at x = -3, -1.5, 0, 1.5, 3, 4.4 (y = -0.5); QB at y = -1.5; back at y = -7.5 | brief (5 linemen and a TE); spots Guess |
| Defensive line | LE -3.9, NT -0.5, DT 2.0, RE 4.9, at y = 0.6 | Guess |
| Linebackers, box of 6 | two, x = -1.8 and 1.8, y = 4.5 | Guess |
| Linebackers, box of 7 | three, x = -3, 0, 3.4 | Guess |
| Box of 8 | the box of 7 plus a safety down at x = 6, y = 6 | Guess |
| Deep safety | one, x = 0, y = 12 | brief; spot Guess |
| Not modelled | receivers, corners, the QB as a blocker or a runner | **CEO**: the QB doesn't block; brief: no QB run |
| Top speed and burst | combine 40 medians by position 2012-2024: LE/RE 9.9 yd/s, NT/DT 9.2, LB 10.1, safety 10.4, OT 8.9, C/G 8.8, TE 9.9, back 10.4; burst = top / 1.4 | **Data** |
| Limits | braking 10 yd/s², contact changes speed by at most 30 yd/s², bodies 0.7 yd apart, no man faster than his top speed | passing lab |
| Clock | movement every 0.05 s; the back looks again every 0.3 s; a play stops at 8 s | brief, Guess |
| Traits | each blocker and front man draws one strength number, normal, sd 0.7 | passing lab |

## The calls and the blocks
Two runs, called to the tight end's side. Each man has one job at the snap. **CEO:** the right assignments
cover the front; a miss frees a man.

| | Inside zone (aim x = 1.5 at the line) | Gap run, the left guard pulls (aim x = 3.8) |
|---|---|---|
| LT | LE | LE |
| LG | NT, with C | pulls behind the line and kicks out RE |
| C | helps on NT, then climbs to a linebacker | NT |
| RG | DT, with RT | DT, with RT |
| RT | helps on DT, then climbs to a linebacker | helps on DT, then climbs to the second linebacker |
| TE | RE | climbs to the first linebacker |

Climb targets: **box 6**: zone RT the right LB, C the left LB; gap TE the right LB, RT the left LB.
**Box 7 and 8**: zone RT the right LB, C the middle LB; gap TE the right LB, RT the middle LB.
So a box of 6 is all blocked, 7 leaves one free (the left LB), 8 leaves two (left LB and the down safety).
The deep safety is always free.

| Rule | Value | Mark |
|---|---|---|
| A block starts | centres within 1.1 yd | passing lab |
| Holding a man | 0.8 yd between them; the blocker sits between the man and the called lane | Guess |
| Push upfield | 0.8 + 0.6 × (blocker strength − defender strength) yd/s, kept between -1.0 and 2.5; +0.8 with two on him | **CEO** (linemen fire upfield); numbers Guess |
| Fighting for the lane | a held defender slides toward the back's x at 0.7 yd/s, half that if the blocker is on that side | Guess |
| Beating a block | chance per second 0.18 × exp(0.8 × (defender − blocker)), × 0.35 with two on him; once beaten, that blocker can't take him again | **CEO**: one lost block can ruin a run; numbers Guess |
| Leaving a double team | the climber leaves after 0.5 s once his linebacker is within 3.5 yd or shallower than 3 yd, and by 1.4 s | brief; numbers Guess |
| A climbing block | when the climber reaches the linebacker he gets him with chance logistic(1.2 + strength difference); a miss keeps him off for 1 s | Guess |
| Free blocker | a blocker with no man takes the nearest free defender ahead of the back | Guess |

## The defense
| Rule | Value | Mark |
|---|---|---|
| Linebackers and down safety read | still (a slow step) for 0.45 s, spread 0.08 (0.3 to 0.7) | brief (read, then fill); number Guess |
| Fill | then run at 75% of top speed to where the back will cross: his x plus 0.4 s of his sideways speed, blended with the aim side the blocks show, at y = 1; within 6 yd of him they chase him, leading him | Guess |
| What a defender sees | the back, unless a body is within 0.4 yd of his line of sight; then he uses where he last saw him | brief (nobody reacts to what he can't see) |
| Deep safety | reads for 0.6 s, then keeps between the back and the goal (y at least 6 yd past him) until the back is 2 yd past the line, then attacks | Guess |
| Front men | a free front man goes for the back | Guess |
| Getting round bodies | a free man picks, from 9 headings, the one with the most room that still gets closer | passing lab's fault list (bodies jam) |

## The tackle
| Rule | Value | Mark |
|---|---|---|
| Contact | a free defender within 1.0 yd of the back; a held defender within 0.9 yd gets an arm on him | Guess |
| **Balance** (stays up) | chance 0.28 head-on, +0.2 if the man comes from the side or behind, 0.8 against a held man's arm; −0.15 if a second man is within 1.5 yd | **CEO** (balance); numbers Guess |
| After staying up | he keeps 55% of his speed; that man can't try again for 1 s | Guess |
| Down | where he is, plus 0.6 yd × (speed / top speed) of falling forward | Guess |

## The back (vision)
**CEO:** vision is choosing the path of least resistance; a great back has vision and balance.

- He takes the handoff at 1.0 s, having run at the called aim at 6 yd/s.
- **He uses only what he could see:** men ahead or beside him (within 100 degrees of straight upfield) with no
  body within 0.35 yd of the line of sight. A hidden man is where he last saw him.
- **Lanes:** aim points 3 yd ahead (at least 1 yd past the line), at sideways offsets -5 to 5 in steps of
  1.25 yd, plus the called aim. For each he guesses where each seen man will be when he gets there
  (their speed carried forward, at most 1.5 s), how much a free man can close on him, and how much room is left.
- **Score:** least room on the way (-3 to 3 yd) + 1.2 × how much upfield the lane points − 0.5 × how sharp the
  turn is + 0.3 for the called lane while he is behind the line.
- **Vision noise:** each room guess is off by a normal error, sd 0.35 yd. He looks again every 0.3 s and switches
  only for a lane better by 0.4.
- Before the line he runs at 75% of top speed until he first leaves the called lane or reaches y = -1; then full.
- One average back for every play. All numbers here are Guess.

### Three simple backs (brief), same blocking, same dice
| Back | Rule |
|---|---|
| Called lane | full speed at the called aim, then straight upfield |
| Random | picks one of the lanes at the handoff, at random; runs it, then straight upfield |
| Sees everything | the smart back's scoring with no hiding, no field of view, no noise, looking every 0.1 s |

**Bet I1831** is judged on mean lab yards: (smart − random) / (sees everything − random) between 0 and 1,
over 1,000 plays (both runs, boxes 6, 7 and 8 equally), seed 8401. The share is reported.

## The picture gate (run once, 1,000 plays, seed 8201, the smart back)
Both runs, boxes 6, 7 and 8 in equal shares. Ranges are Guesses about what looks like football.

| Line | Measured | Passes if |
|---|---|---|
| G1 | mean depth past the line of the five linemen at 1.0 s | -0.2 to 1.5 yd |
| G2 | the same at 2.0 s | 0.5 to 3.5 yd |
| G3 | median time a linebacker first moves toward the line faster than 2 yd/s | 0.35 to 0.9 s |
| G4 | median time the back reaches the line (plays where he does) | 1.4 to 2.4 s |
| G5 | man-steps faster than the man's top speed (more than 0.01 yd/s over) | none |
| G6 | plays where a free man is jammed: more than 2 yd from where he's going, a body within 1.0 yd in front, under 1.5 yd/s, for over 1.0 s in a row | at most 5% |

A plain bug may be fixed with a stated reason and the gate run again. Ranges are not loosened. A fail is recorded.

## The page
Six plays, seed 8301, no choosing: play 1 zone box 6, 2 gap box 7, 3 zone box 8, 4 gap box 6, 5 zone box 7,
6 gap box 8. Each shows the run called, the box and who was unblocked, the eight questions in the brief's table,
notes, saved answers and "Copy all answers".

## Bets (Claude, copied from the brief, before any code)
| Bet | Odds | Middle (80% range) |
|---|---|---|
| I1830: the CEO calls 4 or more of the first 6 run plays believable | 30% | 3 (1 to 5) |
| I1831: the smart back lands between random and perfect at the first try | 65% | 40% of the way (10 to 75) |
| I1832: once tuned, the unopened run numbers are within 3 points on average | 20% | 5 points (2 to 10) |

## Not in version 1
Real numbers (brief step 4), passes, motion, a fullback, a QB run, missed assignments at the snap, five-man fronts.
