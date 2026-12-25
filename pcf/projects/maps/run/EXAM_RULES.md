# The run page's exam: the rules

2026-12-24. W71: the exam is written before the page. The strategy chat writes the page, so **it must not see the questions** until the page is frozen.

**Who writes it:** a fresh Sonnet session, on its own branch, in `maps/run/exam/`.

## The questions
- **30 yes-or-no claims about the run game**, each with an exact rule that decides it from data on disk, 2016-2024. Readers later give each a chance of being true. A page wins only if it helps them forecast.
- **At least 12 are about causes:** what changes when football changes one thing (a back, a lineman, a play caller, a QB), read on something close to the job, never the team's points a play.
- **At least 8 ask how big something is** ("more than X"), so a size on an arrow can help.
- **None is already answered** in `FINDINGS.md`, `HUNCHES.md`, `IDEAS.md` or a project's report. None repeats H328-H332.
- About half should be true as far as the writer can guess. Football first: no claims about our own models.
- **Each can be seen:** say the rows it has and roughly the smallest effect it could show. Counting rows is fine. **No answer is computed, not even a peek.**

## Afterwards
1. The page is written and frozen.
2. The answers are computed by a session that hasn't read the page.
3. Fresh readers give their chances: with the page, with a summary of the lists of the same length, and with nothing.
4. The page wins if its readers' forecasts beat the summary's, with an interval over the questions.

## The scoring, fixed 2026-12-24 before any answer or forecast

- **Six fresh Sonnet readers, two an arm:** the frozen page; a summary of the lists; nothing. Each sees the 30 claims and its own material only, and gives every claim a chance from 1% to 99%.
- **The summary** is written by a session that sees neither the page nor the claims, from `FINDINGS.md`, `HUNCHES.md`, `IDEAS.md`, `KNOWLEDGE.md` and `CONSISTENCY.md`, within 5% of the page's length.
- **The answers** come from the session that wrote the claims (it hasn't read the page), by the rules it already wrote. A claim whose rule can't be run is dropped for every arm, with the reason. The answers aren't shown to the readers or the strategy chat until all six forecasts are in.
- **The score:** each arm's chances are the average of its two readers. Squared error a claim, averaged. The interval is 90%, resampling claims.
- **The page wins** if it beats the summary and the interval leaves zero. **It loses** if its error is the same or worse. Better but not clear is **unclear**, and doesn't count toward the two losses that stop the pages.
- **Also printed, no verdict:** each arm against always saying 50%, the page against nothing, the cause claims and the size claims apart, and how far each pair of readers disagree. With 30 claims only a large gap can be clear.
