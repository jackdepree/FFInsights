# Draft slot: exploration, first look (2026-12-10)

> The CEO, 2026-12-10: "Please start to test all three." Script [`explore/first_look.py`](explore/first_look.py), output [`explore/first_look.txt`](explore/first_look.txt). Pass rules and odds were written in `HUNCHES.md` and `IDEAS.md` before the run (commit f68c4ef). The 2025 vault stayed sealed.

**Go.** Draft position carries a large, smooth signal for usage at every position, and five of the eight bets held. The causal part, a jump at the round line, didn't show in rookie year. Whether there's a project beyond a rookie usage prior is the CEO's call (question 1).

## What we expected, and what went against it

The frame was a price tag: a large, smooth quality part, and a small or invisible sunk-cost jump at the round line. **That held:** no round line moves rookie usage beyond the placebo lines, and pick position explains a lot (the matching lines are one each below). Three things went against the frame:

1. **A gap at the round 1/2 line in years 3 and 4, with the opposite sign to sunk cost.** The first six picks of round 2 play *more* than the last six of round 1 by year 3: +0.19 of a starter's usage (90% +0.06 to +0.32) as plain means, +0.37 by the local fit, beyond 95% of the placebo lines. Rookie and year-two gaps are small and inside the noise. **The round line also flips the drafting team:** the last six picks of round 1 belong to teams that won 62% the season before, and the first six of round 2 to teams that won 34%. Controlling for that doesn't remove the gap (it grows to +0.32), but the two are nearly the same variable at the line, so the control can't separate them. Read as **unclear**, and logged as I741.
2. **Pick position helps more than I bet:** +38% of the squared error beside position alone, against my range of +10% to +35% (I740).
3. **Tight ends don't start below their slot; they start at it and then grow the most** (H219, below).

## The data and the definitions

- **3,065 drafted players**, classes 2013-2024 (snap counts start in 2013), 2,488 with a rookie snap. A player with no snap row counts 0, so busts stay in.
- **Usage** is his share of his team's regular-season snaps on his side (offense, defense; special teams for kickers, punters and long snappers), summed over the season. **Relative usage** divides it by the median usage of his group's starters (the top-N per team-season: QB 1, RB 1, WR 3, TE 1, OL 5, interior DL 2, edge 2, LB 2, DB 5, specialists 3). Benchmarks: QB 0.91, OL 0.86, DB 0.73, LB 0.71, edge 0.66, TE 0.65, WR 0.63, interior DL 0.54, RB 0.52, specialists 0.32.
- **Positions come from the draft table,** grouped into ten. The rosters call most of the front seven "DL" or "LB" (DE and OLB are only about a sixth of them), so roster labels would have hidden the edge rushers. A technical call, disclosed: the benchmark therefore uses drafted players only, and leaves undrafted starters out.

## The noise ceiling

- **The target is solid.** Rookie usage in odd weeks against even weeks: r 0.95, so a season's reliability is 0.97.
- **The room:** on classes 2021-2024, fit on 2013-2020, position alone explains 4% of relative rookie usage; pick and position together explain 41%. **Most of the rest is real** (the target is 97% reliable), so 55% of the variance is left for things the draft doesn't say: the depth chart he joins, injuries, his play.
- **Fitting noise is small:** resampling the training rows moves a forecast by 0.02, against the target's spread of 0.40.

## The verdicts

| | Claim | The CEO | Claude | Verdict | The numbers |
|---|---|---|---|---|---|
| **H215** | A usage jump at a round line | 40% | 20% | **Failed** | Rookie year: no line beyond the placebo lines (95th percentile 0.18). Round 1/2 +0.12 (90% -0.01 to +0.29); plain means +0.04 (-0.06 to +0.15); bandwidth 8 gives +0.01, 16 gives +0.15 |
| **H216** | Early-round usage differs by position | 30% | 85% | **Held** | Rounds 1-3, relative usage: WR 0.73, OL 0.68, DB 0.67, interior DL 0.65, RB 0.63, TE 0.58, LB 0.56, QB 0.55, edge 0.52. Between-group variance 0.0053 against 19 copies' max 0.0030; 11 pairs of positions with intervals apart |
| **H217** | The pick curve bends by position | 20% | 55% | **Held** | Position x pick adds +2.1% (90% +0.7 to +3.5) held out, against 19 copies' max +0.4%. QBs (-0.17 a log pick) and edge rushers (-0.19) have the flattest slopes; backs (-0.31), TEs (-0.30) and receivers (-0.29) the steepest. **The CEO's example holds:** receivers sit above their round's mean in rounds 1, 2 and 3 (0.89 against 0.82; 0.77 against 0.67; 0.54 against 0.46) |
| **H218** | Year two follows draft capital more than year one | 40% | 35% | **Failed** | Spearman with pick: year one -0.59, year two -0.54 (2,808 players); year two weaker by 0.04 (90% 0.02 to 0.06). Weaker at every position; tight ends drop most (-0.67 to -0.51) |
| **H219** | Some positions (TEs) start low and grow into their slot | 60% | 70% | **Failed as worded, real in part** | No position passes every part. **Tight ends grow the most:** +0.13 of a starter's usage from year one to three (90% +0.08 to +0.18), the largest of any position, but they start at their pick's expectation (-0.02, -0.05 to +0.01), not below it. Linemen, edge rushers and linebackers start below (-0.04, -0.13, -0.09) and grow (+0.06 to +0.07), within what shuffled copies produce. QBs start far below (-0.27) and never catch up |
| **H220** | Draft capital goes disproportionately to some positions (QBs) | 90% | 95% | **Held** | Share of draft value over share of starting spots (the Jimmy Johnson chart, classes 2000-2024): QB 2.56 (2.29 to 2.83), RB 1.75, edge 1.55, LB 1.21, interior DL 1.15, WR 1.08, TE 0.97, DB 0.88, OL 0.84 (specialists 0.03). On a curve of career value by pick, QB is 1.32 and RB 2.02 |
| **I739** | H219's plain twin: every rookie grows into his slot | | 45% | **Held** | Pooled, rookies sit 0.036 below their pick's career expectation (-0.046 to -0.026), then +0.037 in year two; +0.055 from year one to three, the same players |
| **I740** | H217's plain twin: pick predicts usage beside position | | 97% | **Held** | +38% of the squared error (+33 to +43), held out on 2021-2024 |

