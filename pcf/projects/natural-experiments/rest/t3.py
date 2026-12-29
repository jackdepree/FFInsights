# ruff: noqa: E501
"""Test 3 (I1731), RULES.md: a front man hurt mid-game. Run from pcf/: python projects/natural-experiments/rest/t3.py events | plant | open"""
import re
import sys

import numpy as np
import polars as pl
from est import DRAWS, OUT, Sample, U, Values, Z, controls, frame
from habits import TEAMS, read

NOTE = re.compile(r"\b([A-Z]{2,3})-(\d{1,2})-[^ ]+? was injured during the play")


def events():
    """Each hurt front man who was on the field and missed the next snap: the snaps he then missed."""
    pbp = read("pbp", range(2017, 2025), ["season", "week", "game_id", "play_id", "desc"]).filter(pl.col("desc").str.contains("was injured during the play"))
    w = read("weekly_rosters", range(2017, 2025), ["season", "week", "team", "gsis_id", "jersey_number"]).drop_nulls(["gsis_id", "jersey_number"])
    jersey = {(s, wk, TEAMS.get(t, t), int(j)): p for s, wk, t, p, j in w.iter_rows()}
    snaps = pl.read_parquet(f"{OUT}/snaps.parquet", columns=["season", "game_id", "play_id", "defteam", "snap", "defense_players"]).filter(pl.col("season") >= 2017)
    by = {(g["game_id"][0], g["defteam"][0]): (g["play_id"].to_numpy(), [set(x.split(";")) for x in g["defense_players"].to_list()]) for g in snaps.sort("game_id", "defteam", "snap").partition_by(["game_id", "defteam"], maintain_order=True)}
    teams = {}
    for g, t in by:
        teams.setdefault(g, []).append(t)
    out = []
    for season, week, gid, play, desc in pbp.iter_rows():
        for team, num in NOTE.findall(desc):
            team = TEAMS.get(team, team)
            p = jersey.get((season, week, team, int(num)))
            if p is None or (gid, team) not in by:
                continue
            plays, on = by[(gid, team)]
            k = np.searchsorted(plays, play)
            if k >= len(plays) or plays[k] != play or p not in on[k] or k + 1 >= len(plays) or p in on[k + 1]:
                continue
            end = k + 1
            while end < len(plays) and p not in on[end]:
                end += 1
            out.append((season, gid, team, p, int(k), int(end - k - 1), len(plays)))
    e = pl.DataFrame(out, schema=["season", "game_id", "defteam", "p", "k", "missed", "snaps"], orient="row")
    return e.unique(["game_id", "p", "k"], maintain_order=True)


class Setup:
    def __init__(self):
        d = frame()
        V = Values(d, habit_cols=())
        front = V.men.select("season", "p", "val", "r")
        e = events().join(front, on=["season", "p"], how="inner", maintain_order="left")
        self.e = e.with_columns(sized=pl.col("val") - pl.col("r"))
        self.d, self.V = d, V
        self.C = controls(d)
        # every defense-game on one line of snaps, so an event is a stretch of it
        g = pl.read_parquet(f"{OUT}/snaps.parquet", columns=["season", "game_id", "defteam", "snap"]).filter(pl.col("season") >= 2017).group_by("season", "game_id", "defteam").agg(n=pl.len()).sort("season", "game_id", "defteam")
        g = g.with_columns(start=pl.col("n").cum_sum() - pl.col("n"))
        self.g = g
        self.total = int(g["n"].sum())
        where = d.join(g.select("game_id", "defteam", "start"), on=["game_id", "defteam"], how="left", maintain_order="left")
        self.at = (where["start"] + where["snap"]).to_numpy()
        ev = self.e.join(g.select("game_id", "defteam", "start", "n").with_row_index("gi"), on=["game_id", "defteam"], how="left", maintain_order="left")
        self.first = (ev["start"] + ev["k"] + 1).to_numpy()
        self.last = self.first + ev["missed"].to_numpy()
        self.injury = (ev["start"] + ev["k"]).to_numpy()
        self.start = ev["start"].to_numpy()
        self.sized = ev["sized"].to_numpy()
        self.missed = ev["missed"].to_numpy()
        ds = np.unique(g.select(pl.format("{}-{}", "season", "defteam"))["season"].to_numpy(), return_inverse=True)[1]
        self.ds_games = [np.flatnonzero(ds == j) for j in range(ds.max() + 1)]
        self.ev_ds = ds[ev["gi"].to_numpy()]
        self.gstart, self.gn = g["start"].to_numpy(), g["n"].to_numpy()

    def stretch(self, first, last, size):
        a = np.zeros(self.total + 1)
        np.add.at(a, first, size)
        np.add.at(a, last, -size)
        a = np.cumsum(a)[:-1]
        return np.where(np.abs(a) < 1e-12, 0.0, a)  # the running sum leaves rounding dust

    def instrument(self, form, first=None, last=None):
        first = self.first if first is None else first
        last = self.last if last is None else last
        if form == "simple":
            return (self.stretch(first, last, np.ones(len(first))) > 0).astype(float)[self.at]
        return self.stretch(first, last, self.sized)[self.at] / U

    def before(self, injury=None, start=None):
        injury = self.injury if injury is None else injury
        start = self.start if start is None else start
        a = self.stretch(np.maximum(injury - 6, start), injury, np.ones(len(injury))) > 0
        return (a & (self.instrument_flags == 0)).astype(float)[self.at]

    def move(self, rng):
        """Each event at a random snap of a random game of the same defense-season, same number missed."""
        gi = np.array([rng.choice(self.ds_games[j]) for j in self.ev_ds])
        n, s = self.gn[gi], self.gstart[gi]
        k = (rng.random(len(gi)) * (n - 1)).astype(int)
        return s + k, s + k + 1, s + k + 1 + np.minimum(self.missed, n - k - 1), s


