# ruff: noqa: E501
"""H336 again with "good lineman" built only from contracts signed before the season (asked for after the
2025 read, so it is a reading beside the scored row, not the score).

The scored row takes a lineman's latest contract signed in or before the season, which lets an extension
signed during the season count. The contract file holds the year only, so this takes years before the
season, which also leaves out that spring's signings.

    CC_NEW=2025 python projects/retro/close_calls/h336_pre.py
"""

import n30
import reader as R

n30._common()
import n30_h336 as H

seasons = list(range(2022, 2025)) if R.MODE == "old" else [R.NEW]
H.pay = lambda g, season: ([p for y, p in H.contracts.get(g, []) if y < season] or [None])[-1]
value, n = n30.h336(seasons)
print(f"H336, contracts before the season, {R.MODE}: {value:+.4f} on {n} games")
