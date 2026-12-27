# Whose run is it? A back against his own team's other backs (I1540, 2026-12-26)

**We can't show that the gap to a back's teammates says more about him than his whole runs do.** WAR
keeps paying him the whole run, so under the best supported credit James Conner is still 2nd for
2021-2024. The free data is too thin to settle it either way: next season's points a run are mostly
noise.

**One thing leans the CEO's way.** Of the lasting differences between backs' runs, only about a fifth
follows the back (0.20, range 0.00 to 0.40). The rest goes with the team: line, scheme, quarterback,
schedule.

**Say this first:** one season on its own reverses. For 2022, the gap's weight beside the whole run
is -1.11 (-2.13 to -0.11). It is one of eight small seasons, and leaving it out gives +0.29 (-0.18 to
+0.71).

Rules, written before any answer: [`TESTS_RULES.md`](TESTS_RULES.md).

## 1. The planted check: the forecast can't see it
Made-up points on the real backs and run counts ([`planted.txt`](planted.txt)). The test asked for
was a season-by-season forecast of next year's points a run. It finds a true 1% gain 13% of the time
or less, and a 3% gain 34% of the time. So by the shared rules **it was never opened**: no forecast
errors, no movers split, no teammate-quality-adjusted forecast. My own first rules file said I would
open it anyway; that was wrong and was struck out before anything was run.

A 1% gain only exists at all if a team's line and scheme don't carry into the next season. If they
do, the whole run already holds them.

## 2. The sharper test: not shown
All eight season pairs at once: next season's points a run on this season's whole run and on the gap
([`planted_better.txt`](planted_better.txt): found 62% of the time at the 1% size, 5% false alarms,
movers alone 22% so left closed). 426 pairs, EPA a run, 95% ranges, teams resampled
([`sharper.txt`](sharper.txt)).

| | Weight on next season | Range |
|---|---|---|
| **The gap, beside the whole run (the deciding number)** | **+0.11** | **-0.33 to +0.55** |
| The whole run, beside the gap | +0.36 | -0.05 to +0.75 |
| The whole run alone | +0.42 | +0.14 to +0.70 |
| The gap alone | +0.41 | +0.11 to +0.68 |
| Gap adjusted for how good the teammates are elsewhere | +0.12 | -0.31 to +0.54 |
| Gap with goal-line and short-yardage runs dropped | +0.22 | -0.20 to +0.65 |

- The two measures forecast about equally well on their own, and are too alike to pull apart.
- Shuffled gaps show nothing (200 shuffles: above zero 1.5% of the time).
- **A lead, not a result:** with his own runs held for down, distance, field and box also in, that
  number takes +1.22 (-0.15 to +2.41) and the plain whole run -0.81 (-1.98 to +0.52). Holding the
  situation may matter more than who his teammates are. Both ranges include zero.

## 3. When the lead back is out
The lead back: most backs' carries over the team's last 4 games, with 40%+. 356 games out (314
hurt, 42 not), 3,027 played ([`absence.txt`](absence.txt), [`absence_planted.txt`](absence_planted.txt)).

| | How much the backs' points a run fall, over the fake absences | 90% range | Found when planted at 0.02 |
|---|---|---|---|
| All absences | +0.014 EPA a run | -0.002 to +0.030 | 70% |
| Hurt | +0.008 | -0.008 to +0.024 | 64% |
| Rested, suspended, other | closed | | 20% |

- About a third of a point over a game's backs' carries (some 22), and not shown.
- **The fake absences were not quite nothing:** -0.004 (-0.008 to -0.001), so backs' runs drift a
  little better than the 4 games before even with the lead back playing. It is subtracted.
- **How much of the fall his own gap explains: can't see it** (a true half is found 24% of the time),
  so it stays closed.

## 4. How much of a run is the back's
From one back's seasons on different teams (the back) against two backs on the same team-season (the
team), situation held ([`share.txt`](share.txt)). Made-up draws recover a planted share within 0.25
in 88% or more.

**Back's share of the lasting differences: 0.20 (0.00 to 0.40).**

- It is a share of the differences between backs that last, not of each run's points.
- It probably leans low: the back's part must survive years and a move, while the team's part is
  measured inside one season.
- It doesn't clash with section 2. A back who stays keeps his team, so his whole run still forecasts.

