# ruff: noqa: E501
"""I1542: the share of measured rows keeping their direction on 2025 Weeks 1-16, resampled by topic.

    python projects/retro/close_calls/count.py     # reads new_2025.txt, no data
"""

import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
TOPIC = {"H407": "absences", "H336": "absences", "H335": "injury", "H357": "defense", "H155": "defense", "H416": "run-pass",
         "H161": "coaches", "I1077": "coaches", "H184": "officials", "I87": "market", "I681": "market", "I193": "rosters"}
kept = {m[1]: m[2] == "yes" for m in re.finditer(r"^(\w+): 2025 alone .*keeps its lean: (yes|no)", (HERE / "new_2025.txt").read_text(encoding="utf-8"), re.M)}
assert set(kept) == set(TOPIC)
topics = sorted(set(TOPIC.values()))
k = np.array([sum(kept[i] for i in kept if TOPIC[i] == t) for t in topics], float)
n = np.array([sum(TOPIC[i] == t for i in kept) for t in topics], float)
w = np.random.default_rng(20261229).multinomial(len(topics), np.full(len(topics), 1 / len(topics)), 20000)
share = (w @ k) / (w @ n)
lo, hi = np.quantile(share, [0.05, 0.95])
print(f"kept {int(k.sum())} of {int(n.sum())} = {k.sum() / n.sum():.1%}; 90% range {lo:.1%} to {hi:.1%} ({len(topics)} topics); passes: {lo > 0.5}")
hunch = [kept[i] for i in kept if i.startswith("H")]
idea = [kept[i] for i in kept if i.startswith("I")]
print(f"hunches {sum(hunch)} of {len(hunch)}; ideas {sum(idea)} of {len(idea)}")
print(f"without the three near-zero rows (H155, H416, I1077): {sum(v for x, v in kept.items() if x not in ('H155', 'H416', 'I1077'))} of 9")
