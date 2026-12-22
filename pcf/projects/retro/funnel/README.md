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

## 5. Round two: `--beside` and `--level` (2026-12-22)

```bash
python score.py tries/mine.py --stage sonnet --beside winners_base.py --level 0.98 --by <session>
```

- **`--beside <base file>`** scores what a try adds to a frozen base try (here `winners_base.py`, the six winners). **Baseline** = the shipped forecast's line **plus the base's columns**; **try** = those **plus its own**. Same rows, same seasons, same per-position lines fit on 2016..s-1, so a gain is what the try adds beside the base and never a refit. The base is walked and look-ahead-checked like any try (once per base file and data; the columns are kept in `<data>/interim/funnel/beside_cache/`, keyed by the base's content, the data hash and `worker.py`). A base must return extra columns, not a whole forecast; its `t_` / `c_` prefixes route its columns to targets / carries as for any try, and are renamed inside so a try may reuse the same names.
- **The shuffled copies keep the base where it is and move only the try's own information** to other players of the same week, position and volume third (the thirds are by the baseline's forecast, which now includes the base). A copy therefore asks: does the try's information help *for the right player*, beside the real base?
- **A try that returns a whole forecast** (`targets_pred` / `carries_pred`) replaces the shipped product in the line: try = line on [its forecast, no-history flag, the base's columns]; a row it leaves out gets the baseline back. Its own information is its departure from the shipped product (`forecast - raw`), and that departure is what a copy moves: copy = line on [shipped product, no-history flag, the base's columns, the departure on the wrong rows]. (Without `--beside` the departure is taken from the fitted baseline, as before.) A whole forecast that already is the shipped forecast scores about 0, not exactly 0: it enters through the line as a different input (-0.07% to +0.02% on the plants below).
- **`--level 0.98`** sets the interval's level (default 0.90, which gives exactly today's numbers). The same 1000 resampled-week draws are used; round two's second gate is the 98% interval's lower end above 0 and all 19 copies beaten, and `score.py` prints it as `second gate (...)` at the level you ask for.
- **The log** gets `beside: {name, sha}` (sha of the base file, line endings ignored), `level` when it isn't 0.90, and `gate`. The scorer's hash changed with this edit (the code is in the hash), so lines before and after it carry different `scorer` values; the numbers for a try scored without `--beside` didn't change.
- **Checks** (`tests/test_funnel.py`, `prove_beside.py`, output in [`proof/`](proof)):
  - *Unchanged without `--beside`*: `e4_pie` and `e1_memory` scored by the old scorer (files from HEAD before this edit) and the new one, on the haiku seasons: the whole `result` record is identical for both. The tests assert the same for `level=0.90`.
  - *Tests* (24, all pass; 6 new): a try equal to the base scores 0; a no-information try beside a base scores near 0; a whole forecast beside a base, and the shipped forecast beside a base scoring exactly 0 with 0 copies beaten; a whole-forecast base is refused; the 98% interval is wider and the 90% level is the old one; the command logs the base's name, hash and level.
  - *Planted signal beside the base* (`proof/beside_plant_*.txt`; z added to the targets that happened and handed to the try as a column; both targets together, found / copies beaten of 19). The planted size is measured against the base's own error, and the base is rerun on the planted data:

    | Planted | 2019-2020, 90% | 2019-2020, 98% | 2021-2022, 90% | 2021-2022, 98% |
    |---|---|---|---|---|
    | 0% | -0.03% (-0.06 to -0.01), 0/19 | -0.03% (-0.07 to +0.01), 0/19 | -0.01% (-0.02 to +0.00), 3/19 | -0.01% (-0.03 to +0.01), 3/19 |
    | 0.5% | +0.40% (+0.14 to +0.62), 19/19 | +0.40% (+0.04 to +0.70), 19/19 | +0.56% (+0.31 to +0.80), 19/19 | +0.56% (+0.21 to +0.93), 19/19 |
    | 1% | +0.86% (+0.51 to +1.18), 19/19 | +0.86% (+0.36 to +1.27), 19/19 | +1.09% (+0.75 to +1.43), 19/19 | +1.09% (+0.60 to +1.61), 19/19 |

    The same signal inside a whole forecast (`targets_pred = shipped targets + the signal`), 90%: 0%: -0.07% (-0.11 to -0.04) and +0.02% (-0.00 to +0.04); 0.5%: +0.33% (+0.12 to +0.51) and +0.57% (+0.37 to +0.75); 1%: +0.78% (+0.49 to +1.04) and +1.08% (+0.79 to +1.34) (2019-2020 and 2021-2022), 19/19 copies from 0.5% up. Like the original plants, the 2019-2020 finds run a little under the planted size.
  - *Planted fakes beside the base* (`proof/beside_fakes.txt`; 200 random columns): the **low bar passes 30 of 200 (15%)**, as before (31 of 200 beside nothing). The **98% gate** (interval above 0 and all 19 copies): **0 of 200 on 2019-2020, 1 of 200 on 2021-2022** (2 of 200 had the 98% interval above 0 alone), and **0 of 200 passed the low bar and then the gate**. A 98% interval should pass about 1 in 100 by luck on one side; 1 of 200 is what that predicts. These fakes move forecasts very little (see section 4's caution).

## 6. The winners' base (2021-2022 read, 2026-12-22)

`winners_base.py`: the plain pie's two columns once (`t_pie`, `c_pie`), the carry split in its simplest form (`c_act`: his last-8 carry share with an empty value as 0, times his chance of a snap with an empty value as 0.5, divided by the team-game's sum, times the team's forecast carries), `t_pos` (pie_posmix), `c_gl` (pie_goalline), `t_sharp` (pie_sharp), `t_ps` / `c_ps` (per_snap), `t_rank` (rank_share). 9 columns, frozen: no constant was tuned to a score, and each version below was scored once (`base_report.py`; the logs hold every line, `--by funnel-misses`).

Gain over the shipped forecast, 90% interval from resampled weeks:

| | Targets | Carries | Both |
|---|---|---|---|
| **2019-2020** | +0.79% | +4.76% | **+3.60% (+2.70 to +4.54)** |
| **2021-2022** | +0.76% | +4.54% | **+3.47% (+2.43 to +4.56)** |
| the plain pie alone, 2019-2020 / 2021-2022 | -0.07% / +0.01% | +0.72% / +1.42% | +0.34% / +0.85% |
| `c_act` beside the plain pie only (the simple split), 2019-2020 / 2021-2022 | | | +3.06% / +2.86% |

All 19 copies are beaten on both pairs of seasons. What each winner adds beside the other five and the plain pie (its columns scored beside a base holding everything else: the same computation as `--beside`), both targets together, 90% interval, copies beaten of 19; and what the base loses when it is left out:

| Winner | Adds, 2019-2020 | Adds, 2021-2022 | Base without it, 2019-2020 / 2021-2022 (full: +3.60 / +3.47) |
|---|---|---|---|
| carry split (`c_act`) | **+2.43% (+1.70 to +3.21)**, 19 | **+1.67% (+0.94 to +2.41)**, 19 | +1.19% / +1.83% |
| pie_posmix (`t_pos`) | **+0.36% (+0.16 to +0.56)**, 19 | **+0.30% (+0.11 to +0.48)**, 19 | +3.25% / +3.18% |
| pie_goalline (`c_gl`) | +0.07% (+0.00 to +0.14), 17 | +0.05% (-0.03 to +0.12), 19 | +3.53% / +3.42% |
| pie_sharp (`t_sharp`) | +0.07% (-0.04 to +0.18), 19 | +0.11% (-0.01 to +0.23), 19 | +3.53% / +3.37% |
| per_snap (`t_ps`, `c_ps`) | **-0.06% (-0.28 to +0.16), 4** | +0.09% (-0.06 to +0.24), 19 | +3.65% / +3.38% |
| rank_share (`t_rank`) | **-0.02% (-0.06 to +0.02), 2** | **-0.04% (-0.07 to -0.01), 0** | +3.62% / +3.51% |

**Two winners add nothing beside the others:** `rank_share` (negative on both pairs, beats 2 and 0 copies) and `per_snap` (negative and 4 of 19 copies on 2019-2020, an interval across zero on 2021-2022; the base is slightly better without it on 2019-2020). `pie_goalline` and `pie_sharp` add 0.05 to 0.11 points with intervals touching zero: marginal, not nothing. The carry split carries the base (about three quarters of what the base adds to the plain pie), and `pie_posmix` is the only other winner whose interval clears zero on both pairs. They are all still in the file; dropping any is the strategy chat's call. The base's own error is what round two's tries are scored against, so the base has to be rerun on any data it is scored on (the cache does that on first use).

---

## How it works

For each scored season s and each position, a least-squares line per target is fit on games played in 2016..s-1. The baseline's inputs are `[raw product, no-history flag]`, the shipped form; a try's are those plus its columns, or `[its forecast, no-history flag]`. Same rows, same seasons, so a gain is never just a refit. The try runs in a fresh process; then again at three cut weeks (one in the training seasons, one in each scored season, picked from the file's hash), each time on a copy with that week's results and every later week removed, and every forecast up to the cut must match to 1e-6.

Files: `score.py` (the command), `core.py` (rules, check, scores, log), `worker.py` (runs a try), `build_data.py` (the frozen files), `prove.py` and `measure.py` (the proofs, output in [`proof/`](proof)), `winners_base.py`, `base_report.py`, `prove_beside.py` and `misses.py` (round two: see sections 5-6 and [`MISSES.md`](MISSES.md)), `tests/` (look-ahead, log and `--beside` tests on made-up data: `python -m pytest projects/retro/funnel/tests` from `pcf/`).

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