## 5. The ranking, 2021-2024
The rule set beforehand: no credit passed, so **whole runs** rank the backs (the simpler, and WAR's).
Points over a replacement back, runs only, 72 backs with 200+ runs ([`ranking.txt`](ranking.txt)).
The other columns are description, not evidence.

| Back | Runs | **Whole runs (the ranking)** | WAR 7, with catches | Gap to teammates | Adjusted gap | Both, weighted as in section 2 |
|---|---|---|---|---|---|---|
| Derrick Henry | 1171 | **1** | 1 | 1 | 1 | 1 |
| James Conner | 829 | **2** | 2 | 24 | 27 | 4 |
| Jonathan Taylor | 996 | **3** | 5 | 3 | 3 | 2 |
| Christian McCaffrey | 665 | **4** | 3 | 11 | 9 | 3 |
| Saquon Barkley | 1049 | **9** | 12 | 2 | 2 | 6 |
| Austin Ekeler | 666 | **17** | 14 | 7 | 13 | 15 |
| De'Von Achane | 306 | **18** | 15 | 8 | 5 | 17 |
| Josh Jacobs | 1091 | **19** | 22 | 15 | 14 | 25 |
| Alvin Kamara | 871 | **46** | 48 | 4 | 6 | 42 |

- Measured only against teammates, all five backs the CEO named sit above Conner. That is the credit
  that agrees with him; nothing here shows it is the right one.
- Kamara moves most: his runs lost points (-0.036 a run), but the other Saints backs did worse.
- Conner's Arizona teammates ran nearly as well as he did (gap +0.014 a run).

## Checks and limits
- **Second build** ([`rebuild.py`](rebuild.py), [`rebuild.txt`](rebuild.txt)): the weights, the falls,
  the share and the ranking match; ranges differ only by resampling noise.
- **The planted world was changed twice** before any answer: no team carry-over, and a wider spread of
  backs (0.05-0.07 EPA a run). Both make the gap look easier to find, not harder.
- **The sharper test was chosen after the forecast's planted check**, before any real number. It asks
  whether the difference is real, not whether VOE or WAR would forecast better.
- **The share's made-up check** was re-run at the data's own spread after seeing the number.
- A coach's reasons for who carries aren't in the data. Score and clock aren't held.
- A teammate gap drops when the backup is good. The adjusted version barely changed Conner (24th to
  27th).

## Odds
I1540 (Claude, 35%, +1% less error): not scored, the forecast wasn't opened. Slope of the fall on the
gap (15%): not scored. A share the data can support (25%): it could.

**Nothing changes:** no VOE, WAR or `src/` change.

## Second reading: the CEO's three reasons held (run after everything above)
The CEO, 2026-12-26: "Coaches tend to take the lead back off the field when they believe the next rb
can pass protect better, when the lead back had multiple touches in a row so that they can rest, or
when they think that the next back is better at short yardage when there are little yards to go."

Also held: down with distance, score, quarter and last 2 minutes, shotgun; the runner's touches in a
row, coming on after another back's 2+, the drive's play number; short runs (1-2 to go or from the 3)
read with, without and alone ([`second.py`](second.py), [`second.txt`](second.txt), rules added after
the first answers). It decides nothing and has no second build. These are situations held, not a test
of why coaches swap.

**The answer doesn't change.**

| | First reading | With the three held |
|---|---|---|
| Gap beside the whole run | +0.11 (-0.33 to +0.55) | +0.12 (-0.33 to +0.55) |
| Back's share of lasting differences | 0.20 (0.00 to 0.40) | 0.20 (0.00 to 0.39) |
| Fall with the lead back out | +0.014 (-0.002 to +0.030) | +0.015 (-0.001 to +0.031) |
| Gap rank: Henry, Barkley, Kamara, Ekeler, Jacobs, Conner | 1, 2, 4, 7, 15, 24 | 1, 2, 4, 6, 17, 23 |

| The gap beside the whole run, by which runs the gap uses | Weight |
|---|---|
| All runs | +0.12 (-0.33 to +0.55) |
| Without short runs | +0.23 (-0.20 to +0.64) |
| Short runs alone (14% of runs) | -0.15 (-0.72 to +0.37) |

Short-yardage runs say the least about who a back is next season, though no row here is shown to
differ from zero.
