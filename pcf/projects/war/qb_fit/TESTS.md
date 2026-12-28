# Quarterback fit: the tests (2026-12-28)

Rules, written first: [`RULES.md`](RULES.md). Seasons 2016-2024; 2025 was not read. The confidences and Claude's odds are in the
hunch rows and were not changed. Verdicts are **proposed**; the CEO closes hunches.

## H398: offenses differ most in designed quarterback runs near the goal line

CEO 55%; Claude 65% the gap is widest inside the 20, about 2 times the gap elsewhere.
Scripts [`h398.py`](h398.py); outputs [`h398_plant.txt`](h398_plant.txt), [`h398_real.txt`](h398_real.txt).

**Planted check:** passes. A spread of 1.5 points elsewhere against 3.0 inside the 20 was found 300 times of 300 (1.5 against
2.25: 97%). With equal spreads the rule passed 4% of the time, as it should.

**Result.** 288 offenses (team-seasons), sneaks left out, chance taken out:

| Yards from the goal | League share | Spread between offenses, points of share (90%) | Against the zone's own average |
|---|---|---|---|
| 1-5 | 3.65% | 3.95 (3.06 to 4.90) | 1.08 |
| 6-20 | 2.46% | 3.14 (2.71 to 3.57) | 1.27 |
| 21+ | 1.29% | 1.83 (1.56 to 2.10) | 1.42 |
| 1-20 together | 2.76% | 3.30 (2.90 to 3.72) | 1.20 |

- **Deciding number:** inside the 20 minus elsewhere **+1.47 points (+1.15 to +1.80)**, beats 19 of 19 copies. That is 1.80 times
  the spread elsewhere (1.60 to 2.05); inside the 5, 2.16 times. With sneaks: +1.80 points.
- **The two readings disagree.** Against each zone's own average the spread is *narrower* near the goal line (inside the 20 minus
  elsewhere -0.22, -0.34 to -0.10; with sneaks -0.20). Offenses sit further apart in points near the goal line because every
  offense runs the quarterback more there, not because they split more sharply in proportion.
- **Rebuild** ([`rebuild.py`](rebuild.py), pandas): 3.30 and 1.83 points, **+1.47**, 1.80 times. Same.

