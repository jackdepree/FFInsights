"""The seven-line gate on pocket 1.0's middle version. ``python gate11.py`` runs once, after
``search13.py freeze``.

The gate holds the ball for up to 8 s to watch the rush, so the quarterback's choice (``decide``)
is off here, and no try can end a play (``ps`` and ``psf`` 0, ``lr`` near 0)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import gate10
import shape2
import shape12


def main() -> None:
    frozen = json.loads(open("pocket_1.0.json").read())
    mid = dict(zip(frozen["names"], frozen["knobs"][frozen["ids"].index(frozen["middle"])], strict=True))
    knobs = {k: v for k, v in mid.items() if k not in ("q", "after", "hot", "bail")}
    knobs["psf"] = 0.0
    on = tuple(c for c in shape12.CHANGES if c != "decide")
    gate10.sim3 = SimpleNamespace(draws=shape12.draws)
    gate10.shape = SimpleNamespace(draws=lambda n, seed: {}, pick_path=shape2.pick_path)
    gate10.settings = lambda: [knobs]
    m = gate10.measure(on)
    gate10.show("1.0 middle", m)
    print(f"  left the pocket by 4 s: {100 * np.median(gate10.LEFT):.0f}% of plays")
    print(f"  interior blocked depth 2.5s {m['inner'][0]:.2f} | QB within {gate10.QB_NEAR:.0f} yd at 4s {100 * m['qb home'][0]:.0f}%")
    gate10.gate(m)


if __name__ == "__main__":
    main()
