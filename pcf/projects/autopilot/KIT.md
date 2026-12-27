# The test kit and the gap list (build steps 1 and 2)

2026-12-26, a Sonnet session for the strategy chat. The plan is [`PLAN.md`](PLAN.md), the review [`REVIEW.md`](REVIEW.md). Nothing is scheduled.

## Short version

- **A third kind, `next_season`** (2026-12-26): one row per player-season, next season's outcome; fields `target`, `baseline`, `add`, `min_chances`, `position`, `movers`; proofs and limits in [`ROUND3.md`](ROUND3.md).
- **Two kinds of card run with no model in the loop:** `columns` (do these columns improve this saved forecast?) and `on_off` (when a labelled man sits, does more change than when another man at his position sits?). A card takes 2 to 16 seconds.
- **Fixed after the second review:** `on_off` compared edge men with interior men. It now compares within position, random labels centre on zero, and near copies of a stopped card are refused.
- **Play-level proof, rerun:** F1190 passes, F1191's claimed rise fails, F1192 passes. 0 of 20 random-men cards passed, with the planted check on and off.
- **First real use:** [Shifts](../shifts/EXPLORATION.md) (4 cards: a lineman's own gap doesn't repeat) and two receiver cards, both held.
- **The kit keeps score:** `score.py` writes [`SCORE.md`](SCORE.md); the gap list's "held" comes from it.

## Added 2026-12-27: forecasts cards and the audit log

- **`forecasts`:** two saved forecasts (`ref`, `new`) of one target, under `rule: gain` or `no_worse` (with a `margin`). No model is fitted in the kit. Builders: `war_forecasts.py`, `rushers.py`.
- **See it first:** `python -m pcf.validation.see` answers "is an effect of this size found?" from a table, without opening an answer.
- **Audit:** every run and stop is logged; `python -m pcf.validation.audit` writes [`AUDIT.md`](AUDIT.md). The kit refuses an uncommitted card (`--uncommitted` to override, and it is flagged). Plan: [`AUDIT_PLAN.md`](AUDIT_PLAN.md). First batch: [`ROUND6.md`](ROUND6.md).

## The two rules

- **Effect size:** `effect` must equal `|odds.middle|`, or the card is refused. A card already in the log (the first proof and noise cards) may run again unchanged.
- **Closed:** once a card stops at "can't see it", no near copy of it runs: same target, outcome, filter and label column (or added columns), for any overlapping position group. A different id, season, label size or rebuilt table doesn't open it. F1171b counts, once: F1171 is now closed in the log, so neither can run again.

## The proof: play level

Rerun after the fix (2016-2024). Gap = labelled men's off-minus-on change, minus that of other men at the same position, with its 90% interval.

| Card | Settled answer | Kit's answer | Planted effect found | Shuffled copies beaten |
|---|---|---|---|---|
| F1190, pressure | -1.5 points, held | **pass**, -1.58 (-2.00 to -1.15) | 100% | 19 of 19 |
| F1192, yards a run (its star part is marked unclear) | +0.09 | **pass**, +0.068 (+0.007 to +0.129); 6 of 9 seasons positive | 70% | 19 of 19 |
| F1191, inside share | the claimed rise (+3 points) failed | **fail**, -1.22 (-1.85 to -0.60) | 100% | 0 of 19 |

**Random men:** 20 cards, five each on pressure, yards a run, inside share and seconds to throw. **0 passed**, check on or off; 8 stopped at "can't see it". Separately, 300 random labels per outcome on F1192's design:

| Outcome | Average of the 300 (its own error) | 90% interval misses zero |
|---|---|---|
| Pressure | 0.000 points (0.014) | 9% |
| Yards a run | -0.000 (0.002) | 11% |
| Seconds to throw | -0.000 (0.0003) | 9% |
| Inside share | +0.006 points (0.019) | 13% |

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

- Only plays between a man's first and last of the game count. Each man-game is demeaned and kept as running sums, as in `shifts/rebuild.py`. Each position group has its own "other men" gap. Error is clustered by game and by man. `keep` limits the men to a yes/no column (`stayed`: one team both seasons).
- A shuffled or planted label is a random set of men with about as many man-games in each group.
- Tables: `tables.py plays` and `tables.py men` (seconds). Label columns: `prod`, `snaps`, `war`, `voe`, `press_gap`, `press_drop` (biggest drop first), `run_gap`, `weight`, and 20 random ones.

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

## Draft cards

| Idea | Question (labelled men against others) | State |
|---|---|---|
| I1295 | WAR's top 40 receivers and tight ends: EPA a dropback | **Run: held**, -0.020 (-0.036 to -0.005), planted 92% |
| I1299 | VOE's top 40 receivers and tight ends | **Run: held**, -0.019 (-0.035 to -0.004), planted 62% |
| I1297 | own pressure gap | **Run in Shifts: not shown.** The draft ranked the wrong end of the list; replaced before anything ran |
| I1293 | WAR's top 40 linemen: opponent's EPA a play | Not run. Planted 98% under the old comparison |
| I1294, I1296, I1298 | backs of the defense, offensive linemen, backs | Closed at the planted check |

The retired column cards D1 to D5 are marked "not worth running".

## What it can't run yet

- Next-season questions (VOE's value, WAR's board, I1259, I1251) until there is a saved table for them.
- Men who rarely sit: starting linemen on offense, corners, quarterbacks.
- Natural experiments beyond on/off (W72): long absences, trades, rule changes.
- Ranges and probabilities (range score, log loss, calibration).
- Other methods: trees, lasso, other weights.
- "Does it repeat?" questions, and market or betting questions.
- Any idea that needs a new column: someone writes the table builder first.

## The case against

- **F1192 is fragile.** +0.100 before the fix, +0.068 after, three of nine seasons the other way, and the planted check only 70%.
- **The proofs are not independent.** They repeat earlier studies on the same data, and their effect sizes are the known answers.
- **The writer still picks the middle.** The rule makes the effect size an owned prediction, scored at the retro. It doesn't stop an inflated one.
- **"Closed" matches names.** A new label column that means the same thing is not caught.
- **On/off is not a season without him.** Coaches choose when to rest a man, and only men who sit 10-60% of a game are counted, so "top receivers" means those who rotate.
- **Offense cards hold the situation only,** since the personnel on the field changes because he sat.
- **The interval is a little narrow for inside share** (misses zero 13% of the time against 10%).
- **Labels:** the group comes from that season's roster. `war` and `voe` are saved season values from experts tuned while looking at these seasons.
- **The planted effect is kind to the test:** linear and spread evenly.
- **0 of 20 is not a zero false-pass rate,** and with the check off one random card passed.
- **"Exam once" and "closed" rest on the local log.** Deleting it resets both.
