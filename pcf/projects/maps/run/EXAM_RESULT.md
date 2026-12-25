# The run page's exam: the result

2026-12-24. **Unclear.** The page's readers forecast a hair better than the summary's, well inside the noise. Under [`EXAM_RULES.md`](EXAM_RULES.md) that is neither a win nor one of the two losses that stop the pages. Claude's odds of a win were 45%.

| Readers | Error (smaller is better) |
|---|---|
| With the page | 0.139 |
| With the summary of the lists | 0.145 |
| With nothing | 0.152 |
| Always saying 50% | 0.250 |

- **Page minus summary: -0.006** (90% interval -0.022 to +0.011).
- Page minus nothing: -0.013 (-0.028 to +0.001). Summary minus nothing: -0.008 (-0.027 to +0.008).
- **On the 15 cause claims the page had no edge** (+0.001, -0.024 to +0.026), though causes were its purpose.
- Two readers with the same material differed by 5 to 8 points a claim, and one no-material reader (0.138) beat both page readers.

## What the exam could and couldn't see
- **Only 7 of 30 claims were true; the rules aimed at about half.** Just 2 of the 15 cause claims were. All three groups doubted them, so there was little left to tell the groups apart.
- **A gap had to be about 0.017 to be clear**, more than the whole distance from nothing to the page.
- The readers already know football. The page has to add to that, not teach from zero.
- **For the next exam:** more claims, thresholds set nearer the likely size, and both directions of a claim in play. Decide this before the next page is written.

## Checks
The forecasts were committed before the answers were opened, and each reader's branch holds only its forecast. The strategy chat recounted 12 of the 30 answers with its own code ([`exam_score/recount.py`](exam_score/recount.py)): all 12 verdicts agree, 2 with small differences in the number. The other 18 rest on the session that wrote the claims; it recounted 6 of those itself. Scoring: [`exam_score/score.py`](exam_score/score.py), [`scores.txt`](exam_score/scores.txt).

## What the answers say about running (2016-2024)
Exam answers, not findings yet: one pass each, no shuffled copies. The claims, rules and answers are on `claude/run-exam-1d35da`.

| Answer | Size | Bears on |
|---|---|---|
| Backs gain more a carry in games a running QB starts than in games a pocket QB starts, same team and season | +0.35 yards (0.07 to 0.63); 23 team-seasons | H339, arrow 14. **Leans the CEO's way.** Play calls and opponents weren't held |
| Two or more starting linemen out: yards before contact | no change (+0.01, -0.17 to +0.18); 97 team-seasons | H331, arrow 7. Doesn't rule out a small loss |
| One guard or center out: stuffs | no change (+0.05 points, -0.70 to +0.80) | H328, arrow 7 |
| Heavier defensive tackles or lines | nothing on inside runs (0.01 yards; 0.05 points of stuffs) | weight isn't the front's or line's skill |
| A back's 16th carry on, beside his first 10 that day | 0.57 fewer yards (0.43 to 0.71) | goes together: late carries often come with a lead and a loaded box |
| Third or fourth and 1: sneak beside a handoff | converts 14.8 points more (12.1 to 17.6), 2022-2024 | goes together: teams choose when to sneak |
| Lead back out: how often the team runs | -0.8 points (-1.8 to +0.1) | the caller hardly changes, as with a missing lineman (arrow 8) |
