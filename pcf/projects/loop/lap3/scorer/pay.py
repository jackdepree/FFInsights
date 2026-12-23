"""Judge 3, pay: does a try's credit add beside what we already ship? **Reported only**: nothing passes
or fails on it. Only a gate pass may run it.

- **VOE sum:** a team's offense EPA over expected a play from last season's rate and the shipped
  quarterback, back and receiver sums, then plus the try's sum (share of plays x last season's value).
- **WAR weekly:** each team-game's shipped forecast, then plus the try's sum weighted by the
  players' share of passing snaps over the team's three games before.

    python pay.py TRY.py            (the file must have passed the gate)
    python pay.py --proof           (a made-up column: noise, then one with a planted effect)
"""

from __future__ import annotations

import paths  # noqa: I001  (must be first)

import sys
from pathlib import Path

import numpy as np
import polars as pl

import core
from pcf.experts.voe import rct

c = pl.col
SEASONS = (2023, 2024)
VOE_BASE = ("qb", "back", "receiver")


def load(world: dict) -> dict:
    voe = paths.DATA / "interim" / "voe"
    p = pl.read_parquet(voe / "outcomes.parquet", columns=["game_id", "play_id", "season", "posteam", "defteam", "resid"]).filter(c("season") <= paths.LAST)
    on = pl.scan_parquet(voe / "on_field.parquet").filter(c("game_id").str.slice(0, 4).cast(pl.Int32) <= paths.LAST).filter(c("side") == "offense").collect()
    on = on.join(p.select("game_id", "play_id", "season", team="posteam"), on=["game_id", "play_id"])
    if not on.height:  # the cache writes sides as o/d
        raise ValueError("no offense rows in on_field.parquet")
    shipped = {k: world["voe"].filter(c("job") == k).select("gsis_id", "season", v="value") for k in VOE_BASE}
    return {"rates": rct.team_rates(p), "on": on, "shipped": shipped, "units": world["war_units"]}


def _sum(on: pl.DataFrame, vals: pl.DataFrame, name: str) -> pl.DataFrame:
    return rct.roster_sum(on, vals, "v").select("team", "season", "side", c("roster").alias(name))


def voe_gain(D: dict, vals: pl.DataFrame, copies: int, vol: pl.DataFrame, seasons=SEASONS) -> dict:
    base = None
    for k, v in D["shipped"].items():
        s = _sum(D["on"], v, k)
        base = s if base is None else base.join(s, on=["team", "season", "side"], how="full", coalesce=True)

    def one(v):
        sums = base.join(_sum(D["on"], v.rename({"value": "v"}), "try"), on=["team", "season", "side"], how="left")
        g = rct.gain(D["rates"], sums, "offense", ["try"], seasons=seasons, base=VOE_BASE)
        d = rct.table(D["rates"], sums, "offense").filter(c("season") >= 2017)
        X = d.select("last", *VOE_BASE, "try").to_numpy()
        coef = float(np.linalg.lstsq(np.column_stack([np.ones(len(X)), X]), d["rate"].to_numpy(), rcond=None)[0][-1])
        return g, coef

    g, coef = one(vals)
    beaten = sum(g.gain > one(core.swapped(vals, vol, core.SEED + 700 + k))[0].gain + 1e-12 for k in range(copies))
    return {"n": int(len(g.se0)), "gain": [100 * g.gain, 100 * g.lo, 100 * g.hi], "by_season": {k: 100 * v for k, v in g.by_season.items()},
            "copies": copies, "copies_beaten": int(beaten), "direction_ok": coef > 0}  # fmt: skip


def lineup_shares(on: pl.DataFrame) -> pl.DataFrame:
    """team, season, week, gsis_id, share: of the team's offense plays in its three games before."""
    g = on.select("team", "season", "week", "game_id", "play_id").unique() if "week" in on.columns else None
    if g is None:
        on = on.with_columns(week=c("game_id").str.slice(5, 2).cast(pl.Int32))
    n = on.group_by("team", "season", "week", "gsis_id").agg(n=pl.len())
    tot = on.group_by("team", "season", "week").agg(t=c("play_id").n_unique())
    games = tot.sort("team", "season", "week").with_columns(k=pl.int_range(pl.len()).over("team", "season"))
    j = n.join(games.select("team", "season", "week", "k"), on=["team", "season", "week"])
    later = pl.concat([j.with_columns(k=c("k") + i) for i in (1, 2, 3)]).group_by("team", "season", "k", "gsis_id").agg(n=c("n").sum())
    den = pl.concat([games.with_columns(k=c("k") + i) for i in (1, 2, 3)]).group_by("team", "season", "k").agg(t=c("t").sum())
    out = later.join(den, on=["team", "season", "k"]).join(games.select("team", "season", "k", "week"), on=["team", "season", "k"])
    return out.select("team", "season", "week", "gsis_id", share=c("n") / c("t"))


