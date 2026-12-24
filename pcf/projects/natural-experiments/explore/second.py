# ruff: noqa: E501
"""The second look (METHOD2.md): changes against a forecast, three checks, then the three known answers.

    python projects/natural-experiments/explore/second.py grade     -> grades2.csv, weights2.csv
    python projects/natural-experiments/explore/second.py known     -> known2.csv

Run from pcf/ after events.py and qb_fixes.py. `grade` never reads a real effect: after a real
change it reads nothing, only the games before it and games of unchanged teams.
"""

from __future__ import annotations

import bisect
import sys
import time
from collections import defaultdict

import numpy as np
import polars as pl

from common import HERE, SEED, c, outcomes, part, team, team_games
from est import BOOT, GAMES, Panel, Row, World
from rows import F_SPEC, QB_KEYS, SPEC, SeasonRow, SeasonWorld, build

PRE, POST, OLD, MIN_OLD, BAND, NEED, HAVE = 4, 4, 16, 8, 0.25, 20, 0.9
NOISE = [(f"{who} ({o})", "noise", [role], worth, o, [("A", role)], False) for o, worth in (("pass_oe", 1.0), ("adot", 0.4))
         for who, role in (("A lineman", "lineman"), ("A top receiver", "top receiver"))]


class Forecast:
    """The panel of games, each value less its week's league mean, and the fitted forecasts."""

    def __init__(self):
        self.w = w = World(churn=False)
        w.rows = pl.read_csv(HERE / "changes2.csv", infer_schema_length=None)
        w.same = defaultdict(set)
        for r in w.rows.filter(c("k").is_not_null()).iter_rows(named=True):
            w.same[(r["kind"], r["role"], r["team"], r["season"], r["side"])].add(r["k"])
        tg = outcomes(team_games(2006))
        pbp = part("play", "pbp", 2006, ["game_id", "posteam", "season_type", "pass_attempt", "sack", "air_yards", "location"])
        ad = pbp.filter((c("pass_attempt") == 1) & (c("sack") == 0) & c("air_yards").is_not_null() & c("posteam").is_not_null()).with_columns(team=team(c("posteam")))
        tg = tg.join(ad.group_by("game_id", "team").agg(adot=c("air_yards").mean()), on=["game_id", "team"], how="left")
        outs = ["off_epa", "def_epa", "pass_oe", "ttt", "adot"]
        w.panel = p = Panel(tg.with_columns(group=c("season")), outs, GAMES)
        w.season_of = {(t, i): (s, k) for (t, s, k), i in p.at.items()}
        neutral = set(pbp.filter(c("location") == "Neutral")["game_id"].to_list())
        sch = part("team_game", "schedule", 2006, ["game_id", "team", "opponent", "home", "game_type"]).filter(c("game_type") == "REG").with_columns(team=team(c("team")), opponent=team(c("opponent")))
        info = {(r["game_id"], r["team"]): r for r in sch.iter_rows(named=True)}
        at_game = {(r["team"], r["season"], r["week"]): r["game_id"] for r in tg.iter_rows(named=True)}
        self.opp, self.home, self.when = {}, {}, {}
        for t in p.teams:
            self.when[t] = list(zip(p.group[t], p.week[t]))
            games = [at_game[(t, s, wk)] for s, wk in self.when[t]]
            self.opp[t] = [info[(g, t)]["opponent"] for g in games]
            self.home[t] = [0.0 if g in neutral else (1.0 if info[(g, t)]["home"] else -1.0) for g in games]
        # league mean by (season, week), from the table as it stands (a planted effect does not move it)
        self.league = {}
        for o in outs:
            acc = defaultdict(list)
            for t in p.teams:
                for key, v in zip(self.when[t], p.v[o][t]):
                    if not np.isnan(v):
                        acc[key].append(v)
            self.league[o] = {k: float(np.mean(v)) for k, v in acc.items()}
        self.base = {o: {t: p.v[o][t] - np.array([self.league[o].get(k, np.nan) for k in self.when[t]]) for t in p.teams} for o in outs}
        self._opp, self._fit, self._res, self._un = {}, {}, {}, {}

    # ------------------------------------------------ inputs
    def opp_form(self, o: str, v: str, key: tuple) -> float:
        """What opponents did against v (the stat from their side), over v's last 16 games before `key`."""
        at = bisect.bisect_left(self.when[v], key)
        if (o, v, at) not in self._opp:
            x = []
            for i in range(max(0, at - OLD), at):
                u = self.opp[v][i]
                j = bisect.bisect_left(self.when[u], self.when[v][i])
                x.append(self.base[o][u][j])
            x = np.array(x)
            x = x[~np.isnan(x)]
            self._opp[(o, v, at)] = float(x.mean()) if x.size >= MIN_OLD else np.nan
        return self._opp[(o, v, at)]

    def inputs(self, o: str, t: str, pre: list[int], post: list[int]):
        """(recent, older, [(post index, x)]) from what was known before post[0]; None if not there."""
        if len(pre) < 3 or not post:
            return None
        b = self.base[o][t]
        r, old = b[pre], b[max(0, pre[0] - OLD) : pre[0]]
        r, old = r[~np.isnan(r)], old[~np.isnan(old)]
        if not r.size or old.size < MIN_OLD:
            return None
        recent, older = float(r.mean()), float(old.mean())
        g = self.when[t][post[0]]
        xs = [(i, np.array([1.0, recent, older, f, self.home[t][i]])) for i in post if not np.isnan(f := self.opp_form(o, self.opp[t][i], g))]
        return (recent, older, xs) if xs else None

    def window(self, t: str, s: int, k: int, length: int = POST):
        p = self.w.panel
        pre = [p.at[(t, s, j)] for j in range(max(0, k - PRE), k) if (t, s, j) in p.at]
        post = [p.at[(t, s, j)] for j in range(k, k + length) if (t, s, j) in p.at]
        return pre, post

    # ------------------------------------------------ the fit and the unchanged teams
    def onsets(self):
        return sorted((t, s, k) for (t, s, k) in self.w.panel.at if k >= 3)

    def weights(self, o: str, keys: tuple, side: str, mode: str) -> dict:
        """season -> coefficients fit without that season ("loso") or on earlier seasons only."""
        if (o, keys, side, mode) not in self._fit:
            ok = self.w.eligible(list(keys), side)
            xx, xy = defaultdict(lambda: np.zeros((5, 5))), defaultdict(lambda: np.zeros(5))
            for t, s, k in self.onsets():
                pre, post = self.window(t, s, k)
                got = self.inputs(o, t, pre, post)
                if got is None or not ok(t, pre, post):
                    continue
                for i, x in got[2]:
                    y = self.base[o][t][i]
                    if not np.isnan(y):
                        xx[s] += np.outer(x, x)
                        xy[s] += x * y
            out = {}
            for s in sorted({s for _, s, _ in self.w.panel.at}):
                use = [u for u in sorted(xx) if (u != s if mode == "loso" else u < s)]
                if use:
                    out[s] = np.linalg.solve(sum(xx[u] for u in use), sum(xy[u] for u in use))
            self._fit[(o, keys, side, mode)] = out
        return self._fit[(o, keys, side, mode)]

    def residual(self, o, keys, side, mode, t, pre, post, actual: np.ndarray | None = None) -> float:
        s = self.w.panel.group[t][post[0]]
        got, b = self.inputs(o, t, pre, post), self.weights(o, keys, side, mode).get(s)
        if got is None or b is None:
            return np.nan
        e = [(actual[i] - self.league[o].get(self.when[t][i], np.nan) if actual is not None else self.base[o][t][i]) - float(x @ b) for i, x in got[2]]
        e = [v for v in e if not np.isnan(v)]
        return float(np.mean(e)) if e else np.nan

    def unchanged(self, o, keys, side, mode, s: int, weeks: tuple) -> dict:
        """team -> residual for every unchanged team in these weeks of season s (weeks[0] = onset)."""
        key = (o, keys, side, mode, s, weeks)
        if key not in self._un:
            ok = self.w.eligible(list(keys), side)
            out = {}
            for u in self.w.panel.teams:
                i0 = bisect.bisect_left(self.when[u], (s, weeks[0]))
                pre = [i for i in range(max(0, i0 - PRE), i0) if self.when[u][i][0] == s]
                by_week = self.w.panel.by_week[s].get(u, {})
                post = [by_week[wk] for wk in weeks if wk in by_week]
                if len(pre) < 3 or not post or not ok(u, pre, post):
                    continue
                e = self.residual(o, keys, side, mode, u, pre, post)
                if not np.isnan(e):
                    out[u] = e
            self._un[key] = out
        return self._un[key]

    def effect(self, o, keys, side, mode, t, pre, post, actual=None) -> float:
        s = self.w.panel.group[t][post[0]]
        mine = self.residual(o, keys, side, mode, t, pre, post, actual)
        others = [v for u, v in self.unchanged(o, keys, side, mode, s, tuple(self.w.panel.week[t][i] for i in post)).items() if u != t]
        return mine - float(np.mean(others)) if others and not np.isnan(mine) else np.nan

    def lookalikes(self, o, keys, side, mode):
        """Every unchanged team-window: recent form, its miss for 1..4 post games, its team-season."""
        key = (o, keys, side, mode, "look")
        if key not in self._res:
            ok = self.w.eligible(list(keys), side)
            recent, eff, who = [], [], []
            for t, s, k in self.onsets():
                pre, post = self.window(t, s, k)
                got = self.inputs(o, t, pre, post)
                if got is None or not ok(t, pre, post):
                    continue
                recent.append(got[0])
                eff.append([self.effect(o, keys, side, mode, t, pre, post[:n]) if len(post) >= n else np.nan for n in range(1, POST + 1)])
                who.append((t, s))
            self._res[key] = (np.array(recent), np.array(eff), who)
        return self._res[key]


