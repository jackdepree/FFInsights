# Night batch D13: retro 13's Opus dreams (I901, I905, I907)

**Run 2026-12-18 to 2026-12-21** in a session started by the build chat (the CEO's night run of D13). The odds, pass rules and the I901 rewrite were committed first ([`D13_opus_bets.md`](D13_opus_bets.md), commit d45a019). A PC restart on Friday stopped the session partway: **I905's output was complete and is reused as it was**; I907 and I901 were run after the restart. Every script starts with `seal()` and reads 2024 and earlier; the 2025 vault stays closed. No package code changed, no MLflow runs (discovery). Code: [`d13_opus_common.py`](d13_opus_common.py), [`d13_opus_build.py`](d13_opus_build.py), [`d13_opus_i901.py`](d13_opus_i901.py), [`d13_opus_i905.py`](d13_opus_i905.py), [`d13_opus_i907.py`](d13_opus_i907.py); output beside each (`.txt`, `_seasons.csv`). Set `PCF_DATA_DIR` to the main checkout's `pcf/data` (read only) and `D13_CACHE` to a scratch folder.

## In short

- **0 of 3 pay.** Two are killed and one couldn't be tested.
- **I901, personnel follows the tight ends: couldn't be tested.** The offseason measure (the week-1 room's snaps from last year) barely predicts who plays as the second tight end this year (r +0.16; the bar set in advance was +0.30).
- **I905, fired coaches go for it: no.** Their go rate over expected rises by 0.4 points more than kept coaches' late in the season (90% -0.3 to +1.1), against the +4 the dream asked for.
- **I907, one law for how many seasons a coach trait needs: no.** It fits fourth-down going after one season, and badly overstates how far pass lean carries.

## Verdicts against the odds

| Bet | Odds (written first) | Result | Size bet (middle, 80%) | Size result |
|---|---|---|---|---|
| I901 main (rewritten) | 40% | **Void** (sanity check failed) | gap +0.04 (-0.03 to +0.12) | -0.008, not scored |
| I901 coach block's interval above zero | 20% | **Not scorable** (badly posed: a partial R² can't be negative) | | |
| I905 both parts | 12% | **No** | +2 points (-2 to +6) | +0.36: inside |
| I905 the rise alone | 30% | **No** | | |
| I907 3 of 4 traits within 0.10 | 60% | **No** (1 of 4) | mean gap 0.06 (0.02 to 0.15) | 0.156: just outside |

## I901: the tight-end room against a new coach (void)

256 team-season changes, 2017-2024. A new head coach in 56, a new offensive coordinator in 99. The 12-personnel rate averages 20.6% and moves with a standard deviation of 9.2 points a season.

- **Sanity check, failed:** the expected second tight end's share against his realized share, r **+0.16**; the change in one against the change in the other, +0.25. The bar was +0.30, so the pass rule can't be read. The join is right: one tight end's own snap share repeats at r +0.62. Rooms change too much for last year's snaps to say who plays second.
- **What the numbers show anyway** (not a verdict): beside last year's rate and the season, the tight-end block adds 0.001 of partial R² (19 shuffled copies reach 0.011) and the coach block 0.009 (copies reach 0.018). Neither beats noise. A new head coach reads -2.1 points of 12 rate.
- **Planted checks:** +5 points on changed staffs came back as +5.00, and +3 points per sd on a shuffled tight-end room as +3.00 net. The test could see an effect; the measure is what failed.
- **The circular link the rewrite removed:** the change in this season's realized second tight end share goes with the change in 12 rate at r +0.42.
- **A fix made after the first run:** Miami and Tampa Bay had no week 1 in 2017 (a hurricane), so their rooms read as empty. The script now uses each team's first game. Sanity was +0.16 before and after, and no verdict moved.
- **What was left out:** rookies count as zero, and so does a tight end who missed last season hurt. A measure that counts draft slot or contract money might pass the sanity check. I didn't open that as an idea: it would change no shipped output (W28).

