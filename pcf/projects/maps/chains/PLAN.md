# The discovery chain: can the order of our findings predict the next ones?

2026-12-24. The CEO: "Please start the chain test." Their version replaces the one in [`../CHAINS.md`](../CHAINS.md):

> "it's less of real football chains, like causal chains. It's actually more of, hey, what if you ordered all of our findings in a specific order from most obvious to least obvious, going from really easy information, really easy computation, and then going to even harder computation and even bigger leaps. How can we leverage the things that we've already found to make predictions on things that we will find in the future? ... something that's really easy to compute gave us A, and then because we had A, we tried 3 different things, right? And 2 of those things worked and 1 of them didn't. And then if you learn that pattern from A to those 3 new findings ... How can we use that pattern and use a model to predict the next findings"

Their example: depth of target follows the receiver; yards per route run follows him too; yards per attempt follows the QB. "given those three things, what would be the next thing that we would find?"

## Two ways to ask it
**The grid (the CEO's example).** Rows are stats. Columns are questions we ask of each: does it repeat within a season, repeat next season, follow the player to a new team, belong to the QB or the coach instead, forecast the next game? Many cells are filled, many are blank. Learn the pattern from the filled cells and forecast the blanks. Blanks are cheap to measure afterwards, so this one gets a true test on things nobody has seen.

**The tree.** Every idea, hunch and finding, with what it grew from, its date, how hard it was, and how it ended. Learn from parents and their children, and forecast later children.

## Stage 1: build the two tables (no patterns looked at)
From the lists' **git history**, so each row's words are the ones written *before* its test.
1. **`nodes.csv`**: id, kind, first date, the words and odds (the CEO's, Claude's) in the last version before its verdict, verdict date, real? (held, failed, unclear), pays?, subject, level, the lists' own tags.
2. **`edges.csv`**: child, parent, and where the link was written. **A parent counts only if it was cited before the child's verdict and was itself known by then.** Links added with the result are marked and never used.
3. **How hard:** four marks, set from the pre-test words only: steps from a root; how many inputs; the grain (team, player, play, lineup); the method (a count or average, a regression, a learned model, a simulation or causal design).
4. **`grid.csv`**: stat, whose it is, what it's made of, column, value, interval, rows, source. From `CONSISTENCY.md` and `FINDINGS.md`. Blanks stay blank.
5. **A hand check of 60 rows** (20 nodes, 20 edges, 20 cells) against the source, with the error count. Over 5% wrong means fix the reader and draw 60 new ones.
6. **Counts only:** rows, dates, parents a child, blanks. **No outcome split by anything.** Stop there.

## Stage 2: the test (after the CEO's confidence on H342; rules fixed now)
**Tree.** Walk forward by date: fit on verdicts already known, forecast the next block; the first 40% of dates only train. Squared error of the chance that it holds.
- Rivals: how often that kind of row has held so far; Claude's written odds, on rows that have them.
- Models, simple first: siblings and parents' record shrunk toward the average; then a logistic with difficulty and subject; then the closest past rows by wording. Nothing larger: about 900 settled rows.
- **Wins** if it beats Claude's odds with the 90% interval clear of zero (resampling blocks of dates). **Useful** if Claude's odds and the tree together beat Claude's odds alone.
- **Fake trees:** the same children given random parents of the same date and kind, 19 times. The real tree must beat them all, or the family history carries nothing.

**Grid.** Hide a filled cell, along with everything measured on that stat in the same run, and forecast it. Rivals: the column's average; the stat's next-season repeat alone. Then **freeze forecasts for at least 30 blank cells before any is measured**, measure them with our usual designs on 2016-2024, and score. The frozen cells give the verdict.

**The next findings.** Whatever wins forecasts the tests still waiting (H328 to H332, H337 to H339 and the open ideas). Those are written down now and scored as they close.

## What could fool us
- **We chose what to follow up.** Children of findings that held got more tries, and nobody saw the ones we skipped. The model learns *our* habits as well as football.
- **Claude wrote most of the ideas,** so "harder" partly means "later", when our tests got stricter. Date goes in as its own input.
- **Rows aren't independent:** ideas from one batch rise and fall together, hence whole blocks in every split and interval.
- **A forecast is never logged as a finding.**

## Odds (Claude, 2026-12-24, before any table)
| | Chance | Size |
|---|---|---|
| I1216: the grid beats both rivals on the frozen blanks | 40% | 8% less error (80% -8 to +22) |
| I1217: the tree beats Claude's written odds | 15% | 0.02 worse (80% 0.05 worse to 0.01 better) |
| ... it beats how often that kind has held | 50% | |
| ... with Claude's odds, it beats them alone | 30% | |
| ... it beats all 19 fake trees | 40% | |

I144 tried tags without the family history and lost, 0.250 to 0.233.
