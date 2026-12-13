# 0097: coaching-choices' build, technical calls

Written 2026-12-13, before any run of the build. Each call is open to the CEO's veto. (0096 is draft-slot's, on its own branch.)

1. **Data.** Play by play through the gateway (`play.pbp`), viewed at 2025-03-01, so nothing from the sealed season exists. Regular season, 1999-2024. Coordinators come from the staff table's filled parquet: the **opening** coordinator only, and a team-season with a mid-season change is left out of that role (the table has no date for the change).
2. **Situation models** as in the first look: boosted trees on the up to 4 seasons before (at least 3), 2002 on.
3. **Gate I752, read on offense.** Events: team-seasons (2006-2024) whose opening head coach, or else opening offensive coordinator, differs from last season's, where the newcomer has an earlier season in either role. The newcomer's card is the call-weighted mean of his earlier seasons. The gap is r(newcomer's card, the team's new season) minus r(the team's last season, the team's new season), teams resampled 2,000 times.
   - **Readability** = pass-or-run surprise. **Aggressiveness** = the mean of the z-scores of pass rate over expected and go rate over expected.
   - The gate **holds** only if both gaps' 90% intervals are above zero and both beat their 19 copies.
   - **Copies.** Readability: every call redrawn from the situation model with that unit-season's own average (a coach exactly as readable as the league). Aggressiveness: the average is the trait, so a copy gives each event another event's newcomer card, shuffled within season.
   - Defensive coordinator changes (rusher counts, 2016 on) are read apart, not in the gate.
   - "Moves at once" is also read by difference in differences: the change in the profile for changed teams against unchanged ones.
4. **Decision value is a one-step tree with a win-chance model at the leaves.** For each fourth down, the go, punt and field-goal options branch into league-average outcomes (conversion and yards gained; punt results; make or miss), and each resulting state is scored by a league win-chance model, both fit on the up to 4 seasons before. Deeper play-by-play rollouts would stack model errors. The card's value is the chosen call's win chance minus the league's usual call (options weighted by the situation model's chance); "left on the table" against the best option is reported beside it.
5. **Copies for the card's repeat.** Readability: own-average copies. Aggressiveness and decision value: calls redrawn from the league model with no coach effect.
6. **The ladder's target** is log loss on the next season's calls, pass-or-run and go-or-kick each, held out 2019-2024, earlier 2010-2018. A rung beats the one below only if the 90% interval (weeks resampled) is above zero.
7. **H225's combination.** As written, (aggressiveness gap) x (readability gap) doesn't change when home and away swap, while the margin flips sign, so it can't favor either side. The tested form is signed: max(A,0)·max(R,0) − max(−A,0)·max(−R,0), for the home team's gaps A and R. The literal product is reported beside it.
