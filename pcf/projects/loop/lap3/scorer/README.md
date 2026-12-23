# Scrimmage 3's scorer: how to write and score a try

A try is one small script that gets play-level passing data through a season and returns credit
for passers and receivers. The scorer runs it walk-forward and says how good that credit is.
What has been proved about the scorer, and what hasn't, is in [PROOF.md](PROOF.md). The data is in
[DATA_DICTIONARY.md](DATA_DICTIONARY.md). Build the frozen files once: `python build.py`, then
`python old_build.py` (the gate does both if they're missing).

## Write a try

```python
"""One line saying the idea (it goes in the log)."""
import polars as pl

def credit(data):   # data["targets"], data["snaps"], data["players"]
    ...             # -> polars frame: gsis_id, season, value, sd, and optionally stage_*
```

- **One row per player and season,** for passers and receivers. `season` is the season the credit
  describes; it forecasts the next one.
- **More `value` = a better player.** A negative push on the judges fails on direction.
- `sd` is required (0 or more). The judges don't use it yet.
- Up to four `stage_*` columns. They're shown in judge 1; judge 2 uses them only if the file sets
  `USE_STAGES = True`.
- A missing value is filled with the season's position median. Missing for more than half of the
  receivers with 100+ passing snaps is refused.
- Allowed imports: numpy, polars, scipy, sklearn and a few of the standard library. No file reads.
- The try is called once per season, handed only the seasons up to it. **A value that changes when
  later seasons are removed is refused,** so set the random seed in anything random.
- Optional `split(data)`: the receiver's share on the three kinds of play below, if your design can
  say it directly: a dict `{"contested": x, "clean": y, "uncatchable": z}` (any of them), or one
  number for contested catches alone. What it doesn't give, the scorer works out by turning those
  plays over (a catch into an incompletion, an uncatchable ball into a catch) and seeing whose
  `value` moves. That assumes `value` is per target (receiver) and per throw (passer); for any other
  unit, write `split`.

## Score it

Run from this folder with the project's Python (`PYTHONIOENCODING=utf-8`).

| Command | What it does |
|---|---|
| `python score.py TRY.py` | search: s+1 = 2019-2022 |
| `python score.py TRY.py --gate` | gate: moves into 2023-2024 pooled with 2010-2016. Only the exact file that passed search |
| `python score.py TRY.py --with A.py B.py` | A and B join the opponent: the try must add to them |
| `... --with A.py --drop-each` | each piece taken out once from the finished stack |
| `python score.py TRY.py --thin` | designs needing the catchable flag (no credit before 2022): 2023-2024, weights cross-fit by player, flagged thin |
| `python pay.py TRY.py` | judge 3, only after a gate pass. **Reported only** |

There are **four gate looks** in all (the stack and three single pieces); a thin run is one of them.
Every run is logged in `pcf/data/interim/loop_lap3/tries.jsonl`.

## What it prints

- **MOVES decides.** Receivers whose team or main passer changed. The number is how much squared
  error the credit removes beside everything the opponent knows, on points and yards a passing snap
  next season (the mean of the two). "Copies" are the same credit swapped among players of the same
  position and similar volume.
  - Search passes with a gain above zero, 16 of 19 copies and the right direction.
  - The gate pools two eras (below). It needs the pooled 90% interval above zero, all 19 copies,
    the right direction, and neither era's own interval entirely below zero. Both eras are printed.
- **Team he left, absences, off the field:** shown, not deciding.
- **Credit splits:** the passer/receiver split on a contested catch, on an uncontested catchable
  catch, and on an uncatchable incompletion (who carries the loss). Printed only: they never pass or
  fail a try. They're run on 2022-2023 plays (charting starts 2022 and runs to 2024). By the card, a
  design that gives the receiver most of a contested catch gets a second look.
- **The made-up leagues:** r between the credit and the true skill, beside plain points a target and
  a passing snap. `v` is WAR's league (one talent a player); `stages` plants earning the throw,
  catching, yards after and ball placement apart. `composite` is a receiver's true points a passing
  snap over a replacement.

## The gate's two eras

The gate's 273 moves into 2023-2024 only saw large effects, so it adds 744 moves into 2010-2016.
Search never prints anything about them, except a refusal.

| | 2023-2024 ("new") | 2010-2016 ("old") |
|---|---|---|
| Rate denominator (credit, opponent, outcome) | passing snaps | **his team's dropbacks in the games he played** |
| Who's in | 100+ snaps before, 50+ after | 12+ targets before, 6+ after |
| Weights | fit on earlier moves | fit on moves into 2018-2022 measured the same way, never on a player being scored (10 folds of players); 2017 left out |
| Try is handed | 2016 to the season it credits | 2009 to the season it credits |

- **He played a game** when the weekly roster lists him active (not "I01", inactive) or play-by-play
  names him in it. Against snap counts for 2013-2015 this finds 99% of games with 10+ offense snaps;
  the roster alone finds 87-91%, because it often says injured reserve for weeks he played.
- In the old world `data["snaps"]` has a row for **every team dropback in a game he played**, so
  the same file runs. `targeted` is right; "on the field" is not.
- **Pooling:** each era's squared errors are divided by that era's mean error without the try, for
  points and yards apart. That removes units, so the pooled gain is the two gains weighted by moves.
  Players are drawn whole across eras; each copy swaps credit in both.
- **Flagged tries are judged on 2023-2024 alone,** as before. A try is flagged when it names a
  coverage, charting or on-field column; sets `NEW_ERA_ONLY = True`; fails or is blank on the old
  seasons; or its credit under the two denominators agrees less than r 0.70 (2017-2021). **If your
  design uses who was on the field play by play** (an on-off split from `data["snaps"]`), set
  `NEW_ERA_ONLY = True`: the scorer can't see that from the file.
- Team he left, absences and off the field stay on 2023-2024. So does `--thin`.

## A worked example (made up)

[`examples/yards_a_snap.py`](examples/yards_a_snap.py): a receiver is worth his yards a passing
snap and a passer his yards a throw, each pulled to the season's average. It takes about 3 seconds.

```
python score.py examples/yards_a_snap.py
```

```
MOVES (decides): gain -0.26% (90% -0.59 to +0.08), beats 10 of 19 copies, direction right, n 506
team he left: gain -0.70% (90% -4.17 to +2.11), beats 15 of 19 copies, ...
absences: gain -0.38% (90% -1.66 to +0.95), beats 8 of 19 copies, ...; 410 absences
contested catch: receiver 16%, passer 84%
uncontested, catchable catch: receiver 16%, passer 84%
uncatchable incompletion (the loss): receiver 16%, passer 84%
league stages, receivers, true earn: r 0.64 (points a target 0.01, a snap 0.14; ...)
league stages, quarterbacks, true place: r 0.67 (points a target 0.72, a snap 0.72; ...)
FAIL (search)
```

How to read it: in the made-up league with stages it finds who earns throws far better than points a
target does. On real movers it adds nothing, as it should, since the opponent already knows yards a
snap. So it fails.

The three splits are alike because this try hands out every yard the same way, whatever kind of play.
And 16% is partly the unit: the scorer assumes a receiver's value is per target, while this one is
per passing snap (about one throw in five snaps). A design in another unit should write `split`.
