"""live-experts round 2: the 2026 weeks 1-13 replay of a step's new models into pcf-data/replay/
(never counted).

Run from pcf/: PYTHONPATH=src .venv/Scripts/python.exe projects/live-experts/explore/round2_replay.py 2 3
"""

# ruff: noqa: E501
from __future__ import annotations

import sys

from pcf.core.seal import seal
from pcf.validation import live

STEPS = {
    # step 2, with the participation forecasts player-opportunity reads
    "2": [*(m for m in live.MODELS if m[0] in ("td-expert", "opportunity-quality")),
          ("participation", "trees_week"), ("participation", "lasso_rest"),
          ("player-opportunity/next", ""), ("player-opportunity/ros", ""), ("qb-talent/live", "")],
    "3": [*(m for m in live.MODELS if m[0] == "availability"), ("environment/total", "")],
}  # fmt: skip

if __name__ == "__main__":
    seal()
    out = live.replay(list(range(1, 14)), models=[m for step in sys.argv[1:] for m in STEPS[step]], workers=4)
    print(out.folder)
