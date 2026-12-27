# Brief: Team capital v1 (`team-capital`)

**Status:** agreed 2026-12-23 (the CEO: "Agree as drafted") · **Layer:** expert · **Cadence:** offseason_events

> Drafted after the [kickoff](KICKOFF.md) and two looks ([first](EXPLORATION.md), [second, reviewed](REVIEW2.md)). Numbers are from them unless said.

## The usual way
Contract sites find a few similar players, take their share of the cap at signing, and adjust for age and stats. Projection systems mostly ignore pay, or use it by hand to guess who has a job.

## Analogies
- **A home appraiser's second opinion.** Our numbers are one appraiser, the team's money is another. They work from different evidence.
- **A used-car lot.** Mileage, age and model explain most of the sticker price. The dearest cars are the ones that don't follow the rule.

## CEO hunches
Full words in [HUNCHES.md](../HUNCHES.md).

| # | Claim | CEO | Claude | Verdict |
|---|---|---|---|---|
| H288 | Money by position and role follows our value | 30% | 35% | **Failed.** It follows how many players a position has |
| H289 | Where pay and our value disagree, we're missing something | 55% | 45% | **Unclear.** Pay adds a little everywhere, not more there |
| H290 | Teams overpay corners most, because corners swing | 40% | 20% | **Failed.** Corners are mid-pack |
| H327 | A slipping veteran keeps playing because the money went to him, so nobody was brought in who could replace him | 40% | 35% | Proposed held, doesn't pay ([RESULTS.md](RESULTS.md)) |

**The CEO's direction:** "both A and B because they're kind of the same". *Room for more: any hunch given before the build starts is tested in it.*

## The question
- **A.** Does a veteran's pay tell us who plays next season, beyond what our aging expert already says?
- **B.** What will a veteran's next deal be, as a share of the cap?

## Why it matters
- **A** helps next season's projections, mostly on the veterans we're least sure of: cheap ones who may lose their jobs.
- **B** says what a player should cost, and names the deals that look strange.
- Later users: `fantasy-projections`' next version, `dynasty-values`, `team-intent`.

