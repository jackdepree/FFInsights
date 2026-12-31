# Running lab: experiment B, rules and odds (written before it runs, 2026-12-30)

**One great lineman or no weak one? An answer about the lab, not about football.**

2,000 plays (seed 8601), both run types, on every kept setting and the lab now, boxes weighted 45 / 40 / 15. The unit
is `T` = two `SPREAD`s of strength, added to the five linemen's own rolls.

| Condition | Change |
|---|---|
| Even up / even down | every lineman `+T/5` / `-T/5` |
| Great at a position | that one lineman `+T` (LT, LG, C, RG, RT) |
| Weak at a position | that one lineman `-T` |

- **Great one:** great minus even up (same total added). Positive: better to have it in one man.
- **Weak one:** even down minus weak (same total taken). Positive: better to spread the loss.
- Reported by position and run type (the lab always builds a run going right, so RG and RT are playside), in yards and
  success (4 or more).

**Built into the formulas:** the chance of beating a block grows exponentially with the strength gap, so a weak man
loses blocks faster than a great one saves them. The lab may answer "no weak one" because it was written that way;
the search moves the sizes, never that shape.

**Real number that could prove it wrong:** games a team's best or worst starting lineman misses, 2021-2024: the
change in its success rate on runs.

## Bets
| Bet | Odds |
|---|---|
| Spreading a loss helps more than concentrating a gain (weak one worse than great one is good), most kept settings | 80% |
| The answer depends on position: at least one position where one great man beats spreading it | 65% |
| In zone runs a playside lineman (RG, RT) matters more than the backside (LT, LG) | 70% |
