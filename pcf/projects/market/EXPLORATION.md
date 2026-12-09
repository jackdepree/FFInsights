# Exploration: Market expert (`market`)

> First look, 2026-12-08. Pass rules and odds: [`BRIEF.md`](BRIEF.md) ("CEO hunches", "Methods"), written before the run (commit 6e368dc). Script: `explore/first_look.py` (reuses D9's frames and team-strength's harness); output: `explore/first_look.txt`. Seasons ≤2024; the 2025 vault stayed sealed. The backlog look: I150 is the exploratory part, I241 is H202's QB side bet, and I211 is scored after 2026.

## In short

- **All four hunches failed as registered** (closed by the CEO, 2026-12-08), and so did my plain twin (I679). The closing line takes popularity, last week's result and turnovers about right. The market is the strong expert we expected.
- **The line already discounts turnovers.** With the result held fixed, a team's next spread drops 0.43 points per turnover it won last game, and the result then lands where the line says (+0.03 a turnover, a tie). That's why H201 failed: the market does what the hunch hoped someone would do.
- **Two leads, both thin:**
  - **VOE's lineup news** (H202) leans the CEO's way in 2019-2024: +0.38 points per sd beyond the spread (+0.02 to +0.70), and +0.38 beyond Elo. It flips in 2016-2018, as F636 found.
  - **The line under-moves** (the exploratory event study, 443 games in 2023-2024): the result keeps going the way the line moved, +0.52 points per point of movement (+0.01 to +0.95). That's finance's drift after news. ESPN BET's move also follows our lineup news (r +0.32).
- **Go, narrowly** (signal isn't zero). The expert's work shifts to the line's move and lineup news, which need our own timed lines from 2026 to confirm.

## What we expected, and what went against it

The frame was the favourite-longshot bias run backwards: a deep market, most leans under the vig, and QB lineup news the one head start.

**What matched it:**
- every lean on the margin beyond the spread came in within ±0.9 points;
- every cover rate came in at 48-51%;
- turnovers and last week's result are priced right.

**What went against it:**
- **The QB side bet ran the wrong way** (−0.56 a sd, a tie). I241's head start didn't show on the injury report's QB absences.
- **Popular teams lean to beating the line, not missing it.** With Elo's edge held fixed (2016-2024), they beat the spread by +0.84 points (+0.13 to +1.57). The stand-in (prime-time games the season before) picks teams the league expects to be good, and those teams may be better than the ratings say. So it reads as a stand-in effect, not the public's money. Without Elo, over 2000-2024, it's +0.19, a tie.
- **The line's own move carries a lead** I didn't price: drift after the move.

## The noise ceiling

- The margin beyond the closing spread has an sd of **13.2 points**, and its mean is exactly 0.
- **A team's split-half repeat within a season is −0.015:** beating the spread doesn't repeat at all.
- **Elo is worse than the close:** squared error 169 against 162, and the two correlate +0.89.

There is no room a team trait can claim. Any lean has to come from news or timing.

## The hunches

| # | Hunch | CEO | Claude | Result | Verdict (closed by the CEO, 2026-12-08) |
|---|---|---|---|---|---|
| H199 | Popular teams get lines shaded toward them | 30% | 25% | Popular against unpopular, 2000-2024: **+0.19 points** (−0.26 to +0.64), covers 49.4%. With Elo's edge fixed, 2016-2024: **+0.84** (+0.13 to +1.57), the other way. Beyond Elo: +0.47 (−0.30 to +1.18) | **Failed.** If anything the other way, likely the stand-in |
| H200 | After a blowout, the next line leans on recency; Elo overrates a turnover-built win | 25% | 25% | After a 14+ point miss: slope **−0.007** a point (−0.021 to +0.009); swing back +0.09 points. Beyond Elo: −0.025 (−0.054 to +0.002). After a big cover, winning the turnovers by 2+ changes nothing (−0.12 beyond Elo, against +0.21) | **Failed** |
| H201 | The line overweights a recent game's turnovers | 60% | 35% | **+0.033 points a turnover** (−0.094 to +0.164), last result fixed; +3 or better covers 48.4%. The line moves **−0.43 a turnover** (−0.50 to −0.36): it discounts them already | **Failed.** The market discounts turnovers by about the right amount |
| H202 | VOE sees lineup news the market misprices | 20% | 25% | **+0.24 points a sd** (−0.06 to +0.55), 2016-2024. 2019-2024: +0.38 (+0.02 to +0.70); 2016-2018: −0.49. Beyond Elo: +0.38 (+0.06 to +0.69). QB: −0.56 (tie). Defenders returning: −0.45 (tie) | **Failed as registered, a lean:** real in 2019-2024, flips before |

**Claude's plain twin I679** (does the line overreact to the last game at all?): −0.007 a point (−0.022 to +0.008). **Killed.**

## The exploratory event study (2023-2024, ESPN BET's open and close)

| | Result |
|---|---|
| Games matched with both | 443 |
| How often the spread moved | 77% of games; 1.2 points on average |
| Does the move follow our lineup news? | r +0.32 with VOE's lineup edge |
| **Drift:** the margin beyond the close per point of movement | **+0.52** (+0.01 to +0.95) |
| Totals' drift per point of movement | +0.41 (−0.26 to +1.14) |

Read plainly: when the spread moved a point toward a team, the result beat the close by about half a point more in that direction. **The market under-reacts to its own news, the way prices drift after earnings.**

The caveats: 443 games, one book, one season and a half, and an interval that barely clears 0. It's discovery only. It also bears on I150 (the move as a target): the move is partly our lineup news, and the part the close leaves unpriced may be the edge.

## The case against

1. **Elo's history starts in 2016,** so every "Elo held fixed" test covers nine seasons, not twenty-six.
2. **The popularity stand-in is weak.** Prime-time games are a forecast of being good. A better stand-in (jersey sales, TV ratings) isn't free.
3. **VOE's lineup value has the wrong sign against the margin in 2016-2018** (−3.9 points a unit). The "worth 1.5+ points" bucket held only 10 games, so it says nothing. F587 and F631 found the same oddity. The lean in 2019-2024 may be VOE's quirk, not the market's.
4. **The drift is one book's open and close, with no times.** The move may include news that broke after the close was taken. It needs our own timed lines (2026), which are sealed for now.
5. **Five tests, one clear interval:** the drift's. With this many tries, one would clear 0 by chance about a quarter of the time.

## Go / no-go

**Go, narrowly.** The hunches didn't find a lean, but two leads point the same way: the close under-prices lineup news and its own movement.

What a brief would aim at:
- **the open-to-close move as an input and a target** (I150);
- **VOE's lineup edge beside it;**
- **scoring on our collected 2026 lines** (FanDuel, timed), which the live ledger already records.

**What's not worth building:** popularity, recency and turnover adjustments. The market prices them.
