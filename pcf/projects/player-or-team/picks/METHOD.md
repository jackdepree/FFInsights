# H343 to H346: definitions, sources and code

2026-12-25. Written and committed before any mover or stayer correlation was computed. It fills in [`../PICKS_RULES.md`](../PICKS_RULES.md); it changes none of it. Code: [`build.py`](build.py).

## Shared terms
- **Data:** the built tables (nflverse), regular season, 2016-2024. The read is limited to those seasons, and the code stops if a later one appears.
- **Play:** a run or pass in play-by-play, penalties that wipe a play out and two-point tries left out. **Pass-play snap:** a dropback (pass, sack or scramble) he was charted on the field for (participation).
- **Main team:** most snaps on his side of the ball (snap counts), ties alphabetical. **All of a season's numbers come from his games for that team only.**
- **Games he played:** a snap on his side in that game.
- **Position:** the on-field position he played most snaps at, else the roster's. Groups: WR; TE; interior line (DT, NT, DL); edge (DE, OLB). A 3-4 end is labelled DE, so he counts as edge.
- **Who is in:** the first season decides position (and, for an outside linebacker, that he rushed). Both seasons need the floor: 30+ targets (receivers), 150+ pass-play snaps (rushers).
- **Centering:** from each value, take the average of its position group that season over every player-season in that group above the floor (outside linebackers: those who mostly rushed). A second season outside the four groups is centred with his first season's group.

## Receivers (WR, TE)
| Stat | Definition | Source | First season |
|---|---|---|---|
| **yards per route run** (H343) | Receiving yards per dropback he was on the field for. "Routes" means dropbacks on the field: free data doesn't say when he stayed in to block | play-by-play, participation | 2016 |
| **separation** (H343) | Next Gen Stats' average separation (yards), his weekly rows weighted by targets | NGS weekly | 2016 |
| **depth of target** (H343) | Air yards per target | play-by-play | 2016 |
| **target share** (H344) | His targets over his team's, in games he played | play-by-play | 2016 |
| **screen share** (H344) | Screens over his targets with FTN charting | FTN | **2022** |
| **drop share** (H344) | His drops over his team's receivers' drops, in games he played | PFR weekly | **2018** |
| yards per target | | play-by-play | 2016 |
| yards per catch | | play-by-play | 2016 |
| 20+ yard catch rate | Catches of 20+ yards **per target** | play-by-play | 2016 |
| cushion | Next Gen Stats' average cushion, weighted as separation | NGS weekly | 2016 |
| share of receiving yards | His yards over his team's, in games he played | play-by-play | 2016 |
| catch rate | Catches per target | play-by-play | 2016 |
| *drops per catchable ball* (beside drop share) | FTN's drops over FTN's catchable targets | FTN | 2022 |

Next Gen Stats' weekly rows exist only for games with about 5+ targets. The season-total row needs about 43+ targets and doesn't split a traded player, so the weekly rows are used for everyone.

## Pass rushers (linemen; outside linebackers who mostly rush)
The whole list runs **2018-2024**: the outside-linebacker test needs PFR.

| Stat | Definition | Source |
|---|---|---|
| **pressure rate** (H345) | PFR pressures per pass-play snap | PFR, participation |
| **QB hit rate** (H345) | QB hits (play-by-play's, sacks included) per pass-play snap | play-by-play |
| **share of team's pass-play snaps** (H345) | His pass-play snaps over his team's dropbacks, in games he played | participation |
| **sacks** (H346) | Sacks (half = 0.5) **per pass-play snap**, like the other rates | play-by-play |
| **time to throw** (H346) | Mean time to throw on the dropbacks he was on the field for (missing on nearly all sacks) | participation |
| **tackles for loss** (H346) | Per defensive snap | play-by-play, snap counts |
| tackles | Solo and assisted, per defensive snap | play-by-play, snap counts |
| how often he rushes | **A stand-in, see below:** pressures / (pressures + targets in coverage) | PFR |

**How often he rushes is a stand-in.** No free source says who rushed on a play. This is the project's existing "rush share" (H80, `FINDINGS.md` F18's "how often he rushes"). It is also how "outside linebackers who rushed on more than half of their pass-play snaps" is read: a share above 0.5 in the first season. It is not the share of his snaps he rushed on. Most linemen sit at or near 1. It isn't one of the CEO's picks. The report gives the gaps with it left out.

