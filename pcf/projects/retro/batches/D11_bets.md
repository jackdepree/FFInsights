# Night batch D11, the three left (I733, I735, I738): design calls, odds and pass rules

Written and committed **before any run** of these three (2026-12-17; the CEO said to run D11 now). The other five D11 ideas
ran as batches C3 and C4. The odds and sizes in the first column are retro 11's (2026-12-10, `IDEAS.md`); they stand
and are what the retro scores. Extra readings added tonight carry their own odds, marked "added".

Every script starts with `seal()`; reads go through the gateway viewed at 2025-03-01 or filter to 2024 at the read.
Nothing here changes a shipped output. Data: participation, play-by-play, `roles-archetypes-v2`'s PCA history
(`823d8d59`, the rung the CEO confirmed), snap counts, rosters, `contract` and `draft_pick` tables.

**Copies:** 19 of each (seed 20261217 + k). **Intervals:** 90%. **Planted checks (W37):** each pass-rule test is run
on a world where the real link is broken by a shuffle and a known effect is planted, and on the same world with none.
It must find the plant at about its size and nothing without it; if it can't, a null is written "can't see effects
under X", not "no".

## I733: does the defense choose away from the matchup?

**What it asks.** When the offense puts a better pass-catching tight end on the field, does the defense answer with more
defensive backs, or with linebackers who cover? Seasons of plays 2017-2024 (participation, and a previous season to
read the players from).

**Design calls**

1. **Pass-catching TE score.** No single PCA code means "catches passes" (code 5 mixes receiving yards with run tackles),
   so the score comes from the same v2 history's rates: the mean of the TE's `targets` and `receiving yards` rates of the
   **previous** season, each z-scored among that season's TEs (200+ snaps), then the sum z-scored again. A play's score
   is the mean over the TEs on the field who have one. Plays with none (no TE, or only rookies and small-snap TEs) are
   out. Offense positions come from the history's `pos`.
2. **Outcomes.** (a) **nickel or more** (5+ defensive backs, from `defense_personnel`), the pass rule's outcome;
   (b) the **linebackers' coverage score**: mean over the LBs on the field of a previous-season score (pass-snap share,
   passes defended, coverage targets; z within LB-season, averaged). Usage is in it on purpose: a coverage linebacker
   is one kept on for passing downs.
3. **Plays:** regular season, downs 1-3, `play_type` pass or run, no two-point tries.
4. **Controls:** offense personnel group, down x distance bin (1-3, 4-6, 7-10, 11+), score difference (clipped at 21, as
   bins), quarter, two-minute flag, field zone. **Not** formation or motion (they can follow the defense's substitution).
   Plus the mean previous-season receiving score of the WRs on the field, so the TE's isn't standing in for his company.
5. **Fixed effects.** Main test: **defense x season** (who the defense is is removed). Causal reading A: add **offense x
   season** too, so the only variation is which tight end the same offense has on the field in the same personnel group.
6. **Causal reading B (absence).** The offense's top previous-season receiving TE on that team (from week 1's roster)
   is in or out of a game. Regressor: his score times "he played this game", all the offense's plays, same controls,
   both fixed effects. Game-level absence is closer to chance than in-game rotation.
7. **Interval:** resample offense team-seasons (2,000 draws). Fixed effects removed once, then clusters resampled.
8. **Copies:** TE scores shuffled among TEs within a season, the play scores rebuilt.
9. **Does the choice matter enough to explain F674** (the interaction nulls)? The **mismatch** is a top-quarter pass-catching
   TE on the field, the defense in base (4 or fewer DBs), and the LBs' coverage score below the median. The same
   regression on that indicator gives the mismatch rate had the defense not reacted to the TE (score set to 0). Only if
   the defense's choice removes **25% or more** of the mismatches can "the matchup is real but chosen away" explain
   the interaction nulls.
10. **Sanity controls** (must hold or the test is void): the score predicts the TE's target rate on this season's pass
    plays; 12 personnel draws less nickel than 11.

