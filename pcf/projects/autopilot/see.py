# ruff: noqa: E501
"""Can our data see it? A planted check for each saved table the kit can read, written to see.json
for `gaps.py`. No card's answer is read: the added column (or label) is random.

    PYTHONPATH=src python projects/autopilot/see.py"""

import json
from pathlib import Path

import yaml

from pcf.config import get_config
from pcf.validation import kit, on_off

H = Path(__file__).resolve().parent
ROOT = get_config().zone("outputs").parent
SIZES = (0.0025, 0.005, 0.01)


def columns(card_file: str, side: str | None, test: list[int]) -> dict:
    """Found rate of a planted gain of each size through one random column."""
    raw = yaml.safe_load((H / "cards" / "noise" / card_file).read_text(encoding="utf-8"))
    if side:
        raw["target"]["where"] = {"side": side}
    raw["seasons"] = {**raw["seasons"], "test": test, "exam": []}
    card = kit.check_card(raw, effect_rule=False)
    d, base, add = kit.build(card, ROOT, test)
    return {f"{100 * e:g}%": kit.power(d, base, add, card | {"effect": e}) for e in SIZES}


def plays(card_file: str, sizes: tuple[float, ...]) -> dict:
    card = kit.check_card(
        yaml.safe_load((H / "cards" / "noise_on_off" / card_file).read_text(encoding="utf-8")),
        effect_rule=False,
    )
    d = on_off.build(card, ROOT, card["seasons"]["test"], kit.need)
    return {f"{e:g}": on_off.power(d, card | {"effect": e}, kit.PLANTS) for e in sizes}


test = [2020, 2021, 2022, 2023, 2024]
out = {
    "WAR units, offense": {"ref": "0.5%", "found": columns("N01.yaml", "o", test)},
    "WAR units, defense": {"ref": "0.5%", "found": columns("N01.yaml", "d", test)},
    "player games": {"ref": "0.5%", "found": columns("N11.yaml", None, test)},
    "plays, pressure on/off": {"ref": "0.01", "found": plays("M01.yaml", (0.005, 0.01, 0.015))},
    "plays, yards a run on/off": {"ref": "0.1", "found": plays("M02.yaml", (0.05, 0.1, 0.15))},
}
(H / "see.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="")
for k, v in out.items():
    print(k, v["found"], flush=True)
