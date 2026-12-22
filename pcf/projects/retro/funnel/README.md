# The funnel pilot's scorer

The design: [`../haiku_pilot.md`](../haiku_pilot.md). The job: **beat the shipped forecast of next week's targets and carries** (backs, receivers, tight ends). Read sections 1-4 and you can work; the rest is the proof.

## 1. Write a try

One Python file, anywhere (say `tries/<session>_<name>.py`), with one function and a one-line docstring saying the idea:

```python
"""Memory: his last three games' share of team targets, beside the long run."""

import polars as pl

c = pl.col


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    recent = past.filter(c("played")).group_by("gsis_id").agg(
        t3=(c("targets") / c("team_targets").clip(1)).tail(3).mean()
    )
    r = now.join(recent, on="gsis_id", how="left", maintain_order="left")
    return r.select("gsis_id", "game_id", t_jump=(c("t3") - c("t_sh_r8")) * c("team_targets_fc"))
```

- It's called **once per week**, in order, from 2016 on. `now` holds that week's players with what's known before kickoff. `past` holds every earlier week, results included, sorted by week. You never see the results of the week you forecast.
- **Return** `gsis_id`, `game_id` and one of:
  - **extra columns** (any names, up to 30). The scorer adds them to the shipped forecast and fits the weights on earlier seasons. A name starting `t_` is used for targets only, `c_` for carries only, any other for both.
  - **a whole forecast**: `targets_pred` and/or `carries_pred`. The scorer fits a line per position to it, as it does to the shipped forecast, so rescaling alone gains nothing.
- Empty values are fine: an empty extra counts as 0; an empty forecast falls back to the shipped one.
- **Only build what `past` doesn't already say:** gains come from information the shipped forecast lacks.

The columns: `shipped_targets` and `shipped_carries` (the forecast to beat, empty before 2017), `season week gw team opponent pos home rest age years_exp report_status practice_status p_active p_snap snap_hat team_targets_fc team_carries_fc targets_r8 carries_r8 snap_r8 t_sh_r8 c_sh_r8 snap_last games_played`, and in `past` also `played targets carries offense_snaps snap_share team_targets team_carries team_snaps receptions rec_yards air_yards rush_yards rz_targets rz_carries gl_carries inactive spread total_line team_score opp_score`. All of them, with when each is known: [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).

**Rules** (a try that breaks one is rejected and logged):
- Imports: `polars numpy scipy sklearn math statistics itertools functools collections dataclasses`. No files, no `os`, no `getattr`, no dunder names. Under 30 kB.
- **The same answer every run.** Seed every random step (`random_state=0`).
- Fit models once a season and keep them in a module-level dict (see `examples/e6_trees.py`): a fit every week is slow.
- Don't open the data folders yourself, above all `sonnet/` and `final/`, and don't write results you've seen into a try as constants.
- Don't edit the scorer (its hash is in every log line).

**Eight working examples**, one per direction, in [`examples/`](examples). They are plumbing, not ideas worth copying.

## 2. Score it

From this folder:

```bash
/c/Users/jacka/Documents/GitHub/FFInsights/pcf/.venv/Scripts/python.exe score.py --list
/c/Users/jacka/Documents/GitHub/FFInsights/pcf/.venv/Scripts/python.exe score.py tries/mine.py --stage haiku --by haiku-3
```

`--list` shows what everyone has tried: **read it first, don't repeat one.** Every try is logged, failures too, in `<data>/interim/funnel/tries.jsonl`.

## 3. Read the result

- **Gain:** the percent of the shipped forecast's squared error your try removes (+ is better), for targets, carries and both together (opportunities), by season and position, on games played. Expect small numbers: 0.3% is a real find.
- **90% interval:** from resampling weeks. An interval that includes 0 could easily be luck.
- **Shuffled copies beaten:** your try's information is moved to other players of the same week, position and volume, 19 times. Beating few means your gain isn't about the right player.
- **Haiku's low bar:** gain above 0 (both) and 10+ of 19. It's low: about 1 in 6 pure-noise columns pass it (proof below).
- `LOOKAHEAD`: a forecast changed when later data was removed. `FAILED`: your code raised; the message is printed.

## 4. Later stages

`--stage sonnet` scores 2021-2022. `--stage final --final-read` scores 2023-2024 **once per try** (by name and by content) and is Opus's alone.

---

## How it works

