# ruff: noqa: E501
"""I1548: does agreement between VOE and WAR make a rating hold up? (FOUR_TESTS_RULES.md, 1.)

    python projects/war/four_tests/i1548.py plant    # the planted and must-zero checks only
    python projects/war/four_tests/i1548.py real     # only if `plant` found it in 60%+
"""

from __future__ import annotations

import json
import sys

import numpy as np
import polars as pl
from scipy.stats import norm, rankdata

from common import D, R, SCRATCH, VOE_RUN, WAR_RUN, boot_counts, c, frames, rank_z, saved
from pcf.config import get_config
from pcf.experts.war import split as SP

GRPS = ["QB", "RB", "WR", "TE", "DL", "LB", "DB"]
MODELS = ("w", "v")
RATE_SEASONS = range(2018, 2024)
PLANT, DRAWS, Z90 = 0.04, 200, 1.645
FLOOR = int(__import__("os").environ.get("FLOOR", "200"))


def ratings() -> pl.DataFrame:
    """pid, season, grp, team, n, w (WAR), v (VOE): one rating of each a season, 2017-2024."""
    path = SCRATCH / "ratings.parquet"
    if path.exists():
        return pl.read_parquet(path)
    f = frames()
    on = R.on_field(f)
    m = R.meta(on)
    plays = R.with_field(f.plays, on)
    hist = saved("war", WAR_RUN).select(pid="gsis_id", season="season", side="side", sp="season_points", hp="plays", q10="q10", q50="q50", q90="q90", mean="mean", rate="rate")
    split = SP.split_rates(plays, m, 0.5, 0.5).select("pid", "season", "side", "rate_split")
    w = m.join(hist, on=["pid", "season", "side"]).join(split, on=["pid", "season", "side"], how="left")
    w = w.with_columns(w=pl.when(c("grp").is_in(list(SP.SPLIT_GROUPS))).then(pl.coalesce("rate_split", c("sp") / c("hp"))).otherwise(c("sp") / c("hp")))
    # VOE: saved points a chance x this season's chances of the job, over plays on the field
    o = pl.read_parquet(get_config().zone("interim") / "voe" / "outcomes.parquet",
                        columns=["season", "pass", "passer_player_id", "receiver_player_id", "rusher_player_id"]).filter(c("season").is_between(2017, 2024))  # fmt: skip
    parts = []
    for job, who, mask in (("qb", "passer_player_id", c("pass") == 1), ("receiver", "receiver_player_id", c("pass") == 1), ("back", "rusher_player_id", c("pass") == 0)):
        parts.append(o.filter(mask & c(who).is_not_null()).group_by(pid=who, season="season").agg(nn=pl.len()).with_columns(job=pl.lit(job)))
    mine = pl.concat(parts).with_columns(c("season").cast(pl.Int32))
    voe = saved("voe", VOE_RUN).select(pid="gsis_id", season="season", job="job", points="points", chances="chances")
    voe = voe.join(mine, on=["pid", "season", "job"], how="left")
    voe = voe.with_columns(nn=pl.when(c("job").is_in(list(D.JOBS_O))).then(c("nn").fill_null(0)).otherwise(c("chances")),
                           side=pl.when(c("job").is_in(list(D.JOBS_O))).then(pl.lit("o")).otherwise(pl.lit("d")))  # fmt: skip
    voe = voe.filter(c("job").is_in(list(D.JOBS))).group_by("pid", "season", "side").agg(tot=(c("points") * c("nn")).sum())
    x = w.join(voe, on=["pid", "season", "side"], how="left").with_columns(v=c("tot").fill_null(0) / c("n"))
    x = x.filter(c("grp").is_in(GRPS) & c("season").is_between(2017, 2024))
    x = x.select("pid", "season", "side", "grp", "team", "n", "w", "v", "rate", "mean", "q10", "q50", "q90")
    x.write_parquet(path)
    return x


def pairs() -> pl.DataFrame:
    """Rows rated s with 200+ plays in s and s+1, ranked within position and season among 200+."""
    x = ratings().filter(c("n") >= FLOOR).sort("season", "grp", "pid", "side")
    x = x.unique(["pid", "season"], keep="first", maintain_order=True)
    x = x.with_columns(rank_z(x, "w"), rank_z(x, "v"))
    nxt = x.select("pid", "grp", season=c("season") - 1, z_w2="z_w", z_v2="z_v", team2="team", n2="n")
    p = x.join(nxt, on=["pid", "season", "grp"]).sort("season", "grp", "pid")
    p = p.with_columns(logn=c("n").log())
    for mo in MODELS:  # walk-forward forecast per position: regression to the mean
        pred = np.full(p.height, np.nan)
        X = np.column_stack([np.ones(p.height), p[f"z_{mo}"].to_numpy(), p["logn"].to_numpy()])
        y, s, g = p[f"z_{mo}2"].to_numpy(), p["season"].to_numpy(), p["grp"].to_numpy()
        for grp in GRPS:
            for season in RATE_SEASONS:
                tr, te = (g == grp) & (s < season), (g == grp) & (s == season)
                pred[te] = X[te] @ np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
        p = p.with_columns(pl.Series(f"f_{mo}", pred))
    p = p.filter(c("season").is_in(list(RATE_SEASONS)))
    return p.with_columns(miss_w=(c("z_w2") - c("f_w")).abs(), miss_v=(c("z_v2") - c("f_v")).abs())


