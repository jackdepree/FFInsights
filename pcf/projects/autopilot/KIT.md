# The test kit and the gap list (build steps 1 and 2)

2026-12-26, a Sonnet session for the strategy chat. The plan is [`PLAN.md`](PLAN.md), the review [`REVIEW.md`](REVIEW.md). Nothing is scheduled.

## Short version

- **Two kinds of card run with no model in the loop:** `columns` (do these columns improve this saved forecast?) and `on_off` (when a labelled man sits, does more change than when another man sits?). A card takes 2 to 16 seconds.
- **Play-level proof: 3 of 3.** Both held findings pass and the claimed rise fails. 0 of 20 random-men cards passed (1 of 20 with the planted check off), inside the bar of 2.
- **Two rules added:** `effect` must be the size of the odds' middle, and a card that stops at "can't see it" is closed.
- **The gap list** now scores "can we see it" from planted checks, and says "not measured" for the rest.
- **Drafts:** seven play-level cards written, **four** pass the planted check (I1293, I1295, I1297, I1299), one short of the five asked. The other three are closed. None has had its answer read.
- **One thing to look at:** on yards a run, the two earlier shifts scripts disagree (+0.090 and +0.100). The kit matches the second to four decimals. See "The case against".

## The two rules

- **Effect size:** `effect` must equal `|odds.middle|`, or the card is refused. A card already in the log (the first proof and noise cards) may run again unchanged.
- **Closed:** once a card stops at "can't see it", no card with the same target, test seasons and added columns (or label) runs, whatever its id. A rebuilt table counts as the same data. F1171b counts, once: F1171 is now closed in the log, so neither can run again.

## The proof: play level

Cards were committed before their first run. Gap = labelled men's off-minus-on change, minus the other men's, with its 90% interval. Label: the 40 edge and 40 interior men with the most sacks, hits and tackles for loss the season before. 2016-2024.

| Card | Settled answer | Kit's answer | Planted effect found | Shuffled copies beaten | Seasons with that sign | Seconds |
|---|---|---|---|---|---|---|
| F1190, pressure | -1.5 points (-1.8 to -1.1), held | **pass**, -1.46 (-1.84 to -1.07) | 100% | 19 of 19 | 9 of 9 | 6 |
| F1192, yards a run | +0.09 (+0.04 to +0.14), held | **pass**, +0.100 (+0.048 to +0.152) | 72% | 19 of 19 | 7 of 9 | 6 |
| F1191, inside share | the claimed rise (+3 points) failed | **fail**, -1.19 (-1.80 to -0.58) | 100% | 0 of 19 | 8 of 9 the other way | 6 |

**Random men:** 20 cards, the label a random 40 a group (each man keeps his draw across seasons), five each on pressure, yards a run, inside share and seconds to throw. With the planted check on, **0 passed** and 7 stopped at "can't see it" (yards a run and seconds to throw are near the limit at those sizes). With it off, **1 of 20 passed** (M20).

## The proof: columns (unchanged)

| Card | Settled answer | Kit's answer | Planted effect found | Copies beaten |
|---|---|---|---|---|
| F1050 | +3.46%, held | **pass**, +3.46% (+2.78 to +4.10) | 100% | 19 of 19 |
| F1170 | no gain | **fail**, +0.04% (-0.16 to +0.23) | 65% | 17 of 19 |
| F1171 as first carded | +1.56%, held | **can't see it** at 0.5% | 52% | not run |
| F1171b (0.9%, counts once) | +1.56%, held | **pass**, +1.56% (+1.08 to +2.03) | 72% | 19 of 19 |
| F1172 | not shown | **fail**, +0.16% (-0.15 to +0.46) | 80% | 19 of 19 |

Noise columns: 0 of 20, with the check on and off. After the rule change, F1050, F1170 and F1172 were rerun against a copy of the log with the same answers, and both F1171 cards were refused as closed.

## The `on_off` card

It names: `side` (offense or defense), position `groups`, `label` (a column and a top N, from the season before; a label from the same season is refused), `outcome` (`press`, `ttt`, `blitz`, `run`, `inside`, `nohud`, `yds`, `epa`, `success`), `filter` (all, pass, run), `hold` (`situation`, `offense` personnel, `package`), `skip_first`, `off_share` (default 10-60% of his plays), seasons, effect and odds.

- Only plays between a man's first and last of the game count. Each man-game is demeaned and kept as running sums, as in `shifts/rebuild.py`. Error is by game.
- A shuffled or planted label is a random set of men with about as many man-games in each group.
- Tables: `tables.py plays` and `tables.py men` (seconds). Label columns: `prod`, `snaps`, `war`, `voe`, `press_gap`, `weight`, and 20 random ones.

