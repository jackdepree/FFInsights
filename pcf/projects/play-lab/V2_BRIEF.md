# Play lab: fixing version 1, then real bodies

**Status:** set by the strategy chat, 2026-12-29, after the CEO judged version 1's 20 plays (`CEO_PLAYS.md` on the play lab's branch) and timed 60 more sacks. Design: [`TRAITS.md`](TRAITS.md). Two parts, in order. Commit each part's rules and odds before its scored numbers are opened.

## Part A: version 1.1, the faults
1. **Speed limit.** No body ever moves faster than its own top speed, blocked or free, and nobody stops or turns in an instant. Test it on every body at every step (CEO plays 2, 6, 7, 9).
2. **Time step.** Find the cause of the 4-5 point shift at 5 and 6 rushers. Halving the step must move pressure and sacks by under 1 point at 3, 4, 5 and 6 rushers, on the final kept settings, before any scored number is opened.
3. **Sight.** A lineman reacts to a man only once he could see him, after a short delay (CEO play 16).
4. **Nobody runs through a blocker.**
5. **Re-tune** on four-man numbers **plus the time-to-sack spread of the 2024 Commanders sacks** (`sack_times/matched.csv`, 2024 rows; leave out row 69 and the Barkley snap; how: `sack_times/COMPARE_V1.md`). Those 46 have been looked at, so they are for tuning only. The CEO stops the watch at first hands, so match that moment. Say how the hold clock (which already contains charted sack times) and this target overlap.

If the rules can't fit both pressure and sack time, that is a result. Say what is missing; don't add knobs to hide it.

## Part B: version 2, real bodies
Only if part A passes its tests.
- Real weights (momentum) and combine speeds for the starting speed, burst and turning; strength means *for his size*; draw invented players with the real links between weight and speed. Moves with about a second's rest between tries.
- Add one trait at a time. Keep it only if a number we didn't tune gets closer.
- Hands, special moves, ratings and decisions wait for versions 3 and 4.

## The fresh test
**The CEO's 60 Ravens 2023 sacks** (`sack_times/matched_ravens_2023_SEALED.csv`). Nobody has compared them with any version. Open once, by one script, after the final settings of the version being scored are committed.
- **Plain rule to beat:** the Commanders' spread of times, unchanged. A tie goes to it.
- **Score:** average gap between the two sets of quantiles (10th, 25th, 50th, 75th, 90th), in seconds, with a range from resampling games.
- Use each game's real mix of rushers. Report it once for version 1.1 or for version 2, not both: whichever is final.
- **Limits:** one defense a set, one pair of eyes, matched by game and order because no clocks were given (all 17 game counts agree; the order can't be checked).
- Pressure at 3, 5 and 6 rushers has been seen. Report it, but it proves nothing new.

## The CEO's eye
Make a new viewer: 20 new random plays with a new seed, and the same buttons. **Bet first** on how many they'll call believable (version 1: 14 of 19). Don't pick the plays.

## Rules
2025 and 2026 stay closed. Exploration only: no package code, nothing pushed or merged. Ideas I1760-I1769, findings F1810-F1819. Every idea has odds, a middle and an 80% range first. No CEO hunches here.
