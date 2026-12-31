# Experiment C (I1880): does VOE's method find the credit we know is true? Rules, before any scoring (2026-12-30)

**Odds, written by the strategy chat before this:** VOE orders linemen by true worth at 0.5 or better: **35%**; middle
0.35; 80% range 0.05 to 0.65. Judged on **one season**, rank correlation, the lab as it is now, mean over leagues.

## The lab league
32 teams. Each play: one offense's eleven against another's eleven, boxes of 6 / 7 / 8 at 45 / 40 / 15%, zone and gap
half each, the smart back. Real numbers, 2021-2024 regular seasons ([`league_numbers.json`](league_numbers.json)):

| What | Number used |
|---|---|
| Runs per team a season | 414, over 17 games |
| A starting lineman misses a whole game / a snap in a game he plays | 13.0% / 5.5% |
| A starting front man misses a game / a snap | 7.6% / 39.0% |
| The lead back misses a game; carries split over three backs | 9.6%; 62 / 28 / 11% |
| Changes team between seasons: line / front / backs | 22.5 / 29.6 / 26.3% |
| Gone the next season: line / front / backs | 12.3 / 12.8 / 4.0% |

- Every spot has a starter and one backup (three backs). Tight ends, receivers and the fullback use the line's numbers;
  linebackers and defensive backs the front's, with no rotation inside a game. A man who is gone is replaced by a new
  one; movers swap places with other movers at the same spot.
- **Strength.** A man's strength is a fixed part, the same all four seasons, and a part that changes play to play, each
  with spread `SPREAD` / √2 (together the lab's own `SPREAD`). **The half-and-half split is a judgment.** Backups are
  drawn like starters.
- **A back's strength** is one number that moves his top speed (10.36 + 0.3 per sd, yd/s) and his lane judgement
  (`NOISE` x exp(-0.5 per sd)). **Both sizes are judgments;** the lab had no back strength.
- Defenders' strength only changes how they shed and are blocked; the lab's tackles don't depend on it.

## True worth
For each position (LT LG C RG RT, LE NT DT RE, back) and each of five strengths (-2.5, -1.25, 0, 1.25, 2.5 sd): the same
plays with a man of that strength in that spot, everyone else drawn at random. Worth = mean yards with him less mean
yards with the average man, **per play he is on the field** (sign turned for defenders). A man's worth is read off his
position's curve. Its noise is reported (two halves of the plays). This is his worth among average team mates, not with
the ones he had.

## The methods, on the same league
The outcome is yards. Expected yards = the league's mean that season for the box count. Value = yards less expected.
- **(a) VOE's method**, shipped v4 on runs (`half_each_zero` changes only the passer):
  - linemen: `line`, the even split. 0.2 of each run's value to each of five linemen on the field; shrunk with
    150 weighted plays. **VOE publishes this but leaves it out of its total.**
  - backs: `back`, his runs' value, shrunk with 100 carries.
  - front: `run_d`, tackles for loss (the tackler, and the play lost yards) less the front's rate times his snaps,
    shrunk with 300.
  - also shown: the `unit` plus-minus (ridge 10,000, half of last season as the prior), published, not in the total.
- **(b) team average:** every man gets his team's mean value (defense: the mean allowed, sign turned).
- **(c) with or without:** mean value of his team's runs with him on less without him; 0 if either has under 20.
- **(d) ridge on who was on the field:** all 22 men (the back is the runner), value as the target, the penalty picked
  from 100 to 10,000 by predicting held-out plays of the same league.

**Simplified against real VOE:** yards in place of EPA smoothed and set against the situation (the lab has no down,
distance or score); no point-in-time expectation; no expected-points scaling (it doesn't change an order); the box is
the only situation; four seasons means each season's value averaged by chances, not VOE's three-season weights for backs;
`even` needs no run direction.

## Scoring
- **Order:** rank correlation of value with true worth, across all men of a group (linemen, backs, front) with 100 snaps
  (backs 30 carries). **One season:** each season scored by itself, then averaged. **Four seasons:** all four together.
- **Two linemen on one team:** over every pair of starting linemen on the same team, the share put in the right order
  (0.5 is a coin).
- **Range:** 20 leagues for the lab as it is; the middle and the 10th to 90th.

## Checks
- **Everyone equal** (no fixed part): every method's value must not repeat. Odd games against even games, correlation
  near 0.
- **One huge lineman planted** (+5 sd): (d) must put him first of the linemen in most leagues.

## Repeat
Two kept search settings, 103 and 93, 10 leagues each, with their own true worth. Does the order of methods change?

## Said about the lab only
The lab is too all-or-nothing on free men: one beaten block usually ends the run. That should make a lineman's strength
show **more** in yards than in football, so the lab likely **flatters** every method's order for linemen. Gains past
5 yards are drawn from real runs and carry no one's strength, which pushes the other way.

## Change, 2026-12-30: stages, for run time (before any league is scored)
The full run needs about 5 hours, not 90 minutes. The strategy chat's call: main answer first. **No score has been
seen** beyond a code test on a league a sixth the size with a 20-play true worth, whose numbers mean nothing.

1. **Stage 1:** true worth for the lab as it is (all five strengths); the two checks with **5 leagues** each; **if
   either fails, stop**; then the 20 leagues.
2. **Stage 2,** only if stage 1 gives a clear order of methods: true worth and 10 leagues for each kept setting. A clear
   order means the 20-league middles of the best methods for linemen differ by more than league-to-league luck.

**The checks, made exact now:**
- **Everyone equal** passes if every method's odd-against-even correlation, averaged over the leagues, is within 0.10
  of 0, for linemen, backs and front. **The front is read within each position** (then averaged): a defensive end makes
  more tackles for loss than a nose tackle at equal strength, which is where he lines up, not who he is. The pooled
  number is reported too. If the average's standard error is over 0.05, add leagues, up to 10.
- **Planted lineman** passes if the ridge, over four seasons, puts him first in at least 4 of 5 leagues; 2 or fewer
  fails; 3 adds leagues up to 10, where it needs 6.
- The front's order is also reported within position, as an extra.

## Change, 2026-12-30: how true worth's noise is measured, and more plays (before any league is scored)
The first code measured noise by splitting the plays into every other one, which also split zone runs from gap runs.
It measured zone against gap, not noise. Now noise comes from **independent batches** of 10,000 plays per position and
strength: the order of men (strength drawn at random at each position) under one batch against another. A lineman's
worth is small (under 1 yd a play across five sds), so this matters. **Add batches until the combined order repeats at
0.90 or better for linemen and front, up to four batches;** say what was reached. The first batch is the one already run.
