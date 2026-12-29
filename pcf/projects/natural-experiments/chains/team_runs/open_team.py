"""Opens what the plants passed (plant.csv), with the zero checks and the plain version."""

import numpy as np
import pandas as pd
from fit import ABSENT, AWAY, Absent, Plain, cluster_weights, interval, parts
from team import SPECS, TARGETS, absences, effects, halves, load

ZERO = {"opp_third": "opponent's third-down distance", "opp_moved": "opponent's passing",
        "open_moved": "own passing before the first run"}


def main():
    d = load()
    b = effects(d, cluster_weights(int(d.game.max()) + 1, 400))
    frames = halves(d)
    p = pd.read_csv("plant.csv")
    ok = p[(p.world == "planted") & (p.found >= 0.6)]
    ok = set(zip(ok.reading, ok.span, ok.what, strict=True))
    rows = []

    def add(reading, span, what, v, n):
        point, lo, hi = interval(v)
        rows.append({"reading": reading, "span": span, "what": what, "point": point, "lo": lo,
                     "hi": hi, "rows": n})

    for spec in SPECS:
        for span in ("long", "short"):
            m = Plain(frames, spec, span)
            s = m.slopes(cluster_weights(m.n, 400))
            out = parts(s, b[span], span, m.fake_rate)
            have = {w for r, sp, w in ok if (r, sp) == (spec, span)}
            for what in have:
                add(spec, span, what, out[what], m.n)
            if "total" in have:
                add(spec, span, "epa (beside)", out["epa"], m.n)
            if {"total", "distance", "box"} <= have:
                add(spec, span, "distance less box (beside)", out["distance"] - out["box"], m.n)
                rest = out["total"] - out["distance"] - out["box"]
                add(spec, span, "everything else (beside)", rest, m.n)
            if have:
                for target, name in ZERO.items():
                    add(spec, span, "zero: " + name, s[:, TARGETS.index(target)], m.n)

    a = absences(d)
    m = Absent(a)
    s = m.slopes(cluster_weights(m.n, 400))
    for j, who in enumerate(ABSENT):
        for k, what in enumerate(AWAY):
            if (who, "long", what) in ok:
                add(who, "long", what, s[:, j, k], m.rows)
    m.y = a[["opp_third", "opp_moved", "open_moved"]].astype(float)
    m.y = m.y.fillna(m.y.mean()).to_numpy()
    s = m.slopes(cluster_weights(m.n, 400))
    for j, who in enumerate(ABSENT):
        for k, target in enumerate(ZERO):
            add(who, "long", "zero: " + ZERO[target], s[:, j, k], m.rows)

    out = pd.DataFrame(rows).sort_values(["reading", "span", "what"])
    out.round(5).to_csv("open.csv", index=False)
    print(out.round(4).to_string(index=False))

    # plain: one line an offense-season, the same games on both sides
    third = d[d.down == 3].groupby("offense").moved.mean().rename("third_converted")
    season = pd.concat(
        [
            d[d.run].groupby("offense").epa.mean().rename("run_epa"),
            d[d["drop"]].groupby("offense").moved.mean().rename("passing"),
            third,
            d[d.down == 3].groupby("offense").ydstogo.mean().rename("third_dist"),
        ],
        axis=1,
    )
    z = (season.run_epa - season.run_epa.mean()) / season.run_epa.std()
    print("\nplain, per SD of season run EPA,", len(season), "offense-seasons")
    for col in ("passing", "third_converted", "third_dist"):
        slope = np.polyfit(z, season[col], 1)[0]
        print(f"{col}: {slope:+.4f}  corr {np.corrcoef(z, season[col])[0, 1]:+.2f}")
    print("\nSD of run quality, yards a run:",
          round(float(np.mean([f.x.std() for f in frames])), 3))
    g = d[d.run].groupby(["offense"]).over20.mean()
    print("offense-season SD of yards beyond usual:", round(float(g.std()), 3))


if __name__ == "__main__":
    main()
