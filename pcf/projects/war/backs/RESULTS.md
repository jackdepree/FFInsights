# WAR version 7: backs' catches in the player values

2026-12-26, decision [0140](../../../docs/decisions/0140-war-back-catches.md), I1523. Run `2793e2786d7645f1a76142f18ca3629c`. Built as tested in [`debate/credit/TESTS.md`](../../debate/credit/TESTS.md): every player's rate and forward value equals the test's variant to 3e-13.

## In plain words

- **Running backs now get half credit for their catches** in what each player is worth, and the passer keeps half on those throws. Receivers' and tight ends' catches are counted as before.
- **Christian McCaffrey goes from 5th to 3rd** among backs over 2021-2024, and is first in 2023.
- **The weekly forecast is unchanged.**
- **This isn't shown to forecast better.** It is a choice about who gets the credit.

## Checks

| Check | Result |
|---|---|
| Weekly forecast, all 7,420 unit-games | Every column equal to version 6 (largest difference 2e-15, rounding) |
| Offense roster change, 2021-2024 | 2.53% of last season's error removed to 3.02%: +0.49 points (-0.39 to +1.40). **Already known not to be visible:** a planted 0.3-point loss was found 23% of the time |
| Sizing multipliers (F1523) | None at exactly 1.0 in any season, 2017-2024; the smallest spread is 0.20 (fit through 2021) |
| Separate rebuild of QB and RB values, 1,868 player-seasons | Rate, season and forward points match to 1e-13 ([`rebuild.py`](rebuild.py)) |
| A target to a back | Passer half + back half on all 27,183 with a listed quarterback; on the other 66 the passer isn't a quarterback and, as before, has no passer share |
| Does a back's value repeat? | Rate a play r 0.26 to 0.28; forward value a play 0.24 to 0.24 |

## Worth knowing

- **Other positions move too,** because the multipliers are fitted together. Forward value: offensive line by about 0.1 points a player-season (up to 1.1), tight ends 0.1 (up to 1.5), receivers 0.05, defense 0.02. The 2024 board's season value moves for 27 linemen and 26 linebackers on defense by a little, through the hits multiplier.
- **Quarterbacks lose** about 1.7 forward points a season on average: they no longer get the other half of a throw to a back.
- **The 2017 quarterback multiplier is 0.00** (version 6: 0.01), so 2017's quarterback forward values are zero. Version 6's 2017 backs were at 0.00 and are now 0.13. That season is fit on itself alone.
- **The contract-as-prior test** (reported, not shipped) still picks the plain prior. Its 2020 reading turned from +2.1% to -6.0%.
- **The sizing test** reads as before: nearer 1 by raw holds (+0.46, was +0.54); net of fake dates still fails.
- **The saved history's 2017-2024 rows** went from 15,916 to 15,976: backs with targets and no runs now have a value.

## Who moves

Full output of [`report.py`](report.py):

