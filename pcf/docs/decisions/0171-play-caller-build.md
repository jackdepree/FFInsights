# 0171: how play-caller v1 was built

2026-12-31. Technical calls, listed for veto. Rules and results: `projects/play-caller/BRIEF.md`,
`BUILD_BETS.md` and `RESULTS.md`.

1. **Forecasts use earlier seasons only,** for histories, repeats and weights. That leaves far fewer
   testable team-seasons than the brief assumed (2019-2024: 31 on offense, 43 on defense).
2. **The share is a description of finished seasons** and uses every season (decision 0102 call 3). It
   is never a forecast input. The head coach's history reaches back to 1999.
3. **R0 has one slope** on the team's own last season; R2 is pulled back to R1 by a ridge penalty
   picked from six values on earlier seasons.
4. **R3 forecasts without the season's own calls:** a pair's chance of being the coordinator's comes
   from its earlier seasons together.
5. **The fake-men band** is the 10th to 90th percentile of the side share over 200 draws.
6. **The gate's fake men leave out the receiving team's own seasons,** as a real man's history does.
   Changed after the first gate run and before any real man was scored.
7. **A side that only ties R0 is "weak"** if its gate passed and its share is outside the fake-men
   band, "no signal" if it is worse than R0. The brief contradicts itself (its R1 row says "no
   signal"); the build chat settled it before any score. The stricter reading is shown beside it.
8. **A rung that fails the gate ships "no signal"** for its share and for "who calls".
9. **The run is logged in an MLflow store inside the build's own data folder,** because the main data
   folder was read-only for this build. No model is registered.

## Added after the score (no rule changed)

- **Two crash fixes between score runs,** after the first run had printed the offense ladder: the 2017-2018 blitz and box split now says "too few earlier seasons to fit" instead of failing, and rows with no team are dropped from the staff table. Neither touches the ladder's numbers.
- **Checks added after I892 came out far above its expected size** (`projects/play-caller/after_checks.py`): the team's own long history, the card cut to other teams, and 19 shuffled cards. They change no verdict.
- **Yardstick script:** reads the saved `team` board and maps old franchise codes in game ids.
