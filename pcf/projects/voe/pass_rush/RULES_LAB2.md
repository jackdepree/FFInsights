# The lab test again, with finishing as a skill (I2000): rules and odds, before any result

2026-12-31, asked by the strategy chat. **This follows a failed check.** I1986 stopped because check
2 read -0.13 where 0.10 was allowed. That check was weak: all 30 settings used the same dice, so
averaging them did not shrink the luck, and the limit was not worked out from the luck expected.
I1986 stays as it is. Nothing from the lab enters VOE.

## The question
How much of a skill must finishing be before half sacks, half pressures ranks rushers better than
pressures alone?

## The lab as it is
A free rusher who gets within reach of the passer brings him down if a random draw is under `ps`
(`psf` on the first try of a man nobody blocked). **One number for every rusher in a setting.** So
finishing is a die roll: who *gets there* is a trait, who *finishes once there* is not, and pressures
should win almost by construction (sacks can still carry how often he got all the way in).

## The three arms
A man's chance of finishing is `logistic(logit(ps) + s * z)` (and the same shift on `psf`), `z`
standard normal, drawn apart from speed and power. **s = 0** (equal), **0.5** (modest), **1.0**
(large). At `ps` 0.4: two men in three finish 29 to 52% (modest), 20 to 64% (large). Done in
[`lab2.py`](lab2.py) by rescaling each man's own dice; no play lab file is edited.

## The run
Pocket 1.0, four rushers, all 30 settings. **Every setting has its own dice and its own men.**
32 teams of four fixed men, 500 dropbacks a team, same men and dice across the three arms.

## Checks (if one fails, the lab is stopped for good)
- **Check 1, unchanged:** one man +2 units in both traits raises his team's pressure rate in at least
  27 of 30 settings, edge and interior.
- **Check 2:** all men equal: odd plays against even plays, correlation across the 64 men of a
  position, averaged over 30 settings, for three credits and two positions. In a fair lab the two
  halves are unrelated, so one reading spreads 1/sqrt(63) = 0.126 and a 30-setting mean 0.0230.
  **Limit 0.061** (2.64 spreads, so a fair lab passes all six together at least 95% of the time).

## Truth
What he adds when he replaces an average man: expected points taken from the offense,
`0.235 x (change in team pressure rate) + 1.382 x (change in team sack rate)`, a sack being part of
pressure. So a sack is 6.9 pressures that don't get home: 2023-24 real dropbacks lose 0.235 points
to such a pressure and 1.617 to a sack ([`price.py`](price.py)).

Each setting and arm gets a run of its own (48 teams of 500, **every play with four new men**), and
the team's pressure and sack chances are fitted (least squares) on one man's speed, power, their
squares and product, his finishing, its square and its products with speed and power, with the other
three men's traits alongside. His value is the fit at his traits less the fit at zero: teammates
drawn from the league. Edge and interior are fitted apart (both spots of a kind pooled). The truth's
own reliability is reported (two halves of its run).

## Credits and score
Per man, one season: **sacks**; **pressures** (first man to pressure, or the man who sacked him);
**half and half**, built as VOE's `plain` (half his pressures, half his sacks times the league's
pressures per sack). Rank correlation with truth, edge and interior apart and their mean, by
setting. **"Half and half ranks better"** needs it ahead of pressures in at least 27 of 30 settings;
3 or fewer means pressures rank better; between is "not settled by the lab's settings".

Labelled readings, no verdict: truth with a sack priced as one pressure; sacks against half and half;
how far a man's sacks per pressure repeat between odd and even dropbacks, in each arm and in real
2018-2024 front men (odd and even games, 150+ pass snaps, PFR pressures), as a rough anchor.

## Odds (Claude, before any result)
| Claim | Odds | Middle (80% range), half and half less pressures |
|---|---|---|
| Both checks pass | 70% | |
| Equal arm: pressures rank better (3 or fewer of 30) | 70% | -0.04 (-0.09 to -0.01) |
| Modest arm: half and half ranks better (27+) | 20% | 0.00 (-0.03 to +0.04) |
| Large arm: half and half ranks better (27+) | 60% | +0.05 (-0.01 to +0.10) |