def fair(row, changes: list[tuple]) -> dict:
    """Check 1. `changes` = (team-season, sign, length, recent, look-alike set) per estimable change."""
    weight: dict[tuple, float] = defaultdict(float)  # team-season of a look-alike -> sum of weight * miss
    mass: dict[tuple, float] = defaultdict(float)
    have = 0
    for _, sign, n, recent, (r, eff, who) in changes:
        band = BAND * r.std()
        ix = np.flatnonzero((np.abs(r - recent) <= band) & np.isfinite(eff[:, n - 1]))
        if ix.size < NEED:
            continue
        have += 1
        for i in ix:
            weight[who[i]] += sign * eff[i, n - 1] / ix.size
            mass[who[i]] += 1 / ix.size
    out = {"n": len(changes), "clusters": len({x[0] for x in changes}), "look_share": have / len(changes) if changes else 0.0}
    if not have:
        return out | {"miss": np.nan, "miss_lo": np.nan, "miss_hi": np.nan, "fair": False}
    keys = sorted(weight)
    a, b = np.array([weight[k] for k in keys]), np.array([mass[k] for k in keys])
    m = np.random.default_rng([SEED, len(keys)]).multinomial(len(keys), np.full(len(keys), 1 / len(keys)), size=BOOT).astype(float)
    d = (m @ a) / (m @ b)
    miss = float(a.sum() / b.sum())
    out |= {"miss": miss, "miss_lo": float(np.quantile(d, 0.05)), "miss_hi": float(np.quantile(d, 0.95))}
    out["fair"] = bool(out["look_share"] >= HAVE and abs(miss) < 0.25 * row.worth)
    return out


