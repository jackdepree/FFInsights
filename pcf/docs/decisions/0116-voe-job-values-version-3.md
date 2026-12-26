# 0116: VOE job values version 3 is published and unpinned

2026-12-26. Version 3 (`dbad2fdd4a5d4363808b90ba7ce8955f`, the build run `792bba1776724e6fbaabd941d579dd9e` plus next-season ranges) corrects two errors in version 2:

1. Run defense counted tackles for loss on every play, so sacks sat inside it (`RUN_DEFENSE_REVIEW.md`).
2. A team's snaps were counted by play number, which repeats across games (F1134).

Both are code fixes, so any new build has them. **No reader's pin moved**: switching is the CEO's call (`projects/player-or-team/FOUR_JOBS.md`). Versions 1 and 2 are untouched.
