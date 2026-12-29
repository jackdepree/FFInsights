# I1679, a good running team: the rules, written before any result

2026-12-29. **Does a good running team help its passing game mostly through shorter third downs?** 2016-2024 regular season (play action 2022-2024). Intervals 90%, 400 resamples of whole offense-seasons.

**This is a second look.** Seen: offenses that ran well in *earlier* weeks moved the chains +0.7 to +0.9 points more per dropback per SD, none through distance ([`../same_drive/RESULTS.md`](../same_drive/RESULTS.md)). That reading was per game, against earlier games only, EPA per run, season held only. The deciding reading here differs for stated reasons: run quality is **yards** beyond usual (yards shorten third downs; EPA also prices the passer's field), from the **other half** of the season's games, with the **franchise** held, so an offense is compared with itself in other seasons.

## Run quality

Designed runs only (no scrambles, kneels, fumbled snaps, two-point tries). Yards beyond the league's usual from that down, distance, field zone and season, each run capped at +20. A season's games are split into alternate games (1st, 3rd, ... against 2nd, 4th, ...). X is one half's runs; everything read comes from the **other** half. Both directions are fitted apart and the two slopes averaged, so no play is on both sides. X is in SD units. 288 offense-seasons is the whole sample.

## The readings

**"Shorter third downs": average distance to go on third downs decides.** It is the CEO's words and I1679's row. It is a picked group (a good run team skips third downs, which should leave the longer ones: a bias against the claim), so two go beside it, each apart: distance on every dropback on second down or later, and the share of series that gain the first down before third. If third-down distance is nothing but fewer series reach third down, the finding is "fewer third downs, not shorter ones".

**The passing total:** share of dropbacks gaining a first down or touchdown (EPA beside). **Its parts:** *distance* (each dropback's usual league rate from its down and distance), *box* (men beyond usual for that down and distance, times what a man is worth), *play action, how often* (same, for a fake), *play action, how well* (what the fake adds over no fake, above usual, times the usual rate), and the rest.

**Held:** season; **franchise**; the share of first- and second-down snaps that were designed runs (in the outcome half); first-down pass EPA (in the run half); how good the defenses faced were against the pass and the run in their other games. **The deciding line holds all of these.** Shown beside: without the run rate, without first-down passing (holding it can swallow play action and box work done on first down), and without the franchise.

**Spans:** total, distance and box on 2016-2024; all the parts together on 2022-2024.

## Within a season: a lead back or linemen out (outranks the above if it can be seen)

Offense-games from the third week on, the same starting quarterback compared with himself (offense, season and starting quarterback held). *Lead back out:* the back with most designed carries in the season's earlier games plays no snap. *Linemen out:* of the five linemen with most snaps in the last four games, how many play none. Both in one regression; defense faced and home held. Read: run yards beyond usual (does the lever move the run game), third-down distance, dropbacks moved. Linemen also protect the passer, so only the back's line is clean.

## Zero check

The **opponent's** passing in the same games (third-down distance, dropbacks moved), against X. If its interval excludes zero, its size is shown beside and the reading says "goes with"; **if it is also at least half the size of the reading it checks, that reading is unclear**. Beside, not a strict zero: this offense's dropbacks before its first designed run of the game.

## Plain version

One line per offense-season, the same games on both sides and labelled so: season EPA per designed run against dropbacks moved, and against third downs converted.

## Planted sizes (200 draws; X shuffled inside the franchise, absences inside the offense-season-quarterback)

| Reading | Planted, per SD of X (absences: per man out) |
|---|---|
| Third-down distance; later-dropback distance | −0.15 yd; −0.15 yd |
| Series gaining it before third down | +0.8 points |
| Total passing; distance part | +0.4; +0.2 points |
| Box; play action how often; how well | +0.05; +0.05; +0.2 points |
| Absences: run yards; third-down distance; passing | −0.3 yd; +0.1 yd; −0.3 points |

Nothing planted runs beside. **Under 60% found: that reading stays closed, "can't see it".**

## Claude's odds, before any result

Fixed by I1679's row: 75% better running shortens third downs; 30% distance is shown to be the largest part; 0.15 yards shorter per SD (80% −0.05 to +0.35). Added here for what the row doesn't cover (the sign says the outcome's own change):

- Third-down distance shown shorter on the deciding line: **45%** (the row's 75% is that it is true; seeing it is harder).
- Later-dropback distance −0.10 yd (−0.25 to +0.03). Series gaining it early +0.8 points (−0.2 to +1.8).
- Total passing +0.3 points (−0.5 to +1.1). Box part +0.02 (−0.05 to +0.10). Play action how often +0.01 (−0.05 to +0.10); how well +0.05 (−0.3 to +0.4); 35% it works better for good running teams.
- **The CEO's whole order shown** (distance most, box smaller, play action almost nothing): **5%**.
- Absences: the back out lowers run yards, shown: 25%; any passing or third-down change shown: 10%.

## Verdict wording (I1679 is an idea, so Claude closes it)

- **Shorter third downs: held** if the deciding line's interval is below zero; **failed** if it is above zero or sits inside ±0.05 yd; else unclear. "Can't see it" if the plant misses.
- **Most of what the run game gives the pass: held** only if the total is above zero, and distance is above box and above play action (how often plus how well), at least three times the larger, box above play action, and play action inside ±0.15 points, on the same seasons. **Failed** if another part is above distance. Else not shown.
- All "goes with". The CEO's H416 stays closed.

## Method

Plants first, committed. Then opened. Then the deciding numbers in separate code.
