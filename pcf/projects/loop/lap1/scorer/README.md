# Lap 1's scorer: beating the closing line on player props

The card: [`../CARD.md`](../CARD.md). Every column, with when it is known: [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md). Read sections 1-3 and you can work. **Don't edit anything in this folder** (the scorer's hash is in every log line). A try scores in 2-5 seconds.

## 1. Write a try

One Python file anywhere (say `tries/<session>_<name>.py`) with a one-line docstring saying the idea and one function:

```python
"""His last-three-games yards against the line, as a share of the line."""
import polars as pl
c = pl.col

def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    r3 = (pl.when(c("stat") == "passing_yards").then(c("passing_yards_r3"))
          .when(c("stat") == "rushing_yards").then(c("rushing_yards_r3"))
          .when(c("stat") == "receiving_yards").then(c("receiving_yards_r3"))
          .otherwise(c("receptions_r3")))
    return now.select("gsis_id", "game_id", "stat", gap_r3=(r3 - c("close")) / c("close").clip(1))
```

- Called **once per week** (`gw` = season*100 + week), in order. `now` = that week's real lines with what is known before kickoff (open, close, spread, total, his and his team's history, injuries, the shipped forecast). `past` = every QB/RB/WR/TE player-game of earlier weeks back to 2016, results included, and the line each had. You never see the week you forecast. Columns: [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).
- **Return** `gsis_id`, `game_id`, `stat` and either **extra columns** (up to 30, any names; a missing value counts as 0) or **`p_over`**, a whole chance of going over (it enters as one column: its departure from the opponent in log-odds). Mix is fine.
- **Rules** (a try that breaks one is rejected and logged): imports only `polars numpy scipy sklearn math statistics itertools functools collections dataclasses`; no files, `os`, `getattr`, dunder names; under 30 kB; the same answer every run (seed every random step); fit models once a season in a module-level dict, not every week.
- The **opponent** is the line itself plus each stat's usual over rate from earlier weeks (shrunk toward 50% with 200 pseudo-lines). Your columns are added to it on the log-odds scale, standardised on earlier weeks, with weights fit on **earlier weeks only** by ridge-penalised logistic regression (penalty 300 pseudo-lines per column). Why this form: one season of lines is thin, so few weights and heavy shrinkage; ridge strengths from 10 to 300 were compared on plants, and 300 lost nothing and passed fewest noise columns. A column the opponent already holds gets weight near 0; build what the line lacks.
- Three plumbing examples (not ideas to copy) in [`examples/`](examples).

## 2. Score it

```bash
PY=/c/Users/jacka/Documents/GitHub/FFInsights/pcf/.venv/Scripts/python.exe
$PY score.py --list                                   # what everyone tried: read first, don't repeat
$PY score.py tries/mine.py --stage search --by <session>
$PY score.py tries/mine.py --stage gate   --by <session>   # at most five tries, per the card
```

`search` = 2024, walked week by week (weights start empty, so a signal is found from about week 5). `gate` = 2025 weeks 1-13, with 2024's lines as earlier weeks. `--stage exam` is refused (Opus's alone, 2026, once). Everything is logged, failures too, in `<data>/interim/loop_lap1/tries.jsonl`.

## 3. Read the result

- **Gain**: log loss of over-or-under (pushes and voids left out) against the opponent, as percent of the opponent's loss (+ is better), with a 90% interval from resampling **weeks**, and a second from resampling **games** (a player's yards and receptions move together; it prints which is wider and, when games are wider, read that one; which is wider varies by try). Expect small numbers: a planted 3-point edge on a quarter of lines is +0.02% on search and +0.09% on gate.
- **Win rate on the quarter it likes most**: the quarter of each week's lines furthest from 50%, betting the side it leans to, against 52.4%. **Read it beside "opponent's own quarter"**: the opponent alone already scores 51.5% (2024) and 53.0% (2025) there, because unders on receptions won (overs 47.3% and 45.6%). A try's 54% on this line may be that, not the try. The line "moves furthest from the opponent, betting the way it moved" isolates the try's own information (the plants below use it).
- **Shuffled copies beaten (of 19)**: the try's information moved to other lines of the same week, position, stat and line-size third, then the whole fit repeated. **Search bar**: gain above 0 and more than 15 of 19. **Gate** (the card, changed 2026-12-22): gain above 0 and all 19 copies beaten; the 90% interval is still printed, not part of the rule. Both rules are printed.
- Also by stat and by the side it leans to (over / under).

## 4. The numbers (proofs in [`proof/`](proof); 11 tests: `python -m pytest tests` here)

