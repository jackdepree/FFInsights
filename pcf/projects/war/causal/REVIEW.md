# The causal tests, reviewed (Opus, 2026-12-26)

Branches, not merged yet: `claude/causal-backs-5fe173`, `claude/causal-neighbors-36d548`, `claude/causal-search-5c8803`. Nothing in VOE or WAR changes.

| Test | Result | After my check |
|---|---|---|
| **I1540**, a back against his teammates | Not shown. Beside his whole runs the gap's weight is -0.18 (-0.40 to +0.05), 1999-2024; the whole run's +0.54 (+0.34 to +0.72) | **Stands.** My own rebuild, no situation held ([`check_backs.py`](check_backs.py), 1,101 pairs): gap -0.05 (-0.10 to +0.02), whole run +0.24 (+0.15 to +0.33). The scales differ, the reading doesn't |
| **H383**, a new man and his neighbors | Proposed failed | **Failed in the secondary; can't be seen on the line.** A rookie in for a veteran: -0.07 yards a throw (-0.39 to +0.25). A collapse is ruled out, a dip of up to 0.25 isn't. Penalties are a thin stand-in for a lineman's play |
| **H382**, a deep threat and the light box | Proposed failed | **Failed for the box:** -0.014 men (-0.034 to +0.006) with personnel held. All plays read -0.026 (-0.041 to -0.011): real, a fortieth of a man. Yards can't be seen |
| **I1541, I1520, I1526**, complex methods | Can't see it, answers not opened | Stands. They see effects about three times the expected size, not the expected one |

## What this says about James Conner
- **The first look ([`../backs/CREDIT_NEXT.md`](../backs/CREDIT_NEXT.md)) isn't supported as a better credit.** It said WAR may be paying him for Arizona's run game. If so, his teammates' runs should say more about his next season than they do. Holding the situation doesn't lower him either: 5th to 1st of 53 in points a touch (description only).
- **But the team part isn't zero.** For a back's next season on a new team, about half of what sets backs apart comes along (0.49, 0.33 to 0.61, looked at after the answers). WAR's sizing step already cuts a back's value by roughly half for next season (0.41 to 0.67 in 2021-2024), the same amount for every back, so it can't move Conner down.
- **The limit:** backs who stay keep their line and scheme, so forecasting them can't separate the back from the team. Backs who move could, and there are too few (a real effect found 28% of the time, 26 seasons).

## What we learned about method
- Older seasons did what the CEO wanted from a bigger sample: the range got 47% narrower, and the test went from finding a 1% effect 62% of the time to 94%.
- Matching before and after on a noisy grade reads change where nothing changed (F1552). Every lineup test needs an unchanged group that reads zero.
- Not run: the CEO's ten cases ([`CEO_CASES.md`](CEO_CASES.md)), which wait for their number.
