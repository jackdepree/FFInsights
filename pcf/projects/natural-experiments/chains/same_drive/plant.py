"""The plants (RULES.md): the run result is shuffled inside the offense-game (the season for (c)),
then a known size is put into each target. Nothing here reads how real runs go with passing."""

import numpy as np
import pandas as pd
from sd import TARGETS, Z90, build, effects, paths, plays, weights

DRAWS, INNER = 200, 60
# per SD of x: total, distance, box, play action
SIZES = {
    "same": (0.05, 0.05, 0.002, 0.002),
    "next": (0.008, 0.0, 0.0015, 0.0015),
    "before": (0.006, 0.003, 0.0015, 0.0015),
    "next_any": (0.008, 0.0, 0.0015, 0.0015),  # beside (b); selected
}
SHOWN = [
    "total", "distance", "box", "play action", "distance less box", "distance less play action",
]


def shuffle(rng, groups: np.ndarray) -> np.ndarray:
    out = np.empty(len(groups), int)
    out[np.lexsort((rng.random(len(groups)), groups))] = np.argsort(groups, kind="stable")
    return out


def main():
    d = plays()
    models = build(d)
    w = weights(int(d.game.max()) + 1, INNER)
    b = effects(d, w)
    print("box, fake effects:", {k: v[0].round(4).tolist() for k, v in b.items()}, flush=True)
    rows = []
    for name, size in SIZES.items():
        for span in ("short", "long"):
            m = models[name, span]
            groups = m.group if m.group is not None else m.ctrl[:, :-4] @ 2 ** np.arange(
                m.ctrl.shape[1] - 4
            )
            groups = np.unique(groups, return_inverse=True)[1]
            b0 = b[span][0]
            planted = np.zeros(len(TARGETS))
            planted[TARGETS.index("moved")] = size[0]
            planted[TARGETS.index("dist")] = size[1]
            planted[TARGETS.index("box_x")] = size[2] / b0[0]
            if span == "short":
                planted[TARGETS.index("pa_x")] = size[3] / b0[1]
            sizes = {"total": size[0], "distance": size[1], "box": size[2], "play action": size[3]}
            sizes["distance less box"] = size[1] - size[2]
            sizes["distance less play action"] = size[1] - size[3]
            for world, scale in (("planted", 1.0), ("nothing", 0.0)):
                rng = np.random.default_rng(11)
                found = {}
                seen = {}
                for _ in range(DRAWS):
                    x = m.x[shuffle(rng, groups)]
                    y = m.y + np.outer(m.residual_x(x), planted * scale)
                    out = paths(m.slopes(w, x, y), b[span], span)
                    for what in SHOWN:
                        if what not in out:
                            continue
                        v = out[what]
                        clear = abs(v[0]) > Z90 * v[1:].std()
                        sign = np.sign(sizes[what]) * scale
                        found.setdefault(what, []).append(
                            clear and (sign == 0 or np.sign(v[0]) == sign)
                        )
                        seen.setdefault(what, []).append(v[0])
                for what, hits in found.items():
                    row = {
                        "reading": name, "span": span, "rows": m.n, "what": what, "world": world,
                        "planted": sizes[what] * scale, "found": np.mean(hits),
                        "mean": np.mean(seen[what]),
                    }
                    rows.append(row)
                    print(row, flush=True)
    pd.DataFrame(rows).round(4).to_csv("plant.csv", index=False)


if __name__ == "__main__":
    main()
