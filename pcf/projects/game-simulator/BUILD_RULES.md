# game-simulator v1: build rules and odds (written before any scored run, 2026-12-26)

Written by the build session before any new fix was run and before 2006-2011 was looked at. Only
round two's kept setup had been rerun by then, to check the port: on 2012-2018 at seed 0 it gives
the same 40 values as `EXPLORATION2.md` (6 clear misses of 40; with the halftime number, 7 of 41).

## The rules

- **Windows:** every choice on 2012-2018; 2006-2011 once, after the code is frozen in a commit;
  2019-2024 after that; 2025 stays closed.
- **Seeds:** 0 to 4. A number is the mean over seeds of each seed's clear misses (and average miss).
- **Keep rule:** round two's. Fewer clear misses by 0.5 or more, or level (within 0.5) and the
  average miss down 0.10; and no check worse (its clear misses up 0.5 or more, or its average miss up
  more than 0.25). A tie goes to the simpler engine.
- **Order:** I1136, I1137, I1138, I1131, each on top of what was kept before it.
- **Where a fix has several settings,** the one with the fewest clear misses is chosen, then the
  lowest average miss, and only that one is held against the keep rule.

| Fix | Settings tried |
|---|---|
| I1136, take the copied game's strength out | `strip=elo:0.5`, `strip=elo:1`, `strip=elorate:1` (the Elo gap; with the ratings too) |
| I1137, softer tilt and pull-back together | `soft=1` with `half=a:b`, at factor 1 and 0.5 |
| I1138, exact clock further out before the half | `h1=180`, `h1=240`, `h1=300` |
| I1131, a cell of its own inside the own 5 | `deep=1`; kept if it costs nothing (no check worse, clear misses not up by 0.5 or more) |

The pull-back's size is set from the give-back, not searched: with `g` the real minus the fake
give-back on the config kept so far, `s` the leader's share of the real give-back and `k` the mean
margin points per unit of tilt, `a = factor * 4 * |g| * s / k` and `b = factor * 4 * |g| * (1 - s) / k`.

## Odds (the middle, then the 80% range)

The brief's odds are in `IDEAS.md`; these are this session's own, on the same bets.

| Bet | Odds | Middle (80% range) |
|---|---|---|
| I1136 is kept | 65% | average margin 0.5 points narrower (0.2 to 1.0) |
| I1137 is kept | 40% | 0.8 fewer clear misses (-0.5 to 2) |
| I1138 is kept | 30% | a third of the gap in drives dying at the half closed (0 to 70%) |
| I1131 is kept | 60% | pass share inside the own 5 within 2 points of real (0.5 to 4) |
| I1139: 8 or fewer clear of 41 on 2006-2011 | 35% | 10 clear (7 to 15) |
| The engine ships (the brief's test) | 85% | 10 clear of 41 on 2019-2024 (8 to 13) |
| Comebacks: no clear miss on either window | 40% | |
| Late game: no clear miss on either window | 45% | |
| Halftime: no clear miss on either window | 50% | |
| Big plays and turnovers: no clear miss on either window | 35% | |
| Scores: no clear miss on either window | 10% | |
| Drives: no clear miss on either window | 5% | |
| Planted extra turnovers and less clock are both caught | 90% | |
| Smallest good-or-bad day the checks see | | 0.05 points-value a play (0.03 to 0.08) |
| Margin range score against Elo's simple curve | | 0.7% worse (0.3% better to 2.5% worse) |
| Total range score against the simple curve | | 0.8% worse (0.5% better to 3% worse) |

## Added after I1136's first result (2026-12-26)

All three settings were rejected: they close the halftime number (-0.078 against a real -0.099 at
`strip=elo:1`) but break the late game, more the stronger the setting. One more setting is tried,
**chosen after seeing that result**: `strip=elo:1,latestrip=0` (the strength stays in on the late
plays, which are chosen for the clock). Same keep rule. Odds it is kept: 35% (the big-play bunching
may still fail); late-game clear misses back to 0: 75%.


## The freeze (2026-12-26, before 2006-2011 was looked at)

None of I1136, I1137, I1138 or I1131 passed the keep rule on 2012-2018. The frozen engine is round
two's, `late=10,decay=0.4,rate=shared:1` (`harness.FINAL_SPEC`). The commit holding this section is
the freeze: no change to the engine, the measures or the spec after it.

Round one's comparator is whichever of its two versions (`A`, no teams; `base`, two teams) has fewer
clear misses on the window: the harder of the two to beat.