**A disclosed change to H220's rule.** The rule said starting spots from snap counts (usage 0.5+). Because roster labels hide edge rushers, the main reading uses fixed starting spots (25 a team, the counts above). The measured spots, from drafted players, give QB 2.17 and the same verdict.

**Sizes against the ranges written first:** H217's receiver premium, H218's gap, H220's QB ratio and I739's year-one gap landed inside. I740 was above (+38% against +10% to +35%). H219's tight ends were above (-2 points against -20 to -3). H215's round 1/2 jump had the opposite sign to my bet, and was larger.

## Method 3: the difference in discontinuities around the 2011 wage scale

- **The outcome** is the share of his team's games he started on the depth chart, which tracks snap usage (r 0.79, rookies 2013-2024). The rookie starter share is steady across classes (0.12 to 0.20). **2004 is left out:** its depth charts list no rookie as a starter, which is a data gap, not football.
- **Before 2011** (2002-2010, 191 players near the line): round 1/2 jump +0.11 (90% -0.04 to +0.31). **From 2011:** +0.16 (-0.01 to +0.30).
- **The change across 2011: +0.05 (90% -0.19 to +0.28).** The rookie wage scale didn't change the line's jump, and neither era has a clear one. That is what sunk cost predicts if there's little of it, but the interval is wide enough to hide a moderate effect either way.

## The case against

- **The round line isn't a clean experiment in the NFL.** It flips the drafting team from the best to the worst (62% against 34% wins), so a jump there mixes the pick's effect with the roster's openings. The textbook NBA result had the same problem to a lesser degree. Any build that wants the causal part needs a design that holds the team fixed (I741).
- **"Usage" counts busts at zero and ignores injuries.** A player hurt all year counts as unused, which a coach didn't choose.
- **Relative usage leans on a benchmark of drafted starters,** so groups with many undrafted starters (DB, OL) have benchmarks set a little high.
- **H219's verdict depends on the copies' rule:** taking the largest change of any of the ten groups in each shuffled copy is strict (the small specialist group swings widely). Against each group's own copies, tight ends pass the growth part (+0.13 against +0.10), but still fail the "start low" part.
- **H220's value curve is approximate:** the Jimmy Johnson chart is read off its published points and interpolated.

## What it means

- **For the CEO's question, what a draft pick causes:** not much at the line that free data can see. Most of what the pick says is the scouts' read of quality, smooth pick by pick.
- **For forecasts:** pick, position and career year make a strong rookie and second-year usage prior (41% of the held-out variance from two inputs). Tight ends, linemen, edge rushers and linebackers grow into their slots, while quarterbacks drafted high often sit. That prior is what `player-opportunity`'s rookie rows and `prospects` would read.
- **What not to redo:** a plain discontinuity at the round line on usage. It's run, and the line is confounded with the team.

## The backlog look

Open ideas that fit this data: **I531** (the drafting team's vacated opportunities beside draft capital; home `player-opportunity`), **I205** (draft round in the life table; home `career-snaps`), **I732** (the combine sets every rookie's codes; D11) and **I738** (guaranteed money; D11). None was run here, since each has its own home. I531 is the natural next test: if a pick's usage depends on the openings he joins, the vacated snaps should explain much of the 55% the draft leaves.

## New idea

- **I741** (Claude, 45%): late first-round picks lose snaps to early second-rounders by year three, beyond the teams' records. Test it within team: the same teams' round-1 and round-2 picks in the same drafts, years 1-4, so team quality is held fixed. Home: draft-slot's brief.
