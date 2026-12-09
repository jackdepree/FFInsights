# Exploration: Scorekeeper (`scorekeeper`)

> First look, 2026-12-08. Pass rules and odds: [`BRIEF.md`](BRIEF.md) ("CEO hunches", "Methods"), written before the run (commit ffe7153). Script: `explore/first_look.py`; output: `explore/first_look.txt` and three csv tables. Seasons ≤2024; the 2025 vault stayed sealed. A look at the backlog first: no open idea in `IDEAS.md` fits (I511 and I640 are closed; the D10 dreams are about player style).

## In short

- **Seven charted columns carry the stadium's lean, all of them the stat crew's** (H197 failed as worded: you said three or fewer). Every control came out clean: tracking, charting, FTN, PFR and the plays' outcomes link to the stadium in none of 18 columns. So the design finds the crew, not the building.
- **Where the ball went on a run is the stadium's most of all.** Run location (middle or not) repeats +0.91 by stadium and run gap +0.88, stronger than pass location (+0.72, F621's column). Assisted tackles: +0.79.
- **Recorder breaks over time are common** (H198 held). The clearest:
  - participation's pressure flag jumped 28% in 2018 with sacks flat;
  - the man-coverage share jumped 43% in 2023 (new labels);
  - time to throw fell 6% in 2023;
  - the assisted share of tackles jumped 23% in 2021 (rushing yards moved 3%).
- **Go.** The pitch's go rule (three or more columns with a stadium effect as large as the team's) is met with seven.

## What we expected, and what went against it

The frame was a lab calibrating its instruments: most columns read the play, a handful counted by eye at the stadium carry its lean, and a few jumped when their source changed.

**What matched it:**
- the stadium-linked count landed at 7, inside my range (80% 3 to 8);
- tracking columns and FTN are clean;
- several breaks match a known change of source, mostly 2023's new participation feed.

**What went against it:**
- **The run columns are the strongest, not pass location.** Run location and run gap were in no finding as the stadium's. Player-style's first look read run gap as "the scheme's". It's the crew's first.
- **QB hits and passes defensed lean less than I expected:** stadium repeat +0.27 and +0.22. They clear the bar, but they're far from the run columns.
- **Tackles for loss are clean** (stadium r +0.04). A tackle for loss is set by the yards, which the crew doesn't judge.
- **Pressure's big break is 2018, not 2021.** F510 and F522 found a 2021 shift in how a missing lineman moves pressure. The league rate itself jumped in 2018.

## H197: the stadium

Method: one fit per season, with every regular-season cell (a game and an offense) explained by an offense team-season effect, a defense team-season effect and a stadium-season effect (ridge, 20 plays). A column counts when:
- a stadium's effect repeats into the next season in the same building, with r ≥0.2 and a 90% interval (over stadiums) above 0;
- the stadium's lasting spread is at least half the defense's.

| Column | Recorder | Stadium repeat (90%) | Defense repeat | Stadium / defense spread | Linked |
|---|---|---|---|---|---|
| run location: middle | crew | **+0.91** (+0.86 to +0.94) | +0.25 | 7.1 | yes |
| run gap: end | crew | **+0.88** (+0.80 to +0.91) | +0.38 | 4.4 | yes |
| assisted share of tackles | crew | **+0.79** (+0.73 to +0.83) | +0.27 | 4.7 | yes |
| pass location: middle | crew | **+0.72** (+0.64 to +0.77) | +0.29 | 2.8 | yes |
| receiver named on incompletions | crew | +0.34 (+0.25 to +0.42) | +0.09 | 2.4 | yes |
| QB hit rate | crew | +0.27 (+0.16 to +0.35) | +0.28 | 1.0 | yes |
| passes defensed on incompletions | crew | +0.22 (+0.12 to +0.29) | +0.05 | 2.3 | yes |
| yards after the catch | crew | +0.12 | +0.20 | 0.8 | no (repeat under 0.2) |
| pass deep | crew | +0.09 | +0.26 | 0.5 | no |
| air yards | crew | +0.07 | +0.31 | 0.4 | no |
| tackles for loss on runs | crew | +0.04 | +0.38 | 0.3 | no |
| time to throw, pressure | tracking | +0.13, +0.05 | +0.31, +0.24 | 0.6, 0.4 | no |
| man share, defenders in the box | charting | +0.07, +0.09 | +0.50, +0.43 | 0.2 | no |
| FTN's 8 flags (2022-2024) | FTN, control | −0.03 to +0.12 | | | none |
| PFR's QB hits and pressures (2018 on) | SIS, control | −0.02, −0.03 | +0.24, +0.26 | 0 | none |
| outcomes: EPA, yards a carry, negative runs, sacks, incompletions | control | −0.14 to +0.08 | | | none |

