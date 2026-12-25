# Angle 2, the family tree: its rules

2026-12-25, before any outcome is compared with any trait. The CEO: "Yes, test the family tree and merge both branches". The grid passed, so this isn't the backup any more. **It's the only test of the CEO's claim about order and difficulty** (H342). [`PLAN.md`](PLAN.md) stage 2, [`REVIEW1.md`](REVIEW1.md) and [`REVIEW2.md`](REVIEW2.md) hold; where they differ, this file wins.

## Two questions, answered apart
1. **Family (I1217):** does what an idea grew from, and how its siblings did, help forecast whether it holds?
2. **Difficulty (I1218):** do Opus's blind scores (how obvious, how much it builds on, how much computing) help forecast it?

## The rows
- Hunches and ideas in `nodes.csv` with pre-test words and a verdict. Findings are only parents: a finding "held" when its statement is true, even a negative one, so its class isn't a win. Give findings their own input.
- **The outcome** is `verdict_class`: held = 1, failed = 0. Unclear rows are left out of the main score, and a second reading counts them as a half. A third reading uses `real`. Untested and unknown rows are dropped.
- Left out: the 26 `number_added_later` rows and the 6 `duplicate_text` rows in `rank_flags.csv`. The 55 `quotes_first_look` rows stay, with a yes/no input; the result is also given without them.
- Difficulty: `rank/rank.csv`, joined through `rank_key.csv`.

## The split, by verdict date
| Part | Dates |
|---|---|
| Train | to 2026-12-09 |
| Tune | 2026-12-10 to 2026-12-15 |
| Final, scored once | 2026-12-17 to 2026-12-24 |

**What a row may know:** only verdicts written before the commit that holds its pre-test words (`pre_commit`'s time, strictly earlier). This covers the parents' record, the siblings' record, the kind's past rate and the nearest past rows. Ideas decided together in one commit can't inform each other. Only `usable` links count. Model weights are fixed after the tuning part; the records above keep updating by date through the final part, inside the code, without printing any final verdict.

## The models, simplest first
0. **The rival:** how often that kind (hunch or idea) has held so far, shrunk toward the overall rate.
1. The rival, with the parents' and siblings' record shrunk toward it.
2. A logistic: kind, date, subject, level, steps, the first-look flag, family inputs, difficulty inputs.
3. Model 2 with the nearest past rows by wording (word counts, nothing downloaded).
4. A small graph network, trained from scratch on this computer.

Pick on the tuning part. A tie goes to the simpler one. The chosen one is **the full model**. Freeze four versions of it: neither block, family only, difficulty only, both.

**Claude's odds** are the second rival, on rows that have them. A fifth frozen version adds Claude's odds to the full model.

## Checks before scoring
- **Fake families:** 19 trees where each child gets random parents of the same kind and nearly the same date. **Fake difficulty:** 19 shuffles of the three scores together, within kind and date.
- **A planted effect, for each block:** draw outcomes where the family (then the difficulty) moves the chance by 10 and by 20 points, on the real rows, dates and links. Report how often the whole pipeline finds it on a part the size of the final one. At least 50 draws each.
- **If a 20-point effect is found less than 60% of the time, a miss on that question is "unclear", not "failed".**

## The verdicts
Error is squared error of the chance. Intervals are 95%, resampling whole verdict dates. The final part has only about seven dates, so also resample date-by-project groups, and count the dates won.

- **Family helps** if "both" beats "difficulty only" with both intervals clear of zero, and beats all 19 fake trees.
- **Difficulty helps** if "both" beats "family only" the same way, and beats all 19 fake shuffles.
- **The tree works** if the full model beats the kind's past rate with both intervals clear.
- **It beats Claude** if it does the same against Claude's odds. **It adds to Claude** if the fifth version beats Claude's odds alone.
- Family is also read on only the final rows with a usable parent. Without enough of those it can't be judged.

## The steps
1. Commit `METHOD.md`, the inputs and the split, before fitting anything.
2. Train and tune. Run the checks. Freeze every final forecast, and forecasts for all open rows. Commit.
3. **Stop. The strategy chat checks for leaks.**
4. Score the final part once.

Forecasts for the open rows are kept and scored as those tests close. H328, H331 and H339 don't count as fresh. **A forecast is never logged as a finding.**

## What this can't show
Claude wrote most of these ideas and we chose what to follow up, so the model learns our habits as well as football. A harder idea is also usually a later one, when our tests were stricter; that's why date is in every version. If this fails, we stop: no third angle without the CEO.

## Odds (Claude, 2026-12-25, before any outcome was compared)
I1217's stay as written in PLAN.md. I1218: 30% that difficulty helps; middle 0.002 less squared error (80% 0.004 worse to 0.010 better).
