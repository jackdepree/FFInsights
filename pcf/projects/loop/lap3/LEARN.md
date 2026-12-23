# Lap 3: what we learned

**Splitting credit on a pass, 2026-12-23. No design held on unseen moves, so there is no exam and 2026 stays sealed.** The search's log: `SEARCH.md` on branch `claude/loop-lap3-search-d2a6ea` (e57c06cb), unmerged. Opus's own check: [`recheck/`](recheck/).

## The designs
- **22 designs scored.** Four made the finished stack: the catch chain on yards, yards over a man's depth role, the defense's effect taken out, and three seasons of targets a snap.
- **In search the stack looked good:** 2.8% less error on receivers who changed team or QB (+0.6 to +4.9).
- **On the final moves it didn't hold.** 1,017 moves into 2010-2016 and 2023-2024:

| | Both eras (decides) | Copies beaten | 2010-2016 (744) | 2023-2024 (273) |
|---|---|---|---|---|
| The finished stack | -0.64% (-3.25 to +2.07) | 4 of 19 | -0.50% | -1.02% |
| Defense taken out | +0.26% (-1.18 to +1.68) | 18 | +0.61% | -0.69% |
| Three seasons of targets a snap | +0.42% (-0.93 to +1.93) | 19 | +0.33% | +0.69% |
| Open catches his in full (H308) | not run: charting starts in 2022 | 11 | | -0.48% (-0.95 to -0.06) |

- **"Not shown", not "nothing there":** this test sees a 2.2% gain four times in five, and misses a 1% gain more than half the time.
- **How the final test ran:** the search's three looks used 2023-2024 only, because a label in the files ("contested") tripped the scorer's check for charting data. Opus ran the same frozen files on both eras once, after 2023-2024 had been seen, with the plan written first ([`PLAN.md`](recheck/PLAN.md)). The credit was identical, and 2023-2024 came out the same as the search's looks.
- **The split nobody learned:** every chain gives the receiver 57% on every kind of throw. That is a ratio of how hard we pull each side toward average, not something the data said.

## What did hold
- **Interceptions muddy a receiver's value.** Scored as plain incompletions, his value travels at 0.31 instead of 0.19 when he changes team or QB, and says more about next season. Capped points and yards do about as well (F1011). To try in VOE: I1116.
- **Made-up league:** the chain finds who earns throws (0.48 to 0.53, against 0.35 for points a target). It never found the hands.

## The CEO's beliefs

| Hunch | Verdict (closed 2026-12-23, W39) | Why |
|---|---|---|
| H301: close man coverage, deep and huge (20%) | **Held in part** | Throws go 1.1 yards deeper (+0.9 to +1.3) and 20+ yard throws are 4.2 points likelier. 40+ yard catches: +0.15 points (-0.13 to +0.43), not shown |
| H304: skill, not body, in rookies (40%) | **Unclear, leaning yes** | Skills beat all 99 shuffles, body didn't, but only 56 rookies. Nearly all of it is yards after the catch: the CEO's "balance" |
| H305: fast and slender beats zone (20%) | **Failed** | Their edge is against man: +0.72 yards a target (+0.16 to +1.29) |
| H306: slender fails against man (30%) | **Unclear** | Thrown to 0.9 points less often (-2.0 to +0.1), as the CEO said, but no worse when thrown to |
| H307: the replacement inherits the role (25%) | **Failed league-wide** | Fill-ins play like themselves. McVay's slot (4 pairs) and Reid's deep man (1) can't be tested |
| H308: an open receiver earned it, the defender pays (40%) | **Unclear** | Openness by separation is his (F995), but open catches don't follow him to a new team, and defenses don't repeat at allowing them |
| H309: a miss to an open man is the QB's (35%) | **Unclear** | Only 12 passers moved. Older data says bad throws follow the QB (F186) |

**The names, as descriptions only** (rank among receivers on earning throws): Beckham 96th percentile, St. Brown 96th to 98th, McLaurin 70th to 81st, Treadwell 3rd to 4th in 2017-2018, Jameson Williams 49th to 61st. Kevin White ranks 81st on his one season with 100+ passing snaps, against the CEO's read.

## Claude's ideas and odds
- **Closed:** I1108-I1113, and two born in the search, I1114 and I1115. **Open:** I1116.
- **Card odds:** a design beats points a target in the made-up league (60%): yes. Beats VOE's receiver value on movers (30%): in search only, not on the final moves. The finished stack passes the gate (25%): no. Improves a shipped forecast (12%): not reached.
- **The recheck:** at least one passes (30%): no.

## What this says
How often a man earns a throw goes with him; what happens after the throw mostly doesn't. That is axiom 1 again. Free play-by-play doesn't separate passer from receiver any further than simple stats, and more clever splits of it are unlikely to. **What could change it is seeing the route:** where every receiver was, open or not, on throws that never came.

## Where the trial stands
The rule set at the start was to keep the loop if two of three laps gave a gain that held on unseen games. **None of the three gave a new one** (lap 2's was already built in N27). By that rule the trial ends here, and no lap 4 is planned. **Worth keeping:** the quick football checks (seven of the CEO's beliefs checked in one session), the locked scorers, and planted checks before any search. **What pays more now:** shipping the gains already proven (F1001 in N27; F1004 in player-opportunity's round 3).

## Logged
- [x] `HUNCHES.md`: H301, H304-H309 (closed as proposed, 2026-12-23)
- [x] `IDEAS.md`: I1108-I1116
- [x] `FINDINGS.md`: F1005-F1015 and the "use and ignore" row
- [x] `CONSISTENCY.md`: eight measures
- [x] `IMPROVEMENTS.md`: 28-30
