# Scrimmage 3's football checks (before any try)

Ranges are 90% intervals, players drawn whole. Each script has its own shuffled copies and planted
effect; raw output is in `out_h*.txt`. Run with the project's Python from this folder.

| Hunch | Answer | Size | Seasons, players | Script |
|---|---|---|---|---|
| H301 close man coverage, deeper shot | **Deeper: yes. Huge gain: not shown.** | Throws +1.1 yards deeper (+0.9 to +1.3), a 20+ yard throw +4.2 points likelier (+3.3 to +5.0), 40+ yard catch +0.15 points (-0.13 to +0.43). Beats 199 of 199 shuffles on depth | 2018-2022, 39,174 WR targets | `h301.py` |
| H304 rookies: skill over body | **Leans yes, not shown.** Skills beat their shuffles, body doesn't clearly | Beside draft slot, skills remove 4.8% of error (-7.3 to +14.2), body -2.5% (-11.2 to +6.5); difference +7.2% (-9.0 to +19.3) | 2018-2022, 56 rookie WRs | `h304.py` |
| H305 fast and slender best against zone | **No: the other way.** Their edge is against man | Zone less man, yards a target: -0.53 against other WRs (-1.07 to -0.03); against man +0.72 (+0.16 to +1.29), against zone +0.18 (-0.24 to +0.56) | 2018-2022, 148 receivers | `h305.py` |
| H306 slender fail against man | **Not shown.** Targets lean that way, yards lean the other | Targets a passing snap, man less zone, slender less heavier: -0.9 points (-2.0 to +0.1). Yards a target: +0.45 (+0.06 to +0.82) | 2018-2022, 235 receivers | `h305.py` |
| H307 the replacement inherits the role | **No sign.** Indistinguishable from fake absence dates | Weight on the absent man's level, yards a snap: -0.07 (-0.34 to +0.18), fake dates +0.03; points +0.28 against fake +0.40. Every role the same. LA (6 pairs) and KC (4) too few | 2018-2022, 207 pairs | `h307.py` |
| H308 an open receiver earned it | **Not shown on movers.** Stayers keep some of it | Open rate, weight on his own: movers -0.04 (-0.29 to +0.23), stayers +0.17 (+0.07 to +0.26). A defense's allowed open rate barely repeats (r +0.04) | 2022-2024, 58 movers | `h308.py` |
| H309 a miss to an open man is the passer's | **Not shown either way** | Uncatchable rate, weight on own: receivers who moved +0.10 (-0.13 to +0.36), passers who moved +0.55 (-0.12 to +1.50, 12 pairs). On a new passer, receiver +0.15 and passer +0.13 | 2022-2024, 58 and 12 movers | `h308.py` |
| I1109 learned profiles | **No sign** | Held-out squared error removed -0.004% (-0.010 to +0.002); a planted man/zone gap of 0.3 points a target is found, 0.1 isn't | 2018-2024, 1,115 receivers | `i1109.py` |
| I1110 body type alone | **No** | Error removed -0.29% (-1.45 to +0.83); planted effect found | 2019-2024, 412 receivers | `i1110.py` |
| I1111 rookies' bodies | **No, it adds error** | -3.94% (-6.84 to -1.23); planted effect found | classes 2018-2024, 203 rookies | `i1110.py` |
| I1113 replacements rise | **No sign** | Weight on the absent man -0.001 (-0.198 to +0.183), beats 10 of 19 fake dates | 2018-2024, 294 pairs | `h307.py` over 2018-2024, `out_i1113.txt` |

## What limits each

- **H301:** the cushion is one number a game (Next Gen, about three quarters of WR targets), and it
  averages the targeted plays, so a go route against press is in both sides.
- **H304:** "balance" holds yards after the catch over expected, which is itself part of yards, so
  the skills have an edge body can't have. It alone removes 7.3%. Separation is only on games where
  he got enough targets. 56 rookies is few: only a very large difference could show.
- **H305, H306:** slender is weight under what height predicts; fast is a forty under the WR median
  (4.48). Only targets and throws show; press isn't charted.
- **H307:** the roles are stand-ins from throw depth ("slot" is the shortest third). Free data has
  no alignment, so McVay's slot and Reid's deep man can't be read (4 pairs and 1).
- **H308, H309:** "open" is catchable and not contested. Two season pairs. An open man who was never
  thrown to can't be seen.
