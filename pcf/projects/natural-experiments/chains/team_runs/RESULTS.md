# I1679: does a good running team help its passing mostly through shorter third downs?

2026-12-29. Rules written first ([`RULES.md`](RULES.md)). A second look: the past-weeks reading had been seen. 2016-2024 regular season, 288 offense-seasons.

## In plain words

**Shorter third downs, yes, but by a hair. "Mostly through them", no.** Take an offense that ran one SD better in half its games (about half a yard a carry) and read its other games, against the same franchise in other years. Its third downs were **0.05 yards shorter** (about two inches). Its dropbacks gained a first down or touchdown **1.2 more times in every 100**. The shorter distance accounts for about **0.1** of that 1.2. Men in the box account for nothing.

The other 1.1 is not explained by any path named, and much of it is probably **a good offense being good**, not the run game: these teams also passed better on their opening drives, before running at all. So the data neither shows that a run game gives the pass much, nor what it gives it through.

## Claims

Per SD of run quality from the other half of the season; franchise, season, run rate, first-down passing and defenses held. 90% intervals. Points are per 100 dropbacks.

| Claim | Result | Verdict |
|---|---|---|
| Third downs are shorter | −0.053 yd (−0.102 to −0.003) | **Held, barely** |
| Dropbacks on second down or later are shorter | −0.057 yd (−0.095 to −0.019) | Beside: agrees |
| More series gain it before third down | +1.5 points of series (1.1 to 1.8) | Beside: agrees |
| Total passing | +1.24 (0.97 to 1.51) | Goes with |
| Of which distance | +0.08 (0.00 to 0.15) | |
| Of which box | 0.00 (−0.01 to 0.00) | |
| Play action, how often or how well | | **Can't see it** with the franchise held (plants found 17% to 37%); without it, 2022-2024, −0.04 (−0.25 to +0.16) |
| Most of what the run game gives the pass is shorter third downs | Everything else +1.17 (0.90 to 1.43), distance +0.08 | **Failed as written** |
| The CEO's order (distance, then box, play action nothing) | Distance above box; play action not visible | Not shown |

## Checks

- **Planted first** ([`plant.csv`](plant.csv), 200 draws), on 2016-2024: third-down distance, later dropbacks, distance and box found 100%, gained early 99%, total 72% to 81%. Nothing planted: false alarms 6% to 12% against a nominal 10%. On 2022-2024 alone (96 offense-seasons) box is 0% and play action mostly under 40%.
- **Separate code** ([`rebuild.py`](rebuild.py)): total +1.24, distance +0.08, third down −0.053, later −0.057, gained early +1.46. Same.
- **Opponent's passing** (should be zero): third-down distance −0.005 (fine), but passing **+0.48 (0.19 to 0.77)**. That is 39% of the total, under the half that would make it unclear by the rule, and six times the distance part. So "goes with".
- **Own passing before the first run** (not a strict zero): **+2.2 (0.75 to 3.7)**, larger than the total. Run quality travels with the whole offense's quality, even with the franchise held.
- **With and without holdings** (third-down distance; total): without run rate −0.061; +1.27. Without first-down passing −0.063; +1.46. Without the franchise −0.075; +1.06. Every line says shorter.

## Within a season: the lead back or linemen out

**The lever does not move the run game**, so it can't outrank the comparison. With the same quarterback, the lead back being out changed run yards by 0.00 a carry (−0.10 to +0.09), and each missing lineman by +0.01 (−0.03 to +0.06). A loss of 0.3 yards would have been found every time. Third-down distance per missing lineman: +0.06 (−0.01 to +0.12), and its opponent check moved (−0.10). Passing effects were closed.

## Plain version

Same games on both sides, one line per offense-season, per SD of season run EPA: passing +1.4, third downs converted +2.4 points, **third-down distance −0.165 yd** (r = −0.33). Using other games shrinks the yards to −0.053. Much of the plain figure is the same plays counted twice.

## The case against

- **The third-down result is thin.** Its interval just clears zero, and on 2022-2024 alone it points the other way (+0.05, −0.07 to +0.16). It rests on 2016-2021.
- **Good offenses.** The opening-drive figure says the franchise and first-down passing do not remove them. The total and "everything else" should not be read as what running gives.
- **The run rating is noisy:** one half predicts the other at r = 0.30 with the franchise held. Per SD of true run quality the sizes could be up to about twice as large. That would not change distance's share.
- **Third downs reached are a picked group** (good run teams skip more of them, which should bias toward longer ones).
- Holding first-down passing can swallow box and play action done on first down; without it the total rises by 0.2.

## Claude's odds against what happened

| Bet | Said | Got |
|---|---|---|
| Better running shortens third downs (row) | 75% | Yes, barely |
| Distance is the largest part (row) | 30% | No |
| Yards shorter per SD (row) | 0.15 (−0.05 to 0.35) | 0.05, inside |
| Shown on the deciding line | 45% | Shown |
| Total passing | +0.3 (−0.5 to +1.1) | +1.24, **outside** |
| Box; gained early; later dropbacks | +0.02; +0.8; −0.10 yd | 0.00; +1.5; −0.06: inside |
| Play action works better | 35% | Can't see it |
| CEO's whole order | 5% | Not shown |
| Lead back out lowers run yards, shown | 25% | No |

## What I'd doubt

"Failed as written" for "most". The rule was fixed beforehand, but the total it divides is inflated by offense quality, so it shows that distance is **a small part of how good running teams pass**, not that it is a small part of what running gives them.

## Files

[`team.py`](team.py) rows · [`fit.py`](fit.py) regressions · [`plant.py`](plant.py) · [`open_team.py`](open_team.py) ([`open.log`](open.log), [`open.csv`](open.csv)) · [`rebuild.py`](rebuild.py) ([`rebuild.log`](rebuild.log)).
