# ruff: noqa: E501
"""H383 by TESTS_RULES.md. PCF_DATA_DIR=... python projects/war/causal/neighbors/h383.py > .../h383.txt
The planted check runs first; a real estimate is opened only where it finds the planted size 60%+ of the time."""

import glob
import os
import sys
from collections import defaultdict

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse"
c = pl.col


def read(kind, years, cols):
    fs = [glob.glob(f"{D}/{kind}/season={y}/*.parquet")[0] for y in years]
    return pl.concat([pl.read_parquet(f, columns=cols) for f in fs], how="vertical_relaxed")


UNITS = {
    "secondary": {"pos": {"CB": "CB", "FS": "S", "SS": "S", "S": "S", "DB": "S"}, "side": "defense", "years": range(2018, 2025), "plant": 0.5},
    "line": {"pos": {"T": "T", "G": "G", "C": "C"}, "side": "offense", "years": range(2016, 2025), "plant": None},
}
players = pl.read_parquet(glob.glob(f"{D}/players/*.parquet")[0], columns=["gsis_id", "pfr_id", "rookie_season"]).drop_nulls("pfr_id")
GSIS = dict(zip(players["pfr_id"], players["gsis_id"], strict=True))
ROOKIE = dict(zip(players["pfr_id"], players["rookie_season"], strict=True))


def load(u):
    U = UNITS[u]
    side, yrs = U["side"], list(U["years"])
    s = read("snap_counts", yrs, ["game_id", "season", "week", "team", "pfr_player_id", "position", f"{side}_pct", f"{side}_snaps"])
    s = s.filter(c("position").is_in(list(U["pos"]))).drop_nulls("pfr_player_id")
    # team-season -> list of games in order, each {man: (share, snaps, pos)}
    T = defaultdict(dict)
    for gid, y, w, tm, p, pos, pct, n in s.iter_rows():
        T[(int(y), tm)].setdefault((int(w), gid), {})[p] = (float(pct or 0), float(n or 0), U["pos"][pos])
    T = {k: [(w, gid, v[(w, gid)]) for w, gid in sorted(v)] for k, v in T.items()}
    num = {}  # (game_id, man) -> (numerator, volume)
    if u == "secondary":
        d = read("pfr_week_def", yrs, ["game_id", "pfr_player_id", "def_targets", "def_yards_allowed"])
        for gid, p, t, yd in d.iter_rows():
            num[(gid, p)] = (float(yd or 0), float(t or 0))
    else:
        d = read("pbp", yrs, ["game_id", "penalty", "penalty_player_id", "penalty_team", "posteam"])
        d = d.filter((c("penalty") == 1) & (c("penalty_team") == c("posteam"))).drop_nulls("penalty_player_id")
        for gid, g, n in d.group_by("game_id", "penalty_player_id").len().iter_rows():
            num[(gid, g)] = (float(n), 0.0)
    inj = read("injuries", yrs, ["season", "week", "gsis_id", "report_status"]).filter(c("report_status").is_in(["Out", "Doubtful"]))
    res = read("weekly_rosters", yrs, ["season", "week", "gsis_id", "status"]).filter(c("status").is_in(["RES", "PUP"]))
    hurt = {(int(y), int(w), g) for y, w, g, _ in pl.concat([inj.rename({"report_status": "status"}), res], how="vertical_relaxed").iter_rows() if g}
    return T, num, hurt


def vals(u, num, game, man):
    """(numerator, volume) of one man's game: yards and targets, or penalties and snaps."""
    _, gid, roster = game
    if man not in roster or roster[man][0] <= 0:
        return None
    if u == "secondary":
        return num.get((gid, man), (0.0, 0.0))
    return (100 * num.get((gid, GSIS.get(man)), (0.0, 0.0))[0], roster[man][1])


def pool(u, num, games, man):
    v = [x for x in (vals(u, num, g, man) for g in games) if x is not None]
    yd, n = sum(a for a, _ in v), sum(b for _, b in v)
    return (yd / n if n else np.nan), n, len(v)