## I905: coaches about to be fired (killed)

567 coach-seasons with 20+ go-or-kick fourth downs in both halves, 2006-2023; 116 ended with a different head coach the next season.

| Test | Result |
|---|---|
| Late rise, fired minus kept | **+0.36 points** (90% -0.33 to +1.05); fired +1.55, kept +1.19 |
| Adds to the firing logit (log loss gain) | -0.0009 (-0.0020 to +0.0001): nothing |
| 19 shuffled copies | -0.53 to +1.27; the real number is inside them |
| Planted +5 points | came back as +4.95 |
| Without 8 retirements and step-asides | +0.36 (-0.38 to +1.11) |

- Positive in 8 of 18 seasons.
- Everyone goes for it a bit more late (+1.3 points over the early weeks), fired or not.
- **The retirement list came from my memory** and one entry is wrong (Arians didn't coach Tampa Bay in 2018), so it matched 8 of 9. It is a side reading only.
- Coaches fired before week 10 are not in the test; the dream is about coaches who finish the season.

## I907: Spearman-Brown for coach traits (killed)

761 coach-seasons, 2002-2024. The law: take how well a trait agrees between odd and even weeks, and forecast how well k seasons predict the next k.

| Trait | Within-season reliability | Carry seen at 1 / 2 / 3 seasons pooled | Law's forecast | Within 0.10 at 1 and 2 |
|---|---|---|---|---|
| Pass rate over expected | 0.87 | 0.56 / 0.59 / 0.57 | 0.87 / 0.93 / 0.95 | **No** |
| Readability | 0.67 | 0.54 / 0.57 / 0.53 | 0.67 / 0.80 / 0.86 | **No** |
| Go rate over expected | 0.43 | 0.43 / 0.50 / 0.45 | 0.43 / 0.60 / 0.69 | Yes (0.00, 0.10) |
| Fourth-down decision value | 0.28 | 0.25 / 0.32 / 0.38 | 0.28 / 0.43 / 0.53 | No (0.03, 0.11) |

- **What it says:** pass lean is measured well inside a season and still moves between seasons, so pooling more seasons buys nothing (0.56, 0.59, 0.57). A coach's going on fourth down carries about as far in one season as its own noise allows; it is short of data more than it is drifting.
- 19 signal-free copies put both the forecast and the carry at about zero (means within 0.08).
- **The planted check missed its own bar.** A constant trait planted at 30% reliability should be forecast within 0.05; it was at one season for pass lean (0.014) and going (0.044), and not at two (0.070, 0.066). So the test can't settle gaps under about 0.1. Pass lean misses by 0.31 to 0.34 and readability by 0.13 to 0.23, so those two fail whatever the noise, and the rule needed 3 of 4. **Decision value's miss (0.11) is inside the noise** and isn't a finding either way.
- **The case against:** "the law" could be read another way, forecasting two seasons from the carry seen at one (added after seeing the results). Then pass lean reads 0.72 against 0.59 and readability 0.70 against 0.57, still both over 0.10, and going and decision value pass: 2 of 4, still short.
- Pooling windows need the same coach with the same team for 4 or 6 straight seasons, so the longer ones are survivors.
- **Where it goes:** F912, F913. `coaching-choices`' history forecast already learns its own shrink from the team's earlier seasons, so nothing shipped changes.

## Closed rows

| # | Result |
|---|---|
| I901 | Closed: couldn't be tested (the offseason tight-end measure fails its sanity check, r +0.16) |
| I905 | Killed (+0.36 points, not +4) |
| I907 | Killed (1 of 4 traits; the law overstates pass lean's carry by 0.3) |

No new ideas opened (I974-I976 unused). Findings F912-F915.

**By-model tally (Opus 5.5): 3 run, 0 paid** (2 killed, 1 couldn't be tested).
