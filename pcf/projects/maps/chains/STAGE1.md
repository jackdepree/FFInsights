# Discovery chain, stage 1: the tables

Built 2026-12-24 to [`PLAN.md`](PLAN.md). No outcome was compared by any trait: only counts below. No football data was read.

## Files

| File | What it is | Script |
|---|---|---|
| `nodes.csv` | one row an H, I or F id | `build_nodes.py` |
| `edges.csv` | one row a cited parent (child, parent, status, field, date, commit) | `build_nodes.py` |
| `grid.csv` | one row a cell (stat, column) from CONSISTENCY.md and FINDINGS.md | `build_grid.py` |
| `rank_input.csv` | random key, kind and pre-test words, shuffled, for the blind ranking | `rank_input.py` |
| `rank_key.csv` | key to id; the ranker must not see it | `rank_input.py` |

`history.py` is shared; `compute.py` adds the computing columns inside `build_nodes.py`; `coverage.py` prints the coverage counts below. `rank_input.py` draws new keys on every run, so keep its two files together. Each script runs in under 20 seconds on one thread. Run them from anywhere: `python pcf/projects/maps/chains/build_nodes.py`, then `build_grid.py`. Both read the committed files at HEAD and their git history.

## Extraction rules

**History.** Every commit of each list (`--full-history`), dated by author time, so rebases and merges don't move dates.

**Which text is which row.** Ids were reused on parallel branches and renumbered at merge. A version belongs to an id if its text is close enough to the id's text today (similarity 0.35+). If not, it goes to a nearby id (within 60) with the same text (0.8+) or the same bold headline; if none, it is dropped. F650, I141 and I63 were read by hand: same row, rewritten.

**Verdict written.** A hunch: its Verdict cell holds more than a dash or "open" (a proposed verdict counts). An open-table idea: its Status says held, failed, killed, graduated, unclear, answered, tested, first look, or similar; any other idea table counts as closed. A finding: its Verdict cell isn't empty.

**Dates and words.** `first_date` is the first appearance. The pre-test words are the last version before the first version with a verdict. `verdict_date` is that first verdict; the verdict's words and classes come from its latest version. A row first committed with its verdict has `no_pretest_text` = 1 and empty pre-test fields.

**Verdict classes.** `held`, `failed`, `unclear` (includes "held in part", with `partial` = 1), `untested` (closed, not planned, or skipped), `unknown`. `real` and `pays` are kept apart: hunches from their Real? and Pays? columns; "real, doesn't pay" is real = held, pays = no; pays = yes only where the row says it held or graduated "and pays", or "real and pays".

**Odds.** The number the odds cell opens with ("40%", "medium (75%)"), or "N% confident". A range, two dated estimates that can't be told apart, or words first: blank. The raw text is kept (`ceo_odds_text`, `claude_odds_text`).

**Edges.** An id written in the child's row (ranges expanded). Statuses:

| Status | Meaning |
|---|---|
| `usable` | cited in the pre-test words, and the parent had appeared (with its verdict, where it has one) before the child's verdict |
| `late` | the link only appears with the child's result; kept, never used |
| `parent_not_known` | cited before the result, but the parent or its verdict came after the child's verdict |
| `ambiguous_local` | a small F number that is probably a project's own list (`project#F9`, or "skill-over-expected F9") |
| `odds_list` | the id only appears in the CEO's quoted list of odds, not as a parent |

**Difficulty marks** (pre-test words only; source, project and status fields left out). `steps`: longest chain of usable links below the row (no parent = 0). `n_inputs`: how many input families from a word list are named. `grain`: the finest named, lineup, then play, player, team. `method`: simulation or causal, then learned model, regression, count or average. No match is `unknown`.

**Grid.** Columns: `repeat_within`, `repeat_next`, `follows_mover`, `belongs_to`, `forecasts`, plus `repeat_unlabelled` where the source doesn't say within or across seasons. A column is filled from the table header that answers it, or from a number that carries its own label ("moved 93%", "movers keep 94%", "trait, his"). A number is taken only if the cell starts with it (not a range, not "9 of 9 seasons"). Blank, "n/a", "in the finding" and "see CONSISTENCY.md" are blank. `text` keeps the source cell; `date` is when that text first appeared.

