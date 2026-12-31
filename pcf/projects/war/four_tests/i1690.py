# ruff: noqa: E501
"""I1690: WAR's receiver gap rebuilt from EPA a target times target share, through the on/off judge's
receiver design (FOUR_TESTS_RULES.md, 2). A second use of the judge's plays.

    python projects/war/four_tests/i1690.py plant   # planted checks only, prints no estimate
    python projects/war/four_tests/i1690.py real    # opens what `plant` passed
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

from common import D, R, SCRATCH, c, frames

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "onoff"))
import judge as J  # noqa: E402

K, FLOOR, REPS, Z = 60.0, 30, 200, 1.645
PLANT_JOINT = 0.003
NEW = ("tgt", "tgt_raw", "tgt_3y")


def values() -> pl.DataFrame:
    """(pid, season = the season it is used in, tgt, tgt_raw, tgt_3y): over replacement, a target."""
    f = frames()
    on = R.on_field(f)
    m = R.meta(on).filter((c("side") == "o") & c("grp").is_in(["WR", "TE"])).select("pid", "season", "grp")
    att = f.plays.filter((c("play_type") == "pass") & (c("sack") == 0) & c("receiver_player_id").is_not_null())
    t = att.group_by(pid="receiver_player_id", season="season").agg(n=pl.len().cast(pl.Float64), e=c("epa").sum())
    t = t.with_columns(c("season").cast(pl.Int32)).join(m, on=["pid", "season"])
    three = pl.concat([t.with_columns(season=c("season") + b, n=c("n") * w, e=c("e") * w) for b, w in {0: 1.0, 1: 0.5, 2: 0.25}.items()])
    three = three.group_by("pid", "season").agg(c("n").sum(), c("e").sum()).join(m, on=["pid", "season"])
    out = None
    for name, x, k in (("tgt", t, K), ("tgt_raw", t, 0.0), ("tgt_3y", three, K)):
        mu = x.group_by("season", "grp").agg(mu=c("e").sum() / c("n").sum())
        x = x.join(mu, on=["season", "grp"]).with_columns(v=c("mu") + (c("e") - c("n") * c("mu")) / (c("n") + k))
        repl = x.filter(c("n") >= FLOOR).group_by("season", "grp").agg(repl=c("v").quantile(0.25))
        x = x.join(repl, on=["season", "grp"]).select("pid", "season", (c("v") - c("repl")).alias(name))
        out = x if out is None else out.join(x, on=["pid", "season"], how="full", coalesce=True)
    return out.with_columns(season=c("season").cast(pl.Int64) + 1)


def patch() -> None:
    """Add the rebuilt values to the judge's rating table; convert them by the man's share, as VOE's."""
    v = values()
    J.RAT = J.RAT.join(v.with_columns(job=pl.lit("receiver")), on=["job", "pid", "season"], how="left")
    old = J.Design.factor

    def factor(self, model):
        return self.share["tgt_share"] if model in NEW else old(self, model)

    J.Design.factor = factor
    # ids not in the table (mates with no rating row at all) still need their rebuilt value
    lookup = v
    init = J.Design.__init__

    def build(self, design, job, what):
        init(self, design, job, what)
        got = self.ids.select("pid", "season", "i").join(lookup, on=["pid", "season"], how="left").sort("i")
        self.ids = self.ids.drop([n for n in NEW if n in self.ids.columns]).with_columns([got[n] for n in NEW])

    J.Design.__init__ = build


def joint(Dz, a: str, b: str, planted: float | None) -> dict:
    """Both ratings in one model. With `planted`: only the planted check on `b`'s coefficient (its
    ratings shuffled), nothing of the real one. Otherwise the real per-spread ranges."""
    ga, gb = Dz.gap(a, Dz.vector(a)), Dz.gap(b, Dz.vector(b))

    def one(gx, gy):
        X = np.column_stack([Dz.x(gx), Dz.x(gy)])
        A = np.linalg.inv(X.T @ X)
        co = A @ (X.T @ Dz.ry)
        U = (X * (Dz.ry - X @ co)[:, None]) @ A
        se = np.sqrt(np.maximum(np.diag(Dz.cluster_cov(U)), 0))
        return co, se

    null_b = [one(ga, p) + (p.std(),) for p in Dz.shuffles(b)]
    nb = np.array([x[0][1] * x[2] for x in null_b])  # per spread
    se = np.array([x[1][1] * x[2] for x in null_b])
    spread = np.maximum(se, nb.std())
    if planted is not None:
        return {"found": float(np.mean(nb + planted - Z * spread > 0)), "false": float(np.mean(np.abs(nb) > Z * spread)), "se": float(np.median(spread))}
    co, se_r = one(ga, gb)
    null_a = [one(p, gb)[0][0] * p.std() for p in Dz.shuffles(a)]
    return {
        a: J.interval(co[0] * ga.std(), max(se_r[0] * ga.std(), float(np.std(null_a)))),
        b: J.interval(co[1] * gb.std(), max(se_r[1] * gb.std(), float(nb.std()))),
        "gap_corr": float(np.corrcoef(ga, gb)[0, 1]),
    }


