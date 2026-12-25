# The discovery chain: can the order of our findings predict the next ones?

2026-12-24. The CEO: "Please start the chain test." Their version replaces the one in [`../CHAINS.md`](../CHAINS.md):

> "it's less of real football chains, like causal chains. It's actually more of, hey, what if you ordered all of our findings in a specific order from most obvious to least obvious, going from really easy information, really easy computation, and then going to even harder computation and even bigger leaps. How can we leverage the things that we've already found to make predictions on things that we will find in the future? ... something that's really easy to compute gave us A, and then because we had A, we tried 3 different things, right? And 2 of those things worked and 1 of them didn't. And then if you learn that pattern from A to those 3 new findings ... How can we use that pattern and use a model to predict the next findings"

Their example: depth of target follows the receiver; yards per route run follows him too; yards per attempt follows the QB. "given those three things, what would be the next thing that we would find?"

## Two ways to ask it
**The grid (the CEO's example).** Rows are stats. Columns are questions we ask of each: does it repeat within a season, repeat next season, follow the player to a new team, belong to the QB or the coach instead, forecast the next game? Many cells are filled, many are blank. Learn the pattern from the filled cells and forecast the blanks. Blanks are cheap to measure afterwards, so this one gets a true test on things nobody has seen.

**The tree.** Every idea, hunch and finding, with what it grew from, its date, how hard it was, and how it ended. Learn from parents and their children, and forecast later children.

## The CEO's addition, the same day (before any table was built)
> "It would have to be almost like Opus would order them both by date and by how difficult they were to find and how much computation it took. So basically, as we increase computation, what will we figure out? ... I don't know if we should use like a super simple LLM, or if we should make our own tokenizer, or if we should make our own knowledge graph or some sort of model that's able to predict this, because I don't necessarily want it just to be Claude. I want it to actually be like a train and test split that we can robustly fine-tune to get what we want and to get our own unique model."

So: Opus ranks the difficulty, computation is an input, and **the predictor is our own trained model. Claude's odds are only a rival to beat.**

**The problem is size.** All our logs come to about 1,580 rows and 214,000 words. That's enough for a small model and far too little for a language model of our own.

| Option | Verdict |
|---|---|
| Our own language model and tokenizer, from scratch | **No.** It would memorise our logs |
| Fine-tune a small open language model | Later, only if the simple ones win. This computer has no NVIDIA card, and it's a download (the CEO's yes first) |
| A small open text reader, frozen, with our own trained layer on top | Good second step for the tree. Also a download |
| Our own knowledge graph and a model trained on it | **Yes.** `nodes.csv` and `edges.csv` are the graph |
| **Our own model on the grid, with training data we make ourselves** | **Yes, first.** Stats x questions x positions x eras gives thousands of cells our normal code can measure, each a training row. More computation means more to learn from |

In the grid model each cell is spelled in our own small football vocabulary (whose stat, built from what, which question, which position, which era). That is the useful part of "our own tokenizer".

**The split, for both:** train, tune, and a final test opened once. The tree splits by date (first 60%, next 20%, last 20%). The grid splits by *family* of stats, so a near-copy of a test stat is never in training. All tuning happens on the middle part.

## Stage 1: build the two tables (no patterns looked at)
From the lists' **git history**, so each row's words are the ones written *before* its test.
1. **`nodes.csv`**: id, kind, first date, the words and odds (the CEO's, Claude's) in the last version before its verdict, verdict date, real? (held, failed, unclear), pays?, subject, level, the lists' own tags.
2. **`edges.csv`**: child, parent, and where the link was written. **A parent counts only if it was cited before the child's verdict and was itself known by then.** Links added with the result are marked and never used.
3. **How hard:** Opus ranks every row from its pre-test words alone, shuffled, with no verdicts, in a fresh session (stage 1b). Beside it, four marks set from the pre-test words only: steps from a root; how many inputs; the grain (team, player, play, lineup); the method (a count or average, a regression, a learned model, a simulation or causal design). And the computing it took, where a run's time or size was logged.
4. **`grid.csv`**: stat, whose it is, what it's made of, column, value, interval, rows, source. From `CONSISTENCY.md` and `FINDINGS.md`. Blanks stay blank.
5. **A hand check of 60 rows** (20 nodes, 20 edges, 20 cells) against the source, with the error count. Over 5% wrong means fix the reader and draw 60 new ones.
6. **Counts only:** rows, dates, parents a child, blanks. **No outcome split by anything.** Stop there.

## Stage 2: the test (after the CEO's confidence on H342; rules fixed now)
**Tree.** Walk forward by date: tune on the middle 20% of dates, then forecast the last 20% once. Squared error of the chance that it holds.
- Rivals: how often that kind of row has held so far; Claude's written odds, on rows that have them.
- Models, simple first: siblings and parents' record shrunk toward the average; then a logistic with difficulty and subject; then the closest past rows by wording. Then a small graph model. Nothing larger: about 900 settled rows.
- **Wins** if it beats Claude's odds with the 90% interval clear of zero (resampling blocks of dates in the last 20%). **Useful** if Claude's odds and the tree together beat Claude's odds alone.
- **Fake trees:** the same children given random parents of the same date and kind, 19 times. The real tree must beat them all, or the family history carries nothing.

**Grid.** Before training, we list the stats, questions, positions and eras to measure for training, and the families kept out. The model (a matrix completion first, then a small network over the football vocabulary) learns on the rest. **Does more computing help?** Train it on 10%, 30% and 100% of the cells and see if the error still falls. Rivals: the column's average; the stat's next-season repeat alone. Then **freeze forecasts for at least 30 blank cells before any is measured**, measure them with our usual designs on 2016-2024, and score. The frozen cells give the verdict.

**Stage 1 is reviewed** ([`REVIEW1.md`](REVIEW1.md)), with four changes to the plan written before any outcome was seen.

**The ranking is reviewed** ([`REVIEW2.md`](REVIEW2.md)): 32 rows left out of the tree.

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
