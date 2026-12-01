# dline-play: the exploration

> **Status:** explored 2026-11-30 (the CEO: "Yes please start the exploration, thank you!"), discovery only, 2016-2024 (the 2025 vault untouched). Three looks in `explore/` (scripts and their outputs; every script re-runs to the same output, checked twice). **GO.** The verdicts below are proposed; the CEO closes the hunches.

**What we expect** is in `BRIEF.md` (a chess clock). Only what went against it is explained in detail below.

## The window and the data (technical calls, for veto)

1. **Dropbacks:** regular season, no spikes, joined to participation: 175,139 over 2016-2024.
   - A pressure is the pressure flag, or a sack. Before 2023 the flag is empty on every sack (F34).
   - A blitz is 5 or more rushers (participation's count, on every dropback from 2016).
2. **Time to throw** is blank on sacks. H155 and H156 therefore work on throws (non-sack dropbacks).
3. **Run defense:**
   - designed runs (no scrambles, no kneels): 115,025;
   - a stuff is no gain or a loss;
   - yards before contact allowed is PFR's rushing, summed over the opponent's runners (2018 on).
4. **Players** (2018 on):
   - **pass rush:** PFR's weekly pressures per pass snap; pass snaps = his defensive snaps × his team's dropback share that game;
   - **run defense:** stops (a tackle on a designed run that failed, play-by-play's `success` = 0) per run snap, and PFR's missed tackles per snap;
   - **his group** (DL, OLB, ILB, S, CB) comes from roles-archetypes, else the roster position.
5. **Each player's rate for a season is his previous season's, pulled to his group's mean.** The pull (100 pass snaps for pressures, 200 run snaps for stops, 1,600 snaps for missed tackles) was picked on the season pairs, pooled. That's a discovery shortcut; the build fits it inside the folds.
   - Run rates are divided by the group's mean, so linemen and linebackers sit on one scale.
6. **Fronts:**
   - the pass front is DL and OLB; the run front adds ILB;
   - regulars play 40%+ of the team's defensive snaps;
   - the top one, top two and weakest are over the regulars; the average is snap-weighted over the whole front.
7. **Who owns the sack (H153):** each dropback is taken over the league's rate by season × down × distance × shotgun. An additive offense + defense model is fit on odd weeks and again on even weeks. Each side's true spread is the covariance of its two halves across team-seasons, so the noise cancels.
8. **Intervals** are 90%, from 2000 resamples of team-seasons (players for H154). Gains are percent of the base's squared error, leave-one-season-out, weighted by dropbacks or carries at game level. "Above zero" means the interval's low end is above zero.

## The noise ceiling (first)

How much of a game's squared error the defense's season could remove at most: its true spread, from a game's covariance with its team-season's other games.

| Target | Room (the defense's true spread) | The defense's last 8 takes | Split-half r (team-season) | Season-to-season r |
|---|---|---|---|---|
| Pressure rate | 5.1% | 1.0% (20% of the room) | 0.50 | 0.28 |
| Sack rate | 1.8% | −0.6% | 0.24 | 0.15 |
| Stuff rate | 10.1% | 3.7% (37%) | 0.48 | |
| Yards before contact allowed (2018+) | 2.9% | −1.5% | 0.29 | |

- **The room is small for the pass rush,** because a game is about 37 dropbacks and most of a game's error is each dropback's coin flip. A defense's sack rate has almost none, and the unpulled last 8 loses.
- **Run defense's stuff rate has the most room** of the four.
- **For comparison:** line-play's offensive line repeated 0.38 season to season. The defense's pressure rate repeats 0.28.
- **The fits' own noise:**
  - 19 shuffled copies of the blitz model spread from −0.66% to +0.03%;
  - the equal-samples blitz test moves 0.04 to 0.22 in r across its 20 draws;
  - both scripts give the same output on a second run.

## The hunches (proposed verdicts; the CEO closes)

| # | The claim | CEO | Claude | Proposed verdict | Real? | Pays? |
|---|---|---|---|---|---|---|
| H149 | Pressure is the top two rushers, not the top one | 70% | 60% | **Held** | Yes | Partly |
| H150 | Run defense is the weakest link | 60% | 25% | **Failed** | Unclear | No |
| H151 | Non-blitz pressure is more consistent than blitz pressure | 70% | 80% | **Failed** | No | No |
| H152 | On blitzes, the weakest link, the strongest link and the fifth rusher interact | 30% | 15% | **Failed** | No | No |
| H153 | A sack is at least as much the offense's as the front's | 40% | 75% | **Held** | Yes | Yes |
| H154 | Sacks per pressure don't repeat past 0.20 (per player) | 40% | 75% | **Failed** | Partly | No |
| H155 | Dropping the fastest pressures makes pressure rate more consistent | 30% | 20% | **Failed** | No | No |
| H156 | Pressure rate binned by time to throw is more consistent and more predictive | 60% | 35% | **Held in part** | Yes | No |

**H149, held.** The top two beat the top one: +3.4% of the team-season pressure rate's error (90% +0.3% to +6.3%).
- **Gravity, the reason given, held too.** In 52 team-seasons where the star missed games, the second rusher's pressures fell from 0.052 to 0.041 a pass snap without him, −0.010 (90% −0.017 to −0.002). That's about a fifth of his rate.
- **But the front isn't its top two.** The snap-weighted average of the front beats the top two by 8.2% (90% 1.4% to 15.3%).
  - The power mean's best p is 2: a little past the average, toward the best (45% of resamples pick 2, and 39% pick 1).
  - p fit inside the folds ties the plain average: −0.3% (90% −1.9% to +1.3%).
- **Pays, beside the defense's own last 8, next game:** the top two add +0.46% (90% +0.04% to +0.85%), and the average adds +0.63% (+0.14% to +1.11%). Against the top one, the top two tie (+0.06%).

**H150, failed.** The weakest link never beats the average:
- stuff rate −2.6% (90% −6.2% to +0.6%);
- yards before contact +0.5% (−1.3% to +2.4%);
- next game, beside the last 8, −0.07%.
- The player who misses the most tackles ties too (+2.3% and +0.4%).
- **Real? is unclear,** not no. Free data's player run-defense measures barely track the team's run defense (r about 0.1 to 0.15, the average's sign the wrong way), so this test can't see a weakest link even if there is one.

**H151, failed.** Non-blitz pressure repeats season to season about as much as blitz pressure:
- as drawn, 0.235 against 0.192: +0.04 (90% −0.08 to +0.16);
- on equal samples, −0.02;
- **within a season, blitz pressure repeats more** (split halves 0.46 against 0.34);
- the two rates apart lose 4.3% to plain pressure rate on next season's.
- The blitz share itself is a strong team trait (0.53 season to season): how often a defense blitzes is its own, and so, within a season, is what its blitzes get.

**H152, failed.** The interaction lasso, beside the team's last-8 blitz rates, ties on blitz sack rate (−0.13%) and on blitz pressure rate (−0.20%). It beats only 14 and 9 of 19 shuffled copies.

**H153, held.**
- **Between team-seasons, the offense (its QB and line) holds 81% of the true spread in sack rate** (90% 71% to 90%) and 71% in pressure rate (63% to 79%).
- **Next game (third look):**
  - the opposing offense's last-8 sack rate allowed adds +4.7% (90% +3.5% to +5.7%) beside the defense's own last 8; its pressure rate adds +6.3% (+4.9% to +7.6%);
  - the reverse, the defense's last 8 beside the offense's, adds +0.3% and +0.5%, both ties.

**H154, failed as worded.** Above 0.20, a rusher's sacks per pressure does repeat a little: slope +0.23 (90% +0.06 to +0.39).
- **0.20 sits below PFR's league ratio (0.271),** and 77% of rushers are above it. PFR counts sacks inside pressures.
- **The football behind it is right in part:** the ratio barely repeats anywhere. The slope is 0.10 over all rushers, r 0.09, and the high ones keep 18% of their excess.
  - Outside the rule, above the league ratio the slope is +0.34 (+0.09 to +0.61); in the top quarter (over 0.33) it's +0.05 (−0.40 to +0.50).
- **Pays:** capping at 0.20 loses 16.9% of next season's sack error to the plain ratio. Pulling to the league wins 42%.

**H155, failed.**
- Pressures on throws faster than 1.67 seconds are 1.3% of all pressures.
- Dropping them moves the season-to-season r by +0.009 (90% −0.001 to +0.019) and next season's forecast by −0.15%. Both are ties.

**H156, held in part.** Pressure rate on throws, read at the league's mix of times (the four quartile bins averaged):
- **On throws:** more consistent than the plain rate on throws, r +0.08 (90% +0.04 to +0.13). With the sack rate beside it, it forecasts next season's pressure better than the plain rate on throws: +2.1% (+0.2% to +4.1%).
- **Against the rule's plain rate (sacks counted):** consistency +0.05 (90% −0.000 to +0.11), a tie on the line; the forecast −0.2%, a tie.
- **Real? yes: binning takes the QB's clock out of the rate.** It doesn't pay beyond the plain rate with sacks.
- **Rule m:** time to throw is known after the season, so it's a prior only.

**H157:** closed untestable by the CEO (a sack has no time to throw).

## Against the frame (a chess clock)

**What matched, one line each:**
- the sack is the offense's (81%);
- the pass rush leans a little toward its best (p about 2), near its average;
- sacks per pressure regress most of the way;
- dropping fast pressures ties.

**What went against it:**
1. **The front owns much less of the clock than expected.** The frame said pressure is mostly the front's, but the offense holds 71% of the true spread in a defense's pressure rate. Next game, the opponent's own last 8 adds +6.3%; the defense's adds +0.5% beside it.
   - **An analogy from baseball (DIPS):** Voros McCracken found pitchers control strikeouts, walks and home runs, but barely control what happens to balls in play. Here, the front controls a slice of the pressure and almost none of the sack. The QB and his line hold the rest.
   - **For the expert:** a front rating has to be read against the opponent (offense-adjusted), or it mostly measures its schedule.
   - **For line-play,** this says its side is the bigger one. Its crude defense stand-in costs little.
2. **Blitz pressure is the more consistent within a season,** not the less (0.46 against 0.34). The blitz is the scheme's, and a scheme holds within a season. That fits schemes-v2 more than this expert.
3. **Binning by time to throw helped consistency on throws** (+0.08 r), where the frame said a tie. It's the QB's clock taken out, the same lesson as item 1.
4. **Run defense's player measures are too weak to say anything about links.** The team's stuff rate has the most room (10%), and the team's own last 8 takes 37% of it. The players' stops and missed tackles add nothing beside it.

## The backlog (ideas that fit this data)

- **I81** (linemen's absences on pressure, night batch N8) is touched by the gravity test: when the star misses games, the second rusher's rate falls by a fifth. The team's own pressure rate in those games wasn't measured, so I81 stays open in N8 and the build checks it (I261).
- **No other open idea** fits the pass-rush or run-defense data.

**New ideas from this exploration** (Claude's; odds before any test; each homed):
- **I260:** a front rating adjusted for the opponent's offense (the additive fit) forecasts the next game's pressure rate better than the raw last 8 (65%, +0.4%; home: the build).
- **I261:** a star's absence moves the team's pressure rate beyond what the snap-weighted average of who plays says (home: the build).
- **I262:** a defense's blitz pressure rate follows its coordinator (home: night batch N7).

## The case against

- **Prior-season player rates only.** The front ratings use each rusher's previous season. A build with in-season rates (pulled) may find the top two or the power mean pays more than this.
- **Run defense was measured badly.** "Failed" for H150 is a failed test of free data's player run measures as much as of the claim, which is why Real? is unclear. Gap assignments aren't in free data.
- **H153's split:**
  - the additive model has no offense × defense interaction;
  - the situation adjustment is crude (down, distance, shotgun);
  - QB and line are one offense effect, so the split between them is untested.
- **H156** hangs on which plain rate it's compared with. As worded against the rate with sacks, it ties. The proposal says "held in part" so the CEO can choose.
- **Gravity's 52 team-seasons** include stars who missed games hurt or late in a lost season. Those are different games for the whole defense, not only for the second rusher.
- **The pull constants** were picked on all the pairs (discovery). That flatters the player-rate tests a little, not the team tests.

## Go / no-go

**GO.** There is signal:
- the defense's pressure rate repeats (split halves 0.50);
- rushers' pressure rates repeat strongly (0.69 season to season);
- a front's average of them tracks its team's rate (r 0.41);
- gravity is measurable.

The room is small (5% of a game's pressure error, 2% of its sacks, 10% of its stuffs) and the opponent owns most of the pass rush. That's the CEO's call on what to build: the expert may matter more for telling the matchup's story (front against line) than as a forecaster of its own.

**What a build would look like** (for the brief, after the CEO's direction):
- the front's pass rush as the snap-weighted average of its rushers' pulled rates (the power mean with p about 2 as the exploratory rung), adjusted for the opponent's offense, beside the team's own last 8;
- the star's absence (gravity);
- run defense from the team's stuff rate and yards before contact, with the players kept as a later rung;
- time-to-throw bins as a retrospective prior;
- every rung beside line-play's rating of the opponent's line.
