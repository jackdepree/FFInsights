# The autopilot's audit log: the plan (written before batch one ran a card, 2026-12-27)

The CEO, 2026-12-27: "Please make sure the sonnet session has a plan to record meta-data so that we can audit and improve the autopilot workflow."

**Where it lives.** The kit writes it, so nobody has to remember. One line a card run in [`results.jsonl`](results.jsonl) (new lines carry `"v": 2`; old lines are never touched). Everything said later (a checked effect size, a hand step, a rebuild, a review) is a new line in `events.jsonl`, linked by card id and hash. [`AUDIT.md`](AUDIT.md) is printed from both by `python -m pcf.validation.audit`.

| Question | What we record | How it is checked | Who reads it, when |
|---|---|---|---|
| **1. Can we rebuild it?** | Code commit and whether the tree was dirty; hashes of the kit's code, the card and each input table, with its version folder; seasons read; random seeds; kit version | The report flags a dirty tree, a missing hash, an input whose file no longer matches | Whoever rebuilds a winner; the review before a merge |
| **2. Were the rules set first?** | The commit that holds the card and its time; whether the file differed from it at run time; every refusal, and every rerun with its reason | The command line refuses a card that isn't committed. The report compares commit time with run time and the card's file today with what ran | The review; the retro |
| **3. How many tries?** | For each opened answer: the target's family and seasons, and how many answers were opened on them before. Uses from before the log go in as `earlier_use` lines | Counted from the log; earlier uses are a hand list from the findings and are a floor | Opus, before believing a winner |
| **4. Where does it lose time or cards?** | The stage a card stopped at and why; seconds for each stage; the chance of seeing the effect the writer expected, and the measured one | The report totals stops and seconds, and sets expected beside measured | The weekly read; whoever next changes the kit |
| **5. Are our odds any good?** | Odds, middle, range; kind of idea; where it came from (CEO, gap list, misses study, earlier test) | Odds against results by kind and source | The retro |
| **6. What needed a person or Claude?** | A `step_in` line: hand edit, new table builder, judgment call or surprise, and one line of why | The report counts them by kind. It can't see a step nobody logged | The weekly read: the next thing to turn into code |
| **7. What happened next?** | `followup` lines: rebuild matched or not, review outcome, shipped, reversed | The report flags a passing card with no rebuild line | The strategy chat at review; the retro |

**Not recorded.** Tokens and session cost: the kit runs with no model in the loop and nothing it can call measures what writing a card cost. The fields are left empty, not estimated. No names, file contents or secrets: only ids, hashes, paths inside the project and one-line reasons.

**What it can't catch.** A card changed *before* its first commit; a look at an answer made outside the kit; a `step_in` nobody wrote; a log that is deleted or hand-edited (git history of the log is the only guard).

**The cheap first step, "can we see it?"** `python -m pcf.validation.see` takes a target table, seasons and an effect size, plants that size through a column of random numbers, and says how often it is found. It never reads an idea's answer, and it logs a `see` line, so the writer's expectation can be scored before a card exists.
