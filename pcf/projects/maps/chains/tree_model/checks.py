"""The planted-effect check, through the whole pipeline. Every outcome here after train and tune is
drawn, not real. Run: python checks.py [draws]. Writes planted.csv."""
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

from common import Data, day_project, known, outcomes
from features import Static
from pipeline import boot, run
from worlds import N_FAKES, fake_difficulty, fake_links, planted

SETTINGS = [("family", 0.0), ("family", 0.1), ("family", 0.2), ("family", 0.4),
            ("difficulty", 0.1), ("difficulty", 0.2), ("difficulty", 0.4)]
G = {}


def start():
    data = Data()
    G.update(data=data, S=Static(data), V=known(data), y=outcomes(data), groups=day_project(data),
             links=[fake_links(data, s) for s in range(N_FAKES)])
    G["D"] = [fake_difficulty(data, G["S"].D, s) for s in range(N_FAKES)]


def one(job):
    block, size, draw = job
    data, S = G["data"], G["S"]
    V, y = planted(S, G["V"], G["y"], block, size, draw)
    res = run(S, V, data.links, S.D, y)
    final = (data.rows.part.to_numpy() == "final") & ~np.isnan(y)
    days, groups = data.rows.verdict_date.to_numpy()[final], G["groups"][final]
    truth = y[final]

    def sq(p):
        return (p[final] - truth) ** 2

    both = sq(res["versions"]["both"])

    def clear(other):
        gain = sq(other) - both
        return boot(gain, days)[0] > 0 and boot(gain, groups)[0] > 0, float(gain.mean())

    out = {"block": block, "size": size, "draw": draw, "pick": res["pick"], "final_rows": int(final.sum())}
    for name, other in (("family", res["versions"]["diff"]), ("difficulty", res["versions"]["family"]),
                        ("tree", res["preds"][0])):
        out[name + "_clear"], out[name + "_gain"] = clear(other)
    linked = np.array([len(l) > 0 for l in data.links])[final]
    gain = (sq(res["versions"]["diff"]) - both)[linked]
    out["parent_rows"] = int(linked.sum())
    out["family_parent_clear"] = boot(gain, days[linked])[0] > 0 and boot(gain, groups[linked])[0] > 0
    # the fakes, only where the intervals already cleared, stopping at the first that does as well
    for name in ("family", "difficulty"):
        found = out[name + "_clear"]
        for s in range(N_FAKES) if found else []:
            links, D = (G["links"][s], S.D) if name == "family" else (data.links, G["D"][s])
            fake = run(S, V, links, D, y)["versions"]["both"]
            if sq(fake).mean() <= both.mean():
                found = False
                break
        out[name + "_found"] = found
    return out


def main(draws=50):
    jobs = [(b, s, d) for b, s in SETTINGS for d in range(draws)]
    with Pool(8, initializer=start) as pool:
        out = []
        for k, r in enumerate(pool.imap_unordered(one, jobs), 1):
            out.append(r)
            if k % 25 == 0:
                print(k, "of", len(jobs), flush=True)
    t = pd.DataFrame(out).sort_values(["block", "size", "draw"])
    t.to_csv("planted_draws.csv", index=False, float_format="%.5f")
    s = t.groupby(["block", "size"]).agg(
        draws=("draw", "size"), final_rows=("final_rows", "mean"), parent_rows=("parent_rows", "mean"),
        family_found=("family_found", "mean"), family_clear=("family_clear", "mean"),
        family_gain=("family_gain", "mean"), family_parent_clear=("family_parent_clear", "mean"),
        difficulty_found=("difficulty_found", "mean"), difficulty_clear=("difficulty_clear", "mean"),
        difficulty_gain=("difficulty_gain", "mean"), tree_clear=("tree_clear", "mean"),
        tree_gain=("tree_gain", "mean"))
    s.to_csv("planted.csv", float_format="%.4f")
    print(s.T.to_string())


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:]))