| | 2024 (search) | 2025 w1-13 (gate) |
|---|---|---|
| lines scored (real lines, pushes and voids out) | 5,645 | 5,563 |
| over rate: passing / receiving / receptions / rushing yards | 50.2 / 50.4 / 47.3 / 47.2% | 49.5 / 46.5 / 45.6 / 46.3% |
| over rate, all | 48.6% | 46.3% |
| lines per stat | 488 / 1,982 / 2,313 / 862 | 366 / 2,070 / 2,070 / 1,057 |

- **Plants** (`plants.txt`, 10 random plants per cell; a random quarter of lines gets a random side and its outcomes move so that side wins N points more): the quarter-lift win rate found is, search / gate, for planted 1: -0.1 / +0.8; 2: +0.8 / +2.4; 3: +1.4 / +3.4; 5: +3.6 / +5.1 points. **The gate finds the size; the search stage finds about 70% of it** (no earlier weeks to learn from; a signal needs about 5 weeks). Nothing planted: -0.01% and -0.00% gain, 9 and 12 of 19 copies beaten (about half, as it should be).
- **Fakes** (`fakes.txt`, 200 random columns, same column on both stages): the search bar passes **39 of 200 (20%)**, so with 40 tries expect about 8 lucky survivors; the gate (gain above 0, all 19 copies) passes 4 of 200 (2%; with the interval above 0 as well: 1); **0 of 200 pass search and then gate.** The luckiest five on 2024 (+0.03 to +0.04%, 19 of 19 copies) were all negative on 2025.
- **Power** (`power.txt`, 30 random plants per size): the smallest planted edge seen 80% of the time is **about 3.5 points of win rate on the flagged quarter for the search bar and 5.0 for the gate** (gate: 4 points 57%, 3 points 40%). In log loss that is about +0.19% (1.3 milli-nats a line) at the gate's 5 points. Gains of 0.05% or less cannot clear the gate.
- **Can the gate see an edge worth betting?** A true 54-55% on the quarter you like most is about 4-5 points over 50%: **barely.** The gate sees 5 points four times in five and 4 points about half the time. 2025's lines end at week 13 (no later weeks exist), so more weeks can't be added. **Adopted 2026-12-22 (the card): the gate = gain above 0 and all 19 copies beaten, no interval** (`gate_rules.txt`: power 85% at 4 points, 93% at 5, 60% at 3; 4 random columns of 200 and 8% of zero-edge plants pass). The interval is left to the exam's 95% on 2026.
- **Cheats** (`cheats.txt`): a try reading its own week's results and one reading next week's are refused by the file rules, and with those switched off the look-ahead check catches both on both stages.
- **No look-ahead in the data** (`audit.txt`): with every result from week 202410 (search) and 202509 (gate) on made different, no column of any line up to and including that week moved; later weeks' columns do move (the control).

## 5. What to know

- **The data rule** (see the dictionary): a line is the (open, close) pair listed **more than once** for a player-game. "Exactly twice" loses 2025 receptions (listed three times). Dropped: player-games with no repeated pair (ladder only; 2024 receiving yards 31%) or several; no result-free rule recovers them. A player who played and had 0 catches counts as an under; one who didn't play is dropped (22 lines in 2024, 3 in 2025).
- **Shipped columns** (`shipped_targets` and the rest) exist for 2024 RB/WR/TE only: the shipped histories end in 2024, so on the gate stage they are empty and a try built on them has nothing to learn from in 2025 except its own 2025 weeks. Build from the r8/r3 history columns if the same try must run on both stages.
- **`close` has no time stamp before kickoff** (ESPN's last update is a median 6.6 hours after kickoff in 2024). We believe it is the closing line; we cannot show it. The 2026 exam's lines are our own timed ones.
- **Over rates:** 2025 receiving yards (46.5%), receptions (45.6%) and rushing (46.3%) sit under the expected 47-50%. A season's over rate has a standard error of about 1 point (weekly sd 3.5 points over 13 weeks), so this is 1 to 1.5 standard errors low, not a data fault we could find; the opponent learns it as the weeks pass. 2024's are all in range.

Files: `score.py` (the command), `core.py` (rules, walk, look-ahead check, model, scores, copies, log), `worker.py` (runs a try), `build_data.py`, `prove.py` (`plants`, `power`, `fakes`, `cheats`, `audit`, `rules`), `tests/`.


## Who is out (added 2026-12-22)

`now` also carries who is missing: teammates and opposing defenders listed Out/Doubtful (the injury report as of kickoff minus one day), the expected starting QB (the holder of the passing-yards line, so known at the close, not earlier; else a fallback), and whether he is a change. Built in `context.py`; all columns are in `DATA_DICTIONARY.md` ("Who is out"). No result of the week is used. Rebuilt and re-audited: no column moved when the week's results are scrambled; tests (12), fakes and gate rules rerun with identical numbers (plants/power not rerun: their code is unchanged).