share = lambda g, p: g[2].get(p, (0.0,))[0]  # noqa: E731


def regulars(prev):
    men = {p for g in prev for p in g[2]}
    return {p for p in men if sum(share(g, p) >= 0.7 for g in prev) >= 3}


def record(u, num, G, i, man, out=(), new=(), fake=0):
    """One neighbor at a change in game i (fake>0: pretend it came `fake` games early)."""
    i0 = i - fake
    if i0 < 1:
        return None
    before = [g for g in G[:i0] if man in g[2] and share(g, man) > 0 and all(share(g, r) >= 0.7 for r in out)][-4:]
    b, vb, nb = pool(u, num, before, man)
    if nb < 2 or vb <= 0 or (u == "secondary" and vb < 8):
        return None

    def window(lo, hi):
        gs = G[i0 + lo : i0 + hi]
        if fake:
            gs = [g for g in G[i0 + lo : min(i0 + hi, i)] if all(share(g, r) >= 0.7 for r in out)]
        elif new:
            gs = [g for g in gs if any(share(g, n) >= 0.5 for n in new)]
        a, v, _ = pool(u, num, gs, man)
        return (a, v) if v > 0 else (np.nan, 0.0)

    ae, we = window(0, 3)
    al, wl = window(3, 6)
    return {"b": b, "vb": vb, "ae": ae, "we": we, "al": al, "wl": wl}


def find(u, T, num, hurt):
    """Changes (team-games) with their stayers, and control man-games."""
    events, ctrl = [], []
    for (y, tm), G in sorted(T.items()):
        seen = set()
        for i in range(3, len(G)):
            reg = regulars(G[max(0, i - 4) : i])
            g = G[i]
            out = [p for p in reg if share(g, p) < 0.3]
            new = [p for p in g[2] if p not in reg and share(g, p) >= 0.7]
            pairs = {(r, n) for r in out for n in new}
            if pairs - seen:
                nn = [n for n in {n for r, n in pairs - seen}]
                oo = [r for r in {r for r, n in pairs - seen}]
                seen |= pairs
                events.append({"y": y, "tm": tm, "i": i, "w": g[0], "out": oo, "new": nn,
                               "stay": [p for p in reg if p not in out and share(g, p) >= 0.5],
                               "hurt": any((y, g[0], GSIS.get(r)) in hurt for r in oo),
                               "rook": any(ROOKIE.get(n) == y for n in nn),
                               "rfv": any(ROOKIE.get(n) == y for n in nn) and any(ROOKIE.get(r) != y for r in oo)})
            elif reg and all(share(g, p) >= 0.7 and share(G[i - 1], p) >= 0.7 for p in reg):
                for p in reg:
                    r = record(u, num, G, i, p)
                    if r:
                        ctrl.append(r | {"y": y, "tm": tm, "w": g[0], "pos": g[2][p][2], "man": p})
    return events, ctrl


def find_week1(u, T, num, hurt):
    events, ctrl = [], []
    for (y, tm), G in sorted(T.items()):
        if (y - 1, tm) not in T:
            continue
        P = T[(y - 1, tm)]
        J = P[-4:] + G  # last season's end, then this season; week 1 is index 4
        reg = regulars(J[:4])
        g = J[4]
        out = [p for p in reg if share(g, p) < 0.3]
        new = [p for p in g[2] if p not in reg and share(g, p) >= 0.7]
        stay = [p for p in reg if share(g, p) >= (0.5 if out and new else 0.7)]
        if out and new:
            events.append({"y": y, "tm": tm, "i": 4, "w": g[0], "out": out, "new": new, "stay": stay, "G": J,
                           "hurt": False, "rook": any(ROOKIE.get(n) == y for n in new), "rfv": False})
        elif len(stay) == len(reg):
            for p in stay:
                r = record(u, num, J, 4, p)
                if r:
                    ctrl.append(r | {"y": y, "tm": tm, "w": g[0], "pos": g[2][p][2], "man": p})
    return events, ctrl


ADJUST = False  # after-result: correct each match for its leftover gap in the before rate


