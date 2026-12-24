# Natural experiments: kickoff

**Status:** exploring, 2026-12-24. The CEO picked it from retro 15's pitches: "Let's do 3 and 6 now." It serves their aim that "the brain ... have more causal understandings", and W72 (look for the change first).

**In one line:** a dated table of every time football changed one thing while most of the rest stayed put, with a grade for how clean each kind of change is.

**Why:** 19% of our findings rest on a change or a matched comparison, and the arrows on the pass map have almost none (retro 15). Today every causal test builds its own event list.

## The usual way, and the analogies
- **Usual:** an event study. Line up all the changes at week zero, compare before and after with teams that had no change.
- **Medicine:** a trial registry. Every trial is listed with who was treated, when, and what else was going on, before anyone reads the results.
- **Aviation:** a black-box library. Each incident is stored the same way, so a new question can be asked of old ones.

## What gets listed (2016-2024; 2012-2015 where the source allows)

| Kind | The change | Why it could be clean | The worry |
|---|---|---|---|
| A. Starter out | QB, lead back, top receiver, tight end, lineman, key defender: announced, and hurt in-game | Injuries are partly chance | Injuries cluster; bad lines get hurt |
| B. Suspension | A starter banned for set games | The date has little to do with form | Few of them |
| C. Play caller or head coach replaced in season | One man changes, the players stay | Players held fixed | It happens to teams on a bad run, which bounce back anyway |
| D. Trade in season | A player changes teams between two weeks | Same man, new team | Role was already falling |
| E. Rule change | The league changes a rule for everyone, such as the 2024 kickoff | Nobody chose it | No untouched team; needs teams it touched more and less |
| F. Same back, new line; same line, new back | One half of the run game stays | Splits line from back | Few, and mostly between seasons |
| G. Guarantees run out | The contract's year | Fixed long before | Team-capital's build owns the test; list the dates only |

The session may add up to three kinds of its own.

## Stage 1: the table and its grades (this session)
1. **Build the table.** One row per change: kind, season, week, team, player or coach, role, when it was known, the source, what else changed for that team within two games either side.
2. **Count.** Per kind: all changes, and the clean ones (nothing else major changed).
3. **Grade each kind without its results of interest.** Were treated and matched teams alike before the change, in level and direction? How small an effect could it find (planted effects of known size)? Do fake dates come back empty?
4. **Check it against what we already know.** It should recover three answers, by its own common method:
   - a starting QB out costs about 0.056 to 0.059 points added a play (F633, F653)
   - with a lineman out the ball comes out about 0.024 seconds sooner (F656)
   - a backup QB's team throws less, about 1.7 points under expected (F390)

**No new football arrow is tested in stage 1.** That includes H326 to H330 and the dreams I1166 to I1172. The table and its grades are fixed first, so nobody can pick the design that gives the nicer answer. The CEO's own picks of clean changes come before stage 2.

## Go or no-go (written before any run)
**Go** if at least three kinds have enough clean changes to see an effect we'd care about, their fake dates come back empty, and at least two of the three known answers are recovered (right sign, and our known size inside the 90% interval).

| Claim | Claude's odds, 2026-12-24 |
|---|---|
| I1173: at least two of the three known answers come back | 75% |
| I1174: at least three kinds pass their grade | 65% |
| I1175: coach and play-caller changes fail the "alike before" check | 60% |
| Used by a later page or build | 60% |

**The case against:** the changes are rarely random, the clean ones may be too few, and the known answers were found on the same seasons, so recovering them shows the method works, not that they're true.

## Limits
- Free data already on disk. No downloads. 2025 and 2026 results are never read.
- Every grade needs a planted effect and fake dates.
- It explains. A forecast gain would be a bonus.

## Stage 2 starts with injured stars (the CEO, 2026-12-24)

Asked which change in football tells them the most about what causes what:

> "A star player getting hurt shows a lot to me. There a different kinds of star players, some stars have different roles within the same position and some stars have impressive stat lines that actually rely heavily on the team mates. Some stars go unnoticed based on the box score because of the nature of the tracked stats and measures."

**So "star" isn't one label.** Every player in the table gets three separate marks, all known before he got hurt:
1. **By the box score:** his rank at his position on ordinary stats.
2. **By our own value:** his rank in VOE or WAR.
3. **By role:** what he does within his position, so a deep receiver is compared with deep receivers.

| Kind of star | Box score | Our value | What his absence should show, if the CEO is right |
|---|---|---|---|
| Full star | high | high | The team loses the most |
| Leans on teammates (H333) | high | lower | The team loses less than his numbers say, and his own numbers fall when a teammate is out |
| Unnoticed (H334) | ordinary | high | The team loses more than anyone expects |

**Order:** stage 1's marks and counts, then the CEO's confidence on H333 and H334, then the tests.
