# Brief: Game simulator v1 (`game-simulator`)

**Status:** agreed 2026-12-23 (the CEO: "keep it as drafted. I like the brief, so I approve it") · **Layer:** composite · **Cadence:** in_season

> Drafted after the [kickoff](KICKOFF.md) and two exploration rounds ([review 1](REVIEW.md), [review 2](REVIEW2.md)). Numbers are from them unless said.

## The usual way
Professionals play each game thousands of times on a computer, either by copying real plays from the same spot or by building each play in steps. The results give the chance of any score, comeback or finish.

## Analogies
- **A flight simulator.** It is good when a pilot can't tell it from flying. Where it feels wrong shows what we don't understand.
- **A stunt double.** Round one showed where the double gives itself away; round two coached most of that out.

## CEO hunches
Full words in [HUNCHES.md](../HUNCHES.md).

| # | Claim | CEO | Claude | Verdict |
|---|---|---|---|---|
| H324 | Blowouts are mostly one team being much better that day | 40% | 50% | **Failed.** Real teams give a little back after halftime; a lasting good day would do the opposite |

*Room for more: any hunch given before the build starts is tested in it.*

## Methods
1. **Copy real plays from the same spot** (score, clock, down, distance, field, timeouts), leaning on recent seasons and tilted by the two teams. Simple, and it got this far. Assumes a play from the same spot fits any two teams.
2. **Take the copied team's strength out** (I1136), so method 1's assumption matters less.
3. **Exploratory:** none in v1. Choosing the call first, then the result, is v2.

## What we expect
**A stunt double, ready for close-ups.** It makes whole games that look real. It isn't a better forecaster than Elo or the market, and doesn't redo `outcome-distributions`, which owns players' ranges.

- Margins and blowouts come into line once leaders stop getting their strength twice.
- Comebacks and the late game stay right.
- Its forecast of a game's range is level with Elo's simple curve, or a bit worse, as the replay's was (F401).

## The noise ceiling
A perfect simulator would show about 0 clear misses out of 41 and an average miss of 0.8 luck units. Round two sits at 11 or 12 of 40, average 2.2. So what is left is real error, and worth chasing.

## The question
Can we play a season's games on a computer so that nobody could tell them from real ones by the scores, drives, comebacks and endings?

## Why it matters
- It answers "how often does this happen from here?" for spots too rare to count in real games.
- It is a test bench: we can plant a known effect in a fake season and see whether our methods find it.
- Players, props and what-if questions can later sit on top, once the games are right.

## Terms
Standard terms are in the [glossary](../../docs/GLOSSARY.md).

| New term | What it means |
|---|---|
| **Luck unit** | How much a real number moves if the same number of real games is redrawn |
| **Clear miss** | A simulated number more than 3 luck units from the real one |
| **The checks** | Scores, comebacks, drives, big plays and turnovers, late game: 40 numbers, plus the halftime number below |
| **Halftime number** | How much of a first-half surprise carries into the second half. Real: about -0.11 a point. Round two: about 0 |
| **Tilt** | How far the two teams' strength pushes the copied plays |
| **Good or bad day** | One team playing above or below itself for a whole game |

## Builds on
| Project | What we use |
|---|---|
| `team-strength` | Elo's expected margin, refit on earlier seasons only |
| `game-replay` | Its lessons: don't use a replay as the centre (F401); one spread for every game (F400) |
| The two explorations | The engine and checks, on branch `claude/game-simulator-1c3e37` (not merged) |

**Already tried, don't repeat:** a coach's own fourth-down habit (F404), softening the tilt alone, the pull-back alone, ratings that move the margin, changing plays when trailing late (already in the copied plays).

## Assumptions
- Plays from the two or three seasons before stand in for this season's. *Tested in every window.*
- Play-by-play from 2000-2005 has a sound clock and timeouts. *A first look says yes for 2001 on. In 2000 about 1 play in 8 repeats the last clock time, but 2000 counts for almost nothing by 2006. The build checks further; if it fails, the fresh window starts later.*
- Players don't matter in v1, except through their team's rating. *A known limit.*

