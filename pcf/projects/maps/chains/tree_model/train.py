"""Train and tune on the real world. Writes tuning.csv (every setting's tune error) and chosen.json."""
import json
import time

import numpy as np
import pandas as pd

from common import Data, known, outcomes
from features import Static
from pipeline import boot, fifth, run

NAMES = {0: "rival (kind's past rate)", 1: "rival plus records", 2: "logistic", 3: "logistic plus nearest rows",
         4: "graph network"}


def main():
    t = time.time()
    data = Data()
    S, y = Static(data), outcomes(data)
    res = run(S, known(data), data.links, S.D, y)
    part = data.rows.part.to_numpy()
    tune = (part == "tune") & ~np.isnan(y)
    train = (part == "train") & ~np.isnan(y)
    days = data.rows.verdict_date.to_numpy()

    def row(label, p, mask=tune):
        ref = res["preds"][0]
        gain = ((ref - y) ** 2 - (p - y) ** 2)[mask]
        lo, hi = boot(gain, days[mask])
        return {"model": label, "rows": int(mask.sum()), "error": float(np.mean((p - y)[mask] ** 2)),
                "better_than_rival": float(gain.mean()), "lo": lo, "hi": hi}

    out = [row(NAMES[r], p) for r, p in res["preds"].items()]
    out += [row("full model, " + v, p) for v, p in res["versions"].items()]
    five = fifth(S, S.D, res)
    has = tune & ~np.isnan(S.claude)
    out += [row("Claude's odds (rows with odds)", S.claude, has),
            row("full (both), same rows", res["versions"]["both"], has),
            row("full plus Claude, same rows", five, has),
            row("rival, same rows", res["preds"][0], has)]
    linked = tune & np.array([len(l) > 0 for l in data.links])
    out += [row(f"{v}, rows with a parent", res["versions"][v], linked) for v in res["versions"]]
    table = pd.DataFrame(out)
    table.to_csv("tuning.csv", index=False, float_format="%.5f")
    chosen = {"pick": res["pick"], "rival_strength": res["m"], "settings": {str(k): v for k, v in res["settings"].items()},
              "train_rows": int(train.sum()), "tune_rows": int(tune.sum()),
              "train_held": float(y[train].mean()), "tune_held": float(y[tune].mean())}
    json.dump(chosen, open("chosen.json", "w"), indent=1)
    print(table.to_string(index=False, float_format="%.4f"))
    print(json.dumps(chosen))
    print("seconds", time.time() - t)


if __name__ == "__main__":
    main()