**Whose it is** (adjacent seasons, share with the season's mean out, sneaks out, inside the 20):

| | Caller = opening coordinator | Head coach as caller |
|---|---|---|
| Same quarterback, new caller | **+0.49** (+0.21 to +0.75), 99 pairs | +0.23 (-0.01 to +0.55), 56 |
| Same caller, new quarterback | **-0.06** (-0.18 to +0.12), 69 pairs | +0.15 (-0.09 to +0.51), 77 |
| Both kept | +0.78 (+0.61 to +0.89) | +0.76 |

It goes with the quarterback. All plays read the same (+0.53 and -0.01). The offense's share is a trait: weeks +0.66, next
season +0.49.

**Verdict (proposed): held, counted in points of share.** The gap between offenses is widest near the goal line, inside the 5
most of all. Measured against how often each zone uses a quarterback run at all, it is not.
**What this means for fit:** a play caller's earlier share of quarterback runs doesn't carry to a new quarterback, so "this
offense asks for legs" can't be read from the caller. It is mostly the quarterback's.
**Can't see:** a designed run is any quarterback run not marked a scramble or kneel, so a broken play or a run-pass option
kept may be counted; sneaks are a rule of thumb (about 90% caught, 75-80% right); the caller is the opening coordinator, not
necessarily who called; the pairs that keep a quarterback also keep most teammates.

## H396: held long and thrown short is partly the quarterback's misread

CEO 45%; Claude 40% clearly follows him, +0.15 link. Script [`h396.py`](h396.py); output [`h396_plant.txt`](h396_plant.txt).

"Long" is 2.90 to 3.07 seconds, set inside each season. Of long-held throws 32.9% travel under 5 yards and 34.9% travel 15+.

**Planted check: stopped.** How often the rule would find a link of the size named:

| Sample | Size | finds +0.15 | finds it 60% of the time at | 80% at |
|---|---|---|---|---|
| Movers to a new team | 67 seasons, 43 QBs | **24%** | about +0.26 | about +0.36 |
| Wider: new team or new play caller | 166 seasons, 68 QBs | **53%** | about +0.17 | about +0.23 |

Both are under 60%, so the real link was never computed, for movers, stayers, the team's earlier quarterbacks or deep throws.

**The forecast, apart:** 209 season pairs, 159 scored. A habit worth 1% less error would be found 4% of the time, and even 8%
only 47%. Not run.

**Rebuild:** pandas gives the same 67 movers and 43 quarterbacks; a formula puts +0.15 at about 33%, +0.25 at 65% and +0.35 at
90% (higher than the simulation, which resamples quarterbacks and must also beat 19 copies). Both are under 60% at +0.15.

**Verdict (proposed): can't see it.** A link of about +0.26 or more among movers would probably have been found, but since the
real number wasn't opened, nothing is ruled in or out. H398's and F650's readings don't speak to it.
**Can't see:** whether anyone was open, so even a measured habit couldn't separate the quarterback's misread from receivers.

## H397: a quarterback fits when the offense asks for what he does well (timing, deep throws, legs)

CEO 35%; Claude 20% it can be shown, +0.01 points a dropback for one standard deviation of better fit.
Scripts [`h397.py`](h397.py); output [`h397_plant.txt`](h397_plant.txt).

**Planted check: stopped.** 74 quarterback seasons with a new team or play caller, 2017-2024, 49 quarterbacks.

| Planted, points a dropback for one standard deviation of fit | +0 | +0.01 | +0.02 | +0.03 | +0.04 |
|---|---|---|---|---|---|
| How often the rule finds it | 2% | **13%** | 38% | 68% | 91% |

It would take about **+0.027** to be found 60% of the time and +0.035 for 80%: on about 30 dropbacks a game, roughly 0.8 to
1.1 points a game for one step of fit, which is near the top of Claude's range or beyond it. The real fit number was not
computed, so the CEO's order of the three skills wasn't compared, and the eleven named examples weren't scored.

**Rebuild:** by formula on about 77 rows (it skips one row filter): +0.01 found about 21%, +0.02 51%, +0.03 81%. Both say
+0.01 can't be seen.

**Verdict (proposed): can't see it.** Why so few rows: a new team or caller, 150+ dropbacks, three earlier seasons of throws,
and a caller who had called for other quarterbacks before.
**Can't see:** what an offense asks is a stand-in (the opening coordinator's earlier shares). H398 found that for designed
quarterback runs those shares don't carry to a new quarterback, so "asks for legs" is weak however many rows there were.

## I1545: the three skills alone (the plain twin)

Claude 15%; +0.4% less error. Same rows, walk-forward 2019-2024 (60 rows scored).

**Planted check: stopped.** +0.4% was found 0 times in 300, and even 16% less error only 7%. Adding three numbers to a fit on
a few dozen earlier rows costs far more (about 12% to 16% more error from noise alone) than the size looked for.
**Rebuild:** with made-up skills, the error fell at all in only 6% of runs at +0.4% and 39% at 8%, with 12% more error on
average at +0.4%. Same answer.
**Verdict: can't see it.** Closed (moved to Killed).

## A mistake found and fixed on the way

The first planted checks for H397, I1545 and H396's forecast shuffled leftovers within each season without taking each
season's average out of them. With nothing planted, H397 read +0.0105: part of the real data had leaked into the "empty"
copy. So I saw that the between-season part of H397's real fit number leans positive; that is not the test's answer and was
not used. With the fix the empty copy reads +0.0001 and every planted size reads back at its size. No verdict changed (the
old, leaky check also stopped all three).

## Technical calls (any can be vetoed)

- Caller = the opening offensive coordinator, else head coach (as N29); head coach shown beside for H398.
- Sneak = a quarterback run with 1 yard or less to go, up the middle or off a guard.
- "Long" = the season's slowest 30% of throws; expected values are fit on other games of the same season, because the
  charting changed in 2023.
- H398's deciding number is the gap in points of share, not against each zone's average (the readings disagree).
- H396 had one wider fallback sample, fixed in the rules before any check.
- H398's planted spread elsewhere (1.5 points) was my guess; 1.0 and 2.0 gave the same.
