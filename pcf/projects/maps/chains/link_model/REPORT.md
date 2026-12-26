# The link grid (I1219): steps 1 to 4

2026-12-25. Rules: [`../LINK_RULES.md`](../LINK_RULES.md). Definitions: [`METHOD.md`](METHOD.md). **Nothing is scored.** The final, half-new, CEO and check-era values are sealed; step 5 (the leak check) comes next, then step 6.

**A link:** what stat A this season says about stat B next season, once B this season is already known. It is a correlation from -1 to +1.

## The short version
- **Links are real and common.** 677 of 5,104 counted open links (13%) pass a 10% false discovery rate. 163 of them are above 0.2.
- **The chosen model is ridge, and on tune it is a tie with the smart simple rule.** Its gain is +0.00001 on an error of 0.00563. So I expect the grid to **fail** its test against the smart rule on the final links.
- **The simple rule is strong.** On tune it removes about 68% of the error that is not noise.
- **Trees and the network did better on tune (about 73% and 76%), but not clearly.** There are only 6 tune families, so the interval is wide. The ladder rule kept ridge.

## What was done
| Step | Commit |
|---|---|
| Method, 152 player stats, overlap marks, family split | `6d87f96b` |
| Model inputs, planted / talent / shuffled checks, leak tests | `257af735` |
| Links measured; open ones in `links_open.csv`, the rest in `sealed/` | `c111543b` |
| Tuned, ridge chosen, forecasts frozen in `forecasts.parquet` | `e19bed35` |

**Sealed rows** (`sealed/SHA256.txt` holds their hashes): final 1,097, half-new 6,386, CEO claims and near-copies 178, check era 8,816.

**Frozen forecasts:** 7,661 links by 104 forecasts (4 rivals, 4 models, 19 spelling-shuffled copies of each model, and ridge and the smart rule on 10% and 30% of the links, five draws each). Links that are not excluded: final 807, half-new 4,983, CEO claims 6.

**Did I see a sealed value?** No. I read only the key columns (position, A, B) of the final, half-new and CEO files once, to find the one link with no value (below). The check-era file was never read.

## Checks
| Check | Result |
|---|---|
| Planted links of 0, 0.05, 0.10, 0.20 on real players and sample sizes | **Pass.** Bias at most 0.013 at 60 pairs (where the spread is about 0.13), at most 0.0075 at larger samples. The standard errors match the real spread |
| Shuffled (A swapped within position and season) | **Pass, a little optimistic.** Mean link within 0.006 of zero. Share beyond 2 standard errors mostly 5 to 7% where 5% is expected (one DB draw 9.3%). So the 677 probably holds somewhat more than 10% false ones |
| Talent world (no direct link; A and B both read one talent) | Measured what the hand formula says: **0.17 to 0.44 from talent alone** |
| Leaks (`pcf/tests/test_link_model_leaks.py`) | 9 passed |

**Read the talent line before the list below.** A link can be real and still be only a second look at the same talent: if B repeats weakly, any other reading of the same skill adds to it.

## The 20 largest real links
"Next year's B is higher (or lower) than this year's B suggests, when A was high." **Pairs** is the number of player season-pairs; the ones at 62 rest on the short charting years and are the shakiest.

| # | Pos | In plain words | Link | Pairs |
|---|---|---|---|---|
| 1 | LB | A linebacker targeted often in coverage gets **fewer sacks** next year | -0.43 | 617 |
| 2 | QB | A heavy play-action quarterback is **out of the pocket less** next year | -0.42 | 62 |
| 3 | DL | A lineman who pressures a lot makes his tackles **closer to the line** next year | -0.40 | 376 |
| 4 | TE | More receiving yards a game, more **third-down targets** next year | +0.39 | 683 |
| 5 | TE | Bigger share of team receiving yards, more **red-zone targets** next year | +0.39 | 696 |
| 6 | TE | More receiving yards a game, more red-zone targets | +0.39 | 669 |
| 7 | RB | More receiving yards a game, more red-zone targets | +0.39 | 806 |
| 8 | QB | Out of the pocket a lot, **scrambles more** next year | +0.38 | 62 |
| 9 | WR | More receiving yards a game, more red-zone targets | +0.38 | 1,145 |
| 10 | TE | Bigger receiving-yards share, more third-down targets | +0.38 | 716 |
| 11 | QB | More shotgun, out of the pocket more next year | +0.37 | 62 |
| 12 | WR | Bigger receiving-yards share, more red-zone targets | +0.37 | 1,194 |
| 13 | RB | Bigger receiving-yards share, more red-zone targets | +0.37 | 843 |
| 14 | LB | A linebacker who pressures a lot tackles closer to the line next year | -0.37 | 485 |
| 15 | WR | More yards a catch, more yards a punt return next year | +0.37 | 62 |
| 16 | QB | Throws it away often, **hurried more** next year | +0.37 | 62 |
| 17 | LB | Targeted often in coverage, tackles **farther downfield** next year | +0.34 | 485 |
| 18 | TE | More third-down targets, **more touchdowns** next year | +0.34 | 640 |
| 19 | TE | More yards per route run, more third-down targets | +0.34 | 519 |
| 20 | DL | Pressures a lot, more of his tackles are solo next year | +0.33 | 376 |

