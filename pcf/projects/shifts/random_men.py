# ruff: noqa: SIM115, E731, E501, E741, E402
from pathlib import Path

import numpy as np
import yaml

from pcf.config import get_config
from pcf.validation import on_off as O


def need(a, m=""):
    if not a:
        raise SystemExit(m)


card = (
    yaml.safe_load(open("projects/autopilot/cards/proof/F1192.yaml"))
    if Path("projects/autopilot/cards/proof/F1192.yaml").is_file()
    else None
)
from pcf.validation import kit

card = kit.check_card(card)
d = O.build(card, get_config().zone("outputs").parent, card["seasons"]["test"], need)
real = O.judge(d, card)
print({k: real[k] for k in real if k in ("gain", "gap", "lo", "hi", "beaten", "best_copy")})
g = []
for i in range(300):
    r = O.fit(d, O.draw(d, 50_000 + i))
    g.append(r.get("gap", r.get("gain", r.get("extra"))))
g = np.array(g, float)
R = real.get("gap", real.get("gain"))
print(
    "300 copies: mean",
    g.mean().round(4),
    "sd",
    g.std().round(4),
    "share at or above the real one",
    (g >= R).mean(),
)
