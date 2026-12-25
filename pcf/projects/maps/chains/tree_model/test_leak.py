"""Fails if any input lets a row see something it couldn't know. Run: python test_leak.py
Prints pass or fail only."""
import re

import numpy as np
import pandas as pd

from common import CHAINS, HERE, SAFE, SEALED, Data, commit_times, known, outcomes, sha
from features import Features, Static
from worlds import N_FAKES, fake_links, planted

FORBIDDEN = ["verdict_words", "latest_text", "verdict_class", "real", "pays", "partial", "level", "project",
             "steps", "origin", "source", "run_time", "rows_used", "n_fits"]


def check_records(data, V, history):
    """Every record a row can see was written strictly before the commit of its pre-test words."""
    times = commit_times()
    T = np.array([times[c[:8]] for c in data.rows.pre_commit])
    assert (T == data.T).all(), "row times differ from git"
    first = history.groupby("id").ts.min()
    seen_i, seen_j = np.nonzero(V >= 0)
    assert len(seen_i) > 1000, "no records at all"
    for i, j in zip(seen_i, seen_j):
        node = data.ids[j]
        assert data.node_verdict_ts[j] < T[i] and first[node] < T[i], f"row {i} sees a verdict not yet written"
        assert j != data.ri[i], f"row {i} sees itself"


def test_all():
    data = Data()
    history = pd.read_csv(SEALED / "verdict_history.csv", dtype={"id": str, "cls": str})
    V = known(data, history)
    check_records(data, V, history)

    # Changing every verdict version written at or after T must change nothing the row sees.
    swap = {"held": "failed", "failed": "held", "unclear": "held", "untested": "failed", "unknown": "held"}
    rng = np.random.default_rng(0)
    for i in rng.choice(len(data.rows), 60, replace=False):
        future = history.copy()
        late = future.ts >= data.T[i]
        future.loc[late, "cls"] = future.loc[late, "cls"].map(swap)
        assert (known(data, future)[i] == V[i]).all(), "a later verdict reaches a row"

    for k, ps in enumerate(data.links):
        assert all(data.node_first_ts[j] < data.T[k] for j in ps), "a parent appeared after the child's words"
    edges = pd.read_csv(CHAINS / "edges.csv", dtype=str)
    usable = set(zip(edges[edges.status == "usable"].child, edges[edges.status == "usable"].parent))
    for k, ps in enumerate(data.links):
        assert all((data.rows.id[k], data.ids[j]) in usable for j in ps), "a link that isn't usable"

    assert not set(SAFE) & set(FORBIDDEN) and not set(data.rows.columns) & set(FORBIDDEN)
    y = outcomes(data)
    assert np.isnan(y[data.rows.part.to_numpy() == "final"]).all(), "the gate lets a final outcome through"
    assert np.isnan(y[data.rows.part.to_numpy() == "open"]).all()

    # Outcome columns are named only by the gate, the sealer, the scorer and this test.
    for f in HERE.glob("*.py"):
        if f.name not in ("common.py", "seal.py", "score.py", "test_leak.py"):
            text = f.read_text(encoding="utf8")
            assert not re.search(r"verdict_class|verdict_words|latest_text|nodes\.csv|sealed|final_outcomes", text), f.name
    for f in ("final_outcomes.csv", "verdict_history.csv"):
        assert sha(SEALED / f) == (SEALED / (f + ".sha256")).read_text().strip(), "a sealed file changed"

    # Fake and planted worlds obey the same clock.
    for seed in range(N_FAKES):
        for k, ps in enumerate(fake_links(data, seed)):
            assert all(data.node_first_ts[j] < data.T[k] and j != data.ri[k] for j in ps), "a fake parent from later"
    drawn, _ = planted(Static(data), V, y, "family", 0.2, 0)
    check_records(data, drawn, history)

    # A row's own features don't move when its own later verdict does (all final rows).
    S = Static(data)
    a = Features(S, V, data.links, S.D)
    final = data.rows.part.to_numpy() == "final"
    assert (V[final, data.ri[final]] == -1).all()
    assert np.isfinite(a.family(10)).all()


if __name__ == "__main__":
    test_all()
    print("leak test passed")
