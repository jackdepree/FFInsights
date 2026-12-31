# The chosen version's recipe, written before 2025 is opened

2026-12-31. Rules: [`RULES.md`](RULES.md). Steps 2018-2024 are done; only `plain` was kept.

**It is not a winner.** It is ahead of v4 on the movers' own rates, but behind by 0.001 on the
movers' team outcome, where the rule asked for ahead by the point. It is looked at on 2025 as the
one kept step, which the rules allow one of.

**`plain`, per defender-season:** credit = half his hit-or-sack plays + half his PFR pressures
(pressures times that season's league ratio of hit-or-sack plays to pressures). Value = (credit
less his group's credit rate x his pass snaps) / (pass snaps + 300). Groups DL, LB, DB as VOE has
them. Code: [`core.py`](core.py), `ratings(g, "plain")["plain"]`.

**2025 run:** `PR_NEW=2025 python .../confirm.py plain plain`: ratings from 2024, outcomes 2025
weeks 1-16, `plain` and `v4`, A and B. Once. Nothing changes after it.
