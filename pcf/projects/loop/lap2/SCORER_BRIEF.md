# Scrimmage 2's scorer: the build brief

For one Sonnet session. Read [`CARD.md`](CARD.md), `docs/VALIDATION.md` sections 1-4 and 9, and `src/pcf/baselines/crude/yardstick.py` first. Reuse the practice scorer's code (branch `claude/loop-s2-practice`, `pcf/projects/loop/s2/scorer/`) where it fits.

**Build** `pcf/projects/loop/lap2/scorer/`: a try is one small script that returns player-game columns, known before kickoff. The scorer says what they add to our best forecast of next game's receiving yards.

- **Opponent:** the yardstick's `receiving_next` board, with participation and the shipped volume forecast as inputs (F347). Reproduce F347's gain (+1.36%, +1.14 to +1.58, beside participation) on its own seasons before anything else, and stop and report if you can't.
- **Stages:** search 2019-2022, gate 2023-2024, walk-forward. Block 2025 and 2026 in code.
- **Same rows, same folds** for the opponent and the try. 19 shuffled copies, shuffled so that the signal is really gone.
- **Report per try:** gain in range score with a 90% interval (games drawn whole), yards of typical miss, copies beaten, each season, each position, how many rows the column covers.
- **Sign:** print which way the column pushes the forecast, and fail a pass that goes against the direction the try declares.
- **Refuse** blank, constant or mostly missing columns, columns that differ when later games are removed (a look-ahead check), and anything read from a blocked season.
- **Fast:** aim for a minute a try. Cache the opponent, and run copies in parallel. Say so if a minute isn't reachable.
- **Data dictionary:** every column a try may read, in plain words, with years and when it's known: play-by-play, on-field snaps, Next Gen receiving (weekly rows need five targets; week 0 is the season total and is known only after the season), QB sack and depth rates, expected pressure, line context, injuries. After-season sources (coverage, routes) come only from finished earlier seasons.
- **Line check** as a separate command, for gate passes only: 2024 and 2025 weeks 1-13. Build it, prove it on a made-up column, and don't run it on a real one.

**Prove it, in `scorer/PROOF.md`:** a planted effect is found at about its size; random columns pass at the rate they should; the smallest gain each stage catches 80% of the time; a planted look-ahead column is refused.

**Don't** test any row of the card, compute anything that bears on H298-H303 or I1100-I1107, or edit `HUNCHES.md`, `IDEAS.md` or `src/pcf/`. Use made-up columns, or our already shipped ones, for every proof.

**Done:** committed on the session's branch, not pushed, with a report of at most 15 lines: F347 reproduced or not, seconds a try, the smallest gain each stage can see, what's refused, and what isn't proven.
