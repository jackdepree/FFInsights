# Close calls: results (2026-12-29)

The question: results that lean held with a range just past zero. Are they real? Rules in
[`RULES.md`](RULES.md), rows in [`LIST.md`](LIST.md), odds in [`ODDS.md`](ODDS.md), all committed before
2025 Weeks 1-16 were read.

## The answer

**Partial: 12 of 34 rows.** 9 of the 12 kept their direction on 2025 (75%). A plain coin does that well
about 7% of the time, so this doesn't show the leans are more than luck. The topic-resampled range
(57% to 92%) is narrower than the doubt. The other 22 rows are being measured.

**No single hunch or idea is settled by this.** One season can't see any of them.

One test was run and it cleared; luck alone clears about 1 in 20. No hunch was tested on its own.

## Hunches

No pooled range was computed: the planted check said a true effect of the first size would clear zero in
the pool only 35% to 56% of the time, under the 80% bar ([`ODDS.md`](ODDS.md)). "2025" is one season alone, a
direction and a size with no range.

| Hunch (the CEO's confidence) | First result | 2025 alone | Same way? | Pooled | Proposed verdict |
|---|---|---|---|---|---|
| H407, backup in: more first reads (50%) | +2.3 points (-0.1 to +4.7) | +5.4 points, 10 team-seasons | yes | not run | still can't see it |
| H335, a slump raises injury risk (25%) | +2.8% per SD (-0.2 to +5.9) | +3.0% | yes | not run | still can't see it |
| H336, lineman out: play action and screens (20%) | +1.76 points (-0.04 to +3.65) | +2.61 points, 127 games | yes | not run | still can't see it |
| H357, runs avoid a strong inside tackle (45%) | -0.59 points (-1.26 to +0.08) | **+1.39 points**, 27 tackles | **no** | not run | still can't see it |
| H416, a great run game helps the pass through third downs (35%) | +0.0022 (-0.0006 to +0.0052) | +0.0013 | yes | not run | still can't see it |
| H161, some teams are better after half, same coach (60%, count only) | correlation +0.07 | +0.13, 25 teams | yes | not run | unchanged |
| H155, dropping the fastest pressures steadies the rate (30%, count only) | +0.009 | +0.009, 32 defenses | yes | not run | unchanged |
| H184, faster throws after a roughing call (10%, count only) | -0.018 seconds | -0.042 seconds, 72 offense-games | yes | not run | unchanged |

- **H407:** calling the usual passer's own games "missed" at random beats the real number 4% of the time.
- **H336:** moving the out games around within a team's season beats it 8% of the time. Screens +1.2
  points and play action +1.2 did the work; runs -0.3 and deep throws +0.1.
- **H357:** 2025 went the other way: with the team's best inside tackle on, more runs went around the end,
  as Claude's first guess had it. Shuffling his on-field marks gets that far 12% of the time, so this is
  not a reversal either.
- **H416:** this is the team part of the first-half to second-half test. It goes together; nothing here
  shows a cause.
- **H321, H299, H202, H306, H309: not measured** (below).

## Ideas

Ideas are counted, not judged one by one (RULES.md).

| Idea | First result | 2025 alone | Kept? |
|---|---|---|---|
| I87, after an in-season QB change, totals come in under | -0.57 points against the closing total | +1.42 points, 101 games | no |
| I681, a moneyline richer than the spread wins more | +0.30 | +0.75, 233 games | yes |
| I193, a lead back who moves takes his share with him | +0.26 | -0.35, only 4 backs | no |
| I1077, a coach's opening-drive edge repeats | +0.15 (odd against even games) | +0.007 against the same coach's earlier seasons, 24 coaches | yes, by almost nothing |

## The direction count (I1542)

| | |
|---|---|
| Kept | 9 of 12 (hunches 7 of 8, ideas 2 of 4) |
| Share and 90% range, resampled by 8 topics | 75%, 57% to 92% |
| Without the three rows that kept by almost nothing (H155, H416, I1077) | 6 of 9 |
| Claude's odds, written first | 65% it passes: passed. Middle 58% kept (80% 50 to 66): landed above |
| Claude's per-row odds added up | 6.9 of 12 expected, 9 seen |

[`count.py`](count.py), [`count.txt`](count.txt).

## Second build

[`rebuild.py`](rebuild.py) is separate pandas code; [`rebuild_2025.txt`](rebuild_2025.txt). **The
direction agrees on all 12 rows.** Eight sizes match to about 0.01 or better (H357, H416, H155, H184, I87,
I681, I193, I1077). The others:

| Row | First build | Second | Why |
|---|---|---|---|
| H407 | +5.41 points | +5.60 | simpler expectation for the first read |
| H335 | +3.03% | +2.47% | cell means in place of the original's fit; same player-weeks |
| H336 | +2.61 points | +2.70 | one pooled difference; same player and team frame as the original |
| H161 | +0.134 | +0.130 | own game-half table |

H335 and H336 reuse the original's data frames, so only their last step is independent. H336's 127 games
and the second build's 206 are the same data: 79 of them are in seasons with no game to compare.

## The case against

**The 12 rows are not a random draw.** The list had 34 measured rows; these are the 12 that were cheap to
rebuild. Rows that needed a WAR, VOE or forecast rebuild are all missing, and they may lean for other
reasons.

Beside that:
- **The range is too narrow.** With 8 topics, resampling by topic understates the doubt. The plain coin
  count (about 7%) is the fairer read.
- **One season's signs are noisy.** The dry run treated 2024 as the new season and kept only 7 of 12,
  though 2024 is inside most first results and should have flattered them.
- **Three rows kept by a hair.** H155, H416 and I1077 are near zero, where the sign is close to a coin flip.
- **One season shares its league-wide trends** across rows, which the topics don't capture.

## What couldn't be seen, or wasn't measured

- **Every hunch on its own:** one part-season adds too little. 2026 adds a second.
- **H321:** who calls plays in 2025 isn't in the data.
- **H299, H306, H309:** movers and coverage tests that need their own rebuild. Not done.
- **H202:** needs VOE forecasts for 2025 made only from earlier data. Not built.
- **H215, H112, H165, H296, H382 and 13 ideas** (I1127, I432, I441, I30, I1242, I1247, I942, I686, I1720,
  I1522, I604, I745, I260): not measured, for the session's size. Cut before 2025 was read.
- The other rows LIST.md drops or can't measure are listed there.

## What was not verified

- H184's usual-split draws are random and the number moves by a few thousandths between runs (its
  direction on 2025 doesn't).
- H336's "good lineman" uses contracts by signing year, so a deal signed during 2025 can count before it
  was signed. This is the original's design.
- "Old numbers reproduced": 11 of the 12; H184 gives -0.011 against -0.018, inside its random draws.
- A run-time check in the dry run: no season's data was opened except through [`reader.py`](reader.py). The
  four files the original code opens itself (saved WAR and VOE histories, contracts, a coordinator list)
  are cut to seasons before or up to 2025 in its own code.

## Technical notes

[Decision 0159](../../../docs/decisions/0159-close-calls.md). The first results' run files:
[`old.txt`](old.txt), [`dry_2024.txt`](dry_2024.txt), [`new_2025.txt`](new_2025.txt).
