# Close calls: results (2026-12-29)

The question: results that lean held with a range just past zero. Are they more than luck? Rules in
[`RULES.md`](RULES.md), rows in [`LIST.md`](LIST.md), odds in [`ODDS.md`](ODDS.md). Each row's number and
direction were committed before 2025 Weeks 1-16 were read for it.

## The answer

**Yes as a group, by the written rule: 24 of 35 rows kept their direction on 2025 (69%).**

| Read | Result |
|---|---|
| Plain coin: chance of 24 or more heads in 35 | **2.0%** |
| Resampled by 18 topics, 90% range (the pass rule: above 50%) | **59% to 79%**: passes |
| Without H321, which rests on a stand-in: 24 of 34 | 71%; coin 1.2%; range 60% to 82% |

The plain count and the topic range agree on the whole list. **They don't show it in every part:**

| Part | Kept | Coin chance | 90% range by topic |
|---|---|---|---|
| The first 12 (read first, picked for being cheap) | 9 of 12, 75% | 7.3% | 57% to 92% |
| The 23 added | 15 of 23, 65% | 10.5% | 48% to 81% |
| Hunches | 14 of 18, 78% | 1.5% | 65% to 93% |
| **Ideas** | **10 of 17, 59%** | **31.5%** | **36% to 82%** |

So the CEO's leans held up as a group; Claude's ideas on their own can't be told from a coin. These splits
were not pre-registered as tests.

**No single hunch or idea is settled by this.** One part-season can't see any of them.

**One test was run and it cleared**; luck alone clears about 1 in 20. No hunch was tested on its own.

Claude's odds, written first: 65% it passes (passed); 58% of rows keep (80% 50 to 66), and 69% did, above
the range. Claude's per-row odds added up to 19.9 of 35; 24 were seen. The dry run on 2024 gave 24 of 35
too (7 of 12, then 17 of 23), but 2024 sits inside most first results, so it says little.

[`count.py`](count.py), [`count.txt`](count.txt).

## Hunches

No pooled range was computed: the planted check said a true effect of the first size would clear zero in
the pool only 35% to 56% of the time, under the 80% bar ([`ODDS.md`](ODDS.md)). "2025" is one season
alone. "Still can't see it" means the hunch stays where it was.

**The ten picked to be tested alone**