For each scored season s and each position, a least-squares line per target is fit on games played in 2016..s-1. The baseline's inputs are `[raw product, no-history flag]`, the shipped form; a try's are those plus its columns, or `[its forecast, no-history flag]`. Same rows, same seasons, so a gain is never just a refit. The try runs in a fresh process; then again at three cut weeks (one in the training seasons, one in each scored season, picked from the file's hash), each time on a copy with that week's results and every later week removed, and every forecast up to the cut must match to 1e-6.

Files: `score.py` (the command), `core.py` (rules, check, scores, log), `worker.py` (runs a try), `build_data.py` (the frozen files), `prove.py` and `measure.py` (the proofs, output in [`proof/`](proof)), `tests/` (look-ahead and log tests on made-up data: `python -m pytest projects/retro/funnel/tests` from `pcf/`).

## Proof results (2026-12-22)

**The baseline is the shipped forecast** (`proof/baseline.txt`): 42,983 rows 2019-2024, run `3eb90c49`, targets and carries: no row differs by more than 4e-14, squared error identical. The frozen files equal a fresh rebuild up to rounding (1e-14: sums on two threads). A column of zeros scores exactly 0.

**The frozen rows don't use later results** (`proof/audit.txt`): with every result scrambled from a week on (five weeks, 2018-2024), no column of any earlier or same-week row moved, nor the baseline's inputs. Participation's saved forecasts were taken as given.

**A planted true signal is found at about its size** (`proof/plant.txt`; both targets together, end to end through `score.py`):

| Planted | Haiku seasons: found (90%), copies | Sonnet seasons: found (90%), copies |
|---|---|---|
| 0% | -0.03% (-0.05 to 0.00), 1/19 | -0.01% (-0.02 to +0.01), 9/19 |
| 0.5% | +0.44% (+0.17 to +0.67), 19/19 | +0.65% (+0.38 to +0.91), 19/19 |
| 1% | +0.92% (+0.56 to +1.25), 19/19 | +1.21% (+0.84 to +1.57), 19/19 |
| 3% | +2.87% (+2.23 to +3.41), 19/19 | +3.32% (+2.69 to +3.90), 19/19 |

**Planted fakes** (`proof/fakes.txt`; 200 random columns, each scored like any try):

| Bar | Pure-noise columns that pass |
|---|---|
| Haiku's low bar (gain above 0, beats 10+ of 19) on 2019-2020 | **31 of 200 (16%)** |
| Interval above 0 and all 19 copies, on 2019-2020 | 0 of 200 |
| Interval above 0 and all 19 copies, on 2021-2022 | 0 of 200 |

The luckiest column on 2019-2020 looked real there (+0.031%, interval +0.004 to +0.059, 18/19 copies) and was nothing on 2021-2022 (-0.000%, 10/19). Of the 10 luckiest, 2 stayed above 0 and none passed. **With 64 tries, expect about 10 survivors of the low bar from luck alone**, if tries were pure noise. The stricter bar on the Haiku seasons would have removed all 200, and the power table puts its interval half at a 0.2% signal found 80% of the time (the power run didn't include the 19 copies, so the whole bar's power is unmeasured); which bar Haiku uses is the design's call, not the scorer's. These fakes move forecasts very little, so they say less about a big, flexible try.

**Cheats are caught** (`proof/cheats.txt`): a try reading this week's result and one reading next week's are refused by the file rules, and with those switched off the look-ahead check catches both on both stages.

**Power** (`proof/power.txt`): the smallest gain, both targets together, found 80% of the time (found = interval above 0):

| Seasons | Signal in every row | In backs only | In 1 row in 10 | Found at 0.5% |
|---|---|---|---|---|
| haiku 2019-2020 | 0.20% | 0.40% | 0.20% | 94-99% |
| sonnet 2021-2022 | 0.15% | 0.35% | 0.15% | 95-96% |
| final 2023-2024 | 0.15% | 0.30% | 0.15% | 96-98% |

**The final read can see 0.5%, so the split needn't change.** Two cautions. These are for a try that changes the forecast a little, in one direction of information. A try that moves forecasts a lot (the trees example) has a wider interval and needs about 0.5-0.65%. And they are for one try read once: the bar Sonnet raises for the number of tries costs power. The simulation also fits the planted weight on the scored rows, not on earlier ones, so it is a little optimistic (the end-to-end plants above aren't).

**Time and memory** (`proof/time.txt`; 16 cores, 16.8 GB, 2 threads a score, with night batch N27 running and 2-3 GB free): a simple try takes 5-9 s, a model-fitting one 15-30 s; about 0.4-0.6 GB a score. Two at once: 23 s wall, 0.9 GB. Four at once: 23 s wall, 1.6 GB. Eight at once would need about 3 GB, which is all that was free: fine unless all eight score in the same second while a build is running. The log took 8 processes × 150 long lines at once with none lost or mixed (`tests/`).

## The strongest case that the scorer can still be fooled

1. **The session sees the scored results.** `past` for 2020 week 10 holds 2019 and 2020 weeks 1-9, and every try's score on 2019-2020 is printed. Sixty tries chosen on those scores, or constants tuned to them, look good with no look-ahead at all. The check can't see it and the shuffled copies barely can. Only 2021-2022 and 2023-2024 answer it, and Sonnet sees 2021-2022 the same way.
2. **The low bar passes noise** (see the fakes). With up to 64 tries, several survivors will be luck. That's the design's intent, but Sonnet's bar has to be a real one.
3. **A determined cheat can get round the file rules.** They're a scan of the source, not a sandbox: some library call that reads a file under a name not on the list would pass. The look-ahead check only hides later data from what the scorer hands over, so a try reading the frozen file by its full path would pass both. Read a surprising survivor's source before believing it.
4. **The data are on the same disk.** A session with a shell can open `final/outcomes.parquet`, or the raw tables. Nothing but the instructions stops it.
5. **Weeks may not be independent.** The interval resamples weeks. The same players recur every week, so a gain carried by a few players looks surer than it is. Check it by player before building on it.
6. **Inherited timing.** Participation's snap forecast and the weekly roster are taken as the shipped forecast took them. A row exists for anyone on that week's roster, inactives included; 2 rows in the four seasons checked exist only because the player played.
7. **Given-they-play only.** Games missed aren't scored, so a try about who sits out can't show up here.
8. **The baseline is refit, the shipped range isn't scored.** This scores the mean on squared error: nothing about the 80% ranges.