Two stories cover most of the list:
- **Receivers: yards now, trusted spots later.** Yards this year say who gets the third-down and red-zone targets next year, beyond who got them this year (4 to 7, 9, 10, 12, 13, 19).
- **Defenders: the job shows before the numbers do.** "DL" and "LB" mix rushers with others, so how a player is used says what he will produce next year (1, 3, 14, 17, 20). This is likely role, not one skill causing another.

The full list is [`real_counted.csv`](real_counted.csv).

**By position** (counted open links, real ones): DB 129 of 330, DL 81 of 190, LB 88 of 256, RB 192 of 1,689, WR 97 of 753, QB 69 of 1,436, TE 21 of 450, OL none open.

**Excluded pairs, shown apart** (same family, or one stat's events inside the other's): 801 of 3,209 are real. Their largest are what you would expect, such as a quarterback's carries and his red-zone carry share next year (+0.42). They are in [`real_excluded.csv`](real_excluded.csv).

## Tuning (on tune links; lower error is better)
2,330 train links, 2,774 tune links. The best any forecast could score, given the noise in the values, is **0.00336**.

| Model | Error | Gain over the smart rule (95% interval) | Same model, spellings shuffled | Chosen |
|---|---|---|---|---|
| no link | 0.01040 | -0.00477 (-0.00820 to -0.00100) | | |
| position average | 0.01053 | -0.00490 (-0.00975 to -0.00081) | | |
| smart rule, plainest | 0.00587 | -0.00024 (-0.00051 to +0.00008) | | |
| **smart rule** (the rival) | 0.00563 | 0 | | |
| **ridge** | 0.00562 | +0.00001 (-0.00016 to +0.00023) | -0.00002 | **yes** |
| low-rank | 0.00560 | +0.00003 (-0.00027 to +0.00045) | -0.00006 | |
| trees | 0.00524 | +0.00039 (-0.00050 to +0.00168) | +0.00013 | |
| network | 0.00505 | +0.00058 (-0.00066 to +0.00212) | -0.00073 | |

"Spellings shuffled" is the gain over the smart rule when each stat gets another stat's spelling (average of 5).

**Error by share of training links** (tune; five draws for 10% and 30%):

| Share | Smart rule | Ridge | Low-rank | Trees | Network |
|---|---|---|---|---|---|
| 10% | 0.00609 | 0.00608 | 0.00608 | 0.00676 | 0.00747 |
| 30% | 0.00580 | 0.00582 | 0.00582 | 0.00606 | 0.00656 |
| 100% | 0.00563 | 0.00562 | 0.00560 | 0.00524 | 0.00505 |

The simple rule barely gains from more links. Trees and the network are still improving at 100%.

## What surprised me
- **Ridge picked the heaviest penalty tried (1,000).** In a straight-line model the spellings add nothing, so ridge is nearly the smart rule. I did not widen the grid after seeing this: more penalty only brings it closer to the rule.
- **The network's shuffled copies do worse than the smart rule while the real one does better.** That hints the spellings carry something non-linear. It is a tune-set reading with a wide interval, not a result. The network is frozen, so the final links give a reading, but only ridge counts.
- **One measurable link has no value:** DL, penalty yards per penalty to special-teams tackles per game (132 pairs). It is most likely the rule that a link needs a number in 150 of the 200 draws.

## Choices I made where the rules left room
All were written in `METHOD.md` before the links were measured, and nothing in it has changed since.
- **152 stats, not 222:** the rest belong to teams, kickers or punters.
- **Excluded pairs are also left out of training and tuning,** not only out of scoring.
- **The overlap rule is generous** (for example, inside-run rate and yards per carry), which shrinks the scored set.
- **The smart rival is the best of four versions on tune.** It uses both kinds of repeat; the plainest version is also frozen.
- **The CEO's three claims needed their own stats** (the grid has no "other tackles" or "catches per pass play"). Six links, measured the grid's way, all of a player's games, with the hunches' floors. They are not a verdict on the hunches.
- **The final set is small** (854 planned, 807 measured and counted), with only 28 planned each for DL, LB and DB. OL has 12, all half-new.

## The case against
- Players with two seasons are the ones who kept their jobs, so links describe survivors.
- Many large links are role or usage, and several are near-repeats of each other (yards a game and yards share). The 677 is far fewer separate facts.
- A link is not a cause.

## Next
The strategy chat's leak check (step 5 of the rules), then one opening of the final links (step 6). Run `link_real.py` to remake the real-link list; it reads only the open file.