## Extras, not deciding, added here before any number
- **Sacks and tackles for loss as season totals,** because the CEO said "sacks", not "sack rate". Shown beside the rates.

All 20 stats on the two lists could be built (one as a stand-in). Nothing is left out.

## Counts (no correlation computed)
| | Movers (season pairs) | Movers (players) | Stayers (pairs) |
|---|---|---|---|
| Receivers: most stats | 174 | 123 | 705 |
| separation, cushion | 172 | 122 | 697 |
| drop share (2018 on) | 125 | 91 | 537 |
| screen share, drops per catchable (2022 on) | 44 | 38 | 185 |
| Receivers with all 12 | **42** | 37 | 182 |
| Rushers with all 8 | **234** | 158 | 715 (rush share; 718 for the rest) |

So, by the rules: **receivers have under 60 movers with every stat, so each receiver stat uses all the movers it has.** Screen share has only 44 movers and covers 2022-2024. Rushers use the shared 234 movers (the 718 stayers with all stats number 715).

## How the numbers are computed
- **Correlation:** Pearson, over season pairs, of the centred values. A player who moved twice counts twice.
- **Interval:** 2,000 draws of players, each drawn player bringing all his pairs; one set of draws for every stat on a list, so gaps are paired. 90% is the 5th to 95th percentile. Receivers' draws are over every receiver mover; a stat uses the rows it has.
- **Share kept:** mover r over stayer r on the same rows rule, shown when the stayer r is 0.20 or more. The share-kept gap averages only the stats that qualify, and names any left out.
- **Nearly the same stats:** target share and share of receiving yards; pressure rate and QB hit rate. Each gap is shown with one of the pair left out, then the other.
- **Planted check:** made-up values on the real movers, with the real pattern of missing values and repeated players, and errors correlated across stats as the real same-season values are. All stats follow at r = 0.40; the three picks get 0.10 or 0.20 more (the "least" tests: less), or nothing. 1,000 made-up leagues each.
- **Shuffled check:** each mover's next season swapped with another mover's in the same position group and season.
- **Known number:** target share and target depth under F1's rules (WR, TE, RB; 40+ targets; 6+ games; not centred).

## Checks, run before any real number ([`checks.py`](checks.py))
- **Known number** (`checks_known.csv`): under F1's rules, movers' target share and depth of target are 0.650 and 0.658 with F1's own code (logged: 0.65, 0.66), and 0.668 and 0.642 with these definitions.
- **Shuffled** (`checks_shuffled.csv`, 500 swaps): every stat's average correlation is between -0.06 and +0.02.
- **Planted** (`checks_planted.csv`, stats following at r = 0.40; at 0.20 the hit rates are lower):

| | Held with nothing planted | Held, picks better by 0.10 | by 0.20 | **"Failed" with nothing planted** |
|---|---|---|---|---|
| H343 | 6% | 89% | 100% | 37% |
| H344 | 4% | 51% | 93% | 22% |
| H345 | 5% | 84% | 100% | 36% |
| H346 | 5% | 80% | 100% | 38% |

The held side is fooled about 5% of the time, as it should be. **The "failed" call is not a 5% call:** under the rules' second clause (gap points the wrong way and the interval's top is under 0.05), a list with no real difference is called failed 22-38% of the time. So "failed" means "not ahead by much", not "shown to be behind". H344 is the weakest test (screen share has 44 movers).

Fixed during the checks, both in the checking code only: the known-number check had let running backs into depth of target; the shuffle could give a mover his own next season. No definition changed.
