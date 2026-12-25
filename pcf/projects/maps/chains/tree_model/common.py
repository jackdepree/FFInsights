"""Inputs, the split and the one gate to outcomes. Nothing here prints a row's verdict."""
import hashlib
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CHAINS = HERE.parent
SEALED = HERE / "sealed"

TRAIN_END, TUNE_END = "2026-12-09", "2026-12-15"
FINAL_START, FINAL_END = "2026-12-17", "2026-12-24"

# The only node columns a feature may come from (METHOD.md). No outcome is among them.
SAFE = ["id", "kind", "first_date", "first_ts", "no_pretest_text", "pre_commit", "claude_pct",
        "verdict_date", "verdict_ts", "subject", "grain"]


def part(verdict_date):
    d = verdict_date
    if pd.isna(d) or d == "":
        return "open"
    if d <= TRAIN_END:
        return "train"
    if d <= TUNE_END:
        return "tune"
    if FINAL_START <= d <= FINAL_END:
        return "final"
    return "outside"


def commit_times():
    log = subprocess.run(["git", "-C", str(HERE), "log", "--all", "--format=%H %at"],
                         capture_output=True, text=True, check=True).stdout.split("\n")
    return {l[:8]: int(l.split()[1]) for l in log if l}


class Data:
    """Every node (findings too), safe columns only. `rows` are the hunches and ideas with pre-test
    words; `ri` is each one's place among all nodes."""

    def __init__(self):
        nodes = pd.read_csv(CHAINS / "nodes.csv", usecols=SAFE, dtype=str).fillna("")
        self.ids = nodes.id.tolist()
        self.pos = {i: k for k, i in enumerate(self.ids)}
        self.node_kind = nodes.kind.to_numpy()
        self.node_first_ts = nodes.first_ts.astype(int).to_numpy()
        self.node_day = pd.to_datetime(nodes.first_date).map(lambda d: d.toordinal()).to_numpy()
        self.node_verdict_ts = np.array([int(v) if v else 0 for v in nodes.verdict_ts])  # 0 = none
        flags = pd.read_csv(CHAINS / "rank_flags.csv", dtype=str)
        flagged = {w: set(flags[flags.why == w].id) for w in flags.why.unique()}
        self.duplicate = flagged.get("duplicate_text", set())
        self.late_number = flagged.get("number_added_later", set())

        rows = nodes[(nodes.kind != "finding") & (nodes.no_pretest_text == "0")].reset_index(drop=True)
        times = commit_times()
        rows["T"] = [times[c[:8]] for c in rows.pre_commit]
        rows["part"] = rows.verdict_date.map(part)
        rows["excluded"] = rows.id.isin(self.duplicate | self.late_number)
        rows["first_look"] = rows.id.isin(flagged.get("quotes_first_look", set())).astype(float)
        rank = pd.read_csv(CHAINS / "rank" / "rank.csv").merge(
            pd.read_csv(CHAINS / "rank_key.csv"), on="key")
        words = pd.read_csv(CHAINS / "rank_input.csv").merge(
            pd.read_csv(CHAINS / "rank_key.csv"), on="key")
        rows = rows.merge(rank[["id", "obvious", "builds_on", "computing"]], on="id", how="left")
        rows = rows.merge(words[["id", "words"]], on="id", how="left")
        assert rows.obvious.notna().all() and rows.words.notna().all()
        self.rows = rows
        self.ri = np.array([self.pos[i] for i in rows.id])
        self.T = rows["T"].to_numpy()

        edges = pd.read_csv(CHAINS / "edges.csv", usecols=["child", "parent", "status"], dtype=str)
        edges = edges[edges.status == "usable"]
        row_of = {i: k for k, i in enumerate(rows.id)}
        self.links = [[] for _ in range(len(rows))]            # row -> parent node positions
        for c, p in zip(edges.child, edges.parent):
            if c in row_of and p in self.pos:
                k, j = row_of[c], self.pos[p]
                if self.node_first_ts[j] < self.T[k] and p not in self.duplicate:
                    self.links[k].append(j)

    def usable(self):
        """Rows that can be trained on or scored (before knowing their outcome)."""
        return ~self.rows.excluded.to_numpy()


# ------------------------------------------------------------------ the gate
def _classes():
    return pd.read_csv(CHAINS / "nodes.csv", usecols=["id", "verdict_date", "verdict_class"],
                       dtype=str).fillna("")


def outcomes(data):
    """Main outcome per row: 1 held, 0 failed, NaN otherwise. ALWAYS NaN for the final part."""
    c = _classes()
    c = c[c.verdict_date.map(part).isin(["train", "tune"])]
    y = dict(zip(c.id, c.verdict_class.map({"held": 1.0, "failed": 0.0})))
    out = np.array([y.get(i, np.nan) for i in data.rows.id])
    out[~data.usable()] = np.nan
    assert np.isnan(out[data.rows.part.to_numpy() == "final"]).all()
    return out


def known(data, history=None):
    """V[row, node]: 1 held / 0 failed as that node's verdict read strictly before the row's T,
    else -1. It includes earlier final-part verdicts, which the rules allow as records. Never print
    it or anything built from a single row of it."""
    if history is None:
        history = pd.read_csv(SEALED / "verdict_history.csv", dtype={"id": str, "cls": str})
    V = np.full((len(data.rows), len(data.ids)), -1, dtype=np.int8)
    code = {"held": 1, "failed": 0}
    for i, g in history.sort_values("ts", kind="stable").groupby("id"):
        j = data.pos.get(i)
        if j is None or i in data.duplicate or not data.node_verdict_ts[j]:
            continue
        ts = g.ts.to_numpy()
        val = np.array([code.get(c, -1) for c in g.cls], dtype=np.int8)
        at = np.searchsorted(ts, data.T, side="left") - 1        # last version with ts < T
        ok = (at >= 0) & (data.node_verdict_ts[j] < data.T)
        V[ok, j] = val[at[ok]]
    V[np.arange(len(data.rows)), data.ri] = -1
    return V


def day_project(data):
    """Date-by-project group of each row, for resampling only. `project` is from the latest text, so it
    is never a model input; a blank one (most ideas) takes the commit that wrote the verdict."""
    p = pd.read_csv(CHAINS / "nodes.csv", usecols=["id", "project"], dtype=str).fillna("")
    p = dict(zip(p.id, p.project))
    out = []
    for i, d, j in zip(data.rows.id, data.rows.verdict_date, data.ri):
        name = p.get(i, "").split()
        out.append(f"{d}|{name[0].strip('`(,;:') if name else data.node_verdict_ts[j]}")
    return np.array(out)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