def war_gain(D: dict, vals: pl.DataFrame, copies: int, vol: pl.DataFrame, seasons=SEASONS, y_add=None) -> dict:
    sh = D.setdefault("shares", lineup_shares(D["on"]))
    u = D["units"].sort("season", "week", "team")

    def one(v):
        last = v.select("gsis_id", season=c("season") + 1, v="value")
        s = sh.join(last, on=["gsis_id", "season"]).group_by("team", "season", "week").agg(x=(c("share") * c("v")).sum())
        d = u.join(s, on=["team", "season", "week"], how="left", maintain_order="left").with_columns(c("x").fill_null(0))
        t, x = d["season"].to_numpy(), d["x"].to_numpy().astype(float)
        y = d["actual"].to_numpy().astype(float) - d["mean"].to_numpy().astype(float)
        if y_add is not None:
            y = y + y_add
        e0, e1, rows, coefs = np.zeros(len(y)), np.zeros(len(y)), np.zeros(len(y), bool), []
        w = np.ones(len(y))
        for s_ in seasons:
            tr, te = t < s_, t == s_
            if not te.any() or tr.sum() < 100:
                continue
            f0 = y[tr].mean()
            f1, beta = core.ridge(x[tr, None], y[tr], w[tr], x[te, None])
            e0[te], e1[te], rows[te] = (y[te] - f0) ** 2, (y[te] - f1) ** 2, True
            coefs.append(beta[0])
        group = (d["season"] * 100 + d["week"]).to_numpy()[rows]
        res = {"n": int(rows.sum()), "gain": core.boot_gain(e0[rows], e1[rows], group), "direction_ok": bool(np.mean(coefs) > 0) if coefs else False,
               "by_season": {int(s_): float(100 * (1 - e1[t == s_].sum() / e0[t == s_].sum())) for s_ in seasons if rows[t == s_].any()}}  # fmt: skip
        return res

    res = one(vals)
    res["copies"] = copies
    res["copies_beaten"] = int(sum(res["gain"][0] > one(core.swapped(vals, vol, core.SEED + 900 + k))["gain"][0] + 1e-9 for k in range(copies)))
    return res


def pay(world: dict, credit: pl.DataFrame, copies: int = core.COPIES, D: dict | None = None) -> dict:
    D = D or load(world)
    vol = core.volumes(world)
    vals = credit.select("gsis_id", "season", "value").drop_nulls()
    return {"voe_sum": voe_gain(D, vals, copies, vol), "war_weekly": war_gain(D, vals, copies, vol)}


def show(res: dict) -> str:
    out = ["judge 3 (reported only, no pass rule):"]
    for name, r in res.items():
        g = r["gain"]
        seasons = ", ".join(f"{k} {v:+.2f}" for k, v in r["by_season"].items())
        out.append(f"{name}: gain {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f}), beats {r['copies_beaten']} of {r['copies']} copies, "
                   f"direction {'right' if r['direction_ok'] else 'wrong'}, n {r['n']} [{seasons}]")  # fmt: skip
    return "\n".join(out)


def proof(world: dict) -> str:
    D = load(world)
    vol = core.volumes(world)
    ids = vol.select("gsis_id", "season")
    rng = np.random.default_rng(3)
    z = rng.standard_normal(ids.height)
    noise = ids.with_columns(value=pl.Series(z))
    out = ["made-up column, pure noise:", show(pay(world, noise, D=D))]
    # plant: the weekly actual moves with the noise column's own lineup sum
    sh = D.setdefault("shares", lineup_shares(D["on"]))
    s = sh.join(noise.select("gsis_id", season=c("season") + 1, v="value"), on=["gsis_id", "season"]).group_by("team", "season", "week").agg(x=(c("share") * c("v")).sum())
    d = D["units"].sort("season", "week", "team").join(s, on=["team", "season", "week"], how="left", maintain_order="left")
    x = d["x"].fill_null(0).to_numpy()
    resid_sd = float((d["actual"] - d["mean"]).std())
    add = 0.2 * resid_sd * (x - x.mean()) / x.std()
    out += ["the same column with a planted effect of 0.2 sd on the weekly actual:", show({"war_weekly": war_gain(D, noise, core.COPIES, vol, y_add=add)})]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    world = core.real_world()
    if argv == ["--proof"]:
        print(proof(world))
        return 0
    if len(argv) != 1:
        print(__doc__)
        return 2
    path = Path(argv[0]).resolve()
    core.check_file(path)
    sha = core.sha_of(path)
    if not any(r.get("sha") == sha and r.get("stage") in ("gate", "thin") and r.get("passed") for r in core.read_log()):
        print(f"refused: {path.name} ({sha}) hasn't passed the gate, so judge 3 is closed to it")
        return 1
    credit = core.walk_forward(path, world, 2023)
    print(show(pay(world, credit)))
    core.append({"sha": sha, "stage": "pay", "name": path.name, "time": __import__("time").strftime("%F %T")})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