**The cheap twin** (F621's design: a stadium's raw rate against a team's road games) agrees on every linked column: stadium raw r +0.41 to +0.93 against road r +0.10 to +0.31.

**The pair that settles it is QB hits.** The stat crew's QB hits lean on the stadium (+0.27), while PFR's QB hits on the same plays, charted from film, don't (−0.02).

**Verdict: failed as worded** (closed by the CEO as proposed, 2026-12-08). Seven, not three or fewer.
- **Real?** No as worded: seven, not three or fewer. But the lean is confined: 18 of 25 recorded columns aren't linked, and all seven linked columns are counted by eye at the stadium.
- **Pays?** Not tested here. That's the build's question.
- My odds: 35% for three or fewer, size 5 (80% 3 to 8). The count of 7 is in my range.

## H198: breaks over time

The rule (written before the run):
- the league rate moves by more than the spread of the column's other season-to-season changes, with its own 90% interval clear of 0;
- the second reader, or the outcome, doesn't move: its change's interval includes 0.

Games are bootstrapped.

**13 columns pass the rule.** That overstates it, because the outcome control is often loose: EPA a dropback is too noisy to rule out a move in yards after the catch. **Read with a tight control, the clear ones are:**

| Column | Season | Change | Second reader | Why I'd call it the recorder |
|---|---|---|---|---|
| pressure (participation) | 2018 | 24.5% → 31.2% (+28%) | sacks +4% (interval includes 0) | the rate never returns; sacks don't move |
| man share (participation) | 2023 | 28.8% → 41.2% (+43%) | EPA no move | new labels in 2023 (the data menu) |
| time to throw (participation) | 2023 | 2.79 → 2.63 s (−6%) | sacks no move | the same 2023 feed change |
| QB hits (crew) | 2009 | 10.9% → 12.1% (+11%) | sacks +3% (includes 0) | then a steady climb to 14% with sacks flat. PFR's hits didn't move in 2022 when the crew's did |
| receiver named on incompletions (crew) | 2018-2019 | 96% → 90% | incompletions moved both ways | a 6-point fall in two seasons, never recovered: throwaways or batted balls logged without a target |
| assisted share (crew) | 2021 | 23.3% → 28.6% (+23%) | yards a carry −3% (moved) | the rule says football moved too, but a 3% change in yards can't make 23% more shared tackles. I count it, flagged |

**Stadium moves** (13 moves, a team's home-minus-road rate the season after a move against the season before):
- the clear one is assisted share (p <0.001);
- pass location, run location, tackles for loss and receivers named come in at p 0.04 to 0.09;
- the outcome "negative runs" also comes in at p 0.05, so tackles for loss may be the turf;
- tracking and charting columns don't change with a move;
- with 20 tests at 0.10, two would pass by chance, and six did.

**Verdict: held** (closed by the CEO as proposed, 2026-12-08). By the rule as written: 13 columns. With a tight control: 5 or 6.
- **Real?** Yes.
- **Pays?** Not tested here.
- My odds: 75%, size 3 (80% 1 to 5). The rule's count (13) is outside my range; the strict count (5 to 6) is at its edge.

## Reliability (errors in variables, reported only)

The stadium's share of a defense-season rate's spread, so a model reading the rate keeps about 1 minus it of its slope:

| Column | Stadium share | A slope keeps |
|---|---|---|
| assisted share | 0.70 | ~30% |
| run location: middle | 0.64 | ~36% |
| run gap: end | 0.51 | ~49% |
| pass location: middle | 0.44 | ~56% |
| receiver named on incompletions | 0.36 | ~64% |
| QB hits | 0.31 | ~69% |
| passes defensed | 0.29 | ~71% |

**Read this only for the linked columns.** The share includes the noise in each stadium's estimate, so columns with few seasons (FTN's 3) show 0.2 to 0.5 without any stadium repeat. That's noise, not lean.

## The noise ceiling

This expert cleans columns rather than forecasting a target, so its room is the stadium's share above: for the run and tackle columns, half to two thirds of a defense's season rate is the crew. Fitting noise: a stadium's effect with fewer than 4 games is dropped from the repeat, and the ridge keeps thin stadiums near 0.

## The case against

1. **The stadium isn't only the crew.** Turf, roof, crowd noise and the home team's own scheme across many seasons all live in the building. Two things argue it's the crew:
   - every outcome control (EPA, yards a carry, sacks, incompletions) and every film-charted twin (PFR, FTN) shows no stadium repeat;
   - the linked columns are the ones counted by eye.

   But a home team's scheme that never changes would also repeat by stadium. A team-by-season home-and-road check on the same team is the build's first job.
2. **The outcome sack rate repeats negatively by stadium (−0.14)**, which makes no football sense. It is probably an artefact of fitting three families in one ridge. It doesn't change a verdict, but the build should refit with the stadium effect alone on visiting teams' plays.
3. **H198's rule is loose.** A noisy control lets almost any break pass. I read the strict count beside the rule's count.
4. **Shared buildings** (MetLife, SoFi) pool two home teams' crews.
5. **One season to the next is the only repeat measured.** A crew that changes mid-span shows as a weaker repeat, not a break, unless it lines up with a stadium move.

## Go / no-go

**Go.** What the build would ship:
- **Cleaned columns** for the seven linked columns (the stadium-season effect taken out, fit on earlier seasons per W27);
- **a reliability per column and season;**
- **a break table** (column, season, size, second reader).

**It feeds:**
- line-play, dline-play and dline-run, which read run location and gap;
- context, which reads pass location;
- player-style's tackle measures, which can use the cleaned assisted share instead of road games only.

**Next look, before a brief:** the stadium against the home team's own scheme (point 1), and a refit with the stadium effect alone (point 2).

## The second look (2026-12-08)

Pass rules and odds: [`BRIEF.md`](BRIEF.md), "The second look's pass rules and odds" (commit 651017c), written before the run. Script: `explore/second_look.py`; output: `explore/second_look.txt`, `second_look_crew.csv` and `second_look_schemes.csv`.

### 1. The crew or the home team's scheme

The test: does a team's home-minus-road difference on offense agree with its home-minus-road difference on defense? A crew counts both sides, so its lean shows in both. A home team's scheme travels to its road games, so it cancels in each difference.

| Column | Offense diff against defense diff, r (90%) | Crew's? | Claude |
|---|---|---|---|
| run location: middle | **+0.88** (+0.83 to +0.91) | yes | 85%: held |
| assisted share | **+0.85** (+0.81 to +0.88) | yes | 85%: held |
| run gap: end | **+0.84** (+0.71 to +0.90) | yes | 85%: held |
| pass location: middle | **+0.69** (+0.62 to +0.75) | yes | 85%: held |
| receivers named on incompletions | +0.25 (+0.17 to +0.33) | under the bar | 55%: failed |
| passes defensed | +0.21 (+0.13 to +0.27) | under the bar | 55%: failed |
| QB hits | +0.19 (+0.12 to +0.26) | under the bar | 55%: failed |
| unlinked columns (air yards, depth, YAC, tackles for loss) | −0.00 to +0.16 | no | |
| outcomes (sacks, EPA, yards a carry) | −0.02 to +0.05 | no | |

**The strong four are the crew's beyond doubt.** A home team's scheme can't explain them, because the lean appears on both sides of the ball at once.

**The weaker three are partly the crew's.** Their two sides agree (every interval sits above 0), but at r 0.2-0.25, under the bar. Something else at home, like the crowd, or noise in rare events, shares their stadium lean.

### 2. The stadium effect alone

The stadium effect is the mean of the two differences. It repeats into the next season in the same building:
- **the strong four:** +0.70 to +0.83;
- **the weaker three:** +0.15 to +0.26;
- **sacks:** −0.09 (−0.15 to −0.04). That's within ±0.1, so my 75% held, but it's still below 0. A small, steady home lean in sacks, perhaps the crowd, flips sign between seasons for reasons I can't see. It's flagged, not used.

### 3. Schemes from road games (the CEO's method)

A team's scheme rate is scored by its r with its own next-season road-only rate:

| Column | Plain | Road ×3 (the CEO's) | Road only | Cleaned (stadium effect from earlier seasons out) |
|---|---|---|---|---|
| pass location: middle | +0.26 | +0.33 (**+0.07**, +0.03 to +0.11) | +0.35 (+0.09) | +0.35 (+0.09) |
| assisted share | +0.10 | +0.18 (**+0.08**, +0.02 to +0.13) | +0.20 (+0.10) | +0.18 (+0.08) |
| run location: middle | +0.31 | +0.35 (**+0.04**, +0.02 to +0.06) | +0.32 (+0.02) | +0.32 (+0.02) |
| run gap: end | +0.29 | +0.31 (+0.02, −0.01 to +0.04) | +0.27 (−0.02) | +0.34 (+0.05) |
| weaker three (QB hits, passes defensed, receivers named) | | +0.00 to +0.01 | −0.03 to +0.01 | +0.01 to +0.02 |
| unlinked four | | −0.01 to +0.02 | −0.04 to +0.01 | −0.01 to +0.00 |

**What the CEO's method does:**
- **It works.** Weighting road games three to one beat the plain rate on 3 of the strong 4 (Claude 80%: held), by about +0.05 in r on average (Claude about +0.10, 80% +0.03 to +0.20: in range).
- **Where there's no crew lean, it costs nothing.** On the unlinked columns it ties (3 of 4 tie or lose: Claude 70%, held). Reading road games only loses there, because it throws away half the sample (air yards −0.04, tackles for loss −0.04).
- **Road only beat road ×3 on 2 of 4,** a coin flip (Claude 50%).

**Cleaning against road weighting:** over the seven linked columns, cleaning gains +0.039 in r against road ×3's +0.031. It was at least as good on 3 of the strong 4 (Claude 55%: held), but the gap between the two is small, so it's a tie by eye. By rule k, a tie goes to the simpler method. Road weighting needs no stadium model at all.

**Against the frame:** I expected cleaning to be the product. A one-line rule, weighting road games, does most of what it does for reading a team's scheme. What cleaning adds beyond road weighting:
- a per-game cleaned value, for play-level models such as context and line-play;
- the reliability per column;
- the break table (H198), which no weighting can replace.

### The second look's case against

1. **One target.** Next season's road rate rewards anything that drops the crew. A forecast target, such as yards, wasn't tried.
2. **The weaker three are mixed,** so cleaning them with a stadium effect may remove some real home football along with the crew.
3. **Cleaning used three earlier seasons, shrunk.** A better prior (more seasons, or the crew's breaks) might widen its edge over road weighting.
