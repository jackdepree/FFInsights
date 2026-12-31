"""The unit-season table: what each unit called, and the two men's histories elsewhere.

A man's history is his team-seasons as head coach, or as that unit's coordinator, at other
franchises and never shared with the other man, pulled toward the league by k = (1 - r) / r
(r: the measure's season-to-season repeat). `before`-only rows use earlier seasons only (the
walk); the others use every season (attribution, decision 0102 call 3)."""

from __future__ import annotations

from dataclasses import dataclass, fields

import numpy as np

from pcf.experts.play_caller import data as D

STAFF_FIRST = 2006  # the staff table's first season
SIDE_SIGN = {"def": 1.0, "off": -1.0, None: 0.0}


@dataclass
class Rows:
    """One row per unit-season, arrays aligned; `z`, `own`, `hh`, `hc_` are (n, measures)."""

    season: np.ndarray
    team: np.ndarray
    hc: np.ndarray
    coord: np.ndarray
    z: np.ndarray
    own: np.ndarray  # last season's z, shrunk by the measure's repeat
    hh: np.ndarray  # the head coach's history
    hco: np.ndarray  # the coordinator's history
    nh: np.ndarray
    nc: np.ndarray
    side: np.ndarray  # +1 defensive head coach (past jobs), -1 offensive, 0 unknown
    tenure: np.ndarray  # earlier seasons this pair worked together at this team
    tree: np.ndarray  # the two share a coaching tree
    tau: np.ndarray  # the measures' repeat used for the shrink (n, measures)

    def __len__(self) -> int:
        return len(self.season)

    def take(self, idx) -> Rows:
        return Rows(**{f.name: getattr(self, f.name)[idx] for f in fields(self)})

    def replace(self, **kw) -> Rows:
        return Rows(**{f.name: kw.get(f.name, getattr(self, f.name)) for f in fields(self)})

    def mask(self, own: bool = True, keep=None) -> np.ndarray:
        """(n, measures): a unit-season's measure counts if it was called, both men have a
        history, and (for the walk) the team had a season before. `keep`: measure indexes."""
        m = ~np.isnan(self.z) & (self.nh > 0) & (self.nc > 0)
        if own:
            m &= ~np.isnan(self.own)
        if keep is not None:
            only = np.zeros(m.shape[1], bool)
            only[list(keep)] = True
            m &= only
        return m


class Table:
    """The staff table and unit z values for one unit, ready to build rows from."""

    def __init__(self, unit: str, staff, z: dict, jobs: dict):
        """`staff`: `data.staff_table`'s frame; `z`: `data.z_table`'s dict; `jobs`: `past_jobs`."""
        self.unit, self.z, self.jobs = unit, z, jobs
        self.ms = list(D.MEASURES[unit])
        coord = D.COORD[unit]
        self.seasons: list[dict] = []  # clean team-seasons (one head coach, coordinator unchanged)
        self.first_hc: dict[str, int] = {}
        for r in staff.to_dicts():
            self.first_hc[r["hc"]] = min(r["season"], self.first_hc.get(r["hc"], 9999))
            if r["n_hc"] == 1 and not r[f"{coord}_changed"] and (r["team"], r["season"]) in z:
                self.seasons.append(
                    {"team": r["team"], "season": r["season"], "hc": r["hc"], "coord": r[coord]}
                )
        self.seasons.sort(key=lambda r: (r["season"], r["team"]))
        self.by_man: dict[str, list[dict]] = {}
        for r in self.seasons:
            for man in {r["hc"], r["coord"]} - {None}:
                self.by_man.setdefault(man, []).append(r)

    def history(self, man, team, other, tau, before=None) -> tuple[np.ndarray, np.ndarray]:
        """(h, n) per measure for `man` elsewhere, without seasons `other` shared."""
        take = [
            r
            for r in self.by_man.get(man, [])
            if r["team"] != team
            and not (other and (r["hc"] == other or r["coord"] == other))
            and (before is None or r["season"] < before)
        ]
        h, n = np.full(len(self.ms), np.nan), np.zeros(len(self.ms))
        if take:
            x = np.array([self.z[(r["team"], r["season"])] for r in take])
            n = (~np.isnan(x)).sum(0).astype(float)
            k = (1 - tau) / tau
            h = np.where(n > 0, np.nansum(x, 0) / (n + k), np.nan)
        return h, n

    def _bosses(self, man: str, team: str, season: int) -> set:
        """The head coaches `man` served under as a coordinator, earlier and elsewhere."""
        return {
            r["hc"]
            for r in self.by_man.get(man, [])
            if r["coord"] == man and r["season"] < season and r["team"] != team
        }

    def rows(self, walk: bool) -> Rows:
        """Unit-seasons from 2006 with a named coordinator who isn't the head coach."""
        out = {f.name: [] for f in fields(Rows)}
        cache: dict[int | None, np.ndarray] = {}
        for r in self.seasons:
            s, team, hc, co = r["season"], r["team"], r["hc"], r["coord"]
            if s < STAFF_FIRST or co is None or hc is None or co == hc:
                continue
            before = s if walk else None
            if before not in cache:
                cache[before] = D.repeat(self.z, len(self.ms), before)
            tau = cache[before]
            hh, nh = self.history(hc, team, co, tau, before)
            hco, nc = self.history(co, team, hc, tau, before)
            prev = self.z.get((team, s - 1))
            own = np.full(len(self.ms), np.nan) if prev is None else prev * tau
            boss_h, boss_c = self._bosses(hc, team, s), self._bosses(co, team, s)
            values = {
                "season": s, "team": team, "hc": hc, "coord": co,
                "z": self.z[(team, s)], "own": own, "hh": hh, "hco": hco, "nh": nh, "nc": nc,
                "side": SIDE_SIGN[D.side_of(hc, self.first_hc, self.jobs)],
                "tenure": sum(1 for q in self.by_man.get(co, []) if q["team"] == team
                              and q["hc"] == hc and q["coord"] == co and q["season"] < s),
                "tree": bool(boss_h & boss_c) or hc in boss_c or co in boss_h,
                "tau": tau,
            }  # fmt: skip
            for k, v in values.items():
                out[k].append(v)
        return Rows(**{k: np.array(v) for k, v in out.items()})


