# Screens, checkdowns and the charge (H386, H387, H388)

2026-12-27. Rules committed before any answer: [`RULES.md`](RULES.md). Nothing in `src/`, VOE or WAR changed. 2016-2024 only.

## In plain words

| Hunch | What it claims | Proposed verdict | Why |
|---|---|---|---|
| **H386** | A screen is the blockers' play | **Can't see it** (not opened) | With the CEO's own split planted, the test found it 10% of the time (needed 60%) |
| **H387** | A checkdown is the back's play | **Can't see it** (not opened) | The CEO's split was found 53% of the time; the one fallback allowed found it 26% |
| **H388** | Charging receivers for checkdowns makes their ratings carry better | **Failed**, with each team's checkdown habit taken off | On every earlier window the best charge was none at all |

**What it means for VOE or WAR: nothing changes.** WAR keeps paying the passer and the back half each on every target to a back, screens and checkdowns alike. That isn't shown to be right; we can't tell the splits apart. Receivers get no checkdown charge. VOE is untouched by all three.

## H386 and H387: whose play is it?

The test asks how much of a throw's gain stays with the team, the back and the quarterback as each changes. Before reading real answers, made-up answers with a known split were put on the real plays' own names, and the test was asked to find it. 300 draws each, carried variance 2% of play-to-play variance ([`plant_splits.txt`](plant_splits.txt)).

| Throws | Plays | CEO's split found | Claude's split called "failed" | Even split called "held" |
|---|---|---|---|---|
| Screens to backs, 2022-2024 | 2,152 | **10%** | 3% | 3% |
| Checkdowns, 2016-2024 | 14,922 | **53%** | 29% | 4% |

- **Screens are far out of reach.** Even with twice the carried variance (4%) the CEO's split was found 8% of the time. Three charted seasons is too little.
- **Checkdowns are close but short.** At 4% carried variance the CEO's split would be found 67% of the time, at 1% only 24%. We don't know which world we're in, and reading it would have meant opening the answer.
- The fallback that gives busy men less weight did worse (26%, [`plant_splits_weighted.txt`](plant_splits_weighted.txt)).
- **No real share, range or number for either hunch was computed.**

### The checkdown definition, and what it misses ([`definition.txt`](definition.txt))
Deciding: a throw to a back 0 to 5 yards past the line. Against FTN's charted checkdowns, 2022-2024:

| | Throws |
|---|---|
| Our definition | 4,190 |
| FTN's charted checkdowns to backs (screens out) | 4,836 |
| In both | 2,927 |

- We catch about **60%** of charted checkdowns. 36% are caught behind the line and 4% past 5 yards.
- About 30% of what we count isn't charted as a checkdown.
- 2.5% of backs' targets at 0-5 yards are flagged screens. Before 2022 they can't be removed.
- **How the definition changes the answer wasn't checked for outcomes**, because the answer wasn't opened.

## H388: the charge

Each checkdown charged every wide receiver and tight end on the field equally; less under fast pressure (pressured, ball out in 2.5 seconds or less). Sizes set on earlier seasons only. The rating is WAR's receiver input (his targets' EPA over replacement, per play on the field), not the whole of WAR.

### The planted check ([`plant_charge.txt`](plant_charge.txt))
| Test | Planted +0.01 found | Planted +0.03 found | Nothing planted, "found" |
|---|---|---|---|
| Movers (the rules' first choice) | 7% | **34%: can't see** | 2% |
| All receivers, team's habit taken off (the fallback) | **22%** | 96% | 4% |

So **movers weren't opened**, and the decision rests on the fallback. It can't see a gain as small as Claude's middle (+0.01).

### The deciding result ([`charge.txt`](charge.txt))
All receivers, 914 season pairs, 2018-2023 into the next season.

| | Next-season correlation |
|---|---|
| Today's rating | 0.259 |
| With the charge | 0.259 (size chosen: **zero**, every window) |
| Change | **0.000** |

That is "failed, never used" by the rules. It isn't only the choosing: on the scored seasons themselves, **no size and no discount gains more than +0.0001**, and bigger charges lose (-0.008 at the largest, [`grid.txt`](grid.txt), looked at after the answer). Every season and both positions are zero at the chosen size.

### Shown beside it: the raw charge (the trap)
Leaving in each team's checkdown habit, the charge looks better. It is not what decides.

| | Change in next-season correlation |
|---|---|
| All receivers | +0.019 (**-0.033 to +0.070**) |
| Wide receivers | 0.287 to 0.281 |
| Tight ends | 0.212 to 0.274 |
| With the team's quarterback EPA regressed out | +0.028 (-0.016 to +0.071) |
| Charges on random dropbacks of the season (null) | median -0.034, 95th -0.009 |
| Charges on random dropbacks of the same team (null) | median +0.002, 95th +0.022; 7% of draws at or above the real gain |

By season: 2018 0.000 (charge not yet chosen), 2019 +0.038, 2020 +0.023, 2021 -0.026, 2022 +0.023, 2023 +0.042; each range includes zero.

- The range includes zero, and the size chosen (4) is the largest on offer.
- It beats charges dropped anywhere in the league, so **which team** matters. Against the same team's random dropbacks it is much nearer chance.
- With the habit taken off it is gone. Read it as the offense's habit, carried by men who stay.

### The discount for fast pressure
**It doesn't help.** Every earlier window chose no discount. At a fixed size on the raw charge, discounting made it worse (size 4, full discount: -0.016, -0.025 to -0.007); on the team-adjusted charge the change is within noise. Only 6% of charged checkdowns come under fast pressure, so it could never matter much. These fixed-size readings were taken after the answer.

## The rebuild ([`check.py`](check.py), [`check.txt`](check.txt))
- H388 built again in separate code: the same chosen sizes, 0.2592 today, +0.0000 deciding, +0.0192 raw. The first run gave 0.2611 and +0.0180 because pandas and polars round the replacement percentile differently; matched to WAR's rounding, they agree.
- The split estimator agrees with a regression over every pair of plays to 2e-16, on made-up outcomes.
- **Not rebuilt:** the planted checks' percentages, the random-dropback nulls, the ranges.

## The case against
- **The equal split gives teammates nearly the same charge.** Within a team the charge varies only by which dropbacks a man was on the field for (its spread is a tenth of the rating's). "This receiver failed to get open" can't be seen at all without route and coverage data, which free data doesn't have. The test says an equal charge adds nothing to a rating, not that receivers never fail on a checkdown.
- The deciding test was the fallback, because movers, the sharpest test of the trap, can't be seen.
- "On the field" isn't "ran a route": blocking tight ends are charged.
- The definition misses checkdowns behind the line.
- The rating is one input to WAR, not WAR.
- The planted split effects are fixed over nine seasons, which flatters the split test; its real power is lower still.

## Not checked
- H386's and H387's real answers, by design.
- Movers' answer for H388, by design. (The planted check read how today's rating alone carries for movers: WR 0.06, TE -0.12.)
- 2025 is closed; 2026 wasn't read, row counts included.
