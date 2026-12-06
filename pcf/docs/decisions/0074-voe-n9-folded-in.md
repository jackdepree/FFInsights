# 0074: N9 folded into the VOE build (technical calls)

Date 2026-12-06. Source: the CEO's call, relayed by the build chat. Veto list; each reversible by rerunning `python -m pcf.experts.voe.n9`.

1. **I77 cells:** team-season by pass or run by down by a distance band (24 cells), folded by game into 4. Not a boosted-tree propensity: the exploration found no gain from nonlinear play models (F47), and a per-player forest was too slow for a night-batch idea.
2. **I77 shrink:** the value is A/(B+300), 300 being the defenders' constant, applied to all rotating groups. Not tuned.
3. **I77 rotating:** 10-70% of the side's plays in a team-season, groups RB, WR, TE, DL, LB (the idea row's "third receivers, second tight ends" cannot be ranked from free data).
4. **I77's comparison:** the plain on-off is the same estimator with no cells and no cross-fit.
5. **I78 events:** a starter (mean 0.5+ of the side's plays over the 6-8 games before), then under 5% for 4+ straight games within a season, cap 8 games. Donors fill missing weeks with their own mean; weights non-negative summing to one (a heavy sum row in non-negative least squares).
6. **I78's rating:** the shipped job value from the season before (QB: qb, RB: back, WR/TE: receiver, DL: rush, LB: run_d, DB: cover).
7. **I82's miss:** a per-group least-squares fit, walk-forward (the earlier-seasons check fits on the other seasons).
8. **Not run:** MLflow logging (nothing here enters the history table), a coverage test of the 80% ranges.

None changes what ships.