def sample(A, col, throws):
    d = A.d
    m = d[col].is_not_null().to_numpy().copy()
    if throws:
        m &= d["throw"].to_numpy()
    S = Sample(d, A.C, m)
    return S, S.resid(d[col].cast(pl.Float64).to_numpy()[S.idx])


def first_stage(A):
    S = Sample(A.d, A.C, np.ones(A.d.height, bool))
    x = S.resid(-A.V.actual(A.V.val) / U)
    rows = []
    for form in ("simple", "sized"):
        z = S.resid(A.instrument(form))
        b, s1, s2 = S.fit(z, x)
        rows.append({"form": form, "first_stage": b, "F": (b / max(s1, s2)) ** 2, "plays_treated": int((A.instrument(form) != 0).sum())})
    return pl.DataFrame(rows)


def events_():
    A = Setup()
    e = A.e
    print("events", e.height, "defense-games", e.select("game_id", "defteam").unique().height, "snaps missed", e["missed"].sum(), "median missed", e["missed"].median(), "came back", round(e.filter(pl.col("k") + 1 + pl.col("missed") < pl.col("snaps")).height / e.height, 2))
    t = first_stage(A)
    t.write_csv(f"{OUT}/t3_first.csv")
    print(t)


READ = {"points a throw": ("epa", True, 0.015), "points a dropback": ("epa", False, 0.02), "shotgun": ("shotgun", False, -0.017), "six snaps before": ("epa", False, 0.02)}


def plant():
    A = Setup()
    best = pl.read_csv(f"{OUT}/t3_first.csv").sort("F", descending=True).row(0, named=True)
    form, fs = best["form"], best["first_stage"]
    A.instrument_flags = A.stretch(A.first, A.last, np.ones(len(A.first)))
    SS = {n: sample(A, c, t) for n, (c, t, _) in READ.items()}
    rng = np.random.default_rng(41)
    res = {n: [] for n in READ}
    for _ in range(DRAWS):
        inj, first, last, start = A.move(rng)
        z_all = A.instrument(form, first, last)
        A.instrument_flags = A.stretch(first, last, np.ones(len(first)))
        lead = A.before(inj, start)
        for n, (_, _, size) in READ.items():
            S, y = SS[n]
            z = S.resid((lead if n == "six snaps before" else z_all)[S.idx])
            # the planted effect: per step of actual rush, carried by the real first stage
            add = size * fs * (lead if n == "six snaps before" else z_all)[S.idx]
            res[n].append((*S.fit(z, y), *S.fit(z, y + S.resid(add))))
    rows = []
    for n, r in res.items():
        a = np.array(r)
        sd, size = a[:, 0].std(), READ[n][2]
        se0, se1 = np.maximum(a[:, 1:3].max(1), sd), np.maximum(a[:, 4:6].max(1), sd)
        rows.append({"reading": n, "form": form, "planted": size, "found": np.mean(a[:, 3] * np.sign(size) - Z * se1 > 0), "false_alarms": np.mean(np.abs(a[:, 0]) > Z * se0), "dealt_sd": sd})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/t3_planted.csv")
    with pl.Config(tbl_cols=-1, float_precision=4):
        print(t)


def open_():
    A = Setup()
    best = pl.read_csv(f"{OUT}/t3_first.csv").sort("F", descending=True).row(0, named=True)
    P = {r["reading"]: r for r in pl.read_csv(f"{OUT}/t3_planted.csv").iter_rows(named=True)}
    A.instrument_flags = A.stretch(A.first, A.last, np.ones(len(A.first)))
    z_all, lead = A.instrument(best["form"]), A.before()
    main = P["points a throw"]["found"] >= 0.6 and best["F"] >= 10
    names = list(READ) if main else ["shotgun", "six snaps before"]
    rows = []
    for n in names:
        if n.startswith("points") and P[n]["found"] < 0.6:
            continue
        S, y = sample(A, *READ[n][:2])
        x = (lead if n == "six snaps before" else z_all)[S.idx]
        b, s1, s2 = S.fit(S.resid(x), y)
        se = max(s1, s2, P[n]["dealt_sd"])
        fs = 1 if n == "six snaps before" else best["first_stage"]
        rows.append({"reading": n, "on_instrument": b, "lo": b - Z * se, "hi": b + Z * se, "per_step": b / fs, "plays": len(S.idx), "plays_flagged": int((x != 0).sum())})
    t = pl.DataFrame(rows)
    t.write_csv(f"{OUT}/t3_open.csv")
    with pl.Config(tbl_cols=-1, float_precision=5, fmt_str_lengths=30):
        print(t)


if __name__ == "__main__":
    {"events": events_, "plant": plant, "open": open_}[sys.argv[1]]()