def fake(rows: Rows, rng: np.random.Generator, which=("h", "c")) -> Rows:
    """Each row gets another same-season row's history (both men, or one): no true link."""
    new = {}
    for man, (h, n) in {"h": ("hh", "nh"), "c": ("hco", "nc")}.items():
        if man not in which:
            continue
        idx = np.arange(len(rows))
        for s in np.unique(rows.season):
            at = np.flatnonzero(rows.season == s)
            idx[at] = rng.permutation(at)
        new[h], new[n] = getattr(rows, h)[idx], getattr(rows, n)[idx]
    return rows.replace(**new)


def fake_elsewhere(table: Table, rows: Rows, walk: bool):
    """The gate's fake men: each row gets another same-season row's man, with that man's history
    worked out for this row's team as a real man's is (never with this team's own seasons).
    Returns `draw(rows, rng)` for rows in the same order as `rows`."""
    n, m = len(rows), rows.z.shape[1]
    h = {k: np.full((n, n, m), np.nan) for k in ("hh", "hco")}
    c = {k: np.zeros((n, n, m)) for k in ("nh", "nc")}
    for s in np.unique(rows.season):
        at = np.flatnonzero(rows.season == s)
        before = s if walk else None
        for i in at:
            for j in at:
                team, tau = rows.team[i], rows.tau[i]
                h["hh"][i, j], c["nh"][i, j] = table.history(
                    rows.hc[j], team, rows.coord[j], tau, before
                )
                h["hco"][i, j], c["nc"][i, j] = table.history(
                    rows.coord[j], team, rows.hc[j], tau, before
                )

    def draw(of: Rows, rng: np.random.Generator) -> Rows:
        new = {}
        for hist, count in (("hh", "nh"), ("hco", "nc")):
            idx = np.arange(n)
            for s in np.unique(rows.season):
                at = np.flatnonzero(rows.season == s)
                idx[at] = rng.permutation(at)
            new[hist] = h[hist][np.arange(n), idx]
            new[count] = c[count][np.arange(n), idx]
        return of.replace(**new)

    return draw


def shuffle_modifiers(rows: Rows, rng: np.random.Generator) -> Rows:
    """R2's null: the modifier columns permuted among same-season units, histories untouched."""
    idx = np.arange(len(rows))
    for s in np.unique(rows.season):
        at = np.flatnonzero(rows.season == s)
        idx[at] = rng.permutation(at)
    return rows.replace(side=rows.side[idx], tenure=rows.tenure[idx])
