# 0167: how the VOE pass rush test was run

2026-12-31. Technical calls, listed for veto. Rules and results: `projects/voe/pass_rush/RULES.md`
and `RESULTS.md`.

1. **A man's pressures exist only by game,** so the adjustments for rushers sent and hold time use the
   game's mix, and hold time comes from the passer's other games.
2. **Pressures are rescaled to hit-or-sack units** (the season's league ratio) so the two halves of
   `plain` weigh the same. A man with no PFR id keeps his hit-or-sack plays.
3. **The win rule was read as written:** 0.001 behind on the team outcome is not ahead. So there is no
   candidate version 5.
4. **The 2025 look went to `plain`,** the one kept step, though it was not a winner.
5. **The lab part stopped at its failed check.** The check was weak (30 settings on the same draws);
   it was not redrawn after seeing the result.
6. **No new VOE version, no saved run.** WAR's pin on version 3 is untouched.
7. **The lab was rerun as I2000** (the strategy chat's call) with its own dice per setting, a check
   limit worked out beforehand, and finishing set by rescaling each man's dice. No lab file edited.