class ForecastRow(Row):
    """Stage 1's Row (fake dates, plant, intervals) with the forecast as its estimator."""

    def __init__(self, fc: Forecast, base: Row, mode: str):
        super().__init__(base.w, base.changes, base.sides, base.keys, base.worth)
        self.halves = []
        self.fc, self.mode, self.k = fc, mode, tuple(base.keys)

    def est(self, ch, side, want_post: bool = True):
        key = (ch.team, ch.season, ch.k, tuple(ch.pre), tuple(ch.post), ch.outcome, side, want_post)
        if key not in self.cache:
            fc, out = self.fc, None
            if fc.inputs(ch.outcome, ch.team, ch.pre, ch.post) is not None and ch.season in fc.weights(ch.outcome, self.k, side, self.mode):
                if not want_post:
                    out = (0.0, 0.0, np.nan)
                else:
                    table = self.w.panel.v[ch.outcome][ch.team]  # the live table, so a plant is seen
                    e = fc.effect(ch.outcome, self.k, side, self.mode, ch.team, ch.pre, ch.post, table)
                    out = None if np.isnan(e) else (0.0, 0.0, ch.sign * e)
            self.cache[key] = out
        return self.cache[key]

    def _summary(self, got):
        out = Row._summary(self, got)
        self.halves.append((out[2] - out[1]) / 2)
        return out

    def fair(self) -> dict:
        got = []
        for ch, sd in zip(self.changes, self.sides):
            if self.est(ch, sd, False) is not None:
                recent = self.fc.inputs(ch.outcome, ch.team, ch.pre, ch.post)[0]
                got.append(((ch.team, ch.season), ch.sign, len(ch.post), recent, self.fc.lookalikes(ch.outcome, self.k, sd, self.mode)))
        return fair(self, got)


