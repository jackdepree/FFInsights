"""The plants (RULES.md): run quality or the absences are shuffled inside a group the model absorbs,
then a known size is put in. Nothing here reads how the real ones go with anything."""

import numpy as np
import pandas as pd
from fit import ABSENT, AWAY, Absent, Plain, cluster_weights, parts, shuffle
from team import SPECS, TARGETS, Z90, absences, effects, halves, load

DRAWS, INNER = 200, 60
# per SD of run quality, in the outcome's own units
SIZES = {
    "third-down distance": -0.15,
    "later-dropback distance": -0.15,
    "gained before third down": 0.008,
    "total": 0.004,
    "distance": 0.002,
    "box": 0.0005,
    "play action, how often": 0.0005,
    "play action, how well": 0.002,
}
MORE = {
    "play action": SIZES["play action, how often"] + SIZES["play action, how well"],
}
MORE["distance less box"] = SIZES["distance"] - SIZES["box"]
MORE["distance less play action"] = SIZES["distance"] - MORE["play action"]
MORE["box less play action"] = SIZES["box"] - MORE["play action"]
PER_MAN = {"run_over": -0.3, "third_dist": 0.1, "moved": -0.003}


def clear(v: np.ndarray, sign: float) -> bool:
    big = abs(v[0]) > Z90 * v[1:].std()
    return bool(big and (sign == 0 or np.sign(v[0]) == sign))


def plain(rows: list, frames, b) -> None:
    for spec in SPECS:
        for span in ("long", "short"):
            m = Plain(frames, spec, span)
            w = cluster_weights(m.n, INNER)
            b_span = b[span]
            size = np.zeros(len(TARGETS))
            for name, target in (
                ("third-down distance", "third_dist"), ("later-dropback distance", "drop_dist"),
                ("gained before third down", "early"), ("total", "moved"), ("distance", "dist"),
            ):
                size[TARGETS.index(target)] = SIZES[name]
            size[TARGETS.index("box_x")] = SIZES["box"] / b_span[0, 0]
            if span == "short":
                size[TARGETS.index("pa_x")] = SIZES["play action, how often"] / b_span[0, 1]
                size[TARGETS.index("pa_gain")] = SIZES["play action, how well"] / m.fake_rate
            for world, scale in (("planted", 1.0), ("nothing", 0.0)):
                rng = np.random.default_rng(11)
                found: dict = {}
                seen: dict = {}
                for _ in range(DRAWS):
                    p = shuffle(rng, m.group)
                    x = [m.x[d][p] for d in (0, 1)]
                    y = [
                        m.y[d] + np.outer(m.residual(d, x[d]), size * scale) for d in (0, 1)
                    ]
                    out = parts(m.slopes(w, x, y), b_span, span, m.fake_rate)
                    for what, v in out.items():
                        planted = SIZES.get(what, MORE.get(what))
                        if planted is None:
                            continue
                        found.setdefault(what, []).append(clear(v, np.sign(planted) * scale))
                        seen.setdefault(what, []).append(v[0])
                for what, hits in found.items():
                    rows.append(
                        {
                            "reading": spec, "span": span, "rows": m.n, "what": what,
                            "world": world, "planted": SIZES.get(what, MORE.get(what)) * scale,
                            "found": np.mean(hits), "mean": np.mean(seen[what]),
                        }
                    )
                print(spec, span, world, {k: np.mean(v) for k, v in found.items()}, flush=True)


def away(rows: list, a: pd.DataFrame) -> None:
    m = Absent(a)
    w = cluster_weights(m.n, INNER)
    size = np.array([PER_MAN[t] for t in AWAY])
    for world, scale in (("planted", 1.0), ("nothing", 0.0)):
        rng = np.random.default_rng(11)
        found = np.zeros((DRAWS, 2, len(AWAY)))
        seen = np.zeros_like(found)
        for i in range(DRAWS):
            x = m.x[shuffle(rng, m.group)]
            y = m.y + np.outer(m.residual(x).sum(axis=1), size * scale)
            s = m.slopes(w, x, y)
            for j in range(2):
                for k in range(len(AWAY)):
                    found[i, j, k] = clear(s[:, j, k], np.sign(size[k]) * scale)
                    seen[i, j, k] = s[0, j, k]
        for j, who in enumerate(ABSENT):
            for k, what in enumerate(AWAY):
                row = {
                    "reading": who, "span": "long", "rows": m.rows, "what": what, "world": world,
                    "planted": size[k] * scale, "found": found[:, j, k].mean(),
                    "mean": seen[:, j, k].mean(),
                }
                rows.append(row)
                print(row, flush=True)


def main():
    d = load()
    w = cluster_weights(int(d.game.max()) + 1, INNER)
    b = effects(d, w)
    rows: list = []
    away(rows, absences(d))
    plain(rows, halves(d), b)
    pd.DataFrame(rows).round(5).to_csv("plant.csv", index=False)


if __name__ == "__main__":
    main()