```
## Weekly rows: 7420 in version 6, 7420 in 7, 7420 matched; same columns True
  every row, every column but the version and run ids: largest number difference 2.4e-15, null in one only 0

## History: 15916 rows in version 6, 15976 in 7, 60 in one only. Rows changed, by group:
- vol: RB 1103
- grade: QB 609, RB 1199
- rate: QB 607, RB 1199
- points: QB 607, RB 1199
- season_points: DL 2486, LB 1599, QB 607, RB 1199
- forward_points: DB 3482, DL 2599, LB 2717, OL 2579, QB 606, RB 1198, TE 952, WR 1743
- multiplier: DB 3491, DL 2599, LB 2720, OL 2587, QB 609, RB 1199, TE 960, WR 1751
- mean: QB 609, RB 1199
- voe_points: none

## How far other positions move (2021-2024, points a player-season: typical and largest change)
- season_points: DB 0.00 / 0.0 (value itself 1.7); DL 0.02 / 0.3 (value itself 5.2); LB 0.02 / 0.4 (value itself 4.5); OL 0.00 / 0.0 (value itself 2.1); QB 6.04 / 45.1 (value itself 44.3); RB 2.74 / 22.4 (value itself 8.7); TE 0.00 / 0.0 (value itself 6.7); WR 0.00 / 0.0 (value itself 10.6)
- forward_points: DB 0.01 / 0.1 (value itself 1.5); DL 0.02 / 0.3 (value itself 5.2); LB 0.02 / 0.4 (value itself 4.6); OL 0.10 / 1.1 (value itself 2.2); QB 1.67 / 12.1 (value itself 13.7); RB 1.51 / 11.2 (value itself 4.0); TE 0.11 / 1.5 (value itself 4.7); WR 0.05 / 0.9 (value itself 1.5)
2024 board, players whose war_season moves, v3 to v4: DL 27, LB 26, RB 64

## RB: top 15 by forward points summed 2021-2024, before (version 6) and after (7)
| # | Version 6 | points | Version 7 | points |
|---|---|---|---|---|
| 1 | Derrick Henry | 70 | Derrick Henry | 92 |
| 2 | Jonathan Taylor | 62 | James Conner | 74 |
| 3 | James Conner | 55 | Christian McCaffrey | 74 |
| 4 | Aaron Jones | 51 | Aaron Jones | 67 |
| 5 | Christian McCaffrey | 49 | Jonathan Taylor | 65 |
| 6 | Nick Chubb | 48 | Tony Pollard | 55 |
| 7 | Tony Pollard | 45 | Nick Chubb | 54 |
| 8 | Jahmyr Gibbs | 36 | James Cook | 51 |
| 9 | James Cook | 35 | Joe Mixon | 49 |
| 10 | David Montgomery | 34 | David Montgomery | 46 |
| 11 | Kyren Williams | 34 | Jahmyr Gibbs | 46 |
| 12 | Saquon Barkley | 33 | Saquon Barkley | 44 |
| 13 | Joe Mixon | 32 | A.J. Dillon | 42 |
| 14 | A.J. Dillon | 31 | Austin Ekeler | 41 |
| 15 | Kareem Hunt | 29 | Devon Achane | 40 |
forward value, in either top 32: up most Bucky Irving 35->26, Breece Hall 31->23, Josh Jacobs 30->22, Austin Ekeler 21->14, Brian Robinson 38->32; down most Miles Sanders 20->39, Chuba Hubbard 18->29, Rhamondre Stevenson 28->36, Kyren Williams 11->19, Khalil Herbert 27->35
season value, in either top 32: up most Austin Ekeler 27->17, Brian Robinson 36->28, Breece Hall 29->23, Jaylen Warren 35->30, Joe Mixon 14->10; down most Miles Sanders 26->44, Chuba Hubbard 13->25, J.K. Dobbins 23->32, Khalil Herbert 25->33, Rashaad Penny 32->35

## The named backs: forward points (rank among backs) and season points, version 6 -> 7
- **Christian McCaffrey**, 2021-2024 summed: forward 49 (5) -> 74 (3); season 107 (5) -> 149 (3)
  - 2021: forward 9.4 (24) -> 17.2 (11); season 14.5 -> 25.8
  - 2022: forward 13.4 (6) -> 24.6 (2); season 29.6 -> 51.9
  - 2023: forward 24.6 (2) -> 30.7 (1); season 57.8 -> 67.6
  - 2024: forward 1.7 (59) -> 1.4 (68); season 5.0 -> 3.3
- **Devon Achane**, 2021-2024 summed: forward 28 (16) -> 40 (15); season 70 (16) -> 92 (13)
  - 2023: forward 21.2 (4) -> 24.2 (3); season 49.7 -> 53.4
  - 2024: forward 7.1 (24) -> 15.7 (10); season 20.7 -> 38.4
- **Jonathan Taylor**, 2021-2024 summed: forward 62 (2) -> 65 (5); season 112 (3) -> 110 (6)
  - 2021: forward 49.8 (1) -> 51.7 (1); season 77.1 -> 77.5
  - 2022: forward -3.8 (144) -> -4.5 (158); season -8.4 -> -9.6
  - 2023: forward 7.2 (24) -> 9.2 (22); season 16.8 -> 20.2
  - 2024: forward 9.1 (14) -> 9.0 (26); season 26.7 -> 21.9

## QB: top 15 by forward points summed 2021-2024, before (version 6) and after (7)
| # | Version 6 | points | Version 7 | points |
|---|---|---|---|---|
| 1 | Patrick Mahomes | 235 | Patrick Mahomes | 213 |
| 2 | Josh Allen | 216 | Josh Allen | 196 |
| 3 | Jared Goff | 186 | Jared Goff | 171 |
| 4 | Tua Tagovailoa | 178 | Tua Tagovailoa | 166 |
| 5 | Joe Burrow | 178 | Dak Prescott | 164 |
| 6 | Dak Prescott | 171 | Joe Burrow | 161 |
| 7 | Justin Herbert | 163 | Justin Herbert | 156 |
| 8 | Matthew Stafford | 146 | Matthew Stafford | 148 |
| 9 | Lamar Jackson | 143 | Lamar Jackson | 130 |
| 10 | Brock Purdy | 134 | Jalen Hurts | 124 |
| 11 | Jalen Hurts | 127 | Brock Purdy | 122 |
| 12 | Kirk Cousins | 127 | Derek Carr | 118 |
| 13 | Derek Carr | 126 | Kirk Cousins | 117 |
| 14 | Tom Brady | 119 | Tom Brady | 116 |
| 15 | Baker Mayfield | 111 | Aaron Rodgers | 93 |
forward value, in either top 32: up most Matt Ryan 31->28, Derek Carr 13->12, Jalen Hurts 11->10, Dak Prescott 6->5, Geno Smith 17->16; down most Daniel Jones 32->37, Sam Darnold 28->31, Baker Mayfield 15->17, Kyler Murray 18->19, Kirk Cousins 12->13
season value, in either top 32: up most Matt Ryan 33->31, Geno Smith 18->16, Jalen Hurts 12->11, Jayden Daniels 28->27, Mac Jones 25->24; down most Daniel Jones 31->34, Gardner Minshew 27->29, Lamar Jackson 8->9, Kyler Murray 17->18, Kirk Cousins 11->12

## Offense roster-change test, forward value, 2021-2024 (already known not to be visible: a planted 0.3-point loss was found 23% of the time)
Version 6 removes 2.53% of last season's error, version 7 3.02%: +0.49 points (90% -0.39 to +1.40)

## Sizing multipliers (F1523): none may be the all-1.0 case
| Fit through | Spread around 1 | Terms at exactly 1.0 |
|---|---|---|
| 2017 | 0.64 | 0 of 9 |
| 2018 | 0.98 | 0 of 9 |
| 2019 | 0.45 | 0 of 9 |
| 2020 | 0.44 | 0 of 9 |
| 2021 | 0.20 | 0 of 9 |
| 2022 | 0.31 | 0 of 9 |
| 2023 | 0.39 | 0 of 9 |
| 2024 | 0.41 | 0 of 9 |

## Does a back's value repeat? (season to season, backs with 200+ plays both years, 2016-2024)
- version 6, rate a play: r +0.258 (325 pairs)
- version 6, forward value a play: r +0.241 (325 pairs)
- version 7, rate a play: r +0.279 (331 pairs)
- version 7, forward value a play: r +0.243 (331 pairs)
```
