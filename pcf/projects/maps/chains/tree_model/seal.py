"""Run once. Copies the final part's outcomes into sealed/, and rebuilds every saved version of each
verdict (so a row can be shown a verdict as it read at its own time). Prints no outcome."""
import sys

import pandas as pd

from common import CHAINS, SEALED, part, sha

sys.path.insert(0, str(CHAINS))
from build_nodes import collect, real_pays, word_class  # noqa: E402


def main():
    SEALED.mkdir(exist_ok=True)
    n = pd.read_csv(CHAINS / "nodes.csv", dtype=str,
                    usecols=["id", "verdict_date", "verdict_ts", "verdict_class", "real"]).fillna("")
    n[n.verdict_date.map(part) == "final"][["id", "verdict_class", "real"]].to_csv(
        SEALED / "final_outcomes.csv", index=False)

    owned, _, _ = collect()
    out = []
    for i, vs in owned.items():
        for ts, _, _, r in vs:
            if r["done"]:
                cls, _ = word_class(r["verdict"])
                real, _ = real_pays(i[0] if i[0] != "H" else "H", r, cls)
                out.append((i, ts, cls, real))
    h = pd.DataFrame(out, columns=["id", "ts", "cls", "real"]).drop_duplicates()
    h.sort_values(["id", "ts"], kind="stable").to_csv(SEALED / "verdict_history.csv", index=False)

    first = h.groupby("id").ts.min()
    settled = n[n.verdict_ts != ""]
    same = sum(i in first and first[i] == int(t) for i, t in zip(settled.id, settled.verdict_ts))
    print("first verdict time matches nodes.csv:", same, "of", len(settled))
    for f in ("final_outcomes.csv", "verdict_history.csv"):
        (SEALED / (f + ".sha256")).write_text(sha(SEALED / f) + "\n")
        print(f, sha(SEALED / f))


if __name__ == "__main__":
    main()
