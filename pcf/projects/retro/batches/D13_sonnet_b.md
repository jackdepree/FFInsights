# Night batch D13, Sonnet part B: I945, I946, I947, I948

**Run 2026-12-18 to 12-21** in a session started by the build chat (the CEO asked for N24 and D13). Odds, pass rules and design calls were
committed first ([`D13_sonnet_b_bets.md`](D13_sonnet_b_bets.md), commit 1c762d1); the dreams' own tests are in
[`../dreams13/sonnet.md`](../dreams13/sonnet.md). The sister session ran I940-I944. Every script starts with `seal()` (decision 0079) and stops
at 2024 at the read; the main checkout's `pcf/data` was read only. No package code changed. No MLflow runs (discovery). A PC restart came
after the four scripts had run and before the write-up: all four outputs were checked complete and are **reused**, except I946, which was
**rerun** to add one planted check (every earlier line came back the same). Code, output and gains per season sit beside this file
(`d13_sonnet_b_i94*.py`, `.txt`, `_seasons.csv`).

## In short

- **0 of 4 pass their rules.**
- **I945, wider ranges after a wild week: no for team and rushing yards.** Passing ranges gain 0.9%, but shuffled misses do as well: what
  matters is that some players are always harder to forecast, not that their weeks come in streaks.
- **I946, the attack on "no clutch trait": F3 stands, but it was never able to say "zero".** The data allow anything from none to a spread of
  0.076 EPA a dropback between quarterbacks.
- **I947, the second meeting with a division rival: a small hint, half the size the rule asked.** The offense is 0.012 EPA a play worse.
- **I948, a weak kicker and fourth down: no.** There is a lean in 2019-2024 only, which a forecast trained on earlier seasons can't use.

## Verdicts against the odds

| Bet | Odds (written first) | Result | Size bet (middle, 80%) | Size result |
|---|---|---|---|---|
| I945 team yards: range score +0.5% | 30% | **No** | +0.6% (-0.4 to +1.8) | 0.00%: inside |
| I945 passing reading (added) | 20% | **No** (fails the copies) | n/a | +0.88% |
| I945 rushing reading (added) | 20% | **No** | n/a | 0.00% |
| I946 slope SD 0.02+, interval above zero, above copies | 10% | **No** | +0.02% of passing error (-0.15 to +0.2) | not measurable |
| I947 second meeting 0.02 worse, both eras | 20% | **No** | -0.01 EPA a play (-0.04 to +0.02) | -0.0115: inside |
| I947 net of the placebo, both eras (added) | 12% | **No** (-0.025 then -0.014) | n/a | -0.0196 pooled |
| I948 log loss +0.3% | 15% | **No** | +0.2% (-0.2 to +0.8) | +0.075%: inside |

The four dreams' odds sum to 0.75 expected passes; 0 passed. Sizes landed in the 80% range in 3 of 3 that could be measured.

## I945: volatility clustering in ranges (killed)

The crude forecaster's saved walk-forward ranges, 2019-2024, tests 2020-2024. Range width is multiplied by 1 + b x (the unit's last 4
misses against the usual, minus 1), with b chosen on earlier seasons.

| Board | Range score gain (90%) | b | Best of 19 shuffled | Coverage |
|---|---|---|---|---|
| Team yards (3,198) | 0.00% | 0 in every season | 0.00% | 76-82% |
| Passing, by player (3,413) | +0.88% (+0.35 to +1.41) | 0.25 in every season | +0.93% (mean +0.39%) | 76-84% |
| Rushing, by player (10,207) | 0.00% | 0 in every season | 0.00% | 80-82% |

- **Planted (W37):** residuals simulated with a 0.3 volatility carry-over read +0.29, and the pipeline gains 1.31% on them; with none planted it
  gains 0.00%. So team and rushing yards don't cluster (real carry-over +0.02 and +0.00).
- **Passing:** real beats the average shuffled copy by about 0.5% but not the best one, and another player's misses give nothing. Shuffling within
  a player keeps his usual miss size, so the copies' +0.39% is **the player's own level of noise**. That is new idea I983.
- **Differences from the bets file:** the interval resamples games, not seasons; players' boards are read by player.

## I946: F3 attacked (F3 stands)

172,880 QB dropbacks, 2016-2024; high leverage is each season's top quarter; 337 QB-seasons, 706 same-QB season pairs.

- **The spread between quarterbacks:** 0.046 EPA a dropback (90% 0.000 to 0.076), from how a QB's high-minus-ordinary gap agrees across his seasons.
  One season's gap has a noise of 0.206, so the trait, if real, would be about 5% of what a season shows.