class Pool:
    def __init__(self, ctrl, span=1):
        self.beta = {}
        for pos in {r["pos"] for r in ctrl}:
            for k in "el":
                v = np.array([(r["b"], r["a" + k] - r["b"], r["w" + k]) for r in ctrl if r["pos"] == pos and r["w" + k] > 0])
                x = v[:, 0] - np.average(v[:, 0], weights=v[:, 2])
                self.beta[(pos, k)] = float(np.sum(v[:, 2] * x * v[:, 1]) / np.sum(v[:, 2] * x * x)) if ADJUST else 0.0
        self.by = defaultdict(list)
        for r in ctrl:
            for w in range(r["w"] - span, r["w"] + span + 1):
                self.by[(r["y"], r["pos"], w)].append(r)
        self.arr = {k: (np.array([[r[x] for x in ("b", "vb", "ae", "we", "al", "wl")] for r in v]), np.array([r["tm"] for r in v])) for k, v in self.by.items()}

    def diff(self, r, y, pos, w, tm):
        """Neighbor's change less the matched controls' change, early and late."""
        if (y, pos, w) not in self.arr:
            return None
        A, tms = self.arr[(y, pos, w)]
        A = A[tms != tm]
        if len(A) < 5:
            return None
        A = A[np.lexsort((np.abs(A[:, 1] - r["vb"]), np.abs(A[:, 0] - r["b"])))[:10]]
        o = {"cl": f"{y}{tm}", "y": y}
        for k, a, wt in (("e", 2, 3), ("l", 4, 5)):
            m = A[:, wt] > 0
            ww = r["w" + k]
            if ww > 0 and m.any():
                o["d" + k] = r["a" + k] - r["b"] - np.average(A[m, a] - A[m, 0], weights=A[m, wt])
                o["d" + k] -= self.beta[(pos, k)] * np.average(r["b"] - A[m, 0], weights=A[m, wt])
                o["w" + k] = ww
            else:
                o["d" + k], o["w" + k] = 0.0, 0.0
        return o


def treated(u, T, num, P, events, fake=0):
    out = []
    for n, e in enumerate(events):
        G = e.get("G") or T[(e["y"], e["tm"])]
        i = e["i"]
        for p in e["stay"]:
            r = record(u, num, G, i, p, e["out"], e["new"], fake)
            if r is None:
                continue
            d = P.diff(r, e["y"], G[i][2][p][2], G[i - fake][0], e["tm"])
            if d:
                out.append(d | {"ev": n, "hurt": e["hurt"], "rook": e["rook"], "rfv": e["rfv"]})
    return out


def arrays(rows):
    cl = np.unique([r["cl"] for r in rows], return_inverse=True)[1]
    return cl, *(np.array([r[k] for r in rows], float) for k in ("de", "we", "dl", "wl"))


def mean_se(d, w, cl):
    m = w @ d / w.sum()
    inf = np.bincount(cl, w * (d - m)) / w.sum()
    G = (np.bincount(cl, w) > 0).sum()
    return m, float(np.sqrt((inf**2).sum() * G / max(G - 1, 1)))


def both(rows, plant=0.0):
    cl, de, we, dl, wl = arrays(rows)
    de = de + plant * (we > 0)
    drop = mean_se(de[we > 0], we[we > 0], cl[we > 0])
    m = (we > 0) & (wl > 0)
    fade = mean_se(de[m] - dl[m], we[m] * wl[m] / (we[m] + wl[m]), cl[m])
    return drop, fade, int((we > 0).sum()), int(m.sum())


def show(x):
    return f"{x[0]:+.3f} ({x[0] - 1.645 * x[1]:+.3f} to {x[0] + 1.645 * x[1]:+.3f})"


