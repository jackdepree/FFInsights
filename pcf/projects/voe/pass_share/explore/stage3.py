# ruff: noqa: E501
"""Stage 3, the causal readings (RULES.md): I1625, I1626, I1650, I1627. `plant` then `open [names]`.

A design is a fixed map of plays to cells: each cell's `d` is the change in a part per target (one
set of plays less another) and `g` the rating gap that should move it. The slope of d on g is `b`.
"""

from __future__ import annotations

import json
import sys

import common as C
import numpy as np
import polars as pl
import scipy.sparse as sp
import stage1 as S1

from pcf.experts.voe import data as D

c = pl.col
SIZES = {"I1625": {"A": 0.55, "B": 0.20}, "I1625K": {"A": 0.55, "B": 0.20}, "I1625S": {"A": 0.55, "B": 0.20},
         "I1626": {"A": 0.5, "B": 0.5}, "I1650": {"A": 0.45, "B": 0.20}}
W = (1.0, 0.5, 0.25)
K = {"q": 200.0, "r": 60.0}
FLOOR = {"q": 200, "r": 50}
BOOT = 2000
YAC_TOTAL, THROUGH = 0.44, 0.55  # I1627's plant (READINGS)


class Map:
    """Every targeted play, sorted, with the absences' inputs."""

    def __init__(self):
        q = C.plays()
        self.all = q
        self.f = q.filter("targeted").sort("season", "game_id", "team", "play_id").with_row_index("i")
        f = self.f
        self.N = f.height
        self.si = f["season"].to_numpy() - 2016
        self.ids, self.pi = {}, {}
        for role in ("q", "r"):
            self.ids[role], self.pi[role] = np.unique(f[role].to_numpy().astype(str), return_inverse=True)
        self.comp = f["comp"].to_numpy() == 1
        self.who = {}
        for role in ("q", "r"):
            key = self.pi[role] * 9 + self.si
            size = len(self.ids[role]) * 9
            self.who[role] = sp.csr_matrix((np.ones(self.N), (key, np.arange(self.N))), shape=(size, self.N))

    def ratings(self, role: str, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """(player, season) shrunk pooled mean of the part from earlier seasons; no history: the mean
        of low-volume players in earlier seasons. Also the raw target counts."""
        s = (self.who[role] @ y).reshape(-1, 9)
        n = (self.who[role] @ np.ones(self.N)).reshape(-1, 9)
        ps, pn = np.zeros_like(s), np.zeros_like(n)
        for k, w in enumerate(W, start=1):
            ps[:, k:] += w * s[:, :-k]
            pn[:, k:] += w * n[:, :-k]
        out = ps / (pn + K[role])
        for t in range(1, 9):
            low = (n[:, :t] > 0) & (n[:, :t] < FLOOR[role])
            none = pn[:, t] == 0
            out[none, t] = s[:, :t][low].sum() / max(n[:, :t][low].sum(), 1)
        return out, n


def player(m: Map, role: str, pid: str) -> int:
    k = np.searchsorted(m.ids[role], pid)
    return int(k) if k < len(m.ids[role]) and m.ids[role][k] == pid else -1


# ---------------------------------------------------------------- shared inputs
def health() -> set:
    inj = C.read("player_game/injury").filter(c("report_status").is_in(["Out", "Doubtful"])).select("gsis_id", "game_id")
    w = C.read("roster_week").filter(c("status").is_in(["RES", "PUP", "RSN"])).select("gsis_id", "game_id")
    return set(pl.concat([inj, w]).iter_rows())


def controls(m: Map) -> dict:
    """Per (game, team): home, the opponent's pass defense in its other games, usual linemen missing."""
    f = m.f
    by = f.group_by("season", "opp", "game_id", "team").agg(s=c("y").sum(), n=pl.len())
    tot = by.group_by("season", "opp").agg(S=c("s").sum(), N=c("n").sum())
    by = by.join(tot, on=["season", "opp"]).with_columns(opp_d=(c("S") - c("s")) / (c("N") - c("n")))
    games = by.select("game_id", "team", "opp_d", home=c("game_id").str.split("_").list.get(3))
    games = D.standard_teams(games, "home").with_columns(home=(c("home") == c("team")).cast(pl.Float64))
    on = pl.read_parquet(D.cache_dir() / "on_field.parquet").filter(c("side") == "offense")
    roster = C.read("roster_week").select("gsis_id", "game_id", "team")
    snaps = on.filter(c("group") == "OL").join(roster, on=["gsis_id", "game_id"]).with_columns(season=c("game_id").str.slice(0, 4))
    usual = (snaps.group_by("season", "team", "gsis_id").len().sort(["len", "gsis_id"], descending=[True, False])
             .filter(pl.int_range(pl.len()).over("season", "team") < 5))  # fmt: skip
    present = snaps.join(usual, on=["season", "team", "gsis_id"], how="semi").group_by("game_id", "team").agg(k=c("gsis_id").n_unique())
    games = games.join(present, on=["game_id", "team"], how="left").with_columns(ol=5 - c("k").fill_null(5))
    return {(g, t): np.array([h, o, ol], float) for g, t, o, h, ol in games.select("game_id", "team", "opp_d", "home", "ol").iter_rows()}


def starters(m: Map) -> dict:
    """What the absence designs need about passers: each game's top passer and each team-season's usual one."""
    p = m.all.filter(c("q").is_not_null())
    top = (p.group_by("game_id", "season", "week", "team", "q").len().sort(["len", "q"], descending=[True, False])
           .group_by("game_id", "team", maintain_order=True).first())  # fmt: skip
    usual = (top.group_by("team", "season", "q").len().filter(c("len") >= 4).sort(["len", "q"], descending=[True, False])
             .group_by("team", "season", maintain_order=True).first())  # fmt: skip
    return {"p": p, "top": top, "usual": {(t, s): q for t, s, q, _ in usual.iter_rows()}}


class Design:
    """Cells: (team, season, plays_minus, plays_plus, g_A, g_B players, weight, control differences)."""

    def __init__(self, m: Map, name: str, cells: list):
        self.m, self.name, self.cells = m, name, cells
        n = len(cells)
        rows, cols, vals = [], [], []
        for k, x in enumerate(cells):
            for sign, idx in ((1.0, x["plus"]), (-1.0, x["minus"])):
                rows += [k] * len(idx)
                cols += list(idx)
                vals += [sign / len(idx)] * len(idx)
        self.M = sp.csr_matrix((vals, (rows, cols)), shape=(n, m.N))
        self.w = np.array([x["w"] for x in cells])
        self.ctrl = np.array([x["ctrl"] for x in cells]) if cells else np.zeros((0, 3))
        self.team = np.unique([x["team"] for x in cells], return_inverse=True)[1]
        self.season = np.array([x["season"] for x in cells])
        # g = sum over (weight, player, season) terms of the rating
        self.G = {}
        for role in ("q", "r"):
            rr, cc, vv = [], [], []
            for k, x in enumerate(cells):
                for w, pid, s in x["g"].get(role, []):
                    j = player(m, role, pid)
                    if j >= 0:
                        rr.append(k)
                        cc.append(j * 9 + s - 2016)
                        vv.append(w)
            self.G[role] = sp.csr_matrix((vv, (rr, cc)), shape=(n, len(m.ids[role]) * 9))
        self.role = "r" if name == "I1626" else "q"

    def gap(self, ratings: np.ndarray) -> np.ndarray:
        return self.G[self.role] @ ratings.ravel()

    def slope(self, y: np.ndarray, ratings: np.ndarray, boot: int = BOOT, seed: int = 0) -> dict:
        d, g = self.M @ y, self.gap(ratings)
        X = [np.ones(len(d)), g]
        if self.name != "I1650":  # same game: nothing to control
            X += [self.ctrl[:, k] for k in range(self.ctrl.shape[1])]
        X = np.column_stack(X)
        T = self.team.max() + 1
        XX, Xy = np.zeros((T, X.shape[1], X.shape[1])), np.zeros((T, X.shape[1]))
        np.add.at(XX, self.team, self.w[:, None, None] * X[:, :, None] * X[:, None, :])
        np.add.at(Xy, self.team, (self.w * d)[:, None] * X)
        b = np.linalg.solve(XX.sum(0), Xy.sum(0))[1]
        rng = np.random.default_rng(seed)
        pick = rng.integers(0, T, (boot, T))
        counts = np.zeros((boot, T))
        np.add.at(counts, (np.arange(boot)[:, None], pick), 1)
        bs = np.linalg.solve(np.einsum("bt,tij->bij", counts, XX), np.einsum("bt,ti->bi", counts, Xy)[:, :, None])[:, 1, 0]
        return {"b": float(b), "lo": float(np.quantile(bs, 0.05)), "hi": float(np.quantile(bs, 0.95)),
                "lo80": float(np.quantile(bs, 0.1)), "hi80": float(np.quantile(bs, 0.9)), "cells": len(d),
                "boot": bs}  # fmt: skip


def cell_controls(ctrl: dict, team: str, games_plus: list, games_minus: list) -> np.ndarray:
    a = np.mean([ctrl[(g, team)] for g in games_plus], axis=0)
    b = np.mean([ctrl[(g, team)] for g in games_minus], axis=0)
    return a - b


# ---------------------------------------------------------------- the three designs
def plays_by(m: Map) -> dict:
    out: dict = {}
    for i, g, t, q, r in m.f.select("i", "game_id", "team", "q", "r").iter_rows():
        out.setdefault((t, g), []).append((i, q, r))
    return out


def kinds(m: Map) -> tuple[np.ndarray, np.ndarray]:
    """Each play's kind of throw: depth band (behind the line, 0-9, 10-19, 20+), and the same with
    charted screens held apart (2022 on; -1 before). Used to match throws, never counted (H407)."""
    air = m.f["air"].fill_null(np.nan).to_numpy().astype(float)
    band = np.where(np.isnan(air), 4, np.digitize(air, [0, 10, 20]))
    ftn = C.read("play/ftn", 2022).select("game_id", c("play_id").cast(m.f["play_id"].dtype), "is_screen_pass")
    j = m.f.select("i", "game_id", "play_id").join(ftn.unique(["game_id", "play_id"]), on=["game_id", "play_id"], how="left").sort("i")
    screen = j["is_screen_pass"].cast(pl.Int8).fill_null(-1).to_numpy()
    return band, np.where(screen < 0, -1, np.where(screen == 1, 5, band))


def split_kind(cells: list, kind: np.ndarray) -> list:
    """The same receivers' comparisons, one for each kind of throw both passers gave them."""
    out = []
    for x in cells:
        for k in sorted({int(kind[i]) for i in x["plus"]} - {-1}):
            plus = [i for i in x["plus"] if kind[i] == k]
            minus = [i for i in x["minus"] if kind[i] == k]
            if minus:
                out.append({**x, "plus": plus, "minus": minus, "w": len(plus) * len(minus) / (len(plus) + len(minus))})
    return out


def i1625(m: Map, st: dict, hurt: set, ctrl: dict, bg: dict) -> tuple[Design, list]:
    threw = {(g, q) for g, q in st["p"].select("game_id", "q").iter_rows()}
    games = st["top"].select("team", "season", "game_id", "week", "q").sort("team", "season", "week").rows()
    by_ts: dict = {}
    for t, s, g, _, q in games:
        by_ts.setdefault((t, s), []).append((g, q))
    cells, episodes = [], []
    for (t, s), gl in sorted(by_ts.items()):
        star = st["usual"].get((t, s))
        if star is None or s == 2016:  # no earlier season to rate from
            continue
        missed = [(g, q) for g, q in gl if (g, star) not in threw and (star, g) in hurt]
        for b in sorted({q for _, q in missed}):
            gb = [g for g, q in missed if q == b]
            plus, minus = {}, {}
            for g in gb:
                for i, q, r in bg.get((t, g), []):
                    if q == b:
                        plus.setdefault(r, []).append((i, g))
            for g, _ in gl:
                for i, q, r in bg.get((t, g), []):
                    if q == star:
                        minus.setdefault(r, []).append((i, g))
            got = False
            for r in sorted(set(plus) & set(minus)):
                np_, nm = len(plus[r]), len(minus[r])
                if np_ < 5 or nm < 5:
                    continue
                got = True
                cells.append({"team": t, "season": s, "plus": [i for i, _ in plus[r]], "minus": [i for i, _ in minus[r]],
                              "w": np_ * nm / (np_ + nm), "g": {"q": [(1.0, b, s), (-1.0, star, s)]},
                              "ctrl": cell_controls(ctrl, t, [g for _, g in plus[r]], [g for _, g in minus[r]])})  # fmt: skip
            if got:
                episodes.append({"team": t, "season": s, "s": star, "b": b, "games": gb,
                                 "s_games": [g for g, q in gl if (g, star) in threw], "first": next(k for k, (g, _) in enumerate(gl) if g in gb),
                                 "order": [g for g, _ in gl]})  # fmt: skip
    return Design(m, "I1625", cells), episodes


def i1626(m: Map, hurt: set, ctrl: dict, bg: dict) -> Design:
    week = C.read("roster_week").select("gsis_id", "game_id", "team", season=c("season").cast(pl.Int32), week=c("week").cast(pl.Int32))
    on = pl.read_parquet(D.cache_dir() / "on_field.parquet").filter(c("side") == "offense")
    active = set(on.select("game_id", "gsis_id").unique().iter_rows())
    games: dict = {}
    for t, g, s, w in m.f.select("team", "game_id", "season", "week").unique().sort("team", "season", "week").rows():
        games.setdefault((t, s), []).append(g)
    listed: dict = {}
    for pid, g, t, s in week.select("gsis_id", "game_id", "team", "season").iter_rows():
        listed.setdefault((pid, t, s), set()).add(g)
    receivers: dict = {}
    for (t, g), rows in bg.items():
        for _, _, r in rows:
            receivers.setdefault((t, int(g[:4])), set()).add(r)
    cells = []
    for (t, s), gl in sorted(games.items()):
        if s == 2016:
            continue
        per = {g: bg.get((t, g), []) for g in gl}
        for r in sorted(receivers.get((t, s), [])):
            mine = listed.get((r, t, s), set())
            played = tg = tot = 0
            usual = False
            for g in gl:
                if g not in mine:
                    continue
                if played >= 4 and tg / tot >= 0.15:
                    usual = True
                if (g, r) in active:
                    played += 1
                    tg += sum(1 for _, _, x in per[g] if x == r)
                    tot += len(per[g])
            if not usual:
                continue
            with_ = [g for g in gl if g in mine and (g, r) in active]
            without = [g for g in gl if g in mine and (g, r) not in active and (r, g) in hurt]
            passers = sorted({q for g in gl for _, q, _ in per[g]})
            for q in passers:
                gw = [g for g in with_ if sum(1 for _, x, _ in per[g] if x == q) >= 10]
                go = [g for g in without if sum(1 for _, x, _ in per[g] if x == q) >= 10]
                if len(gw) < 4 or len(go) < 1:
                    continue
                pw = [(i, x) for g in gw for i, y, x in per[g] if y == q]
                po = [(i, x) for g in go for i, y, x in per[g] if y == q]
                share = sum(1 for _, x in pw if x == r) / len(pw)
                rise = {}
                for j in {x for _, x in po} - {r}:
                    up = sum(1 for _, x in po if x == j) / len(po) - sum(1 for _, x in pw if x == j) / len(pw)
                    if up > 0:
                        rise[j] = up
                if not rise or share == 0:
                    continue
                total = sum(rise.values())
                gterm = [(share * u / total, j, s) for j, u in sorted(rise.items())] + [(-share, r, s)]
                cells.append({"team": t, "season": s, "plus": [i for i, _ in po], "minus": [i for i, _ in pw],
                              "w": len(pw) * len(po) / (len(pw) + len(po)), "g": {"r": gterm},
                              "ctrl": cell_controls(ctrl, t, go, gw)})  # fmt: skip
    return Design(m, "I1626", cells)


def i1650(m: Map, st: dict, hurt: set, bg: dict) -> Design:
    injured = set(C.read("player_game/injured").select("gsis_id", "game_id").iter_rows())
    pp = st["p"].sort("game_id", "team", "play_id").select("game_id", "season", "week", "team", "play_id", "q")
    games: dict = {}
    for g, s, w, t, pid, q in pp.iter_rows():
        games.setdefault((t, s, w, g), []).append((pid, q))
    order = sorted(games)
    cells = []
    target_ids = dict(m.f.select("i", "play_id").iter_rows())
    for k, key in enumerate(order):
        t, s, _, g = key
        if s == 2016:
            continue
        rows = games[key]
        star = rows[0][1]
        last = max(pid for pid, q in rows if q == star)
        after = [q for pid, q in rows if pid > last]
        before = sum(1 for pid, q in rows if pid <= last and q == star)
        nxt = order[k + 1] if k + 1 < len(order) and order[k + 1][:2] == (t, s) else None
        out_next = nxt is not None and (star, nxt[3]) in hurt
        if len(after) < 10 or before < 5 or not ((star, g) in injured or out_next):
            continue
        b = max(sorted(set(after)), key=after.count)
        plus, minus = {}, {}
        for i, q, r in bg.get((t, g), []):
            if q == b and target_ids[i] > last:
                plus.setdefault(r, []).append(i)
            elif q == star and target_ids[i] <= last:
                minus.setdefault(r, []).append(i)
        for r in sorted(set(plus) & set(minus)):
            np_, nm = len(plus[r]), len(minus[r])
            cells.append({"team": t, "season": s, "plus": plus[r], "minus": minus[r], "w": np_ * nm / (np_ + nm),
                          "g": {"q": [(1.0, b, s), (-1.0, star, s)]}, "ctrl": np.zeros(3), "game": g, "last": last})  # fmt: skip
    return Design(m, "I1650", cells)


def build() -> tuple[Map, dict, list]:
    m = Map()
    st, hurt, ctrl, bg = starters(m), health(), controls(m), plays_by(m)
    d25, episodes = i1625(m, st, hurt, ctrl, bg)
    band, screen = kinds(m)
    designs = {"I1625": d25, "I1625K": Design(m, "I1625K", split_kind(d25.cells, band)),
               "I1625S": Design(m, "I1625S", split_kind(d25.cells, screen)),
               "I1626": i1626(m, hurt, ctrl, bg), "I1650": i1650(m, st, hurt, bg)}  # fmt: skip
    for k, v in designs.items():
        if k in ("I1625", "I1626", "I1650"):  # nothing counted by kind of throw (H407)
            print(f"{k}: {len(v.cells)} cells, {sum(len(x['plus']) for x in v.cells)} targets on the changed side", flush=True)
    return m, designs, episodes


# ---------------------------------------------------------------- synthetic seasons
class Synth:
    """Synthetic parts on the real map: team-game noise plus drifting effects with given variances."""

    def __init__(self, m: Map, part: str, var: dict):
        self.m, self.part, self.var = m, part, var
        mask = m.comp if part == "B" else np.ones(m.N, bool)
        f = m.f.filter(pl.Series(mask))
        self.mask, self.d, self.noise = mask, C.Design(f), S1.Noise(f, part)

    def draw(self, rng, skip=()) -> np.ndarray:
        x = np.zeros(self.m.N)
        var = {k: (0.0 if k in skip else v) for k, v in self.var.items()}
        x[self.mask] = self.noise.draw(rng) + C.effects(self.d, var, rng)
        return x


def planted_b(m: Map, synth: Synth, design: Design, b: float, ratings: np.ndarray, rng) -> np.ndarray:
    """Synthetic parts in which the designed role's effect is b x his real rating plus a drifting rest,
    so the slope the design should find is b."""
    role = design.role
    terms = (role, role + "s")
    y = synth.draw(rng, skip=terms)
    spread = synth.var[terms[0]] + synth.var[terms[1]]
    rated = ratings.ravel()[m.pi[role] * 9 + m.si]
    rest = max(spread - b**2 * float(np.var(rated[m.si > 0])), 0.0)
    lasting = synth.var[terms[0]] / spread
    d = synth.d
    u = np.zeros(d.N)
    for k, w in zip(terms, (lasting, 1 - lasting), strict=True):
        u += rng.normal(0, np.sqrt(rest * w), d.sizes[k])[d.play[k]]
    y[synth.mask] += u
    # a part is a mean per target: the after-catch effect sits on completions only
    rate = synth.mask.mean()
    y[synth.mask] += b * rated[synth.mask] / rate
    return y


def plant(draws: int = 200) -> None:
    m, designs, _ = build()
    cal = json.loads((C.OUT / "calib.json").read_text())
    out: dict = {}
    for part in ("A", "B"):
        var = C.truth_var(S1.TRUTH[part], S1.DESIGN, cal[part]["total"], cal[part]["lasting"])
        synth = Synth(m, part, var)
        real = {r: m.ratings(r, m.f[part].to_numpy())[0] for r in ("q", "r")}
        for name, d in designs.items():
            for b in (SIZES[name][part], 0.0):
                found, got = 0, []
                for i in range(draws):
                    y = planted_b(m, synth, d, b, real[d.role], np.random.default_rng(3000 + i))
                    res = d.slope(y, real[d.role], boot=500, seed=i)
                    found += res["lo"] > 0 or res["hi"] < 0
                    got.append(res["b"])
                out[f"{name} {part} b={b}"] = {"found": found / draws, "mean": float(np.mean(got)), "sd": float(np.std(got))}
                print(name, part, f"b={b}", out[f"{name} {part} b={b}"], flush=True)
    (C.OUT / "plant3.json").write_text(json.dumps(out, indent=1))


# ---------------------------------------------------------------- the real slopes
def predicted(m: Map, design: Design, part: str, var: dict, draws: int = 200) -> list:
    """The slopes the design finds in seasons made from the learned spreads (ratings remade each time)."""
    synth = Synth(m, part, var)
    out = []
    for i in range(draws):
        y = synth.draw(np.random.default_rng(4000 + i))
        out.append(design.slope(y, m.ratings(design.role, y)[0], boot=2)["b"])
    return out


def checks(m: Map, d: Design, episodes: list, ratings: np.ndarray) -> dict:
    """I1625's zero checks, by episode: yards before contact a carry, and the starter's own trend."""
    pfr = C.read("player_game/pfr").filter(c("pfr_rush_carries").is_not_null())
    team = C.read("roster_week").select("gsis_id", "game_id", "team")
    ybc = (pfr.join(team, on=["gsis_id", "game_id"]).group_by("game_id", "team")
           .agg(y=c("pfr_rush_rushing_yards_before_contact").sum(), n=c("pfr_rush_carries").sum()))  # fmt: skip
    ybc = {(g, t): (y, n) for g, t, y, n in ybc.iter_rows()}
    s_part = {(t, g): (s, n) for t, g, s, n in m.f.group_by("team", "game_id").agg(s=c(d.part).sum(), n=pl.len()).iter_rows()}
    out = {}
    rows = {"ybc": [], "trend": []}
    for e in episodes:
        t, s = e["team"], e["season"]
        g = float(ratings[player(m, "q", e["b"]), s - 2016] - ratings[player(m, "q", e["s"]), s - 2016])

        def rate(games):
            v = [ybc[(x, t)] for x in games if (x, t) in ybc]
            return sum(a for a, _ in v) / sum(b for _, b in v) if v and sum(b for _, b in v) else None

        a, b = rate(e["games"]), rate(e["s_games"])
        if a is not None and b is not None:
            rows["ybc"].append((t, g, a - b, len(e["games"])))
        before = [x for x in e["order"][: e["first"]] if x in e["s_games"]]
        if len(before) >= 8:

            def part(games):
                v = [s_part[(t, x)] for x in games]
                return sum(a for a, _ in v) / sum(b for _, b in v)

            rows["trend"].append((t, g, part(before[-4:]) - part(before[-8:-4]), 1))
    for k, v in rows.items():
        t = np.unique([x[0] for x in v], return_inverse=True)[1]
        g, y, w = (np.array([x[i] for x in v], float) for i in (1, 2, 3))
        X = np.column_stack([np.ones(len(g)), g])
        slope = lambda idx: np.linalg.lstsq(X[idx] * np.sqrt(w[idx])[:, None], y[idx] * np.sqrt(w[idx]), rcond=None)[0][1]  # noqa: B023, E731
        rng = np.random.default_rng(0)
        by = [np.flatnonzero(t == i) for i in range(t.max() + 1)]
        bs = [slope(np.concatenate([by[i] for i in rng.integers(0, len(by), len(by))])) for _ in range(1000)]
        out[k] = {"slope": float(slope(np.arange(len(g)))), "lo": float(np.quantile(bs, 0.05)), "hi": float(np.quantile(bs, 0.95)), "episodes": len(v)}
    return out


def run_check(m: Map, d: Design, ratings: np.ndarray) -> dict:
    """I1650's zero check: the team's EPA a run, after less before the exit, on the passers' gap."""
    runs = pl.read_parquet(D.cache_dir() / "plays.parquet").filter(c("pass") == 0, c("season") <= 2024).drop_nulls("epa")
    by: dict = {}
    for g, t, pid, epa in runs.select("game_id", "posteam", "play_id", "epa").iter_rows():
        by.setdefault((t, g), []).append((pid, epa))
    gap = d.gap(ratings)
    rows = {}
    for x, g in zip(d.cells, gap, strict=True):
        v = by.get((x["team"], x["game"]), [])
        before, after = [e for p, e in v if p <= x["last"]], [e for p, e in v if p > x["last"]]
        if before and after:
            rows[x["game"], x["team"]] = (x["team"], g, np.mean(after) - np.mean(before), len(before) * len(after) / len(v))
    v = list(rows.values())
    t = np.unique([x[0] for x in v], return_inverse=True)[1]
    g, y, w = (np.array([x[i] for x in v], float) for i in (1, 2, 3))
    X = np.column_stack([np.ones(len(g)), g]) * np.sqrt(w)[:, None]
    slope = lambda i: np.linalg.lstsq(X[i], y[i] * np.sqrt(w[i]), rcond=None)[0][1]  # noqa: E731
    by_team = [np.flatnonzero(t == i) for i in range(t.max() + 1)]
    rng = np.random.default_rng(0)
    bs = [slope(np.concatenate([by_team[i] for i in rng.integers(0, len(by_team), len(by_team))])) for _ in range(1000)]
    return {"slope": float(slope(np.arange(len(g)))), "lo": float(np.quantile(bs, 0.05)), "hi": float(np.quantile(bs, 0.95)), "exits": len(v)}


def open_(names: list) -> None:
    """`names`: design-part pairs whose plant passed, e.g. I1625:A."""
    m, designs, episodes = build()
    shares_path = C.OUT / "stage1_shares.json"
    learned = json.loads(shares_path.read_text()) if shares_path.exists() else None
    out = {}
    for item in names:
        name, part = item.split(":")
        d = designs[name]
        d.part = part
        y = m.f[part].to_numpy()
        ratings, counts = m.ratings(d.role, y)
        res = d.slope(y, ratings)
        res.pop("boot")
        sd = np.sqrt(np.cov(ratings.ravel(), aweights=counts.ravel()))
        res["typical_swap_points"] = float(res["b"] * sd)
        res["rating_sd"] = float(sd)
        res["by_season"] = {}
        if learned:
            pred = predicted(m, d, part, learned[f"{part}|all"]["var"])
            res["predicted_90"] = [float(np.quantile(pred, 0.05)), float(np.quantile(pred, 0.95))]
            res["predicted_mean"] = float(np.mean(pred))
        if name == "I1625":
            res["zero_checks"] = checks(m, d, episodes, ratings)
        if name == "I1650":
            res["zero_checks"] = {"runs": run_check(m, d, ratings)}
        out[item] = res
        print(item, json.dumps(res), flush=True)
    for part in ("A", "B"):
        if f"I1625:{part}" in out and f"I1626:{part}" in out:
            y = m.f[part].to_numpy()
            s = designs["I1625"].slope(y, m.ratings("q", y)[0], seed=1)["boot"] + designs["I1626"].slope(y, m.ratings("r", y)[0], seed=2)["boot"]
            out[f"sum:{part}"] = {"sum": out[f"I1625:{part}"]["b"] + out[f"I1626:{part}"]["b"], "lo80": float(np.quantile(s, 0.1)), "hi80": float(np.quantile(s, 0.9))}
            print(f"sum {part}", out[f"sum:{part}"])
    (C.OUT / f"stage3_{'_'.join(x.replace(':', '') for x in names)}.json").write_text(json.dumps(out, indent=1))


# ---------------------------------------------------------------- I1627: after the catch, through the throw?
class Catches:
    """Completions 2017-2024: after-catch yards against the situation, rated by the passer's earlier
    after-catch yards with other receivers, compared within a receiver's season."""

    def __init__(self):
        f = C.plays().filter(c("targeted"), c("comp") == 1, c("yac").is_not_null(), c("air").is_not_null())
        part = pl.concat([pl.read_parquet(C.TABLES / "play" / "participation" / f"season={s}" / "data.parquet",
                                          columns=["game_id", "play_id", "time_to_throw"]) for s in range(2017, 2025)], how="diagonal_relaxed")  # fmt: skip
        part = part.select("game_id", c("play_id").cast(f["play_id"].dtype), ttt=c("time_to_throw").cast(pl.Float64, strict=False)).unique(["game_id", "play_id"])
        f = f.join(part, on=["game_id", "play_id"], how="left")
        f = f.with_columns(sit=pl.concat_str([c("season"), c("down"), c("ydstogo").cut([3, 6, 9]).cast(pl.String),
                                              c("yardline").cut([10, 20, 40, 60, 80]).cast(pl.String)], separator="|"))  # fmt: skip
        f = f.with_columns(dev=c("yac") - c("yac").mean().over("sit"))
        by = f.group_by("q", "r", "season").agg(s=c("dev").sum(), n=pl.len())
        ps = pl.concat([by.with_columns(season=c("season") + k, s=c("s") * w, n=c("n") * w) for k, w in enumerate(W, start=1)])
        self.pair = ps.group_by("q", "r", "season").agg(ps=c("s").sum(), pn=c("n").sum())
        self.passer = self.pair.group_by("q", "season").agg(S=c("ps").sum(), N=c("pn").sum())
        f = self.rate(f.filter(c("season") > 2016), ["q", "r", "season"])
        self.f = f.sort("season", "game_id", "team", "play_id")
        _, self.g = np.unique((self.f["r"] + "|" + self.f["season"].cast(pl.String)).to_numpy().astype(str), return_inverse=True)
        self.team = np.unique(self.f["team"].to_numpy().astype(str), return_inverse=True)[1]
        self.y = self.f["dev"].to_numpy()
        self.R = self.f["R"].to_numpy()
        self.air = self.f["air"].to_numpy()
        self.loc = self.f["loc"].fill_null("none").to_numpy().astype(str)
        ttt = self.f["ttt"].fill_null(-1.0).to_numpy()
        self.ttt = np.where(ttt <= 0, 0, np.clip(np.floor(ttt / 0.25), 0, 24).astype(int) + 1)  # 0 = not recorded
        self.ttt_recorded = float((self.ttt > 0).mean())

    def rate(self, f: pl.DataFrame, on: list) -> pl.DataFrame:
        f = f.join(self.passer, on=["q", "season"], how="left").join(self.pair, on=on, how="left")
        return f.filter(c("N") - c("pn").fill_null(0) > 0).with_columns(
            R=(c("S") - c("ps").fill_null(0)) / (c("N") - c("pn").fill_null(0) + 200))  # fmt: skip

    def dummies(self, air: np.ndarray) -> np.ndarray:
        a = np.clip(np.floor(air), -10, 40).astype(int) + 10
        loc = np.unique(self.loc, return_inverse=True)[1]
        X = np.zeros((len(a), 51 + loc.max()))
        X[np.arange(len(a)), a] = 1
        for k in range(1, loc.max() + 1):
            X[:, 50 + k] = loc == k
        T = np.zeros((len(a), 26))
        T[np.arange(len(a)), self.ttt] = 1
        X = np.column_stack([X, T[:, 1:]])
        return X[:, X.any(axis=0)]

    def within(self, v: np.ndarray, g: np.ndarray) -> np.ndarray:
        n = np.bincount(g)
        if v.ndim == 1:
            return v - (np.bincount(g, v) / n)[g]
        G = sp.csr_matrix((np.ones(len(g)), (g, np.arange(len(g)))), shape=(len(n), len(g)))
        return v - ((G @ v) / n[:, None])[g]

    def slopes(self, y: np.ndarray, air: np.ndarray, boot: int, seed: int = 0) -> dict:
        """Total slope c, slope c' with depth and location held, and the share through them."""
        T = self.team.max() + 1
        yw, Rw, Z = self.within(y, self.g), self.within(self.R, self.g), self.within(self.dummies(air), self.g)
        V = np.column_stack([Rw, Z])
        XX, Xy = np.zeros((T, V.shape[1], V.shape[1])), np.zeros((T, V.shape[1]))
        for t in range(T):
            k = self.team == t
            XX[t], Xy[t] = V[k].T @ V[k], V[k].T @ yw[k]
        rng = np.random.default_rng(seed)
        ws = np.vstack([np.ones(T), [np.bincount(rng.integers(0, T, T), minlength=T) for _ in range(boot)]])
        tot, direct = np.empty(len(ws)), np.empty(len(ws))
        ridge = 1e-8 * np.eye(V.shape[1])
        for i, w in enumerate(ws):
            A, b = np.tensordot(w, XX, 1), w @ Xy
            tot[i] = b[0] / A[0, 0]
            direct[i] = np.linalg.solve(A + ridge, b)[0]
        share = 1 - direct / tot
        q = lambda v: [float(np.quantile(v[1:], 0.05)), float(np.quantile(v[1:], 0.95))]  # noqa: E731
        return {"c": float(tot[0]), "c90": q(tot), "direct": float(direct[0]), "direct90": q(direct),
                "share": float(share[0]), "share90": q(share)}  # fmt: skip

    def air_slope(self) -> float:
        a = self.within(self.air, self.g)
        return float(a @ self.within(self.y, self.g) / (a @ a))


def plant_i1627(draws: int = 200) -> None:
    x = Catches()
    X = x.dummies(x.air)
    coef = np.linalg.lstsq(X, x.y, rcond=None)[0]
    resid = x.y - X @ coef
    beta = x.air_slope()
    shift = THROUGH * YAC_TOTAL / beta
    f = x.f.with_columns(E=pl.Series(resid), D=pl.Series(x.air.astype(float)))
    # a play's depth and its leftover yards move together, so the planted world has no real link to
    # the rating: the same team-game reordering is applied to both
    noise, depth = S1.Noise(f, "E"), S1.Noise(f, "D")
    out: dict = {"beta_air": beta, "shift": shift, "catches": len(resid)}
    # the real yards-after-catch curve by depth (and location), looked up for a moved throw depth
    bins = lambda air: np.clip(np.floor(air), -10, 40).astype(int) + 10  # noqa: E731
    by_air = np.full(51, np.nan)
    for k in range(51):
        hit = bins(x.air) == k
        if hit.any():
            by_air[k] = (X @ coef)[hit].mean()
    by_air = np.interp(np.arange(51), np.flatnonzero(~np.isnan(by_air)), by_air[~np.isnan(by_air)])
    curve = lambda air: by_air[bins(air)]  # noqa: E731
    # the depth curve is far from straight, so set the depth shift by what it really delivers: a slope
    # of THROUGH x YAC_TOTAL on the rating, within receiver-season
    Rw = x.within(x.R, x.g)

    def delivered(k: float) -> float:
        out = []
        for i in range(10):
            rng = np.random.default_rng(100 + i)
            air = np.floor(depth.draw(rng) + k * x.R + rng.random(len(resid)))
            out.append(Rw @ x.within(curve(air), x.g) / (Rw @ Rw))
        return float(np.mean(out))

    near, far = 0.0, 10.0 * np.sign(beta)
    for _ in range(25):
        mid = (near + far) / 2
        near, far = (mid, far) if delivered(mid) < THROUGH * YAC_TOTAL else (near, mid)
    shift = (near + far) / 2
    out.update(shift=shift, delivered=delivered(shift))
    print("shift", shift, "delivers", out["delivered"], flush=True)
    for label, total in (("planted", YAC_TOTAL), ("null", 0.0)):
        found, got = 0, []
        for i in range(draws):
            rng = np.random.default_rng(5000 + i)
            moved = depth.draw(np.random.default_rng(9000 + i))
            left = noise.draw(np.random.default_rng(9000 + i))
            air = np.floor(moved + shift * total / YAC_TOTAL * x.R + rng.random(len(resid)))
            y = curve(air) + left + (1 - THROUGH) * total * x.R
            res = x.slopes(y, air, boot=300, seed=i)
            found += res["c90"][0] > 0 and (res["share90"][0] > 0 or res["share90"][1] < 0)
            got.append([res["c"], res["share"]])
        out[label] = {"found": found / draws, "c": float(np.mean([a for a, _ in got])), "share_median": float(np.median([b for _, b in got]))}
        print("I1627", label, out[label], flush=True)
    (C.OUT / "plant_i1627.json").write_text(json.dumps(out, indent=1))


def open_i1627() -> None:
    x = Catches()
    out = x.slopes(x.y, x.air, boot=2000)
    out["catches"] = len(x.y)
    out["time_to_throw_recorded"] = x.ttt_recorded
    yw, Rw = x.within(x.y, x.g), x.within(x.R, x.g)
    Z = x.within(x.dummies(x.air), x.g)
    df = len(yw) - (x.g.max() + 1) - 1
    resid = yw - Rw * out["c"]
    se = np.sqrt(resid @ resid / df / (Rw @ Rw))
    f = abs(out["c"]) / se / np.sqrt(df)
    out["robustness_value"] = float(0.5 * (np.sqrt(f**4 + 4 * f**2) - f**2))
    out["depth_partial_r2"] = {}
    for k, v in (("outcome", yw), ("passer_rating", Rw)):
        e = v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0]
        out["depth_partial_r2"][k] = float(1 - e @ e / (v @ v))
    # zero check: the rating of a passer the receiver only gets next season should not move this season's catches
    main = (x.f.group_by("r", "season", "q").len().sort(["len", "q"], descending=[True, False])
            .group_by("r", "season", maintain_order=True).first().drop("len"))  # fmt: skip
    nxt = main.with_columns(season=c("season") - 1).rename({"q": "nq"})
    had = x.f.select("r", "season", "q").unique().rename({"q": "nq"}).with_columns(had=pl.lit(True))
    nxt = nxt.join(had, on=["r", "season", "nq"], how="left").filter(c("had").is_null()).drop("had")
    cur = main.rename({"q": "cq"})
    k = x.f.drop("R", "S", "N", "ps", "pn").join(nxt, on=["r", "season"]).join(cur, on=["r", "season"])
    k = k.with_columns(q=c("nq"), season=c("season") + 1)
    k = x.rate(k, ["q", "r", "season"]).rename({"R": "Rn"}).drop("S", "N", "ps", "pn")
    k = x.rate(k.with_columns(q=c("cq"), season=c("season") - 1), ["q", "r", "season"])
    g = np.unique((k["r"] + "|" + k["season"].cast(pl.String)).to_numpy().astype(str), return_inverse=True)[1]
    # both ratings are fixed within a receiver-season, so compare across receiver-seasons, team by team
    V = np.column_stack([np.ones(k.height), k["Rn"].to_numpy(), k["R"].to_numpy()])
    team = np.unique(k["team"].to_numpy().astype(str), return_inverse=True)[1]
    yk = k["dev"].to_numpy()
    T = team.max() + 1
    XX = np.array([V[team == t].T @ V[team == t] for t in range(T)])
    Xy = np.array([V[team == t].T @ yk[team == t] for t in range(T)])
    rng = np.random.default_rng(0)
    bs = []
    for _ in range(2000):
        w = np.bincount(rng.integers(0, T, T), minlength=T)
        bs.append(np.linalg.solve(np.tensordot(w, XX, 1), w @ Xy)[1])
    out["zero_check"] = {"slope": float(np.linalg.solve(XX.sum(0), Xy.sum(0))[1]), "lo": float(np.quantile(bs, 0.05)),
                         "hi": float(np.quantile(bs, 0.95)), "receiver_seasons": int(g.max() + 1)}  # fmt: skip
    (C.OUT / "stage3_I1627.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    n = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 200
    if sys.argv[1] == "plant":
        plant(n)
    elif sys.argv[1] == "plant1627":
        plant_i1627(n)
    elif sys.argv[1] == "open1627":
        open_i1627()
    else:
        open_(sys.argv[2:])