**Pass rule** (retro 11's words): on the main test, the nickel coefficient is **+1.0 point per sd or more**, its 90%
interval above zero, and above all 19 copies. "The defense chooses" is called **causal** only if reading A is also
above zero with its interval.

| Bet | Odds | Size |
|---|---|---|
| Main pass rule (retro 11) | 60% | +2.5 points of nickel share per sd (80% +0.5 to +6) |
| Reading A above zero, interval included (added) | 50% | +1.2 points (80% 0 to +3) |
| Reading B above zero, interval included (added) | 20% | +1.0 point (80% -2 to +4) |
| LBs' coverage score rises with the TE's (added) | 45% | +0.03 sd per sd (80% -0.02 to +0.08) |
| The choice removes 25%+ of the mismatches (added) | 8% | 8% removed (80% 0 to 20) |

**Planted:** with the TE scores shuffled, add +2.5 and +1.0 points per sd to the nickel indicator. Both must be found
(interval above zero) and no plant must read about zero.

## I735: niche overlap in a receiving room

**What it asks.** A receiver who changes team gets a smaller share when the new room already has players used like him.
Receivers: WR and TE. Target seasons 2017-2024.

**Design calls**

1. **Mover:** a WR or TE with a v2 row in season S-1, on a different team in week 1 of S than his S-1 team, with 4+ games
   played in S (a share needs games; the bias, that cut players drop out, is stated).
2. **Target share:** his targets over his team's targets in the games he played. Last share: the same in S-1.
3. **Room:** WRs and TEs on the new team's week-1 roster of S who played for it in S-1 and have a v2 row for S-1.
4. **Codes:** v2's six active codes (2-7) of S-1, `v` values, **centred within position-season** first: otherwise every
   receiver overlaps every receiver just for being one. Overlap = cosine between the mover's vector and each returning
   man's, averaged with that man's S-1 targets as weights. Raw (uncentred) cosine is reported beside it.
5. **Vacated targets:** share of the new team's S-1 targets by WR/TE/RB not on its week-1 roster.
6. **Model:** share in S on last share, vacated, a TE flag, overlap. Least squares over all movers; overlap per sd.
   Interval: resample movers. Second outcome: walk-forward squared error (2020-2024, fit on earlier seasons), with and
   without overlap.
7. **Copies:** each mover gets another same-season team's returning room.
8. **Causal reading (absence).** Moves aren't random (a team signs the receiver who fits), so the mover slope is not
   causal. Niche theory has a sharper prediction: **when a receiver's niche twin misses a game, he gains more than when
   an unlike teammate does.** All WR/TE pairs on a team-season 2017-2024, team games, player-season fixed effects: the
   player's share in a game he played on the absent teammates' usual shares, and on their usual shares times overlap
   with him (overlap from S-1 codes). The interaction positive with its interval (resampled team-seasons) reads as niche
   competition. Absences (injuries, mostly) are close to chance.

**Pass rule** (retro 11's words): overlap's coefficient negative, 90% interval below zero, and below all 19 copies.

| Bet | Odds | Size |
|---|---|---|
| Main pass rule (retro 11) | 35% | -1.5 points of target share per sd (80% -4 to 0) |
| Absence interaction above zero, interval included (added) | 30% | +0.1 share of the absent share per sd of overlap (80% -0.05 to +0.25) |

**Planted:** with rooms shuffled, subtract 1.5 points per sd from the share; for the absence test, add +0.10 per sd to
the interaction with overlap shuffled among pairs.

## I738: does guaranteed money left keep a veteran on the field?

**What it asks.** Teams may keep playing a man they still owe (sunk cost). Seasons S 2016-2024.

**Design calls**

1. **Contract:** the player's latest `contract` row with year signed <= S that still covers S (`year + years > S`).
2. **The date leak.** The source gives only the year signed, so an extension signed during season S (after good play)
   looks like a preseason one. Both are run: **as written** (year <= S) and **strict** (year <= S-1, signed before S for
   certain, but losing March's free agents).
3. **Guaranteed money left:** `guaranteed` x years left / years (straight-line, a crude stand-in: real guarantees are
   front-loaded). Inflation: its percentile within position and signing year's cohort would be noisy, so it is
   `log1p` of the amount, z-scored within position and season.
4. **Veterans:** a snap-count row in S-1 and at least one year in the league before S.
5. **Target:** share of his side's snaps over all his team's games in S (missed games count zero; offense or defense,
   whichever was his side in S-1). A cut or retired player under contract counts zero: that is the question.
6. **Base:** last snap share, age, age squared, years in the league, position dummies. **Obvious input:** the contract's
   average per year, the same transform (the team's view of how good he is), added to the base.
7. **Fit:** ridge (alpha 1 on standardized inputs), seasons before S only; test seasons 2018-2024. Interval: resample
   players.
8. **Copies:** guaranteed-left shuffled within position and season.
9. **Causal reading.** The team sets the guarantee knowing more than we do, so the slope beside pay is not causal. A
   natural experiment exists for rookies: at the round 1 / round 2 boundary (picks 22-43, classes 2011-2021) talent is
   nearly the same and the guarantee jumps. Snap share in years 2-3 with a straight line in pick and a jump at 32.5.
   Reported, with its smallest visible effect; it's small-sample.

**Pass rule** (retro 11's words): guarantees left add to the base with the gain's interval above zero, and the gain beats
all 19 copies. **Added for point in time:** it graduates only if the **strict** run passes too; if only the as-written run
passes, the verdict is "can't tell: in-season signings not excluded". **The sunk-cost reading** needs a gain beside the
average-per-year base as well; without it the finding is "contract money predicts snaps, pay not guarantees".

| Bet | Odds | Size |
|---|---|---|
| Main pass rule, as written (retro 11) | 40% | +1.5% of the squared error (80% +0.3% to +4%) |
| Also passes strict (added) | 30% | +0.8% (80% 0 to +2.5) |
| Adds beside average per year (added) | 15% | +0.1% (80% -0.3 to +0.8) |
| Round 1 jump in years 2-3 snap share, interval above zero (added) | 12% | +3 points (80% -6 to +12) |

**Planted:** with guarantees shuffled, add to the target an effect worth about +1.5% of the squared error.