def planted(plac, n_events, plant, rng, draws=200):
    """Fake changes among unchanged units, the same number of them: false alarms and power."""
    by = defaultdict(list)
    for r in plac:
        by[r["ev"]].append(r)
    keys = list(by)
    fa = [0, 0]
    hit = [0, 0]
    for _ in range(draws):
        rows = [r for k in rng.choice(len(keys), min(n_events, len(keys)), replace=False) for r in by[keys[k]]]
        for plant_, tally in ((0.0, fa), (plant, hit)):
            drop, fade, *_ = both(rows, plant_)
            tally[0] += drop[0] - 1.645 * drop[1] > 0
            tally[1] += fade[0] - 1.645 * fade[1] > 0
    return [x / draws for x in fa], [x / draws for x in hit]


def placebo_rows(ctrl, P):
    out = []
    for r in ctrl:
        d = P.diff(r, r["y"], r["pos"], r["w"], r["tm"])
        if d:
            out.append(d | {"ev": f"{r['y']}{r['tm']}{r['w']}"})
    return out


def run(u, kind, T, num, hurt, rng):
    events, ctrl = (find if kind == "in season" else find_week1)(u, T, num, hurt)
    P = Pool(ctrl, 1 if kind == "in season" else 0)
    rows = treated(u, T, num, P, events)
    plac = placebo_rows(ctrl, P)
    base = sum(r["b"] * r["vb"] for r in ctrl) / sum(r["vb"] for r in ctrl)
    plant = UNITS[u]["plant"] or 0.25 * base
    print(f"\n## {u}, {kind}: {len(events)} changes, {len(rows)} neighbor records, {len(ctrl)} control records; control base rate {base:.3f}, planted {plant:.3f}")
    print(f"Placebo (nothing changed), average drop: {show(both(plac)[0])}")
    groups = [("all new men", lambda r: True), ("rookie new man", lambda r: r["rook"]), ("veteran new man", lambda r: not r["rook"])]
    if kind == "in season":
        groups += [("rookie for veteran", lambda r: r["rfv"]), ("replaced man hurt", lambda r: r["hurt"]), ("replaced man benched", lambda r: not r["hurt"])]
    for name, f in groups:
        g = [r for r in rows if f(r)]
        ne = len({r["ev"] for r in g})
        if ne < 10:
            print(f"- {name}: {ne} changes, too few")
            continue
        if ne >= len({r["ev"] for r in plac}):
            print(f"- {name}: {ne} changes. Too few unchanged teams to run the planted check: not opened.")
            continue
        fa, hit = planted(plac, ne, plant, rng)
        head = f"- {name}: {ne} changes. Planted check: drop found {hit[0]:.0%}, fade {hit[1]:.0%}; false alarms {fa[0]:.0%}, {fa[1]:.0%}."
        if hit[0] < 0.6:
            print(head + " CAN'T SEE IT: not opened.")
            continue
        drop, fade, n, nf = both(g)
        print(head)
        print(f"    drop {show(drop)} on {n} records; fade {show(fade)} on {nf}")
        by = []
        for y in sorted({r["y"] for r in g}):
            s = [r for r in g if r["y"] == y]
            cl, de, we, *_ = arrays(s)
            if (we > 0).sum() > 5:
                x = mean_se(de[we > 0], we[we > 0], cl[we > 0])
                by.append(f"{y} {x[0]:+.2f} ({x[0] - 1.645 * x[1]:+.2f} to {x[0] + 1.645 * x[1]:+.2f})")
        print("    drop by season: " + "; ".join(by))
        if kind == "in season":
            ev = [e for e in events]
            keep = {r["ev"] for r in g}
            fk = [r for r in treated(u, T, num, P, ev, fake=3) if r["ev"] in keep]
            if len(fk) > 10:
                print(f"    made-up date (3 games early): drop {fake_drop(fk)} on {len(fk)} records")


def fake_drop(rows):
    cl, de, we, *_ = arrays(rows)
    return show(mean_se(de[we > 0], we[we > 0], cl[we > 0]))


if __name__ == "__main__":
    ADJUST = "--adjust" in sys.argv
    rng = np.random.default_rng(383)
    for u in UNITS:
        T, num, hurt = load(u)
        for kind in ("in season", "week 1"):
            run(u, kind, T, num, hurt, rng)