| Hunch (CEO's confidence) | First result | 2025 alone | Same way? | Proposed verdict |
|---|---|---|---|---|
| H407, backup in: more first reads (50%) | +2.3 points (-0.1 to +4.7) | +5.4 points, 10 team-seasons | yes | still can't see it |
| H335, a slump raises injury risk (25%) | +2.8% per SD (-0.2 to +5.9) | +3.0% | yes | still can't see it |
| H336, lineman out: play action and screens (20%) | +1.76 points (-0.04 to +3.65) | +2.61 points, 127 games | yes | still can't see it |
| H416, a great run game helps the pass through third downs (35%) | +0.0022 (-0.0006 to +0.0052) | +0.0013 | yes | still can't see it |
| H202, VOE sees lineup news the market misprices (20%) | +0.24 points (-0.06 to +0.55) | +0.29 points, 233 games | yes | still can't see it |
| H309, a miss to an open receiver is the QB's (35%) | +0.55 (-0.12 to +1.50) | +0.11, **9 passers** | yes | still can't see it |
| H357, runs avoid a strong inside tackle (45%) | -0.59 points (-1.26 to +0.08) | **+1.39**, 27 tackles | **no** | still can't see it |
| H299, openness is partly role and team (30%) | +0.29 (-0.05 to +0.58) | **-0.15, 9 movers** | **no** | still can't see it |
| H306, slender receivers fail against man (30%) | -0.009 targets a snap | **+0.007**, 114 receiver-seasons | **no** | still can't see it |
| H321, the caller sets the read order (70%) | +0.36 (-0.10 to +0.89) | **-0.15, 19 pairs**, stand-in | **no** | still can't see it |

**The eight in the count only** (verdicts unchanged)

| Hunch (CEO's confidence) | First result | 2025 alone | Same way? |
|---|---|---|---|
| H161, some teams are better after half (60%) | correlation +0.07 | +0.13, 25 teams | yes |
| H155, dropping the fastest pressures steadies the rate (30%) | +0.009 | +0.009, 32 defenses | yes |
| H184, faster throws after a roughing call (10%) | -0.018 seconds | -0.042, 72 offense-games | yes |
| H215, a usage jump at the round 1/2 line (40%) | +0.12 of a starter's usage | +0.46, 24 picks | yes |
| H112, replacing a lost top player against leaving the spot (30%) | +0.0095 EPA a play | +0.0053, 68 groups | yes |
| H165, the score-state tilt follows the coach (80%, for a wider claim) | correlation +0.08 | +0.10, 23 coaches | yes |
| H296, the QB decides who takes over from a quiet star (20%) | +0.038 | +0.076, 125 cases | yes |
| H382, a deep threat lightens the box (35%) | -0.014 men | -0.052 (90% -0.096 to -0.008) | yes |

**H382** is the one row whose 2025 range clears zero on its own. It was not planned as a test and no
planted check was run for it, so it's a lead, not a result.

## Causal designs and their fake checks

- **H407** (backup in): calling the usual passer's own games "missed" at random beats the real number 4% of
  the time.
- **H336** (lineman out): moving the out games around within a team's season beats it 8% of the time.
  Screens +1.2 points and play action +1.2 did the work; runs -0.3 and deep throws +0.1.
- **H357** (on and off): shuffling his on-field marks gets as far as +1.39 12% of the time, so 2025's flip
  isn't a reversal either.
- **H299, H309, H321** (who moved): shuffling who got which team or partner reaches the real number 50%,
  31% and 63% of the time ([`fake_movers_2025.txt`](fake_movers_2025.txt)). With 9 to 19 cases, one season
  says nothing about them.
- **H416:** goes together; nothing here shows a cause.

## H336 with only pre-season contracts

"Good lineman" now means the contract signed before that season, not any deal up to that year.

| Seasons | As scored | Pre-season contracts only |
|---|---|---|
| 2022-2024 | +1.76 points, 380 games | +2.17, 336 games |
| 2024 | -0.11, 79 games | +0.34, 84 games |
| 2025 | +2.61, 127 games | +2.33, 123 games |

The lean holds either way on 2025. The count uses the scored version. The contract file has the signing
year only, so the pre-season version also drops that spring's signings.

## Ideas

Counted, not judged one by one (RULES.md). "Error" rows ask whether adding the thing lowers squared error.

| Idea | 2025 alone | Kept? |
|---|---|---|
| I1242, a QB's runs help forecast next season | 5.9% less error, 30 QBs | yes |
| I1522, hurries beside hits and sacks | 2.1% less error, 143 rushers | yes |
| I441, the front's success to date | 0.11% less error | yes |
| I260, the front's rating adjusted for offense | 0.11% less error | yes |
| I432, EPA margin as a second reading | 0.01% less error | yes |
| I30, long first half hurts the pass defense | +0.023 EPA per 10 snaps | yes |
| I1127, late pressure after long drives | +0.5 points of pressure rate per 10 plays | yes |
| I745, a readable play-caller | +0.016 EPA a snap per SD, 25 coaches | yes |
| I681, a moneyline richer than the spread | +0.75, 233 games | yes |
| I1077, a coach's opening-drive edge repeats | +0.007, 24 coaches | yes, by almost nothing |
| I87, totals after a QB change come in under | +1.42 points, 101 games | no |
| I193, a lead back who moves takes his share | -0.35, 4 backs | no |
| I1720, big runs and second-half first downs | -0.007 | no |
| I942, a starting defensive back out | -0.010 EPA a dropback | no |
| I1247, a running QB and his back | -0.009 a carry per SD | no |
| I604, depth when a starter is out | -0.67 points per SD | no |
| I686, the early-season hangover | -0.91 points per SD | no |

## Second build

Every 2025 number was built twice, in separate code.

- **The first 12** ([`rebuild.py`](rebuild.py), [`rebuild_2025.txt`](rebuild_2025.txt)): direction agrees on
  all 12. Sizes match to about 0.01 except H407 (+5.41 and +5.60), H335 (+3.03% and +2.47%), H336 (+2.61
  and +2.70), H161 (+0.134 and +0.130). H335 and H336 reuse the original's data frames, so only their last
  step is independent.
- **The 23 added** ([`rebuild2.py`](rebuild2.py), [`rebuild2_2025.txt`](rebuild2_2025.txt)): direction
  agrees on all 23. Twenty-one match to 0.0001. H306 is +0.0095 against +0.0065 (cause not traced) and
  I1247 is -0.0094 against -0.0087 (fixed pulls in place of the fitted model). The second build shares the
  reader, PCF's Elo walk (I604) and the scikit-learn model (I745).

## The case against

- **The coin is not exactly the right null.** Rows share a season, players and league trends. Topics catch
  some of that, not all. 2.0% is likely too small.
- **The rows are very uneven.** Twelve rows have 30 or fewer cases; several sit near zero (I432, I1077, H155,
  H416, I441, I260), where the sign is close to a flip. Without the three near-zero rows of the first 12:
  21 of 32, coin 5.5%, range 56% to 77%.
- **It passes on hunches, not ideas.** The hunch and idea split was looked at after the fact.
- **The first 12 were read before the other 23 were built.** Those 23 had their directions fixed by the
  list, but Claude wrote ten of their odds after seeing 9 of 12 and the dry run.
- **Six of the 23 are smaller versions of the first design** (H321, I441, I604, I1247, I260, I1522; see
  LIST.md). Without H321 the count is stronger, so no conclusion hangs on that stand-in.
- **One season.** 2026 is the next new one.

## Couldn't be seen, or not measured

- **Every hunch on its own.**
- **H246** (needs a 2025 WAR fit), **H264** (no 2025 coordinator data), **H275** (needs the frozen fantasy
  build), **H369** (didn't lean held).
- **The ideas** LIST.md lists as dropped, unmeasurable on Weeks 1-16 or needing another project's build.

## What was not verified, and what went wrong

- **H112 was run twice on 2025.** The first run crashed: the original code's season range was stuck at
  2024. The fix changed only which seasons are read; no 2025 number had been seen. Old and 2024 values were
  unchanged.
- The 2024 dry run can't catch code stuck at 2024 or earlier. The other rows' 2025 case counts differ from
  their 2024 ones, and the second build reads 2025 on its own.
- **Old numbers:** most match to the second figure. H299 +0.27 against +0.29, I942 +0.010 against +0.008,
  I1522 +1.36% against +1.41%, I260 +0.002% against +0.02%, H184 -0.011 against -0.018 (random draws). All
  the same direction.
- H184's usual-split draws are random; the number moves by a few thousandths between runs.
- H336's scored version can count a deal signed during 2025 (above).
- The data were read through [`reader.py`](reader.py). The files the original code opens itself (saved WAR
  and VOE histories, contracts, a coordinator list) are cut to seasons before or up to 2025 in its own code.

## Technical notes

[Decision 0159](../../../docs/decisions/0159-close-calls.md). Run files: [`old.txt`](old.txt),
[`dry_2024.txt`](dry_2024.txt), [`new_2025.txt`](new_2025.txt), [`new_2025_2.txt`](new_2025_2.txt).
