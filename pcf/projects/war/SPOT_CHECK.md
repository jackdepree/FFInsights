# Spot-check: how the board sizes linemen and defenders (the CEO's pick, 2026-12-14)

The CEO: "Can you please spot check the linemen and defenders size? ... we should size them first". The script ([`explore/spot_check_sizing.py`](explore/spot_check_sizing.py)) rebuilds the build's own ratings, lineup weights and unit-games (2017-2024, the 2025 vault sealed), with the build's code.

## The question

On the 2024 board, wins spread (sd) 2.03 for quarterbacks and 0.04-0.12 for linemen and defenders. Maxx Crosby reads -0.03 wins. Two things could cause this:
- **the scales differ by group**: one reader (EPA a touch for QB, RB, WR, TE) credits a player with the whole play's value, the other (the ridge plus-minus for OL, DL, LB, DB) is heavily shrunk;
- **the plus-minus can't rank pass rushers**.

The check tested both.

## 1. The scale: what one unit of each group's rating is worth in the next game

For each group, I measured how much a unit's next-game EPA a play moves per unit of that group's lineup-weighted rating from last season. A multiplier of 1 means the board's scale is right for that group. Fit on 4,222 unit-games per side; 90% intervals come from resampling games.

| Group | Multiplier | 90% | Rating repeats, next season (r) |
|---|---|---|---|
| QB | **0.25** | 0.19 to 0.33 | +0.39 |
| RB | 0.31 | 0.15 to 0.47 | +0.28 |
| WR | **0.06** | -0.03 to +0.17 | +0.15 |
| TE | 0.58 | 0.35 to 0.81 | +0.19 |
| OL | **1.45** | 0.96 to 1.90 | +0.31 |
| DL | 1.68 (0.85 beside hits) | 0.51 to 3.17 | +0.15 |
| LB | 1.45 (1.61 beside hits) | 0.56 to 2.29 | +0.77* |
| DB | 0.81 (0.68 beside hits) | 0.09 to 1.45 | +0.77* |
| Rushers' hits and sacks (I820) | 0.65 | 0.44 to 0.88 | (split-half +0.48) |

\*LB and DB are rated on three seasons pooled, so their repeat is inflated by overlap.

**The board is not too small for linemen and defenders; it is too big for skill players.** A quarterback's EPA a touch carries his line's and receivers' work, so only about a quarter of it shows up again next game. A receiver's EPA a target barely repeats at all. The line and defense plus-minus is shrunk, but roughly to the right size (multipliers 0.7 to 1.7). Beside the base forecast (last value, season to date, VOE), the multipliers barely move: QB 0.16, OL 1.55, LB 1.28, DB 0.81.

## 2. The ranking: pass rushers live in the hits column

Rescaling alone doesn't fix Crosby (-0.05 wins) or Brian Burns (-0.15). The plus-minus barely sees individual rushers (DL repeat r +0.15). Their value is in I820's hits and sacks, which the shipped forecast uses but **the board leaves out**. With the hits column folded in at its own multiplier (0.65 EPA a play per hit a pass snap, about 35.9 points a win):

| 2024 | Board now | Sized, with hits | VOE |
|---|---|---|---|
| T.J. Watt | 0.25 | **0.92** | 0.65 |
| Myles Garrett | 0.05 | **0.58** | 0.64 |
| Nick Bosa | 0.09 | 0.53 | 0.44 |
| Maxx Crosby | -0.03 | 0.26 | 0.48 |
| Brian Burns | -0.10 | 0.15 | 0.60 |
| Penei Sewell | 0.34 | 0.49 | (no VOE for OL) |
| Lamar Jackson | 6.67 | 1.67 | 4.20 |
| Ja'Marr Chase | 1.37 | **0.08** | 1.96 |

| Spread of wins (sd), 2024 | QB | LB | TE | RB | OL | DL | DB | WR |
|---|---|---|---|---|---|---|---|---|
| Board now | 2.03 | 0.07 | 0.36 | 0.61 | 0.12 | 0.04 | 0.09 | 0.51 |
| Sized, with hits | 0.51 | 0.21 | 0.21 | 0.19 | 0.18 | 0.16 | 0.06 | 0.03 |
| VOE | 1.50 | 0.15 | 0.36 | 0.45 | 0.00 | 0.14 | 0.12 | 0.58 |

The sized defenders agree with VOE far more: r 0.86 for DL (now 0.32), 0.79 for LB (now 0.31). The top of each list reads like football: DL Zach Allen, Hendrickson, Garrett, Bosa; LB Watt, Bonitto, Greenard.

## Verdict

**The board's flag was right, and its cause was half wrong.** The build blamed shrinkage on the line and defense. The bigger problem is that the two readers aren't on one scale: the touch reader overstates skill players about four times, and the board leaves out the rushers' hits. Sizing every group by what its rating is worth in the next game, plus the hits for DL and LB, puts all positions on one scale and makes the defenders readable.

**What still looks wrong after sizing:**
- **Receivers nearly vanish** (Chase 0.08 wins). Sizing by the next game rewards what repeats, and EPA a target barely does. It's the right number for "what he's worth going forward", and the wrong one for "what he did". The board probably needs both columns: a forward value (sized) and a season value (credit as it happened, split fairly between passer and receiver).
- **The offensive line is led by one team.** Baltimore holds four of the top six (Faalele, Stanley, Linderbaum, Mekari). That looks like the team's run game leaking into each lineman's plus-minus.
- **DL's multiplier is wide** (-0.47 to +2.06 beside hits), so it should be shrunk toward 1.
- **The multipliers here were fit on all seasons pooled.** A shipped version must fit them on earlier seasons only.

## The CEO's call and what it changes

- **The CEO: size them first.** I831 (one scale for every position) moves from night batch N22 into this build, to run now, with this spot-check's method: group multipliers fit on earlier seasons and shrunk toward 1, plus the rushers' hits for DL and LB. Its pass rule stays as written (the missed-games slope).
- **Odds for the extra checks, written before the build runs them** (Claude, 2026-12-14):
  - the 2023 board's DL and LB rows agree with VOE at r 0.6 or more: 70%;
  - no group's sized spread is more than twice VOE's for that group, except OL, which VOE doesn't rate: 55%;
  - the weekly gate is unchanged, because the board's sizing doesn't touch the shipped forecast: 95%.
