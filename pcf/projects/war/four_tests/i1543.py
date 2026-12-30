# ruff: noqa: E501
"""I1543 (cap one play at 4 points) and I1544 (leave out decided plays): FOUR_TESTS_RULES.md, 3-4.

    python projects/war/four_tests/i1543.py cap build     # values and forecasts, with reproduction checks
    python projects/war/four_tests/i1543.py cap plant     # planted checks only, prints no estimate
    python projects/war/four_tests/i1543.py cap real      # opens what `plant` passed
    (`wp` in place of `cap` for I1544)
"""

from __future__ import annotations

import dataclasses
import json
import sys

import numpy as np
import polars as pl

from common import D, R, SCRATCH, WAR_RUN, boot_counts, c, frames, saved
from pcf.experts.war import board as B
from pcf.experts.war import opponent as OPP
from pcf.experts.war import priors as PR
from pcf.experts.war import project as P
from pcf.experts.war import run as X
from pcf.experts.war import seat as SEAT
from pcf.experts.war import sizing as S
from pcf.experts.war import split as SP

CAP, WP = 4.0, (0.05, 0.95)
FEATS = ["uv0", "std", "Pv", "Pg", "P820", "Pgu", "qb"]
FIT, TESTED = range(2017, 2024), range(2018, 2024)
GAIN, DRAWS = 0.004, 200
ROWKEY = ["pid", "season"]