- **Against the rule:** size yes (0.046 over 0.02); interval above zero **no**; above all 19 copies **no** (their best 0.050, mean 0.016);
  forecasting next season's gap, r +0.10 (-0.03 to +0.23), copies up to +0.15: **no**.
- **Both eras lean the same way** (0.055 in 2016-2019, 0.058 in 2020-2024), too noisy to count.
- **Planted (W37):** as first written the plant sat on top of the real number (0.067 read for 0.05). Added: in 10 worlds with the leverage flag
  shuffled, a planted 0.05 reads 0.054 and nothing planted 0.018. So 0.018 is what "nothing" looks like, and a spread near 0.05 is about the smallest
  this could ever show.
- **Not tested:** the yards-board clause (+0.02% is far under what that board can read; said before the run).

## I947: times through the order (fails; a hint)

9,854 team-games 2006-2024, 1,606 division pairs with both meetings. An offense's EPA a play against what both sides' earlier games expected.

| Reading (second minus first meeting, EPA a play) | 2006-2015 | 2016-2024 | All |
|---|---|---|---|
| Raw | -0.012 (-0.028 to +0.003) | -0.011 (-0.026 to +0.005) | **-0.0115** (-0.023 to -0.000) |
| Placebo: non-division games in those weeks | +0.013 | +0.003 | +0.008 |
| Net of the placebo | -0.025 (-0.048 to -0.004) | -0.014 (-0.037 to +0.009) | -0.020 (-0.036 to -0.004) |

- The raw pooled number is below all 19 label-swapped copies (lowest -0.009). Planted -0.05 reads -0.048.
- Controlling for the first game's margin doesn't move it (-0.0115). The margin itself matters far more: each standard deviation of first-game margin
  costs 0.10 EPA a play in the rematch, which is ordinary regression to the mean.
- The team yards board shows nothing (+2 yards at second meetings, -4 at first); it couldn't have read this size.
- **Differences from the bets file:** a first meeting needs 1 earlier game, not 3; the interval resamples division pairs, not team-seasons; Elo wasn't added.
- **A bug, caught before the recorded result:** the first run called a team's second division game of the season the "second meeting", whoever the opponent.

## I948: a weak kicker and fourth down (killed)

7,504 fourth downs on the opponent's 33-45 (a 50-62 yard kick). The kicker's rating is makes over the league curve on 40+ yard kicks, earlier games only.

| Test seasons | Log loss gain (90%) | Rating's coefficient (logit per +10 points of make) |
|---|---|---|
| 2019-2024 (2,480) | +0.08% (-0.07 to +0.21) | -0.45 |
| 2010-2018 (3,397) | -0.07% (-0.20 to +0.06) | -0.06 (fit 2006-2018) |

- Best of 19 copies +0.30%. 10 or 40 pseudo-attempts instead of 20 change nothing (+0.09%, +0.03%).
- **Planted (W37):** +5 points of go per -10 points of make reads +3.6 (inside 3 to 7), but gains only +0.33% of log loss; nothing planted reads -1.1.
  **A weak null:** effects under about 5 points can't be seen.
- **The recent lean:** in 2019-2024 a better kicker goes for it less, about 9 points of go chance per +10 points of make if the coefficient is read
  at the average rate. It was found after the run, in-sample, one era. That is new idea I984.

## Closed rows

The I945-I948 rows in `IDEAS.md` still say open; this session appends only. For the build chat:

| # | Result |
|---|---|
| I945 | **Killed** (F932, F933) |
| I946 | **Killed**; F3 stands (F934) |
| I947 | **Killed** by its rule; the hint is recorded (F935) |
| I948 | **Killed** (F936) |

**New:** I983 (range width from the player's own usual miss), I984 (the kicker in the go call, newest era). None graduates, so nothing
goes to `KNOWLEDGE.md`. **W22:** nothing shipped changes.

## The case against

- **I945 only tried one shape of clustering** (last 4 games, half-life 3, one multiplier). A longer memory would be measuring the player's level, which is I983.
- **I946's "high leverage" is my cut** (top quarter of pre-snap leverage), not the flag F3 used.
- **I947's placebo is rough:** "the non-division game nearest that week" can be a week or two off.
- **I948's kicker is the last man who kicked for the team**, so a fresh injury replacement is rated as the man he replaced until he tries a field goal.

## Technical calls (for the CEO to veto)

1. I945's range score is the mean of the pinball losses at the 10th and 90th percentiles.
2. I946's trait spread comes from agreement across a QB's seasons, not a fitted mixed model.
3. I948's base is a plain logistic situation model, not coaching-choices' rung.

**Tally for the by-model scoring (Sonnet, part B): n run 4, n paid 0.**