class SeasonForecast:
    """F: the same, a season a game. recent = seasons s-2 and s-1, older = s-3."""

    def __init__(self):
        self.w = w = SeasonWorld()
        p = w.panel
        years = sorted({s for (_, s, _) in p.at})
        self.league = {s: float(np.nanmean([p.v["run_epa"][t][i] for (t, y, _), i in p.at.items() if y == s])) for s in years}
        self.base = {(t, s): p.v["run_epa"][t][i] - self.league[s] for (t, s, _), i in p.at.items()}
        self.neither = {k for k, r in w.role.items() if r["role"] == "neither"}
        self._b = {}

    def x(self, t: str, s: int):
        v = [self.base.get((t, s - j), np.nan) for j in (1, 2, 3)]
        return None if np.isnan(v).any() else np.array([1.0, (v[0] + v[1]) / 2, v[2]])

    def weights(self, mode: str) -> dict:
        if mode not in self._b:
            rows = [(t, s, self.x(t, s)) for t, s in sorted(self.neither) if self.w.role[(t, s)]["clean"] and (t, s) in self.base]
            out = {}
            for s in sorted(self.league):
                use = [(x, self.base[(t, y)]) for t, y, x in rows if x is not None and (y != s if mode == "loso" else y < s)]
                if len(use) > 3:
                    out[s] = np.linalg.lstsq(np.array([u[0] for u in use]), np.array([u[1] for u in use]), rcond=None)[0]
            self._b[mode] = out
        return self._b[mode]

    def residual(self, t: str, s: int, mode: str, actual: float | None = None) -> float:
        x, b = self.x(t, s), self.weights(mode).get(s)
        if x is None or b is None or (t, s) not in self.base:
            return np.nan
        return float((self.base[(t, s)] if actual is None else actual - self.league[s]) - x @ b)

    def effect(self, t: str, s: int, mode: str, actual: float | None = None) -> float:
        others = [e for u, y in sorted(self.neither) if y == s and u != t and not np.isnan(e := self.residual(u, y, mode))]
        return self.residual(t, s, mode, actual) - float(np.mean(others))


class ForecastSeasonRow(SeasonRow):
    _summary = ForecastRow._summary

    def __init__(self, fc: SeasonForecast, base: Row, mode: str):
        Row.__init__(self, base.w, base.changes, base.sides, base.keys, base.worth)
        self.halves = []
        self.fc, self.mode = fc, mode

    def est(self, ch, side, want_post: bool = True):
        key = (ch.team, ch.season, ch.k, want_post)
        if key not in self.cache:
            out = None
            if self.fc.x(ch.team, ch.k) is not None and ch.k in self.fc.weights(self.mode):
                if not want_post:
                    out = (0.0, 0.0, np.nan)
                else:
                    i = self.w.panel.at[(ch.team, ch.k, ch.k)]
                    e = self.fc.effect(ch.team, ch.k, self.mode, self.w.panel.v["run_epa"][ch.team][i])
                    out = None if np.isnan(e) else (0.0, 0.0, e)
            self.cache[key] = out
        return self.cache[key]

    def fair(self) -> dict:
        who = [k for k in sorted(self.fc.neither) if not np.isnan(self.fc.residual(*k, self.mode))]
        r = np.array([self.fc.x(*k)[1] for k in who])
        eff = np.array([[self.fc.effect(*k, self.mode)] for k in who])
        got = [((ch.team, ch.k), ch.sign, 1, self.fc.x(ch.team, ch.k)[1], (r, eff, who)) for ch, sd in zip(self.changes, self.sides) if self.est(ch, sd, False) is not None]
        return fair(self, got)


def grade(row) -> dict:
    out = row.fair()
    row.halves = []
    out |= row.fake()
    half = float(np.nanmedian(row.halves)) if row.halves else np.nan
    out["mde_strict"] = half * (1.6449 + 0.8416) / 1.6449  # METHOD2, changes 1
    out |= row.earlier()
    out["fake_pass"] = bool(out.get("fake_ok")) and out.get("earlier_ok") is not False
    out["seen"] = bool(out.get("seen"))
    out["passes"] = bool(out["fair"]) and out["fake_pass"] and out["seen"]
    return out