def changed(f, on, test: str):
    """(plays, on) as WAR's readers see them under `test`."""
    if test == "today":
        return f.plays, on
    if test == "cap":
        return f.plays.with_columns(c("epa").clip(-CAP, CAP)), on
    wp = pl.concat([D._view(s).table("play").select("game_id", "play_id", "wp") for s in D.SEASONS])
    plays = f.plays.join(wp, on=["game_id", "play_id"], how="left", maintain_order="left")
    assert plays["wp"].is_not_null().mean() > 0.95
    plays = plays.filter(c("wp").is_null() | c("wp").is_between(*WP)).drop("wp")
    return plays, on.join(plays.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")


def values(plays: pl.DataFrame, on: pl.DataFrame) -> pl.DataFrame:
    """The season value a play, as the board counts it: (pid, season, side, grp, team, n, v)."""
    m = R.meta(on)
    field = R.with_field(plays, on)
    raw = R.gate_raw(plays, on, m, D.SEASONS)
    counted = R.value_involvements(field, m)
    touched = R.touch(field, m, counted=counted).join(m, on=R.KEYS)
    both = pl.concat([touched.select(raw.columns), raw.filter(~c("grp").is_in(list(R.TOUCH)))], how="vertical_relaxed")
    x = B.replacement(both)
    hv = S.hit_values(x.select("pid", "season", "side", "grp", "n"), R.hits(plays, on, D.SEASONS))
    mh = saved("war", WAR_RUN, "multipliers").filter(c("term") == "hits").select(season=c("through").cast(pl.Int32), mh="m")
    x = x.join(hv, on=R.KEYS, how="left").join(mh, on="season", how="left")
    x = x.with_columns(v=c("rate") - c("repl") + c("over").fill_null(0) * c("mh").fill_null(0))
    split = SP.split_rates(field, m, 0.5, 0.5).select("pid", "season", "side", "rate_split")
    x = x.join(split, on=R.KEYS, how="left")
    x = x.with_columns(v=pl.when(c("grp").is_in(list(SP.SPLIT_GROUPS))).then(pl.coalesce("rate_split", "v")).otherwise(c("v")))
    return x.select("pid", "season", "side", "grp", "team", "n", "v")


class Weekly:
    """The shipped weekly forecast with Pg and Pgu read from the given plays."""

    def __init__(self, f, on):
        self.f = f
        m = R.meta(on)
        self.V = R.voe(f.voe, m)
        self.H = R.hits(f.plays, on, D.SEASONS)
        self.units = P.unit_games(f.plays)
        rows = P.lineup(f, self.units)
        self.W = P.weigh(rows, P.played_from_snaps(f), self.units)
        base = P.add(self.units, P.project(self.W, self.V, "v", "Pv"))
        base = P.add(base, P.project(self.W, self.H, "x", "P820"))
        self.seats = SEAT.seats(2017, 2024)
        self.base = base

    def __call__(self, plays, on) -> pl.DataFrame:
        m = R.meta(on)
        G = R.centre(R.gate_raw(plays, on, m, D.SEASONS), "rate").select(*R.KEYS, g="rate")
        K = R.k_table(R.halves(R.with_field(plays, on), on, m, D.SEASONS[:-1]), D.SEASONS)
        gu, _ = PR.in_season(dataclasses.replace(self.f, plays=plays), on, m, self.W, G, self.H, K)
        u = P.add(self.base, P.project(self.W, G, "g", "Pg"))
        u = u.filter(c("season").is_in(list(X.ALL)) & c("uv0").is_not_null())
        u = P.add(u, P.project(self.W, gu, "g", "Pgu", by_row=True))
        u = SEAT.add(u, self.seats)
        return OPP.add(X.ranges(u, FEATS)).sort("season", "week", "game_id", "team", "side")


def build(test: str) -> None:
    f = frames()
    on = R.on_field(f)
    plays, on2 = changed(f, on, test)
    w = Weekly(f, on)
    if not (SCRATCH / "v_today.parquet").exists():
        v = values(f.plays, on)
        v.write_parquet(SCRATCH / "v_today.parquet")
        hist = saved("war", WAR_RUN).select(pid="gsis_id", season=c("season").cast(pl.Int32), side="side", grp="group", sp=c("season_points") / c("plays"))
        j = v.join(hist, on=["pid", "season", "side", "grp"]).filter(c("season").is_between(2017, 2024) & ~c("grp").is_in(list(SP.SPLIT_GROUPS)))
        print("reproduction, value a play (not QB/WR/TE): rows", j.height, "largest difference", float((j["v"] - j["sp"]).abs().max()))
        fc = w(f.plays, on)
        fc.write_parquet(SCRATCH / "fc_today.parquet")
        old = saved("war", WAR_RUN, "units").select("game_id", "team", "side", old="mean", oPg="Pg", oPgu="Pgu")
        j = fc.join(old, on=["game_id", "team", "side"])
        print("reproduction, weekly: unit-games", j.height, "of", old.height, "largest difference mean/Pg/Pgu",
              *[float((j[a] - j[b]).abs().max()) for a, b in (("mean", "old"), ("Pg", "oPg"), ("Pgu", "oPgu"))])  # fmt: skip
    values(plays, on2).write_parquet(SCRATCH / f"v_{test}.parquet")
    w(plays, on2).write_parquet(SCRATCH / f"fc_{test}.parquet")
    for h in (0, 1):
        for name, (p, o) in (("today", (f.plays, on)), (test, (plays, on2))):
            hp = p.filter(c("week") % 2 == h)
            values(hp, o.join(hp.select("game_id", "play_id"), on=["game_id", "play_id"], how="semi")).write_parquet(SCRATCH / f"v_{name}_half{h}.parquet")
    print("built", test, "plays kept", plays.height, "of", f.plays.height, "plays over the cap", int((f.plays["epa"].abs() > CAP).sum()))


# ---------------------------------------------------------------- the season-to-season rows
def one_per_player(v: pl.DataFrame) -> pl.DataFrame:
    return v.sort("season", "grp", "pid", "side").unique(ROWKEY, keep="first", maintain_order=True)


def centred(d: pl.DataFrame, cols) -> pl.DataFrame:
    return d.with_columns([(c(k) - c(k).mean().over("season", "grp")).alias(k) for k in cols])


def pairs(test: str) -> pl.DataFrame:
    """Rows rated s with 200+ plays in s and s+1 (today's counts): x_t, x_c from s, y from s+1."""
    t = one_per_player(pl.read_parquet(SCRATCH / "v_today.parquet")).filter(c("n") >= 200)
    a = pl.read_parquet(SCRATCH / f"v_{test}.parquet").select(*ROWKEY, "side", x_c="v")
    nxt = t.select("pid", "grp", season=c("season") - 1, y="v", team2="team")
    p = t.join(nxt, on=["pid", "season", "grp"]).join(a, on=[*ROWKEY, "side"], how="left")
    p = p.filter(c("season").is_in(list(FIT))).rename({"v": "x_t"})
    assert p["x_c"].null_count() < 0.01 * p.height
    p = p.drop_nulls("x_c")
    return centred(p, ("x_t", "x_c", "y")).sort("season", "grp", "pid")


def halves_pairs(test: str, from_half: int) -> pl.DataFrame:
    """Same season: x from one half of the weeks, y today's value on the other half."""
    rows = one_per_player(pl.read_parquet(SCRATCH / "v_today.parquet")).filter((c("n") >= 200) & c("season").is_in(list(FIT))).select(*ROWKEY, "side", "grp", "team")
    key = [*ROWKEY, "side"]
    x = pl.read_parquet(SCRATCH / f"v_today_half{from_half}.parquet").select(*key, x_t="v")
    z = pl.read_parquet(SCRATCH / f"v_{test}_half{from_half}.parquet").select(*key, x_c="v")
    y = pl.read_parquet(SCRATCH / f"v_today_half{1 - from_half}.parquet").select(*key, y="v")
    p = rows.join(x, on=key).join(z, on=key).join(y, on=key).with_columns(team2="team")
    return centred(p, ("x_t", "x_c", "y")).sort("season", "grp", "pid")


class Rows:
    def __init__(self, p: pl.DataFrame):
        self.p = p
        s, g = p["season"].to_numpy(), p["grp"].to_numpy()
        self.cells = [(np.flatnonzero((g == k) & (s < t)), np.flatnonzero((g == k) & (s == t))) for k in D.GROUPS for t in TESTED]
        self.test = np.isin(s, list(TESTED))
        y = p["y"].to_numpy()
        self.var = np.ones(len(y))
        for k in D.GROUPS:
            if (self.test & (g == k)).any():
                self.var[g == k] = y[self.test & (g == k)].var()

    def errors(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """Walk-forward y = a + b x per position; squared error over the position's spread."""
        out = np.zeros(len(y))
        for tr, te in self.cells:
            if len(tr) < 3 or not len(te):
                continue
            xm, ym = x[tr].mean(), y[tr].mean()
            b = np.dot(x[tr] - xm, y[tr] - ym) / np.dot(x[tr] - xm, x[tr] - xm)
            out[te] = (y[te] - ym - b * (x[te] - xm)) ** 2
        return out / self.var


class Boot:
    def __init__(self, cluster: np.ndarray):
        self.ix, self.counts = boot_counts(cluster)

    def __call__(self, et: np.ndarray, ec: np.ndarray, mask: np.ndarray) -> dict:
        n = self.counts.shape[1]
        a = self.counts @ np.bincount(self.ix[mask], et[mask], n)
        b = self.counts @ np.bincount(self.ix[mask], ec[mask], n)
        g = 1 - b / np.where(a == 0, np.nan, a)
        q = np.nanpercentile(g, [5, 95, 2.5, 97.5])
        return {"gain": float(1 - ec[mask].sum() / et[mask].sum()), "lo": float(q[0]), "hi": float(q[1]), "lo95": float(q[2]), "hi95": float(q[3])}


def cells_of(d: pl.DataFrame, by) -> list[np.ndarray]:
    return [np.array(x) for x in d.with_row_index("i").group_by(by, maintain_order=True).agg("i")["i"].to_list()]


def shuffles(change: np.ndarray, cells, n: int, seed: int):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        out = change.copy()
        for q in cells:
            out[q] = change[rng.permutation(q)]
        yield out


def calibrate(gain_of, shuffled: list[np.ndarray], target: float, unit: float) -> float:
    """The size g of the planted signal at which the mean gain over shuffles is `target`."""
    mean = lambda g: float(np.mean([gain_of(d, g) for d in shuffled]))  # noqa: E731
    lo, hi = 0.0, unit
    while mean(hi) < target:
        hi *= 2
        assert hi < 1e4 * unit
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if mean(mid) < target else (lo, mid)
    return hi


def planted_check(x_t, y, change, cells, errors, boot, mask) -> dict:
    """W74: the change shuffled, a signal in it worth GAIN (or nothing), found how often."""
    def gain_of(d, g):
        yy = y + g * d
        return 1 - errors(x_t + d, yy)[mask].sum() / errors(x_t, yy)[mask].sum()

    calib = list(shuffles(change, cells, 60, 11))
    out = {}
    for name, target in (("planted", GAIN), ("nothing", 0.0)):
        g = calibrate(gain_of, calib, target, 1.0)
        found, found95, seen = [], [], []
        for d in shuffles(change, cells, DRAWS, 12):
            yy = y + g * d
            r = boot(errors(x_t, yy), errors(x_t + d, yy), mask)
            found.append(r["lo"] > 0)
            found95.append(r["lo95"] > 0)
            seen.append(r["gain"])
        out[name] = {"g": g, "found90": float(np.mean(found)), "found95": float(np.mean(found95)), "mean_gain": float(np.mean(seen)), "sd": float(np.std(seen))}
    return out


def setup(test: str):
    p = pairs(test)
    rows = Rows(p)
    boot = Boot(p["pid"].to_numpy())
    return p, rows, boot


def weekly_frame(test: str) -> pl.DataFrame:
    a = pl.read_parquet(SCRATCH / "fc_today.parquet").filter(c("season") >= 2020)
    b = pl.read_parquet(SCRATCH / f"fc_{test}.parquet").select("game_id", "team", "side", new="mean")
    return a.join(b, on=["game_id", "team", "side"], how="left", maintain_order="left")


def weekly_parts(test: str):
    d = weekly_frame(test)
    y, pt, pc = d["uvg"].to_numpy(), d["mean"].to_numpy(), d["new"].to_numpy()
    return d, y, pt, pc, Boot(d["team"].to_numpy()), cells_of(d, ["season", "side"])


def plant(test: str) -> None:
    p, rows, boot = setup(test)
    x_t, y = p["x_t"].to_numpy(), p["y"].to_numpy()
    out = {"rows": int(rows.test.sum()), "players": int(p.filter(c("season").is_in(list(TESTED)))["pid"].n_unique())}
    out["season"] = planted_check(x_t, y, p["x_c"].to_numpy() - x_t, cells_of(p, ["season", "grp"]), rows.errors, boot, rows.test)
    d, y, pt, pc, wboot, cells = weekly_parts(test)
    out["unit_games"] = d.height
    out["weekly"] = planted_check(pt, y, pc - pt, cells, lambda f, yy: (yy - f) ** 2, wboot, np.ones(len(y), bool))
    (SCRATCH / f"{test}_plant.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def seen(check: dict, key: str = "found90") -> bool:
    return check["planted"][key] >= 0.6 and check["nothing"][key] <= 0.15


def measure(p: pl.DataFrame) -> dict:
    rows, boot = Rows(p), Boot(p["pid"].to_numpy())
    y = p["y"].to_numpy()
    et, ec = rows.errors(p["x_t"].to_numpy(), y), rows.errors(p["x_c"].to_numpy(), y)
    s, g = p["season"].to_numpy(), p["grp"].to_numpy()
    moved = (p["team"] != p["team2"]).to_numpy()
    cut = {"pooled": rows.test, "movers": rows.test & moved, "stayers": rows.test & ~moved, "without_LB_DB": rows.test & ~np.isin(g, ["LB", "DB"])}
    cut.update({f"grp {k}": rows.test & (g == k) for k in D.GROUPS})
    cut.update({f"season {t}": s == t for t in TESTED})
    out = {k: {**boot(et, ec, m), "rows": int(m.sum())} for k, m in cut.items()}
    return out


def real(test: str) -> None:
    P_ = json.loads((SCRATCH / f"{test}_plant.json").read_text())
    key = "found95" if test == "wp" else "found90"
    out: dict = {}
    if not seen(P_["season"], key):
        out["season"] = "can't see it"
    else:
        p = pairs(test)
        out["season"] = measure(p)
        t = Rows(p).test
        out["rank_corr_change"] = {k: float(p.filter(pl.Series(t) & (c("grp") == k)).select(pl.corr("x_t", "x_c", method="spearman"))[0, 0]) for k in D.GROUPS}
        for h, name in ((1, "odd_to_even"), (0, "even_to_odd")):  # week % 2 == 1 is odd
            out[name] = measure(halves_pairs(test, h))
    if not isinstance(out["season"], str) or seen(P_["weekly"], key):  # with the rows' test, or on its own planted check
        d, y, pt, pc, wboot, _ = weekly_parts(test)
        et, ec = (y - pt) ** 2, (y - pc) ** 2
        side, season = d["side"].to_numpy(), d["season"].to_numpy()
        cut = {"pooled": np.ones(len(y), bool), "offense": side == "o", "defense": side == "d"}
        cut.update({f"season {s}": season == s for s in range(2020, 2025)})
        out["weekly"] = {k: wboot(et, ec, m) for k, m in cut.items()}
    (SCRATCH / f"{test}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    test, step = sys.argv[1], sys.argv[2]
    {"build": build, "plant": plant, "real": real}[step](test)
