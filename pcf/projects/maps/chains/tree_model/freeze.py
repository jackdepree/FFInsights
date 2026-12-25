"""Freeze every forecast. Run once: python freeze.py. Writes forecasts_final.csv, forecasts_open.csv
(one column a version and one a fake) and fakes_tune.csv. Prints counts and tune errors only."""
import json
from multiprocessing import Pool

import numpy as np
import pandas as pd

from common import HERE, Data, known, outcomes, sha
from features import Static
from pipeline import fifth, run
from worlds import N_FAKES, fake_difficulty, fake_links

G = {}


def start():
    data = Data()
    G.update(data=data, S=Static(data), V=known(data), y=outcomes(data))


def one(job):
    kind, seed = job
    data, S = G["data"], G["S"]
    links = fake_links(data, seed) if kind == "tree" else data.links
    D = fake_difficulty(data, S.D, seed) if kind == "diff" else S.D
    res = run(S, G["V"], links, D, G["y"])
    cols = {f"fake_{kind}_{seed:02d}": res["versions"]["both"]}
    if kind == "real":
        cols = dict(res["versions"])
        cols["rival"] = res["preds"][0]
        cols["claude"] = S.claude
        cols["full_plus_claude"] = fifth(S, D, res)
    tune = (data.rows.part.to_numpy() == "tune") & ~np.isnan(G["y"])
    err = float(np.mean((res["versions"]["both"][tune] - G["y"][tune]) ** 2))
    return job, cols, {"kind": kind, "seed": seed, "pick": res["pick"], "tune_error_both": err}


def main():
    jobs = [("real", 0)] + [(k, s) for k in ("tree", "diff") for s in range(N_FAKES)]
    with Pool(8, initializer=start) as pool:
        done = pool.map(one, jobs)
    start()
    data = G["data"]
    r = data.rows
    frame = pd.DataFrame({"id": r.id, "kind": r.kind, "verdict_date": r.verdict_date,
                          "has_parent": [int(len(l) > 0) for l in data.links],
                          "first_look": r.first_look.astype(int),
                          "not_fresh": r.excluded.astype(int)})
    frame = frame.assign(**{name: p for _, cols, _ in done for name, p in cols.items()})
    final = frame[(r.part == "final") & ~r.excluded].drop(columns="not_fresh")
    open_ = frame[r.part == "open"]
    final.to_csv("forecasts_final.csv", index=False, float_format="%.6f")
    open_.to_csv("forecasts_open.csv", index=False, float_format="%.6f")
    fakes = pd.DataFrame([info for _, _, info in done])
    fakes.to_csv("fakes_tune.csv", index=False, float_format="%.5f")
    hashes = {f: sha(HERE / f) for f in ("forecasts_final.csv", "forecasts_open.csv")}
    json.dump(hashes, open("frozen.json", "w"), indent=1)
    real = fakes.tune_error_both[fakes.kind == "real"].iloc[0]
    for k in ("tree", "diff"):
        g = fakes[fakes.kind == k]
        print(f"fake {k}: tune error {g.tune_error_both.mean():.5f} (best {g.tune_error_both.min():.5f}), "
              f"real {real:.5f}, real beats {(g.tune_error_both > real + 1e-9).sum()} of {len(g)}; "
              f"picks {sorted(g.pick.value_counts().to_dict().items())}")
    print("final rows", len(final), "with a parent", int(final.has_parent.sum()),
          "with Claude's odds", int(final.claude.notna().sum()), "first-look", int(final.first_look.sum()))
    print("open rows", len(open_), "of them not fresh", int(open_.not_fresh.sum()))


if __name__ == "__main__":
    main()