def groups(p: pl.DataFrame) -> list[np.ndarray]:
    return [np.array(x) for x in p.with_row_index("i").group_by("season", "grp", maintain_order=True).agg("i")["i"].to_list()]


def pct(x: np.ndarray, G) -> np.ndarray:
    out = np.empty(len(x))
    for g in G:
        out[g] = (rankdata(x[g]) - 0.5) / len(g)
    return out


def controls(p: pl.DataFrame, mo: str, which=("pos", "level", "plays")) -> np.ndarray:
    g = p["grp"].to_numpy()
    cols = [np.ones(p.height)]
    if "pos" in which:
        cols += [(g == k).astype(float) for k in GRPS[1:]]
    z = p[f"z_{mo}"].to_numpy()
    if "level" in which:
        cols += [z, np.abs(z), z**2]
    if "plays" in which:
        cols.append(p["logn"].to_numpy())
    return np.column_stack(cols)


class Fit:
    """Slope of a miss on the gap percentile with the controls held, and player resamples."""

    def __init__(self, p, which=("pos", "level", "plays"), models=MODELS, draws=2000):
        self.models, self.p = models, p
        self.C = {mo: np.linalg.qr(controls(p, mo, which))[0] for mo in models}
        self.ix, self.counts = boot_counts(p["pid"].to_numpy(), draws)

    def resid(self, mo, v):
        Q = self.C[mo]
        return v - Q @ (Q.T @ v)

    def __call__(self, gap: dict, miss: dict):
        """(point, draws) of "closest third misses less than the widest", as a share of the mean miss."""
        n = self.counts.shape[1]
        points, boots = [], []
        for mo in self.models:
            rg, rm = self.resid(mo, gap[mo]), self.resid(mo, miss[mo])
            a = np.bincount(self.ix, rg * rm, n)
            b = np.bincount(self.ix, rg * rg, n)
            mm = np.bincount(self.ix, miss[mo], n)
            k = np.bincount(self.ix, None, n).astype(float)
            points.append(a.sum() / b.sum() * (2 / 3) / miss[mo].mean())
            boots.append((self.counts @ a) / (self.counts @ b) * (2 / 3) / ((self.counts @ mm) / (self.counts @ k)))
        return float(np.mean(points)), np.mean(boots, axis=0)


def base_arrays(p):
    G = groups(p)
    gap = pct(np.abs(p["z_w"].to_numpy() - p["z_v"].to_numpy()), G)
    return G, gap, {mo: p[f"miss_{mo}"].to_numpy() for mo in MODELS}


def fake_partner(p, mo, G, rho, rng) -> np.ndarray:
    """A made-up second rating with the position's correlation with `mo`'s."""
    g, z = p["grp"].to_numpy(), p[f"z_{mo}"].to_numpy()
    r = np.array([rho[k] for k in g])
    raw = r * z + np.sqrt(1 - r**2) * rng.standard_normal(len(z))
    out = np.empty(len(z))
    for ix in G:
        out[ix] = norm.ppf((rankdata(raw[ix]) - 0.5) / len(ix))
    return out


def plant() -> None:
    p = pairs()
    G, gap, miss = base_arrays(p)
    fit = Fit(p, draws=500)
    rng = np.random.default_rng(7)
    res = {}
    for size in (0.0, PLANT):
        got = []
        for _ in range(DRAWS):
            g = gap.copy()
            for ix in G:
                g[ix] = gap[rng.permutation(ix)]
            # widest third minus closest = size of the mean miss, linear in the percentile
            m = {mo: miss[mo] * (1 + size * 1.5 * (g - 0.5)) for mo in MODELS}
            pt, boot = fit({mo: g for mo in MODELS}, m)
            got.append((pt, np.quantile(boot, 0.05), np.quantile(boot, 0.95)))
        a = np.array(got)
        res[size] = {"found": float((a[:, 1] > 0).mean()), "either": float(((a[:, 1] > 0) | (a[:, 2] < 0)).mean()), "mean": float(a[:, 0].mean()), "sd": float(a[:, 0].std())}
    rho = {k: float(np.corrcoef(p.filter(c("grp") == k)["z_w"], p.filter(c("grp") == k)["z_v"])[0, 1]) for k in GRPS}
    fk = []
    for _ in range(DRAWS):
        g = {mo: pct(np.abs(p[f"z_{mo}"].to_numpy() - fake_partner(p, mo, G, rho, rng)), G) for mo in MODELS}
        fk.append(fit(g, miss)[0])
    out = {"rows": p.height, "players": int(p["pid"].n_unique()), "by_group": dict(p.group_by("grp").len().rows()),
           "mean_miss": {mo: float(miss[mo].mean()) for mo in MODELS}, "rho": rho,
           "nothing_planted": res[0.0], "planted_4pct": res[PLANT],
           "made_up_partner": {"mean": float(np.mean(fk)), "q95": float(np.quantile(fk, 0.95)), "q05": float(np.quantile(fk, 0.05))}}  # fmt: skip
    out["open"] = bool(res[PLANT]["found"] >= 0.6 and res[0.0]["either"] <= 0.15)
    (SCRATCH / "i1548_plant.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def main() -> None:
    if sys.argv[1] == "plant":
        plant()
    else:
        real()


if __name__ == "__main__":
    main()
