# Brief: Expectation audit (`expectation-audit`)

> **Status: draft, kickoff 2026-12-15.** Written in the build chat: the CEO, 2026-12-15, "I deleted the strategy chat ... So this chat is the correct place for this exploration and brief". The CEO's confidences, 2026-12-15: "H260; 25%. H261; 35% but do not download big bowl data so if that is a roadblock then we can scrap h261". First look done the same day ([EXPLORATION.md](EXPLORATION.md), GO); the build section below is for the CEO to agree.

## The usual way
nflfastR's authors fit expected points, win chance, completion chance, expected YAC and the pass chance with xgboost, test them by holding out one season at a time, and then ship one model fit on every season (through 2019). That is right for describing the past and a leak for a forecaster: a 2015 play is scored by a model that saw 2016 to 2019. The usual audit (quant finance's point-in-time discipline) lists every input, asks what data it was fit on, checks whether it fits better on exactly those seasons, and rebuilds the leaky ones walk-forward, then checks whether anything downstream changes. The usual finding: the leak moves levels and calibration more than rankings (pace#F13: `xpass` ran 1 to 2 points high, rankings r 0.988).

## Analogies
1. **Restated earnings.** Company accounts get revised later; backtests on the revised numbers looked great and failed live, so quants buy "as first reported" data. nflverse's columns before 2020 are the restated version.
2. **Weather reanalysis.** The best record of past weather is rebuilt with later observations, so it can't stand in for what was known then. PCF met this already (environment, decision 0063).

## The data menu
*Written after the hunches this time (the kickoff missed W30); plain facts.*

| Source | Level | Years | Known | What it holds for this project |
|---|---|---|---|---|
| Play-by-play (nflverse) | play | 1999→ (air yards, CP 2006→) | next day | situation, yards, air yards, YAC, run gap and direction, shotgun, no-huddle; nflverse's `ep`/`epa`, `wp`/`wpa`, `vegas_wp`, `cp`/`cpoe`, `xyac_*`, `xpass`/`pass_oe` |
| FTN charting | play | 2022→ | 14 days | play action, motion, screens, RPO, blitzers, the box, QB out of the pocket, contested ball, drops, catchable |
| Participation | play | 2016→ | after the Super Bowl | personnel, formation, coverage, pressure, time to throw, the target's route |
| Next Gen Stats | player-week | 2016→ | weekly | rushing yards over expected (tracking), CPOE, time to throw, separation: summed, not per play |
| PFR advanced | player-week | 2018→ | about 8 days | yards before and after contact, broken tackles, pressures, drops |
| Our outputs | play | 2017→ | per their cards | context-live, context-retro, `pcf_xpass`, `play.xfp` |

**What free data can't see:** where contact happens on a play, tracking (except a Big Data Bowl one-time download, a few half-seasons), routes other than the target's, blocking assignments.

## CEO hunches
Recorded as said (HUNCHES.md).

| # | Hunch | CEO's confidence | Claude expects | What the usual way says | How the exploration will test it |
|---|---|---|---|---|---|
| H260 | "We want to find outcomes and patterns that are moderately predictable without touching a level that is completely random or a level that is guaranteed before the snap. So the expectations that matter most will fall in the r-squared of around 0.20 to 0.80 in my eyes, as a rough estimate." | 25% | 30%: in-band over-expected measures clear a yardstick gain about 40% of the time against 25% out of band (gap 80% −10 to +35 points) | Every expectation is judged one at a time | Each expectation's held-out R² (for a chance, the share of the Brier score removed) against its over-expected measure's consistency and yardstick gain |
| H261 | "It would also be interesting to add conditionals to our models when an outcome is too random, for example rush yards given contact at the line of scrimmage." | 35%, no Big Data Bowl download (tested on free in-play events) | 55% a too-random outcome moves into the band given the event (rush yards R² about 0.03 to 0.30, 80% 0.15 to 0.50); 25% it pays on the yardstick | One expectation per outcome, before the snap | Before-the-snap against given-the-event models per outcome; the plain twin is I873 |

**The CEO's decision, 2026-12-15 (product):** "Yes I think it would be smart to use the next day play by play data to forecast the upcoming week instead of two weeks in advance." context-live's outputs are known 14 days after a game (FTN's known-at), so a **live-now** variant built only on fields known the next day joins this project's scope.

## Scope
1. **Inventory** every expectation PCF reads (kickoff, 2026-12-15):

| Column | Whose | Status at kickoff | Read by |
|---|---|---|---|
| context-live, context-retro histories | ours | walk-forward; inputs are raw situation and call fields (I876) | voe, qb-talent, line-play, skill-over-expected, the yardstick |
| `pcf_xpass`, `pcf_pass_oe` | ours | clean (decision 0028) | pace |
| `play.xfp` | ours | fit on earlier seasons (opportunity-quality) | opportunity-quality, player-opportunity |
| `xpass`, `pass_oe` | nflverse | in-sample before 2020, drifts after; **still read** (I874) | tendencies → schemes-v2, td-expert; stabilization |
| `ep`, `epa` | nflverse | in-sample before 2020 (tag-tables#F4, unmeasured) | efficiency, team-efficiency, pace, td-expert, qb-talent, aging, participation, roles, tags |
| `wp`, `wpa`, `vegas_wp` | nflverse | same | efficiency (bands, the leverage gap), leverage, player_game, tags, pace |
| `cp`, `cpoe` | nflverse | same | skill-over-expected, stabilization, qb-talent, environment, tags |
| `xyac_mean_yardage` | nflverse | same | opportunity (YAC over expected), qb-talent, stabilization |

2. **Test** each for the in-sample leak (I875, I876).
3. **Rebuild** the leaky ones point-in-time, as `pcf_xpass` was, and swap them into their consumers.
4. **Map the gaps:** outcomes with no expectation yet (a blitz or call chance, I93; expected rushing yards that see the blocking, F12; scrambles; targets per route), placed on H260's predictability scale.
5. **Conditionals** (H261): given-the-event expectations where free per-play events exist.
6. **Live-now context:** context-live on next-day fields only.

## Methods
*For the CEO to weigh in on.*
- **A. Season-boundary check, then refit (the usual way).** Calibration and error of each nflverse column by season; a step at 2020 beyond the era's drift marks the leak. Then refit walk-forward with nflfastR's published features and compare. Assumes nflfastR's feature lists are enough to match their models; costs a session per model.
- **B. Swap only (the cheap way).** Skip measuring the leak: refit point-in-time and rerun each consumer's shipped check. If nothing moves beyond fitting noise, keep nflverse's (a tie goes to the simpler). Assumes the consumers' checks are the right judge; cheapest.
- **C. Adversarial validation (exploratory, from ML competitions).** Train a classifier to tell fit seasons (≤2019) from later ones using only each play's residual and situation. If it beats 19 shuffles, the model knows its own training seasons. Assumes the era's real changes (rules, passing) don't fool it; the 2017 to 2019 against 2020 to 2022 window limits that. Cheap.
- **Tempting but bad: drop every season before 2020.** Kills the leak and most of our history, and does nothing about drift after 2020.

## What we expect
**Analogy: an audit of a company's books before a sale.** Most accounts are fine, a few have a known restatement, and the buyer wants to know whether any of it changes the price. Here: our own expectations pass (I876), nflverse's show a small in-sample edge for one or two columns (I875), the swap barely moves rankings and moves a few levels (as pace found), and the leftover `xpass` gets swapped for consistency (I874). The new parts (H260's scale, H261's conditionals, live-now) are where the findings will be. The audit feeds every consumer listed above; it overlaps pace (`pcf_xpass`) and context-retro (the chain given pressure) and must not redo them.

Live-now: next-day play-by-play has the situation, shotgun and no-huddle, but most calls (motion, play action, screens, the box, blitzers) come from FTN or participation. Expect live-now near context-live's situation-only rung: about two thirds of the calls' gain lost for time to throw and depth of target (80% one third to all).

## The noise ceiling
*The exploration fills this in first.*

## The build (drafted from the first look, for the CEO to agree)
1. **xYAC point-in-time:** rebuild expected YAC walk-forward and swap it into opportunity, qb-talent and stabilization; rerun each one's shipped check (I875's downstream half).
2. **The `xpass` leftovers:** tendencies and stabilization move off nflverse's `xpass`; I878 (a recentred nflverse `xpass`) decides which replacement.
3. **EP, WP, CP:** keep nflverse's unless a consumer's rerun moves beyond its noise. The tie goes to the simpler, keeping nflverse's.
4. **H260 and I873 on the yardstick,** at the play level and summed by game.
5. **Live-now:** I877 first; if lagged call rates keep under a third of the calls' gain, live-now is dropped, since it would be the situation-only model already shipped.

## Open questions for the CEO
1. Confidences for H260 and H261.
2. H261's own example needs a per-play contact point, which only tracking has (Big Data Bowl, a one-time download, allowed by rule b). Use it, or start with events in free play-by-play and FTN?
3. Methods: A, B, C, or a mix?
4. Live-now: a variant inside context-live (no new expert), or its own expert `context-now`? A new expert needs your sign-off.
