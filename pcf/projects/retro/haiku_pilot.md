# The funnel pilot (W67)

**Status:** the CEO approved one try, 2026-12-22: "If it is the brute force ideas, then yeah, we can try it one time ... and then we can try and measure its effectiveness, and then we can see if we want to keep it." Not started. The project is waiting for the CEO.

## The question
Do many cheap Haiku sessions, then Sonnet, find more improvements that hold than one Sonnet session with the same tokens?

## Proposed project
Next game's targets and carries (`player-opportunity`): it has a fixed score, thousands of player-games, and its gains feed fantasy and props. Not VOE: its roster-change test can't see a gain under about 6% (F880). Not WAR: too few team-games to tell small gains apart.

## The steps
1. **Opus** writes eight different, loose directions (for example "what a player's last month says that his season doesn't") and the locked scorer.
2. **The scorer** is one script nobody else edits. It takes a session's new columns and returns the gain over today's forecast. It checks for information from after kickoff. Before the start it must find a planted true column and reject a planted fake.
3. **Eight Haiku sessions**, one direction each, up to four tries each, judged on two seasons with a low bar: any gain above zero and above most shuffled copies. Findings go in one shared file.
4. **Sonnet** takes what's left and tests it on four seasons Haiku never saw. The bar is raised for the number tried.
5. **Opus** reviews at most five survivors. Any that hold go to a build.
6. **Beside it:** one Sonnet session with the same token budget, the same scorer, the same seasons and bars, working alone and unaware of the funnel's results.

## How we judge it
- Gains that hold on the four unseen seasons, per million tokens: funnel against single session.
- Planted fakes let through, and tries that broke the rules.
- **Keep it** only if it finds more that hold. A tie goes to the single session (rule k). One pilot is a small sample, so a close result settles little.
- The 2025 vault stays closed.

**Claude's odds, 2026-12-22:** 30% the funnel beats the single session; 50% that neither finds anything that holds.