def main_grade():
    fc, season = Forecast(), SeasonForecast()
    results = []
    jobs = [(n, k, counts, roles, worth, o, keys) for n, k, roles, worth, o, keys, counts in SPEC] + [(n, k, counts, roles, worth, o, keys) for n, k, roles, worth, o, keys, counts in NOISE]
    for mode, samples in (("loso", ("clean", "all")), ("earlier", ("clean",))):
        for name, kind, counts, roles, worth, outcome, keys in jobs:
            for sample in samples:
                t = time.time()
                row = ForecastRow(fc, build(fc.w, roles, outcome, keys, worth, sample == "clean"), mode)
                g = grade(row)
                results.append({"fit": mode, "row": name, "kind": kind, "counts": counts, "sample": sample, "outcome": outcome, "worth": worth, **g})
                show(results[-1], time.time() - t)
        for name, role, worth in F_SPEC:
            for sample in samples:
                t = time.time()
                row = ForecastSeasonRow(season, season.w.row(role, worth, sample == "clean"), mode)
                results.append({"fit": mode, "row": name, "kind": "F", "counts": True, "sample": sample, "outcome": "run_epa", "worth": worth, **grade(row)})
                show(results[-1], time.time() - t)
    pl.DataFrame(results, infer_schema_length=None).write_csv(HERE / "grades2.csv", float_precision=5)
    # the forecast's weights (mean over left-out seasons), for the main keys
    w = []
    for o, keys, side in [("off_epa", (("A", "lineman"),), "offense"), ("def_epa", (("A", "key defender"),), "defense"), ("ttt", (("A", "lineman"),), "offense"),
                          ("pass_oe", (("A", "lineman"),), "offense"), ("adot", (("A", "lineman"),), "offense")]:
        b = np.mean(list(fc.weights(o, keys, side, "loso").values()), axis=0)
        w.append({"outcome": o, "intercept": b[0], "recent": b[1], "older": b[2], "opponent": b[3], "home": b[4]})
    b = np.mean(list(season.weights("loso").values()), axis=0)
    w.append({"outcome": "run_epa (season)", "intercept": b[0], "recent": b[1], "older": b[2], "opponent": None, "home": None})
    pl.DataFrame(w).write_csv(HERE / "weights2.csv", float_precision=5)


def show(r: dict, secs: float):
    print(f"{r['fit']:7s} {r['row']:30s} {r['sample']:5s} n={r['n']:4d}/{r['clusters']:3d} miss={r['miss']:8.4f} look={r['look_share']:.2f} fair={r['fair']!s:5s} "
          f"excl={r.get('fake_excl', float('nan')):.3f} fake={r['fake_pass']!s:5s} earlier={r.get('earlier_ok')} mde={r.get('mde', float('nan')):.4f} seen={r['seen']!s:5s} shift={r.get('plant_shift', float('nan')):.4f} PASS={r['passes']} [{secs:.0f}s]", flush=True)


KNOWN = [
    ("F633/F653 starting QB out, points a play", ["QB", "QB benched"], QB_KEYS, "off_epa", 0.04, -0.056, (-0.059, -0.056)),
    ("F656 lineman out, time to throw (s)", ["lineman"], [("A", "lineman")], "ttt", 0.02, -0.024, (-0.024, -0.024)),
    ("F390 backup QB, pass rate over expected (points)", ["QB", "QB benched"], QB_KEYS, "pass_oe", 1.5, -1.73, (-1.73, -1.73)),
]


def main_known():
    fc, out = Forecast(), []
    for mode, samples in (("loso", ("clean", "all")), ("earlier", ("clean",))):
        for name, roles, keys, outcome, worth, size, (lo_k, hi_k) in KNOWN:
            for sample in samples:
                row = ForecastRow(fc, build(fc.w, roles, outcome, keys, worth, sample == "clean"), mode)
                e = row.effect()
                recovered = bool(e["effect"] < 0 and e["lo"] <= hi_k and e["hi"] >= lo_k)
                g = grade(row)
                e |= {k: g[k] for k in ("miss", "fair", "fake_excl", "fake_ok", "earlier_ok", "mde", "passes")}
                out.append({"fit": mode, "known": name, "sample": sample, "size": size, **e, "recovered": recovered, "excludes_zero": bool(e["lo"] > 0 or e["hi"] < 0)})
                print(f"{mode:7s} {name:48s} {sample:5s} n={e['n']:4d}/{e['clusters']} effect={e['effect']:8.4f} ({e['lo']:8.4f}, {e['hi']:8.4f}) recovered={recovered} row_passes={e['passes']}", flush=True)
    pl.DataFrame(out, infer_schema_length=None).write_csv(HERE / "known2.csv", float_precision=5)


if __name__ == "__main__":
    {"grade": main_grade, "known": main_known}[sys.argv[1]]()
