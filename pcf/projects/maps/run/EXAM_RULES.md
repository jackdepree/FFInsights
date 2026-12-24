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
