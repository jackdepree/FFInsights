"""Test 2's plants (RULES.md): the first-half run result is shuffled within an offense's season,
then a known effect is put in. Nothing here reads how real runs go with later passing."""

import numpy as np
import pandas as pd
from games import clear, drives, interval, plays, slopes, team_games, unit, within

DRAWS, INNER = 200, 60


def shuffle(rng, groups: np.ndarray) -> np.ndarray:
    """A permutation of the rows that stays inside each group."""
    out = np.empty(len(groups), int)
    out[np.lexsort((rng.random(len(groups)), groups))] = np.argsort(groups, kind="stable")
    return out


def run(name, draws_fn) -> dict:
    """draws_fn(rng) gives (stat, game, planted sign); found = clear of zero on that side."""
    found = 0
    points = []
    rng = np.random.default_rng(11)
    for i in range(DRAWS):
        stat, game, sign = draws_fn(rng)
        point, boots = interval(stat, game, np.ones(len(game)), draws=INNER, seed=i)
        point, boots = float(point), boots.astype(float)
        points.append(point)
        hit = clear(point, boots)
        found += hit and (sign == 0 or np.sign(point) == sign)
    res = {"test": name, "found": found / DRAWS, "mean": float(np.mean(points))}
    print(res, flush=True)
    return res


def main():
    d = plays()
    t = team_games(d)
    print(len(t), "team-games;", int(t.pa_rate.notna().sum()), "with play action")
    fe = [t.off.to_numpy(), t.def_.to_numpy()]
    g = t.g.to_numpy()
    rows = []

    def total(y_col, c_col, tau):
        sd = unit(t.run1.to_numpy(), fe)

        def draw(rng):
            p = shuffle(rng, t.off.to_numpy())
            x = t.run1.to_numpy()[p] / sd
            res = within(x[:, None], fe, np.ones(len(t)))[:, 0]
            y = t[y_col].to_numpy() + tau * res
            xs = np.column_stack([x, t[c_col], t.home])
            return (lambda w: slopes(y, xs, fe, w)[0]), g, np.sign(tau)

        return draw

    for y_col, c_col, tau in (("fd2", "fd1", 0.01), ("epa2", "epa1", 0.02)):
        rows.append(run(f"total {y_col} planted {tau}", total(y_col, c_col, tau)))
        rows.append(run(f"total {y_col} nothing", total(y_col, c_col, 0.0)))

    def big(tau):
        sd = unit(t.big_part1.to_numpy(), fe)

        def draw(rng):
            p = shuffle(rng, t.off.to_numpy())
            x = t.big_part1.to_numpy()[p] / sd
            rest = t.rest1.to_numpy()[p]
            res = within(x[:, None], fe, np.ones(len(t)))[:, 0]
            y = t.fd2.to_numpy() + tau * res
            xs = np.column_stack([x, rest, t.fd1, t.home])
            return (lambda w: slopes(y, xs, fe, w)[0]), g, np.sign(tau)

        return draw

    rows.append(run("breakaway planted 0.01", big(0.01)))
    rows.append(run("breakaway nothing", big(0.0)))

    # the three paths, each planted alone
    sub = {
        "third": (t.dropna(subset=["third2", "box2"]), "third2", ["box2"], 0.004),
        "box": (t.dropna(subset=["third2", "box2"]), "box2", ["third2"], 0.0015),
        "play action": (
            t.dropna(subset=["third2", "box2", "pa_rate"]), "pa_rate", ["third2", "box2"], 0.0015
        ),
    }
    for name, (s, m, others, path) in sub.items():
        s = s.reset_index(drop=True)
        sfe = [pd.factorize(s.off)[0], pd.factorize(s.def_)[0]]
        sg = pd.factorize(s.g)[0]
        one = np.ones(len(s))
        base = np.column_stack([s[m], s[others], s.fd1, s.home])
        b = slopes(s.fd2.to_numpy(), base, sfe, one)[0]
        sd = unit(s.run1.to_numpy(), sfe)
        print(f"{name}: one unit of {m} goes with {b:+.4f} of first-down share")

        def draw_path(size, s=s, sfe=sfe, sg=sg, m=m, others=others, b=b, sd=sd):
            def draw(rng):
                p = shuffle(rng, sfe[0])
                x = s.run1.to_numpy()[p] / sd
                res = within(x[:, None], sfe, np.ones(len(s)))[:, 0]
                med = s[m].to_numpy() + size / b * res
                y = s.fd2.to_numpy() + size * res
                med_x = np.column_stack([x, s.fd1, s.home])
                y_x = np.column_stack([x, med, s[others], s.fd1, s.home])

                def stat(w):
                    return slopes(med, med_x, sfe, w)[0] * slopes(y, y_x, sfe, w)[1]

                return stat, sg, np.sign(size)

            return draw

        rows.append(run(f"path {name} planted {path}", draw_path(path)))
        rows.append(run(f"path {name} nothing", draw_path(0.0)))

    # the drive as the unit
    dr = drives(d)
    print(len(dr), "drives")
    dfe = [dr.tg.to_numpy()]
    dw = dr.n_drop.to_numpy(float)
    sd = unit(dr.earlier.to_numpy(), dfe)

    def drive(tau):
        def draw(rng):
            p = shuffle(rng, dr.ts.to_numpy())
            q = shuffle(rng, dr.ts.to_numpy())
            x = dr.earlier.to_numpy()[p] / sd
            later = dr.later.to_numpy()[q] / sd
            res = within(x[:, None], dfe, dw)[:, 0]
            y = dr.fd.to_numpy() + tau * res

            def stat(w):
                return (
                    slopes(y, x[:, None], dfe, w * dw)[0] - slopes(y, later[:, None], dfe, w * dw)[0]
                )

            return stat, dr.g.to_numpy(), np.sign(tau)

        return draw

    rows.append(run("drive planted 0.01", drive(0.01)))
    rows.append(run("drive nothing", drive(0.0)))
    pd.DataFrame(rows).round(4).to_csv("plant_runs.csv", index=False)


if __name__ == "__main__":
    main()