def plant() -> None:
    Dz = J.Design("main", "receiver", "y")
    out = {"rows": Dz.n, "units": Dz.nkeys, "men": Dz.men, "joint_planted_0.003": joint(Dz, "voe", "tgt", PLANT_JOINT)}
    out["alone"] = {}
    for design in ("main", "whole", "hurt"):
        d = Dz if design == "main" else J.Design(design, "receiver", "y")
        for m in ("tgt", "voe", "war", "tgt_raw", "tgt_3y"):
            f = d.fit(m)
            out["alone"][f"{design}|{m}"] = {"found": f["power"], "false": f["false"], "open": f["open"]}
    (SCRATCH / "i1690_plant.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def subset(keys: pl.DataFrame | None = None, weeks: int | None = None):
    """A receiver Design on part of the rows: the given (key) man-games, or odd (1) or even (0) weeks."""
    old = J.rows_of

    def rows(design, job, what):
        d = old(design, job, what)
        if keys is not None:
            d = d.join(keys, on="key", how="semi")
        if weeks is not None:
            d = d.filter(c("game_id").str.split("_").list.get(1).cast(pl.Int32) % 2 == weeks)
        return d

    J.rows_of = rows
    try:
        return J.Design("main", "receiver", "y")
    finally:
        J.rows_of = old


def mover_keys(moved: bool) -> pl.DataFrame:
    f = frames()
    on = R.on_field(f)
    m = R.meta(on).filter(c("side") == "o").select("pid", season=c("season").cast(pl.Int64) + 1, then="team")
    d = pl.read_parquet(J.OUT / "main.parquet").filter(c("job") == "receiver").select("key", "pid", "season", "team").unique("key")
    d = d.with_columns(c("season").cast(pl.Int64)).join(m, on=["pid", "season"])
    return d.filter((c("team") != c("then")) == moved).select("key")


def alone(Dz, m: str) -> dict:
    f = Dz.fit(m)
    r = {"found": f["power"], "false": f["false"], "open": f["open"], "rows": Dz.n, "men": Dz.men}
    if f["open"]:
        iv = J.interval(f["b"], f["range_se"])
        r.update(slope=iv, per_sd=J.interval(f["b"] * f["sd"], f["range_se"] * f["sd"]), verdict=J.verdict("receiver", iv[1], iv[2]), gap_sd=float(f["sd"]))
    r["_fit"] = f
    return r


def real() -> None:
    P = json.loads((SCRATCH / "i1690_plant.json").read_text())
    out: dict = {}
    Dz = J.Design("main", "receiver", "y")
    j = P["joint_planted_0.003"]
    if j["found"] >= 0.6 and j["false"] <= 0.15:
        out["joint_voe_tgt"] = joint(Dz, "voe", "tgt", None)
    else:
        out["joint_voe_tgt"] = "can't see it: not fitted"
    fits = {}
    for design in ("main", "whole", "whole|fake", "hurt"):
        d = Dz if design == "main" else J.Design(design, "receiver", "y")
        for m in ("tgt", "voe", "war", "tgt_raw", "tgt_3y"):
            key = f"{design}|{m}"
            chk = P["alone"].get(key)
            if design == "whole|fake":
                chk = P["alone"].get(f"whole|{m}")
            if chk is None or not chk["open"]:
                out[key] = "can't see it"
                continue
            r = alone(d, m)
            f = r.pop("_fit")
            if design == "main":
                fits[m] = f
            out[key] = r
    for other in ("war", "voe"):
        if "tgt" in fits and other in fits:
            a, b = fits["tgt"], fits[other]
            diff = a["b"] * a["sd"] - b["b"] * b["sd"]
            se = max(float(np.sqrt(max(Dz.cluster_cov((a["infl"] * a["sd"] - b["infl"] * b["sd"])[:, None])[0, 0], 0))), float((a["nsd_b"] - b["nsd_b"]).std()))
            out[f"tgt_minus_{other}_per_sd"] = J.interval(diff, se)
    out["gap_corr"] = {f"{a}-{b}": float(np.corrcoef(Dz.gap(a, Dz.vector(a)), Dz.gap(b, Dz.vector(b)))[0, 1]) for a, b in (("tgt", "war"), ("tgt", "voe"), ("war", "voe"))}
    z = J.Design("main", "receiver", "z")
    for m in ("tgt", "voe", "war"):
        f = z.fit(m)
        out[f"unrelated|{m}"] = J.interval(f["b"] * f["sd"], f["range_se"] * f["sd"])
    # per season, and carry: movers, and odd against even weeks (described, not decided on)
    for s in range(2018, 2025):
        keys = pl.read_parquet(J.OUT / "main.parquet").filter((c("job") == "receiver") & (c("season") == s)).select("key").unique()
        d = subset(keys=keys)
        out[f"season|{s}"] = {m: J.interval((o := d.one(d.gap(m, d.vector(m))))["b"] * o["sd"], o["se"] * o["sd"]) for m in ("tgt", "voe", "war")}
    for name, kw in (("movers", {"keys": mover_keys(True)}), ("stayers", {"keys": mover_keys(False)}), ("odd", {"weeks": 1}), ("even", {"weeks": 0})):
        d = subset(**kw)
        got = {"men": d.men, "units": d.nkeys}
        for m in ("tgt", "voe", "war"):
            r = alone(d, m)
            f = r.pop("_fit")
            got[m] = {"found": r["found"], "false": r["false"], "per_sd": J.interval(f["b"] * f["sd"], f["range_se"] * f["sd"]) if r["open"] else "can't see it"}
        out[name] = got
    (SCRATCH / "i1690.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    patch()
    plant() if sys.argv[1] == "plant" else real()
