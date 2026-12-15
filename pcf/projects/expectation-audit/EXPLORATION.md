# Expectation audit: the first look (2026-12-15)

> The CEO, 2026-12-15: "H260; 25%. H261; 35% but do not download big bowl data so if that is a roadblock then we can scrap h261. Please proceed". Odds for H260, H261 and I873-I876 were committed before any run (5556025, e39b6e8); H261's pass rule before its run (the scripts' commit). Seasons 1999-2024 only (`seal()` in every script). Scripts and outputs in `explore/`.

**Go.** One nflverse column leaks measurably (expected YAC), two leak a little (expected points, completion chance), and one leftover is worth swapping (`xpass`). The rest of the scope (H260's map, I873, live-now) has work left for the build.

## The verdicts in one table

| # | The claim | Odds (CEO / Claude) | Result | Verdict |
|---|---|---|---|---|
| H260 | The expectations that matter sit at an R² of 0.20 to 0.80 | 25% / 30% | The map is built (below); the yardstick test of each over-expected measure isn't run. From the record, 1 of 2 in-band measures pays (pass rate over expected), and 2 of 5 out of band (EPA, time to throw over expected) | **open** (preliminary read: no clear difference); home: the build |
| H261 | Condition a too-random outcome on an event within the play | 35% / 55% (contact) | Contact can't be seen without the Big Data Bowl (the CEO: no download). On the free events, **no outcome moves from under 0.20 into the band**: sack 0.013 → 0.174 given the pressure, completion 0.038 → 0.107, YAC 0.089 → 0.171, dropback yards 0.022 → 0.070, rush yards 0.017 → 0.018 given the run's direction | **failed, proposed** (on the stand-in; real: the events add, up to 13 times the R², but none reach 0.20) |
| I873 | H261's twin: given-the-event expectations add downstream | 35% | Not run (needs the yardstick) | open; home: the build |
| I874 | nflverse's `xpass` leftovers: swapping in `pcf_xpass` matters | 25% | Team-game r 0.990-0.997; next game's pass rate from the season to date: R² +0.0021 for `pcf_xpass` (90% +0.0007 to +0.0036), about 2% better | **graduated, small** (consumers' own checks not rerun) |
| I875 | nflverse's columns fit better on their own seasons | 60% / 80% (downstream under 0.1%) | nflverse's edge over a walk-forward refit, before 2020 minus after, in points of % loss: **xYAC +2.46** (+2.18 to +2.74), **EP +0.56** (+0.40 to +0.74), **CP +0.25** (+0.06 to +0.42), WP +0.43 (−0.16 to +0.97), Vegas WP +0.79 (−0.06 to +1.72), `xpass` +0.05 (−0.17 to +0.29). Team-season "over expected", nflverse against the refit: r 0.93 (CP) to 0.999 (WP) before 2020 | **graduated** (the downstream half goes to the build) |
| I876 | Our own expectations are clean | 90% | Every registered run of context-live, context-retro, pace and opportunity-quality passed all its leakage checks (MLflow). **But `pcf_xpass` and pace's expected gap read nflverse's `wp`, `vegas_wp` and `ep` as inputs.** The inherited leak ties zero: `pcf_xpass`'s edge over a refit with no nflverse column is +0.18% before 2020 and +0.11% after (difference +0.08, −0.11 to +0.28) | **graduated** (clean in effect; its wording "inputs raw" was wrong) |

## The noise ceiling

- **Room:** what each expectation explains of its outcome, held out (the R² map below). Most play-level outcomes leave 80% or more unexplained.
- **What hindsight buys:** our own refit trained in-sample through 2019 beats the walk-forward refit by 0.7% (EP), 0.7% (CP), 1.3% (`xpass`), 2.0% (WP), 2.8% (xYAC) and 5.9% (Vegas WP) of loss. That is the most a full in-sample leak could be worth. nflverse's measured edge is a fraction of it, so its fits were held back (season-held-out tuning, as its authors describe).
- **Fitting noise:** a second seed moves a refit's loss by 0.03% to 0.28%: under every gap called clear above.

## The R² map (H260's x-axis), held out

| Band | Expectations (R²) |
|---|---|
| **0.20-0.80** | Vegas WP 0.39, WP 0.34, run TD 0.28, `xpass` 0.25, run first down 0.24 |
| **0.10-0.20** | depth of target 0.18, dropback TD 0.18, time to throw 0.17 (the calls), sack given the pressure 0.17, YAC given the catch point 0.15-0.17, EP 0.13 (next score), CP 0.12, xYAC 0.12 |
| **under 0.10** | completion 0.04 (0.11 given the pressure), dropback yards 0.02 (0.07), run success 0.04, pressure 0.04, rush yards 0.01-0.02, sack 0.01, explosive plays 0.01-0.02 |

Almost everything at the play level sits under 0.20; the in-band ones are mostly the clock and the score (win chance, the run's touchdown and first down, the pass chance). Over a game or a season the same expectations sum to measures with far higher R², so H260's band likely depends on the level it's read at. The build reads it at both.

## What we expect (W16), against what we found

**The frame:** an audit of a company's books before a sale. Most accounts fine, one or two restated, and the question is whether any of it changes the price.

**Against the frame:**
- **The leak that matters is expected YAC, not expected points.** nflverse's xYAC is 2.5 points of loss better on its own seasons than after, and after 2020 it expects 0.2 yards more YAC a catch than happens. It feeds opportunity's YAC over expected, qb-talent and stabilization. The rebuild is worth it here.
- **nflverse's `xpass` is the more accurate pass chance, out of sample too.** It beats `pcf_xpass` by 1.6% of log loss on 2020-2024, where both are out of sample, and its edge doesn't change at 2020 (no leak). pace replaced it for its *level* (it runs high, pace#F13), and the swap still helps the next game's forecast (I874). So `pcf_xpass` is better centred, nflverse's sharper. A recentred nflverse `xpass` may beat both (I878).
- **Live-now keeps less than expected.** Next-day play-by-play (shotgun and no-huddle) keeps about a fifth of the calls' gain for pressure (0.21) and time to throw (0.22), and almost none for depth of target (0.01), completion (0.01) and sack (0.00). The frame said about a third. A live-now context is almost the situation-only model. The calls' gain lives in FTN's charting, which arrives two weeks late; a team's charted call rates from games already two weeks old might stand in for this week's calls (I877).

**As expected (one line each):** our own models pass their checks (I876); the leak moves levels more than rankings (team-season r 0.93-0.999); H261's events add but stay under the band (as the record on contact numbers said, F15, F118).

## The case against

- **Era drift is mixed into "before 2020 against after".** The refit uses fresher seasons after 2020, and the league changed (YAC's loss fell from 44 to 36 at 2020). A difference at 2020 isn't only the leak. The xYAC result is large enough to survive this; the EP and CP ones (+0.56, +0.25) might not.
- **Our refits aren't nflverse's models.** Fewer inputs (no weather, no era terms), and our EP target is the next score as points, not their seven-way next-score model. nflverse's edge includes its better inputs, which is why only the change at 2020 is read.
- **H260 isn't tested.** The table above counts outcomes from old rows, picked by me. The pass rule needs the yardstick run on every over-expected measure.
- **H261 was tested on a stand-in.** The CEO's own example (contact) is untested. A free event that isn't contact failing says little about contact.

## For the brief

1. Rebuild xYAC point-in-time and swap it into opportunity, qb-talent and stabilization; rerun each one's shipped check.
2. Swap the `xpass` leftovers (tendencies, stabilization); test a recentred nflverse `xpass` first (I878).
3. EP, WP and CP: keep nflverse's unless the consumers' reruns move beyond their noise (a tie goes to the simpler, keeping nflverse's).
4. H260 and I873 on the yardstick, at the play and the game level.
5. Live-now: two-week-old team call rates as stand-ins (I877), or drop live-now.

## Not run

- **Method C (adversarial validation):** method A with the in-sample control answered I875 directly; C would have needed its planted-effect check (W37) for little more. Out of the time box.
- **The consumers' own checks** for I874 and I875's downstream half: a build's job.