**WAR still never sees the money** (the CEO's 2026-12-14 ruling).

## What we expect
**The second appraiser knows who has a job.** Pay sharpens next season's playing time a little, and says almost nothing new about how well he'll play. The contract forecaster is good on ordinary deals and low on stars.

It doesn't redo aging, rookies' draft slot, or weekly snaps. The two halves share data but not forecasts: **A reads the pay itself, not B's surprise,** because the surprise added nothing beyond plain pay (I1089).

## The noise ceiling
- **A:** pay took 7% off a strong baseline's error on 2014-2017, 3% without 2014. The aging expert is a stronger baseline than that one, so expect less.
- **B:** 72% of a deal's size is explained. Refitting alone moves small gains by 1 to 2 points of error, so **every tree result is averaged over ten fits.**

## Terms
Standard terms are in the [glossary](../../docs/GLOSSARY.md).

| New term | What it means |
|---|---|
| **Cap share** | A deal's average a year, as a percent of the salary cap when signed |
| **In force** | A deal signed before the season that still covers it |
| **Guarantees used up** | The first season after the cash he's been paid reaches what was guaranteed at signing |

## Builds on
| Project | What we use |
|---|---|
| `aging` | Its saved next-season snap share and still-playing chance: **the rival for A** |
| `war` | Single-season value, as an input to B only |
| ESPN transactions, 2010 on (on disk) | The day a deal was signed |

**Already tried, don't repeat:** role labels (I1080), clusters (I1087), position totals (I1083), money in a unit (I1084), a front office's type (I1085), the surprise in a deal (I1089), steadier positions (I1088).

## Assumptions
- **Deals can be dated.** *Partly:* a first match by name dates 69% of 2016-2024 veteran deals, and 65% of those at 5% of the cap or more. Undated deals are kept out of anything that needs a date, and counted.
- **The money at signing is the money we use.** The year-by-year table shows what a deal became, so its later numbers never enter a forecast.
- **Guarantees can be placed in time.** *Roughly:* of 2,409 multi-year veteran deals signed 2012-2023, about 1,360 reach a paid season with the same team after the guarantees are used up. This is our estimate from cash paid, not the contract's own terms.

## Methods
1. **A, plain:** the aging forecast, plus pay in force, his pay's rank at his position and the deal's age. A straight-line fit.
2. **B, plain:** trees on playing time, box score, value, age, draft slot, last deal, and career and recent snaps.
3. **Causal:** what happens to the same player when his guarantees are used up (below).
4. **Exploratory:** a separate part of B for stars (I1145).

## The causal gate, run first
**I1143: when the guarantees run out.** Pay goes with more snaps, but that could be teams playing the contract or teams knowing more. When the guarantee is used up, the money stops protecting him and what the team knows doesn't change.

- **Compare** a player's snaps the season after his guarantees are used up with similar deals whose guarantees run another year: same position, age, deal size, last two seasons' snaps and value.
- **A player who is cut counts as zero snaps,** or the test would only see survivors.
- **Holds if** his snaps fall further than the matched players', 90% interval below zero, and matched players' snaps had moved together the season before.
- **The case against it:** teams choose when guarantees end, often when they expect a decline. So a pass is good evidence, not proof.
- **If it holds,** A also reads how much guaranteed money is left, and we may say teams play the contract. **If it fails,** A uses pay alone, as a forecast with no story about why.

## What the build tests
| Row | Claim | Claude's odds | Expected (80% range) |
|---|---|---|---|
| **I1143** | Snaps fall when the guarantees are used up | 45% | -4 points of snap share (-10 to +2) |
| **I882** | Pay adds to the aging expert's next-season snap share | 55% | +0.8% of squared error (0 to +2.5) |
| **I1146** | On the eve of the season, this offseason's new deals add more than old ones did | 65% | +2.5% of squared error (0 to +6) |
| **I1145** | A separate star part cuts B's miss on deals of 5% or more, without hurting the rest | 45% | 2.2 points low becomes 1.5 (0.9 to 2.2) |
| **I1140** | Career and recent snaps stay in B with years in the league known | 40% | +1.5% (-0.5 to +3.5) |

**H327, added 2026-12-23 after the brief was agreed** (a hunch given before the build starts is tested in it; the CEO's 40% was written 2026-12-24, before any test). It runs beside the causal gate and changes neither the gate nor what ships.
- **Part 1:** teams that pay one veteran more have less invested in the others at his position (cap share plus draft slot).
- **Part 2:** among veterans whose play fell last season, matched on pay, age, position and snaps, the less invested behind him, the more he plays next season. A cut counts as zero.
- **It holds if** both parts are clear of zero, beyond 19 shuffled copies. Only investment made before the season he slipped counts, because a team that sees him slipping may go and get a replacement.
- **Also reported:** how much of pay's link with snaps (F1018) is left once the investment behind him is held.

I1144 (corners who change teams) waits for deals signed from 2025 on.

## Tests
| Piece | Ships if | Otherwise |
|---|---|---|
| **A in March** (deals from earlier years) | It beats the aging forecast on 2018-2024, 90% interval above zero, beyond 19 shuffled copies, and in at least 5 of 7 seasons | Aging's forecast stands, and pay stays a note |
| **A on the eve of the season** (adds this offseason's dated deals) | Same test, against the March version | The March version is used |
| **B** | It beats the usual way (the average of his five closest players' deals) and a plain line on last deal, age, position and snaps, on 2020-2024 | We ship the simpler one that wins |
| **B's range** | Its 80% range holds 75% to 85% of deals, for small and large deals apart | It ships without a range, and says so |

- **What A is judged on** (approved with this brief): next season's snap share, a missed season counted as zero.
- **A tie goes to the simpler side:** no pay in A, no star part in B.
- **Planted checks first,** with an effect planted and with nothing planted.
- **B forecasts a deal if he signs one.** It doesn't say whether he will. It is fitted and scored on deals signed between seasons; deals signed mid-season are reported apart.
- **The vault:** 2025 is opened once, at the end, after the code is frozen.

## Inputs and outputs
**Inputs:** contracts as signed, transaction dates, snaps, box scores, value, draft slot, birth dates, and aging's saved forecasts. Everything fitted uses earlier seasons only.

**Outputs**
- **Next season's snap share with pay in it,** per veteran, in March and on the eve of the season, with a range.
- **A fair price:** each veteran's expected next deal as a share of the cap, with a range.
- **The strange-deals list:** real deals furthest from their fair price, with the date signed.

## How it will be used
A replaces aging's next-season snap share for veterans where it ships. B is for reading and for `dynasty-values` later. Not for bets.

## Plan
One build session, overnight.
1. Date the deals, and show the CEO how many could be dated.
2. The causal gate.
3. A, in March and on the eve of the season.
4. B, its star part and its range.
5. The vault once, then RESULTS.md with the interface card, the strange-deals list and the case against.

**Left out of v1:** rookies, whether a player gets re-signed, coaches' and front offices' habits, and any weekly use.

**The case against, to carry into RESULTS:** the aging expert may already know most of what pay knows, and then A won't ship. B explains deals well, but nothing we make today needs a contract forecast.