## The seasons
| Window | Role |
|---|---|
| 2012-2018 | Every choice is made here |
| **2006-2011** | **The fresh test:** never simulated or scored (its plays were only copied from). Looked at once, after the code is frozen |
| 2019-2024 | Seen twice already. Reported, and it must not get worse |
| 2025 | The vault. Opened once, at the end |

## What the build tests
In this order, on 2012-2018, by round two's keep rule (fewer clear misses, no check worse), **judged on five seeds**, since one seed moved round two's count between 6 and 9.

| Row | Claim | Claude's odds | Expected (80% range) |
|---|---|---|---|
| **I1136** | Taking the copied teams' own strength out narrows the margins | 60% | average margin 0.6 points narrower (0.1 to 1.2) |
| **I1137** | After that, the pull-back and a softer tilt **together** earn a place | 40% | 1 fewer clear miss (-1 to 3) |
| **I1138** | Copying how real halves end, with exact seconds and timeouts from further out, fixes drives that die at the half | 50% | half the gap closed (10% to 90%) |
| **I1131** | A cell of its own for snaps inside the own 5, kept if it costs nothing over five seeds | 50% | pass share there within 3 points of real |
| **I1139** | The finished simulator has 8 or fewer clear misses of 41 on 2006-2011 | 40% | 10 (5 to 17) |

**The good-or-bad-day check.** The checks missed a planted day of 0.05 points a play. The halftime number moves toward it but by only 1.4 to 1.7 luck units in one window. The build pools 2006-2024, and reports **the smallest day it can see**. Until then, "no good or bad day" stays "not seen", not "ruled out".

**Quick football looks on real games** (no change to the simulator unless a check needs it): I1125 no-huddle's menu, I1126 after a sack, I1127 tired blocking, I1128 runs and play action, I1130 road false starts. Their odds are in `IDEAS.md`.

**Waiting for v2,** because v1 copies the call and result together: I255, I443, I521, I780, I781, I782, I783. I587 and I920 are forecasts of a game, not realism.

## Tests
| Piece | Ships if | Otherwise |
|---|---|---|
| **The engine** | On 2006-2011 it has fewer clear misses than round one's version, and no more than round two's 12 on 2019-2024 | It stays an exploration |
| **Each kind of answer** | Its own check has no clear miss on 2006-2011 and 2019-2024 | It ships with a printed warning naming what is off and which way |
| **Calling it "realistic"** | 8 or fewer of 41 clear misses on 2006-2011, none in comebacks or the late game | We say "close", and list the tells |

- **The planted mistakes are run again:** extra turnovers and less clock must be caught.
- **A tie goes to the simpler engine.**
- **Reported, not a test:** its range for each game's margin and total against Elo's simple curve. Claude expects level or up to 2% worse.
- **The vault:** one season is a loose test (luck units more than twice as wide), so it can only catch a big break. Reported as it comes.

## Inputs and outputs
**Inputs:** past play-by-play, Elo's expected margin, team ratings from earlier weeks. All known before kickoff.

**Outputs**
- **Whole fake games,** play by play, for any matchup and season.
- **A game table:** each fake game's score, margin, drives, turnovers and halftime score.
- **"From here" answers:** give it a score, clock, spot and timeouts; it returns how often each side wins and how the game ends.

## How it will be used
For questions about games and as our test bench. **Not for bets:** the market's range beats ours (F406).

## Plan
One build session, overnight.
1. Check the 2000-2005 play-by-play, then bring the engine into `composites/`, with leakage checks, and confirm it repeats round two's numbers.
2. The fixes above, in order, on 2012-2018. Freeze the code.
3. 2006-2011 once, then 2019-2024.
4. The quick football looks.
5. The "from here" tool, the vault once, then RESULTS.md with the interface card, five fake games and the case against.

**Left out of v1:** players, props, coaches' own habits, weather, overtime rule changes after 2024, and play calls chosen as a separate step.

**The case against, to carry into RESULTS:** it may be a good copy that teaches little, since it is made of real plays. Realistic games didn't forecast better before. And 2006-2011 is older football, so a miss there may be the era's, not the simulator's.
