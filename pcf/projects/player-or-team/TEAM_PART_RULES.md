# The team's part of a player's value: rules (I1248, I1249)

Written 2026-12-25, before either test. The CEO: "Yes please start with the team's part of value." Seen before: H367's look (2009-2024) put 0.48 of each extra point in the backup's value too.

**Value here** is points added a play, against that season's average. For a quarterback: his dropbacks and runs, fumbled snaps out, at whole credit, because receivers' names on incompletions start in 2009. For a receiver, tight end or back: his targets; for a back, his carries apart. Nothing from 2025 or 2026 is read.

## 1. The look again, on seasons it never saw (I1248)
1999-2008, the same method. **Confirmed** if the range (90%, by team-season) is all above 0.

## 2. Quarterbacks who change teams (I1248, decides)
- **Who:** the season's main team with 150+ plays, then 100+ plays for a different team the next season. First seasons 1999-2023, so the next ones run to 2024.
- **The team's part:** how his old team's other quarterbacks did, that season and the one before, pulled toward average by 200 plays, as his own value is.
- **Board's forecast:** next season from his own value. **Adjusted:** his own value and the team's part, weights fit on the other seasons.
- **If his team was helping him, the team's part gets a minus sign for movers.**
- **Held:** less error, range all above 0, and better than 18 of 19 shuffled team parts. **Failed:** range all under +2%. **Unclear:** anything else.
- **Beside it:** quarterbacks who stayed; the new team's other quarterbacks; the board's half credit from 2009.
- **Can it see it?** Made-up careers on the same quarterbacks and play counts, with a team part of none and of half.

## 3. Receivers, tight ends and backs (I1249)
- **The main man** is the one with the most plays at his position on that team that season, 2009-2024.
- **Games split in two at random, 20 times.** His value in one half says how good he looks. In the other half, how much of that is there for him again, and how much is there for the others at his position? The second over the first is **the team's part**.
- Different games, so one game's luck or opponent can't be shared.
- **Receivers decide. Held (over half):** range all above 0.5. **Failed:** all below 0.5. **Unclear:** anything else.
- **What the offense loses:** games he took no snaps in, 2012-2024 (snap counts), against games he played, opponent adjusted.
- **Can it see it?** Made-up team parts of none and half.
- **Limits:** receivers share a quarterback, so his part is inside the team's part. Good receivers may also free each other up. Linemen and defenders need the lineup ratings and are a separate step; F753 has a first answer for them.

## The CEO's names, written down before any test (2026-12-25)
Said of the 2026 season, which no test here reads. The numbers the CEO gave with them haven't been checked.
- **Most help:** Patrick Mahomes by production; Matthew Stafford and Caleb Williams, with Brock Purdy near the top, by roster.
- **Least help:** Tyler Shough by production; Malik Willis by roster.

---

# Results (2026-12-25)

## 1. The look again: confirmed
| Quarterbacks | The team's part | Separate rebuild |
|---|---|---|
| **1999-2008, never seen** (271 team-seasons) | **0.41 (0.17 to 0.67)** | 0.49 |
| 2009-2024 (420) | 0.39 (0.21 to 0.60) | 0.42 |

About 40% of what separates two main quarterbacks shows up in their teams' other quarterbacks too. The others play different games, but a team's schedule and a habit of picking good quarterbacks are still inside this number.

## 2. Quarterbacks who change teams: unclear
| | Pairs | Error removed | Weight on the team's part | Shuffles beaten |
|---|---|---|---|---|
| **Movers (decides)** | 129 | **+2.98% (-2.91 to +8.55)** | -0.31 (his own value +0.53) | 19 of 19 |
| Stayed | 624 | +0.09% (-0.77 to +0.97) | +0.11 | 16 |
| Movers, half credit, 2009 on | 78 | +1.28% (-7.06 to +8.30) | -0.34 | 17 |

- The signs are the ones a team's part predicts: minus for movers, plus for those who stay. The range still includes zero.
- **The test is too small.** With a made-up team part of half, it said held 1 time in 20. So a tie here says little. Separate rebuild: 129 pairs, +2.98%.
- The new team's other quarterbacks add +0.45% (-3.58 to +3.71).
- **WAR isn't changed.** A tie goes to the simpler model.

**A look at 2024** (points over average, half credit, 0.6 of the team's part off): Allen and Jackson stay on top, Hurts goes from 14th to 16th, Goff stays 3rd. **Daniels goes up, 5th to 4th,** against the CEO's eye, because Washington's others were poor. Most of those plays are 2023, under another staff. That shows the weakness of reading a team's part from the season before.

## 3. Receivers, tight ends and backs
| Points a play | The team's part | His value again in his other games |
|---|---|---|
| **Receivers, targets (decides)** | **0.91 (0.71 to 1.22): held** | 0.21 |
| Tight ends, targets | 0.55 (0.25 to 0.99) | 0.17 |
| Backs, targets | 0.92 (0.34 to 3.09), too wide to read | 0.08 |
| Backs, carries | 0.43 (0.18 to 0.72) | 0.19 |

- **Nearly all of what a top receiver's points a target tell us is there for the team's other receivers.** Rebuild 0.84. Made-up parts of 0 and 0.5 came back as 0.03 and 0.50. The quarterback is inside this number.
- This is points **a target**. It says nothing about earning targets, which is his (F2 and the target-share findings).
- Claude's 55% and middle of 55% were too low.

**What the offense loses without him** (points a game)
| | Loses | |
|---|---|---|
| Top receiver | +3.8 (+2.7 to +5.0) | same quarterback both times +3.3 (+2.2 to +4.4) |
| **The game before he went out** | **+2.0 (+0.7 to +3.3)** | a fake date, so part of the loss is there already |
| Tight end | +0.9 (+0.2 to +1.7) | no fake date run |
| Back | +1.2 (+0.4 to +1.9) | no fake date run |

The game before may be one he left hurt, so the true loss for a top receiver is somewhere between about 1 and 3 points. His own targets are worth only 0.3 points a game over average, so points a target may miss most of what he gives.

**Not done:** linemen and defenders.

Code: [`team_part.py`](team_part.py), [`team_part_check.py`](team_part_check.py). The same-quarterback, fake-date and 2024 looks were added after the results.
