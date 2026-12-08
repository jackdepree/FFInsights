"""live-experts round 2: the 2026 weeks 1-13 replay of a step's new models into pcf-data/replay/
(never counted). `--local` writes to the local trial folder and pushes nothing.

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
    # step 4, with the forecasts vacated-live and game-replay read
    "4": [("availability", "next_logit"), ("elo", "margin"), ("vacated-live/live", ""),
          ("line-play/live", ""), ("dline-play/live", ""), ("game-replay/live", "")],
}  # fmt: skip

if __name__ == "__main__":
    seal()
    steps = [a for a in sys.argv[1:] if a != "--local"]
    models = [m for step in steps for m in STEPS[step]]
    out = live.replay(list(range(1, 14)), models=models, send="--local" not in sys.argv, workers=4)
    print(out.folder)