## Judgment calls to check

- **All 594 findings were committed with their verdict.** They can only be parents. They have no pre-test words, odds or difficulty.
- A finding's "held" means the statement is established, even a negative one. It is not a bet that paid. "Suggestive", "discovery", "method" and "use" verdicts are `unknown`.
- A result written in an open idea's Status cell counts as the verdict.
- "Cited" includes co-mentions (a twin rule, "seen first" notes, a whole batch listed as a finding's source), not only true parents. The `where` column shows the field.
- A renumbered id cited by its old number elsewhere may point to the wrong row (`parent_renumbered` flags it).
- `steps` is a lower bound: many real parents are never cited.
- A pre-test row can have been edited after the result was known but before the verdict was written in the list. Git can't show that.
- A stat named in several CONSISTENCY tables is several rows, which inflates blank counts.
- FINDINGS cells are read from "Consistent?" and "Predicts" (plus a mover number in the finding's own sentence). `belongs_to` is never filled for findings.

## Counts

**Nodes:** 1,585 (hunch 305, idea 686, finding 594), 2026-11-03 to 2026-12-24.

| Kind | Rows | No pre-test text | With pre-test text and a verdict date | Of those, with Claude's % | Open |
|---|---|---|---|---|---|
| hunch | 305 | 31 | 258 | 190 | 16 |
| idea | 686 | 55 | 561 | 489 | 70 |
| finding | 594 | 594 | 0 | 0 | 0 |

- CEO's % read on 233 hunch rows. Verdict class `unknown`: hunch 1, idea 19, finding 102.
- `unknown` marks among rows with pre-test text: inputs 162, grain 122, method 136, subject 214.
- Renumbered ids: 27. Other-row texts dropped: 1 (I803). Citations of an id with no row: 4.

**Edges:** 2,585: late 1,672, usable 588, parent_not_known 196, ambiguous_local 126, odds_list 3.

Usable parents per child (children with pre-test text): 0: 520, 1: 254, 2: 86, 3: 29, 4: 8, 5: 6, 6: 1, 7: 1.

**Grid:**

| Source | Cells | Blank | With a number | With interval | With row count |
|---|---|---|---|---|---|
| CONSISTENCY | 2,566 | 1,093 | 937 | 245 | 100 |
| FINDINGS | 3,143 | 2,476 | 163 | 20 | 26 |

| Column | CONSISTENCY filled / blank | FINDINGS filled / blank |
|---|---|---|
| repeat_within | 363 / 167 | 8 / 586 |
| repeat_next | 451 / 73 | 9 / 585 |
| follows_mover | 192 / 323 | 41 / 553 |
| belongs_to | 130 / 353 | 0 / 594 |
| forecasts | 326 / 177 | 436 / 158 |
| repeat_unlabelled | 11 / none | 173 / none |

## Computing columns (added after the plan changed)

`nodes.csv` has `run_time`, `rows_used`, `n_fits`, each with a `_before` column (1 = known before the verdict), and `compute_source`. A figure is taken from the row's own words, or from a linked report under `pcf/projects` on a line or section naming that id and no other (a report linked by one row only is read whole). A run time given for a whole batch is kept for each row in it, marked `whole run:`.

| Column | Rows with a figure | Known before the verdict |
|---|---|---|
| run_time | 10 (all "whole run:") | 0 |
| rows_used | 93 | 19 |
| n_fits | 1 | 0 |

97 of 1,585 rows have any figure, so **the logs can't support a computing-cost feature.** `rows_used` is a count stated about the row, sometimes a slice and not the whole test sample. A spot check of 20 found one false count (a threshold, since excluded).

## The rank file

905 rows (hunch 274, idea 631): hunch and idea rows with pre-test words. Words are the claim and test fields only. Removed: ids (now "an earlier result"), dates, odds, origin tags, report links, run hashes, batch and retro names, and notes saying something was already seen or tried.

**Script check** (hits left, all read except the last two, which were read in part): ids 0, dates 0; odds 1 ("odds are against you"); "beats N copies" 23 (pass rules); verdict words 130 (claim wording such as "held fixed", or an earlier result's); signed percentages 45 (earlier work quoted as motivation). One row (H213) shares 8 words with its result: its own pass rule.

**Hand check:** 20 random rows against their sources and verdicts. None carried its own verdict or result. Two cosmetic flaws (a stray space; "an earlier result planted check"). Judged by Claude, who wrote the script.

**Limits for the ranking:**
- Earlier results and their numbers stay in the words, because they were there before the test. They can hint at how hard a row looked.
- 40 claims grew by more than 15 words after their first version. Some additions report an interim reading on the same question (I196 is one), so these aren't first-thought claims.
- Some rows are planning notes more than claims (e.g. H5, H163).

## What the grid covers

Filled cells cover **959 stat names** (spellings, not merged by meaning; CONSISTENCY 497, FINDINGS 462), **5 questions** (the five columns), **11 positions** (QB, RB, WR, TE, OL, DL, LB, DB, K/P, coach, team or unit) and **64 season ranges** with start years 1999 to 2024. Position comes from a word match; 751 of 2,140 filled cells name none. Era isn't a grid column: it was matched from the source row's text, and 1,301 filled cells state none (CONSISTENCY 1,253, FINDINGS 48).

**Blank cells existing code could measure.** These are upper bounds: each stat still needs its per-game or per-player table, and nothing was measured.

| Column | Blank: CONSISTENCY / FINDINGS | Code |
|---|---|---|
| repeat_within | 167 / 586 | `validation.consistency.consistency` (team, per game), `validation.stabilize` (players) |
| repeat_next | 73 / 585 | `validation.consistency.consistency`, `validation.owners.season_pairs` + `kept` |
| follows_mover | 323 / 553 | `validation.owners.kept`, `kept_interval` |
| forecasts | 177 / 158 | `baselines.crude.yardstick.score_input` (yards targets only) |
| belongs_to | 353 / 594 | none shared; only one-off splits inside experts |

## The 60-row hand check

20 nodes, 20 edges, 20 cells a draw, random, checked against the source rows. The plan's bar is 5% (3 errors). **Claude wrote the reader and judged the sample**, mostly from excerpts of each row, so it isn't a blind check.

| Draw | Errors | What was wrong (then fixed) |
|---|---|---|
| 1 | 6/60 (10%) | I1131 method "regression" from "shrinks"; I826 grain "play" from "each player's"; I416 pays "yes" on "killed for the pay"; H27's parent F3 was a project's own F3; a RB cell labelled with QB;RB;WR/TE; "0.19–0.46" read as 0 |
| 2 | 5/60 (8%) | I222 marked no pre-test text though it sat under its old id I201; CEO's % missed on H331, H299, H69; F951 "n/a" counted as filled |
| 3 | 5/60 (8%) | H189 Claude's 15% missed; H244 subject "RB" from "carry the least"; "season r 0.89" left without a number; two "trait, his" owners left blank |
| 4 | 5/60 (8%) | H251 grain "lineup" from the test's "lineups known before each game"; a "see CONSISTENCY.md" pointer counted as filled; "9 of 9 seasons" read as 9; two stated mover numbers left blank (F642, shotgun over expected) |
| 5 | **1/60 (1.7%)** | three "EPA a touch" rows lost whose they are (the Group column: TE, RB, WR) |

Draw 5's error was fixed after the draw, and the fix wasn't re-sampled. Its nodes 0/20, edges 0/20, cells 1/20. Across all five draws the edges had one error in total (draw 1).

## What the plan got wrong or didn't foresee

1. **Findings have no pre-test text.** "Words in the last version before the verdict" is empty for all 594, so a test on bets can use them only as parents.
2. **About 900 settled rows is high for what the test can use:** 819 hunch and idea rows have both pre-test text and a verdict date (679 with Claude's %), and that 819 still includes `untested` closures.
3. **Ids aren't stable.** 27 were renumbered, so matching on the id alone, as the task said, would have mixed rows. Matching also needs the text.
4. **Most links are written with the result** (1,672 of 2,585), so the usable family tree is thin: 520 children with pre-test text have no usable parent.
5. **"Real? held / failed / unclear" doesn't fit findings** (see above), and `pays` is `unknown` for many rows.
6. **The grid's five columns don't match the sources' tables one to one.** FINDINGS rarely states a repeat number with its kind, so most of its repeat cells are blank or unlabelled; many stats won't join across the two files by name.
