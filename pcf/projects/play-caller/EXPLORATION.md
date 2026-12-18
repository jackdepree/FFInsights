# Who calls the plays (`play-caller`): exploration

**Date:** 2026-12-17 · **Brief:** [BRIEF.md](BRIEF.md) · **Scripts and full output:** [explore/](explore/) (`build.py`, `analysis.py`, `events.py`, `extra.py`; [`analysis.txt`](explore/analysis.txt), [`extra.txt`](explore/extra.txt)) · **Technical calls:** [decision 0102](../../docs/decisions/0102-play-caller-exploration.md)

## In short

**Go, but free data tells us whose habits a unit follows, not who holds the call sheet.**

- **Defense follows its coordinator.** The coordinator's history elsewhere predicts the unit better than the head coach's, and a new coordinator under the same head coach breaks the blitz-rate carry (r +0.67 kept, +0.17 new).
- **Offense leans to the head coach, but not cleanly.** Both men's histories carry weight; the head coach's more (+0.54 against +0.20).
- **The one check where truth is nearly known fails.** Under defensive head coaches, who (Claude's football knowledge) almost always leave the offense to the coordinator, the estimate says the coordinator "called" only about half the time, close to what fake coaches give. A head coach can set the house style while the coordinator calls, so the numbers can't be read as who calls.

## How it was measured

- **A team-season's calls** are its plays minus the chance the league situation model gives (fit on earlier seasons only, W27), in z-scores against that season's teams. Offense, neutral snaps: pass rate, readability (how much easier to guess than the situation says), shotgun, no-huddle, fourth-down go rate. Defense: blitz rate (5+ rushers) and box count (2017 on), and the pass rate offenses choose against it.
- **A man's history** is his team-seasons as head coach or as that unit's coordinator, at **other** franchises, never shared with the other man, pulled toward the league when thin.
- **Testable** means both men have such a history: 204 offensive and 221 defensive team-seasons (of about 510 clean ones). For H262 that is 63 of the 155 offensive coordinators, so it is a sample of well-travelled pairs, not of everyone.
- "Error" below is the mean squared error of the unit's calls in z-scores: 1.0 is about a guess of the league average. Lower is better.

## Noise ceiling

| Measure (team-season) | Odd against even weeks r | Season to season r | Fitting noise (of the between-team spread) |
|---|---|---|---|
| Offense pass rate over expected | +0.68 | +0.45 | 3% |
| Offense readability | +0.48 | +0.38 | 12% |
| Shotgun / no-huddle | +0.93 / +0.89 | +0.63 / +0.53 | 1% |
| Fourth-down go | +0.31 | +0.41 | 14% |
| Defense blitz / box | +0.66 / +0.77 | +0.42 / +0.41 | 2-3% |
| Defense: pass rate faced | +0.28 | +0.23 | 5% |

Fitting noise is small. The noise is in the football: a team-season's calls are only moderately its own from one year to the next.

**Room:** a hindsight oracle that picks the better of the two histories per team-season removes 22% of the offense's error and 21% of the defense's. Fake coaches give 3% and 6% the same way, so most of that room is real. The head coach's history alone removes 10% on offense and nothing on defense.

## The planted-effect check (W37)

Fake coaches (another team's two histories from the same season) were planted into the real calls at known strength.

| What was planted | What came back |
|---|---|
| Nothing | Slopes +0.03 / +0.03 (offense), +0.09 / +0.03 (defense); no predictor gap |
| Coordinator calls in 0%, 50%, 80%, 100% of seasons (offense) | Latent share 0.08, 0.48, 0.73, 0.90 |
| The same (defense) | 0.10, 0.56, 0.76, 0.92 |
| A shift on mid-season changes at strength 0, 1, 2 | Slope +0.02, +0.95, +1.99; found in 5%, 100%, 100% of draws |

It passes, with two limits:

- With **no information at all**, the latent share is not 0 or missing: it sits at 0.55 to 0.6. A share near that reads as "nothing learned".
- The defense's share is wide (80% interval about ±0.16 at a 50/50 truth).

The head coach has longer histories, so even a true 50/50 world tilts the offense's error gap slightly his way (-0.03).

## The designs

### (a) Mid-season changes (event study)

Each change is compared with unchanged seasons cut at the same game. A slope near 1 means the unit's calls jump to the new man's habits; 0 means they don't.

| Change (3+ games each side) | Unit | Movement against ordinary drift | Slope toward the new man |
|---|---|---|---|
| Head coach (37) | offense | 1.23x (tie) | -0.07 (-0.25 to +0.15) |
| Head coach | defense | 0.81x (tie) | +0.29 (-0.49 to +1.11) |
| Offensive coordinator (11) | offense | 1.03x (tie) | +0.41 (-0.30 to +1.79), 7 events |
| Defensive coordinator (3) | defense | 0.14x | 3 events: unreadable |

**A mid-season change moves nothing we can see.** On offense the test would have found a full jump every time, and rules it out. The likely reasons: the interim is usually a man already on the staff, running the same playbook, and often has no history of his own. Coordinator change dates exist only as words in the staff table, so 16 changes are dated and the rest dropped.

Obvious-input check: the team's own previous season predicts the unit better than either man on offense (0.90 against head coach 0.97, coordinator 1.05), and about as well as the coordinator on defense (0.88 against 0.86).

### (b) Movers

| Unit | Head coach's history | Coordinator's history | Own previous season | Gap, head coach minus coordinator error |
|---|---|---|---|---|
| Offense (204) | 0.971 | 1.046 | 0.904 | **-0.076** (-0.18 to +0.03): tie |
| Defense (221) | 0.940 | 0.860 | 0.882 | **+0.080** (+0.004 to +0.149) |

In one fit with the team's past, the weights are: offense head coach +0.40, coordinator +0.18, own +0.77; defense head coach +0.18 (tie), coordinator +0.75, own +0.84. Histories from earlier seasons only give the same signs on a much smaller sample (n 60 and 108, both ties).

### (c) Latent class (the exploratory method)

Each team-season is either "the coordinator's" or "the head coach's" (Mosteller and Wallace's authorship test).

- **Offense:** coordinator share 0.35 (90% 0.24 to 0.44). Under offensive head coaches 0.37, under defensive ones 0.49.
- **Defense:** coordinator share 0.81 (0.56 to 1.00), about the same under either kind of head coach (0.81 and 0.83).

### The defense, season to season

The carry of a defense's calls into the next season (r):

| | Same head coach and coordinator | Same head coach, new coordinator | New head coach |
|---|---|---|---|
| Blitz rate | +0.67 (n 116) | +0.17 (41) | +0.29 (50) |
| Box count | +0.56 | +0.42 | +0.37 |
| Pass rate faced | +0.27 (309) | -0.01 (96) | +0.14 (127) |

This agrees with F391 and adds the blitz rate: it is the coordinator's.

## The bets

Verdicts on the CEO's hunches are **proposed**.

### H262: about 40% of offensive coordinators call the plays. Proposed: **unclear**

- **Pass rule:** the middle sits in 30% to 50%. **By the letter it does not pass:** 29% of the 63 testable coordinators (90% 16% to 48%), each counted once as a caller if he called in most of his seasons. The average per coordinator is 36% (25% to 47%), and team-seasons 34%.
- **Why unclear and not failed:** the stand-in can't see calls. It reads defensive head coaches' offenses as coordinator-called only about half the time (49% to 58%), and fake coaches give a coordinator share of 61%. So the 29% mostly says "offenses look like their head coach's", which is true whether or not he calls.
- **Real?** Unknown. **Pays?** Not tested.
- **Odds:** the CEO 30%; Claude 35% that the estimate lands in 30% to 50% (it landed at 29%).

### H263: a head coach's side can be read from past coordinator jobs. Proposed: **held**

- **Pass rule:** agreement of 85%+ on covered coaches. **16 of 17 (94%)** agree. The miss is Sean McDermott (the jobs say def, the CEO says off).
- **Coverage:** 17 of 25 (68%). Missing: careers from before 2006 (Belichick, Carroll, McCarthy, Payton, Kubiak, Bowles), Kelly (no coordinator job) and Lynn. Lynn is missing only because a one-game interim spell in 2016 counts as his first head job; counting from the first 8-game season gives 18 of 25 (72%) and 17 of 18 agreeing. The coaches' pages add nothing before 2006.
- **Real?** Yes. **Pays?** Not tested.
- **Odds:** the CEO 70%; Claude 70% on agreement (held) and 40% on 70%+ coverage (68% as first defined: missed narrowly).

### H264: with a clear side, the opposite coordinator calls. Proposed: **unclear**

- **Pass rule:** the opposite unit's calls follow its coordinator in both directions, interval above zero. **Not met: both point the CEO's way and neither interval clears zero.**

| Head coach's side, unit tested | Team-seasons (coaches) | Error gap, head coach minus coordinator | Nearer the coordinator |
|---|---|---|---|
| Offense, defense | 16 (3) | +0.63 (-0.02 to +1.14) | 69% |
| Defense, offense | 11 (2) | +0.23 (-0.29 to +1.12) | 45% |

- **Why unclear:** three coaches and two can't settle anything.
- **Against the mechanism:** a defensive head coach's **own** defense also follows the coordinator (weights head coach -0.29, coordinator +1.20; n 22). So the defense follows its coordinator whatever the head coach's side, which is not what "the other side's coordinator calls" predicts.
- **Real?** Unknown. **Pays?** Not tested.
- **Odds:** the CEO 50%; Claude 75% (did not pass).

### I891: the same with no condition. **Killed as worded**

- Defense: the coordinator wins (+0.080, +0.004 to +0.149; best of 19 shuffled copies +0.034).
- Offense: he doesn't (-0.076, -0.18 to +0.03), so "both units" fails. His history still beats every shuffled copy of it (-0.11 to -0.12), so it carries something.
- **Odds:** Claude 55% both units (failed), 80% defense alone (held).

## What we expect

**Analogy: a restaurant.** On offense the menu reads like the owner's (the head coach) whoever is cooking; on defense the kitchen serves the chef's (the coordinator's) own dishes. So this expert should find **whose habits a unit follows**, side by side with the coach card, and should not claim who holds the call sheet.

- **Feeds:** the coach card's key (defense keyed to the coordinator), and the calling policy in `game-simulator`.
- **Overlaps:** F385, F391 and coaching-choices' card. It shouldn't redo them.
- **Expected:** a defense card keyed to the coordinator forecasts next season's blitz rate clearly better than one keyed to the team or head coach (r about +0.6 kept against +0.2 to +0.3 new). On offense, a blend leaning to the head coach, with little gain over the team's own past. Nothing on the betting margin (F727).

## The case against

- **The testable pairs are a special group.** Both men must have worked elsewhere. First-time coordinators, the interesting ones, are left out.
- **Shared history isn't removed.** A coordinator who learned under this head coach at another team, or two men from the same coaching tree, share habits.
- **The head coach's "history" mixes his coordinators' calls**, so a head coach who never calls still has a history that predicts his staff's choices through philosophy and personnel.
- **Defense carry can be roster.** A new defensive coordinator often arrives with new players. The blitz-rate drop (+0.67 to +0.17) isn't proof he calls.
- **Measures overlap** (pass rate and shotgun), and the latent class treats them as independent, so its intervals are too narrow.
- **H263 is nearly circular:** a coach's reputation as "offensive" mostly comes from his past jobs.

## Go or no-go

**Go** (there is clearly signal), with one change of question for the brief: estimate **whose habits each unit follows** (head coach, coordinator, team), and treat "who calls" as something only labels can settle. The defense half is the strong one.

**Not run:** I782 (the new head coach's blend) and I780/I781 stay with `game-simulator`'s build; I789b stays in night batch N23 (it is about one-score games, not calls). Coordinator changes without a date (CAR 2021, WAS 2023 and the two-name cases from coaches' pages) are out of the event study. No new data source.

**New idea logged:** I892 (a defense's blitz card keyed to its coordinator).

## Open questions for the CEO

1. **Should the project's target change from "who calls" to "whose habits the unit follows"?** Free data can't see the call sheet, and the one near-known case says the first can't be read. Changing what a target means needs your sign-off. Your instinct first.
2. **Is there play-calling you'd swear to?** Even 15 to 20 team-seasons labelled "head coach calls" or "coordinator calls", from what you remember, would give a direct check. A public source for this (season-page prose or beat reports) would be a new data source and needs your yes.
3. **Does it surprise you that defensive head coaches' own defenses follow their coordinators?** If some of them call their own defense, name them: they are the best test of this whole method.