## How to use it

From `pcf/`, with `PYTHONPATH=src` and `PCF_DATA_DIR` set:

```powershell
python -m pcf.validation.kit projects/autopilot/cards/draft/D6-war-front.yaml
```

- Code: `src/pcf/validation/kit.py` and `on_off.py`; tests: `tests/validation/test_kit.py`.
- Every run adds a line to `results.jsonl` (refusals and stops too) and writes a report to `reports/`.
- `--exam` reads a card's held-back seasons, once, and only after that exact card passed.
- `see.py` reruns the planted checks behind the gap list, `noise.py noise|noise_on_off` the false-pass counts, `gaps.py` the list.

## The gap list

Score = room x see x held, doubled for VOE and WAR. "See" is now how often a planted effect is found in the saved table that could answer the gap:

| Table | 0.25% | 0.5% | 1% |
|---|---|---|---|
| WAR units, offense | 12% | 45% | 75% |
| WAR units, defense | 35% | 62% | 90% |
| Player games | 100% | 100% | 100% |

On/off plays: pressure 48% at 0.5 points and 90% at 1 point; yards a run 32% at 0.05 and 65% at 0.1. A gap with no table scores 0.5, "not measured". Which table answers a gap is still read from its words.

The set-aside for H372 to H375 is gone (they have been tested). The list gives no verdict on them.

## Draft cards (not run)

The planted check uses shuffled labels, so it reads no answer. Odds were committed before it.

| Idea | Question (labelled men against others, off minus on) | Claude's chance | Middle (80% range) | Planted check |
|---|---|---|---|---|
| I1293 | WAR's top 40 linemen: opponent's EPA a play | 30% | +0.02 (-0.005 to +0.04) | 98% |
| I1295 | WAR's top 40 receivers and tight ends: EPA a dropback | 40% | -0.03 (-0.06 to +0.005) | 92% |
| I1299 | VOE's top 40 receivers and tight ends: EPA a dropback | 30% | -0.02 (-0.05 to +0.015) | 62% |
| I1297 | last season's 40 biggest own pressure gaps: pressure, points | 35% | -0.8 (-1.5 to +0.2) | 60%, just |
| I1294 | WAR's top corners and safeties | 25% | +0.03 | 32%, closed |
| I1296 | WAR's top offensive linemen: yards a run | 20% | -0.15 | 12%, closed |
| I1298 | VOE's top backs: yards a run | 20% | -0.1 | 38%, closed |

I1293 and I1295 help WAR most: they ask whether the men WAR rates highest are the ones missed. Starting corners, linemen and backs sit too little, or are too few, for this kind of card. The retired column cards D1 to D5 are marked "not worth running".

## What it can't run yet

- Next-season questions (VOE's value, WAR's board, I1259, I1251) until there is a saved table for them.
- Men who rarely sit: starting linemen on offense, corners, quarterbacks.
- Natural experiments beyond on/off (W72): long absences, trades, rule changes.
- Ranges and probabilities (range score, log loss, calibration).
- Other methods: trees, lasso, other weights.
- "Does it repeat?" questions, and market or betting questions.
- Any idea that needs a new column: someone writes the table builder first.

## The case against

- **F1192 rests on one script's version.** `first_look.py` reported +0.090 and beat only 14 of 19 shuffles; `rebuild.py` and the kit give +0.100 (they build the roster from one file, `first_look` mixes two), and the kit's copies are matched on man-games, which gives 19 of 19. Under this kit's pass rule with the first script's numbers, it would have failed. F1192's "held" deserves a second look. Its size sits at the edge of what the data can see (72%).
- **The proofs are not independent.** They repeat earlier studies on the same data, and their effect sizes are the known answers.
- **The writer still picks the middle.** The rule makes the effect size an owned prediction, scored at the retro. It doesn't stop an inflated one.
- **"Closed" is an exact match.** Changing a season, a group or the label's N makes a new card. A person or a later rule has to catch that.
- **On/off is not a season without him.** Coaches choose when to rest a man, and only men who sit 10-60% of a game are counted, so "top receivers" means those who rotate.
- **Offense cards hold the situation only,** since the personnel on the field changes because he sat.
- **Error by game** ignores that the same men recur. The shuffled copies are the guard.
- **Labels:** the group comes from that season's roster. `war` and `voe` are saved season values from experts tuned while looking at these seasons.
- **The planted effect is kind to the test:** linear and spread evenly.
- **0 of 20 is not a zero false-pass rate,** and with the check off one random card passed.
- **"Exam once" and "closed" rest on the local log.** Deleting it resets both.
