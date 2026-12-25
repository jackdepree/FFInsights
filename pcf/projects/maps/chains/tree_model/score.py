"""Scores the frozen final forecasts ONCE, after the strategy chat's leak check. Prints totals only:
no row's id, forecast or verdict. Run: python score.py --score-the-final-part"""
import json
import sys

import numpy as np
import pandas as pd

from common import CHAINS, HERE, SEALED, Data, day_project, sha
from pipeline import boot

N = 19


def main():
    if sys.argv[1:] != ["--score-the-final-part"]:
        sys.exit("Not run. This opens the final part; see the docstring.")
    for f, h in json.load(open(HERE / "frozen.json")).items():
        assert sha(HERE / f) == h, f"{f} changed after the freeze"
    for f in ("final_outcomes.csv",):
        assert sha(SEALED / f) == (SEALED / (f + ".sha256")).read_text().strip(), f"{f} changed"
    fc = pd.read_csv(HERE / "forecasts_final.csv").merge(
        pd.read_csv(SEALED / "final_outcomes.csv", dtype=str), on="id", how="left", validate="1:1")
    data = Data()
    group = dict(zip(data.rows.id, day_project(data)))
    fc["group"] = fc.id.map(group)
    planted = pd.read_csv(HERE / "planted.csv").set_index(["block", "size"])

    code = {"held": 1.0, "failed": 0.0}
    main_y = fc.verdict_class.map(code)
    readings = {
        "main": (main_y, np.ones(len(fc), bool)),
        "unclear as a half": (fc.verdict_class.map({**code, "unclear": 0.5}), np.ones(len(fc), bool)),
        "the `real` verdict": (fc.real.map(code), np.ones(len(fc), bool)),
        "without first-look rows": (main_y, fc.first_look.to_numpy() == 0),
        "only rows with a usable parent": (main_y, fc.has_parent.to_numpy() == 1),
        "only rows with Claude's odds": (main_y, fc.claude.notna().to_numpy()),
    }
    pairs = [("family: both vs difficulty only", "both", "diff"),
             ("difficulty: both vs family only", "both", "family"),
             ("tree works: both vs the kind's past rate", "both", "rival"),
             ("beats Claude: both vs Claude's odds", "both", "claude"),
             ("adds to Claude: full plus Claude vs Claude", "full_plus_claude", "claude"),
             ("extra reading (REVIEW5): difficulty only vs the kind's past rate", "diff", "rival")]
    for name, (y, keep) in readings.items():
        rows = keep & y.notna().to_numpy()
        sub, truth = fc[rows], y[rows].to_numpy(float)
        print(f"\n== {name}: {len(sub)} rows, {sub.verdict_date.nunique()} dates, held share {truth.mean():.3f}")
        for label, a, b in pairs:
            has = sub[[a, b]].notna().all(axis=1).to_numpy()
            s, t = sub[has], truth[has]
            ea, eb = (s[a].to_numpy() - t) ** 2, (s[b].to_numpy() - t) ** 2
            gain, days = eb - ea, s.verdict_date.to_numpy()
            d_lo, d_hi = boot(gain, days, n=20000)
            g_lo, g_hi = boot(gain, s.group.to_numpy(), n=20000)
            by_day = pd.Series(gain).groupby(days).mean()
            print(f"{label}: {int(has.sum())} rows, error {ea.mean():.4f} vs {eb.mean():.4f}, better by "
                  f"{gain.mean():+.4f}; by dates {d_lo:+.4f} to {d_hi:+.4f}; by date-project "
                  f"{g_lo:+.4f} to {g_hi:+.4f}; dates won {(by_day > 1e-12).sum()} of {len(by_day)}")
        for kind, label in (("tree", "fake trees"), ("diff", "fake difficulty")):
            real = np.mean((sub.both.to_numpy() - truth) ** 2)
            beaten = sum(np.mean((sub[f"fake_{kind}_{s:02d}"].to_numpy() - truth) ** 2) > real + 1e-12
                         for s in range(N))
            print(f"'both' beats {beaten} of {N} {label}")
        if name == "only rows with a usable parent" and len(sub) < 30:
            print("Fewer than 30 rows with a usable parent: family on these rows can't be judged.")
    print("\nPower of the whole pipeline at a 20-point gap (METHOD.md); under 60% makes a miss 'unclear':")
    for block in ("family", "difficulty"):
        print(f"  {block}: {planted.loc[(block, 0.2), block + '_found']:.0%}")


if __name__ == "__main__":
    main()
