# ruff: noqa: E501
"""A second build of the deciding numbers (TESTS_RULES.md), calling nothing from pipeline.py,
judge.py or hurries.py. Package functions only. Touches are counted in half-units (a whole touch is
two rows, a half is one) instead of weights. Run from pcf/:
python projects/debate/credit/tests/rebuild.py"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.core.seal import seal
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource
from pcf.experts.voe import rct
from pcf.experts.war import board as B
from pcf.experts.war import data as D
from pcf.experts.war import project as P
from pcf.experts.war import ratings as R
from pcf.experts.war import run as X
from pcf.experts.war import seat as SEAT
from pcf.experts.war import sizing as S

c = pl.col
SHIPPED = "d846b05cdf274a33af1d2236ceb404b1"
FEATS = ["uv0", "std", "Pv", "Pg", "P820", "Pgu", "qb"]
MAIN = (2021, 2022, 2023, 2024)
RES = Path(__file__).parent / "results"
# halves of a touch: (back's target, passer on a back's target, passer on a WR/TE target, WR/TE's target)
UNITS = {"v5": (0, 2, 2, 2), "A": (1, 1, 2, 2), "B": (1, 1, 1, 1)}


def half_units(plays: pl.DataFrame, group: dict, name: str) -> pl.DataFrame:
    back, qb_back, qb_rec, rec = UNITS[name]
    cols = ["pid", "season", "week", "game_id", "play_id", "epa", "grp"]
    db = plays.filter(c("qb_dropback").fill_null(0) == 1)
    runs = plays.filter(c("qb_dropback").fill_null(0) != 1)
    tg = db.join(group.rename({"pid": "receiver_player_id", "grp": "to"}), on=["receiver_player_id", "season"], how="left")
    parts = [
        tg.with_columns(pid="passer_player_id", grp=pl.lit("QB"), copies=pl.when(c("to") == "RB").then(qb_back).when(c("to").is_in(["WR", "TE"])).then(qb_rec).otherwise(2)),
        runs.with_columns(pid="rusher_player_id", grp=pl.lit("RB"), copies=pl.lit(2)),
        # every receiver is read as a WR and as a TE, as WAR's involvements are; his own group is kept later
        *[tg.with_columns(pid="receiver_player_id", grp=pl.lit(g), copies=pl.lit(rec)) for g in ("WR", "TE")],
        tg.filter(c("to") == "RB").with_columns(pid="receiver_player_id", grp="to", copies=pl.lit(back)),
    ]
    x = pl.concat([p.select(*cols, copies=c("copies").cast(pl.Int32)) for p in parts], how="vertical_relaxed").drop_nulls("pid")
    x = x.filter(c("copies") > 0)
    return x.with_columns(i=pl.int_ranges(0, "copies")).explode("i").drop("i", "copies")


def summed(x: pl.DataFrame, *extra: str) -> pl.DataFrame:
    return x.group_by("pid", "season", "grp", *extra).agg(
        k=pl.struct("game_id", "play_id").n_unique(),
        w=pl.len() / 2.0,
        total=c("epa").sum() / 2.0,
    )


def over_repl(x: pl.DataFrame, m: pl.DataFrame) -> pl.DataFrame:
    """(pid, season, side, grp, rate, repl_e): the touch groups' raw rating."""
    t = summed(x).join(m.filter(c("side") == "o").select("pid", "season", "grp"), on=["pid", "season", "grp"], how="semi")
    t = t.with_columns(e=c("total") / c("w"))
    q = t.filter(c("k") >= 50).group_by("season", "grp").agg(repl_e=c("e").quantile(0.25))
    t = t.join(q, on=["season", "grp"]).join(m.filter(c("side") == "o"), on=["pid", "season", "grp"])
    return t.select("pid", "season", "side", "grp", rate=(c("e") - c("repl_e")) * c("w") / c("n"))


def build(name: str, f, on, m, W, pm, others, base_units) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """(units with this variant's Pg and Pgu, raw ratings, centred gate)."""
    group = m.filter(c("side") == "o").select("pid", "season", "grp")
    every = half_units(f.plays, group, name)
    field = every.join(on.select("game_id", "play_id").unique(), on=["game_id", "play_id"], how="semi")
    raw = pl.concat([over_repl(field, m), pm.select("pid", "season", "side", "grp", "rate")], how="vertical_relaxed")
    raw = raw.filter(c("season").is_in(list(D.SEASONS)))
    gate = raw.select("pid", "season", "side", g=c("rate") - c("rate").mean().over("season", "grp"))

    h = summed(field.filter(c("season").is_in(list(D.SEASONS[:-1]))).with_columns(half=(c("week") % 2).cast(pl.Int32)), "half")
    h = h.join(group, on=["pid", "season", "grp"], how="semi").filter(c("k") >= 30).select("grp", "pid", "season", "half", n=c("k").cast(pl.Int64), v=c("total") / c("w"))
    K = R.k_table(pl.concat([h.select(others.columns), others], how="vertical_relaxed"), D.SEASONS).select("season", "grp", K="k")

    # the in-season blend
    weekly = summed(every, "week")
    pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
    rows = W.join(pos, on=["pid", "season"], how="left")
    o = rows.filter(c("side") == "o")
    want = o.select("pid", "season", "grp", now="week").unique()
    cum = want.join(weekly, on=["pid", "season", "grp"]).filter(c("week") < c("now"))
    cum = cum.group_by("pid", "season", "grp", "now").agg(tk=c("k").sum(), tw=c("w").sum(), tsum=c("total").sum())
    season_tot = summed(every).with_columns(e=c("total") / c("w"))
    repl = season_tot.filter(c("k") >= 50).group_by("season", "grp").agg(repl=c("e").quantile(0.25)).with_columns(season=c("season") + 1)
    mu = over_repl(every, m).group_by("season", "grp").agg(mu=c("rate").mean()).with_columns(season=c("season") + 1)
    x = o.join(cum, left_on=["pid", "season", "grp", "week"], right_on=["pid", "season", "grp", "now"])
    x = x.join(repl, on=["season", "grp"]).join(mu, on=["season", "grp"]).join(K, on=["season", "grp"])
    plays_so_far = pl.when(c("cumk") > 0).then(c("cumk"))
    x = x.with_columns(std=(c("tsum") / c("tw") - c("repl")) * c("tw") / plays_so_far - c("mu")).drop_nulls(["std", "K"])
    last = gate.select("pid", "side", season=c("season") + 1, g="g")
    x = x.join(last, on=["pid", "season", "side"], how="left").with_columns(c("g").fill_null(0))
    a = c("tk") / (c("tk") + c("K"))
    upd = x.select("pid", "game_id", "side", u=a * c("std") + (1 - a) * c("g"))
    gu = rows.join(last, on=["pid", "season", "side"], how="left").join(upd, on=["pid", "game_id", "side"], how="left")
    gu = gu.select("pid", "game_id", "side", g=pl.coalesce("u", c("g").fill_null(0)))

    units = P.add(base_units, P.project(W, gate, "g", "Pg"))
    units = units.filter(c("season").is_in(list(X.ALL)) & c("uv0").is_not_null())
    units = P.add(units, P.project(W, gu, "g", "Pgu", by_row=True))
    return units, raw, gate


def forecast(units: pl.DataFrame) -> pl.DataFrame:
    out = []
    for s in range(2018, 2025):
        parts = []
        for d in (units.filter(c("season") < s), units.filter(c("season") == s)):
            cols = [d[k].to_numpy() for k in FEATS]
            parts.append((d, np.column_stack([np.ones(d.height), (d["side"] == "d").to_numpy().astype(float), *cols])))
        (tr, Xa), (te, Xb) = parts
        beta = np.linalg.lstsq(Xa, tr["uvg"].to_numpy(), rcond=None)[0]
        out.append(te.with_columns(mean=pl.Series(Xb @ beta)))
    return pl.concat(out)


def removed(old: pl.DataFrame, new: pl.DataFrame) -> dict:
    """Offense squared error removed, 2021-2024, 90% from teams resampled."""
    j = old.select("game_id", "team", "side", "season", "uvg", a="mean").join(new.select("game_id", "team", "side", b="mean"), on=["game_id", "team", "side"])
    j = j.filter((c("side") == "o") & c("season").is_in(list(MAIN)))
    t = j.group_by("team").agg(a=((c("uvg") - c("a")) ** 2).sum(), b=((c("uvg") - c("b")) ** 2).sum()).sort("team")
    a, b = t["a"].to_numpy(), t["b"].to_numpy()
    idx = np.random.default_rng(11).integers(0, len(a), (4000, len(a)))
    lo, hi = np.percentile(1 - b[idx].sum(1) / a[idx].sum(1), [5, 95])
    return {"gain": float(1 - b.sum() / a.sum()), "lo": float(lo), "hi": float(hi)}


def forward_values(units, raw, gate, f, m, W) -> pl.DataFrame:
    """(pid, season, v) on offense: the season's multiplier x (rate - replacement)."""
    pos = f.positions.select(pid="gsis_id", season="season", grp=pl.coalesce("grp", "grp_any"))
    su = S.unit_columns(units, W, gate, pos)
    mults = pl.concat([S.multipliers(su, s).select(grp="term", m="m").with_columns(season=pl.lit(s, pl.Int32)) for s in X.ALL])
    x = raw.join(m.select("pid", "season", "side", "n"), on=["pid", "season", "side"])
    low = x.filter(c("grp").is_in(["OL", "DL", "LB", "DB"]) & c("n").is_between(*B.LOW_SNAPS))
    q = low.group_by("season", "grp").agg(repl=c("rate").quantile(R.REPL_Q))
    x = x.join(q, on=["season", "grp"], how="left").join(mults, on=["grp", "season"])
    return x.filter(c("side") == "o").select("pid", "season", v=c("m") * (c("rate") - c("repl").fill_null(0))).drop_nulls("v")


def roster_errors(values: pl.DataFrame) -> pl.DataFrame:
    """Each team-season's squared error: last season's rate alone, and with the players' values."""
    d = Path(os.environ["PCF_DATA_DIR"]) / "interim" / "voe"
    plays = pl.read_parquet(d / "outcomes.parquet").filter(c("season") <= 2024)
    on = pl.read_parquet(d / "on_field.parquet").filter(c("side") == "offense")
    on = on.join(plays.select("game_id", "play_id", "season", team="posteam"), on=["game_id", "play_id"]).drop_nulls("gsis_id")
    n = on.group_by("team", "season").agg(tp=pl.struct("game_id", "play_id").n_unique())
    used = on.group_by("team", "season", "gsis_id").agg(np_=pl.len()).join(n, on=["team", "season"])
    v = values.select(gsis_id="pid", season=(c("season") + 1).cast(used["season"].dtype), v="v")
    used = used.join(v, on=["gsis_id", "season"], how="left")
    sums = used.group_by("team", "season").agg(v=(c("np_") / c("tp") * c("v").fill_null(0)).sum())
    tr = rct.team_rates(plays).filter(c("side") == "offense")
    t = tr.join(tr.select("team", season=c("season") + 1, last="rate"), on=["team", "season"])
    t = t.join(sums, on=["team", "season"], how="left").with_columns(c("v").fill_null(0)).filter(c("season") >= 2018)
    out = []
    for s in MAIN:
        a, b = t.filter(c("season") < s), t.filter(c("season") == s).sort("team")
        errs = []
        for cols in (["last"], ["last", "v"]):
            Xa = np.column_stack([np.ones(a.height)] + [a[k].to_numpy() for k in cols])
            Xb = np.column_stack([np.ones(b.height)] + [b[k].to_numpy() for k in cols])
            errs.append((b["rate"].to_numpy() - Xb @ np.linalg.lstsq(Xa, a["rate"].to_numpy(), rcond=None)[0]) ** 2)
        out.append(b.select("team", "season").with_columns(se0=pl.Series(errs[0]), se1=pl.Series(errs[1])))
    return pl.concat(out)


def hurries() -> dict:
    years = list(range(2018, 2025))
    f = D.frames(range(2018, 2025))
    on = R.on_field(f)
    snaps = R.pass_snaps(f.plays, on)
    x = snaps.group_by("pid", "season").agg(drop=pl.len(), hit=c("h").sum())
    view = Gateway(TableSource(seasons=years)).view(END_OF_TIME, "retrospective", {"player_game": ("roster", "pfr")})
    pg = view.table("player_game").join(f.plays.select("game_id").unique(), on="game_id", how="semi")
    pg = pg.select(
        pid="gsis_id", season=c("season").cast(pl.Int32), h="pfr_def_def_times_hurried", p="pfr_def_def_pressures",
        t="pfr_def_def_targets", pos="depth_chart_position",
    )
    totals = {}
    for row in pg.iter_rows():
        e = totals.setdefault((row[0], row[1]), [0, 0, 0, 0, {}])
        if row[2] is not None:
            e[0] += row[2]
            e[1] += 1
        e[2] += row[3] or 0
        e[3] += row[4] or 0
        if row[5]:
            e[4][row[5]] = e[4].get(row[5], 0) + 1
    recs = {}
    for pid, season, drop, hit in x.select("pid", c("season").cast(pl.Int32), "drop", "hit").iter_rows():
        e = totals.get((pid, season))
        if drop < 150 or e is None or e[1] == 0:
            continue
        top = max(e[4].values(), default=0)
        pos = min((k for k, v in e[4].items() if v == top), default=None)
        if pos in ("DE", "DT", "NT", "DL"):
            g = "line"
        elif pos == "OLB" and e[2] + e[3] > 0 and e[2] / (e[2] + e[3]) > 0.5:
            g = "edge"
        elif pos in ("ILB", "MLB", "LB"):
            g = "ilb"
        else:
            continue
        recs[(pid, season)] = [g, hit / drop, e[0] / drop]
    for g in ("line", "edge", "ilb"):
        for s in years:
            keys = [k for k, v in recs.items() if v[0] == g and k[1] == s]
            for j in (1, 2):
                mean = float(np.mean([recs[k][j] for k in keys]))
                for k in keys:
                    recs[k][j] -= mean
    by_player: dict = {}
    for t in range(2020, 2025):
        for g in ("line", "edge"):
            train, test = [], []
            for (pid, s), (now_g, rate, _) in recs.items():
                prev = recs.get((pid, s - 1))
                if prev is None or prev[0] != g:
                    continue
                if s < t:
                    train.append((1.0, prev[1], prev[2], rate))
                elif s == t:
                    test.append((pid, 1.0, prev[1], prev[2], rate))
            tr = np.array(train)
            b0 = np.linalg.lstsq(tr[:, :2], tr[:, 3], rcond=None)[0]
            b1 = np.linalg.lstsq(tr[:, :3], tr[:, 3], rcond=None)[0]
            for pid, one, h, u, y in test:
                e = by_player.setdefault(pid, [0.0, 0.0, 0])
                e[0] += (y - b0 @ [one, h]) ** 2
                e[1] += (y - b1 @ [one, h, u]) ** 2
                e[2] += 1
    a = np.array([by_player[k][0] for k in sorted(by_player)])
    b = np.array([by_player[k][1] for k in sorted(by_player)])
    idx = np.random.default_rng(11).integers(0, len(a), (4000, len(a)))
    lo, hi = np.percentile(1 - b[idx].sum(1) / a[idx].sum(1), [5, 95])
    return {"gain": float(1 - b.sum() / a.sum()), "lo": float(lo), "hi": float(hi), "rows": int(sum(v[2] for v in by_player.values())), "players": len(a)}


def main() -> None:
    res = {"hurries, line and edge": hurries()}
    print(res, flush=True)
    f = D.frames(note=lambda t: print(t, flush=True))
    on = R.on_field(f)
    m = R.meta(on)
    field_plays = R.with_field(f.plays, on)
    pm = pl.concat([R.season_fits(field_plays, on, m, D.SEASONS, g, n) for g, n in ((R.ONE_SEASON, 1), (R.POOLED, 3))], how="vertical_relaxed")
    pm = pm.join(m, on=R.KEYS)
    others = R.halves(field_plays, on, m, D.SEASONS[:-1]).filter(~c("grp").is_in(list(R.TOUCH)))
    V = R.voe(f.voe, m)
    H = R.hits(f.plays, on, D.SEASONS)
    all_units = P.unit_games(f.plays)
    W = P.weigh(P.lineup(f, all_units), P.played_from_snaps(f), all_units)
    base_units = P.add(P.add(all_units, P.project(W, V, "v", "Pv")), P.project(W, H, "x", "P820"))
    base_units = SEAT.add(base_units, SEAT.seats(X.ALL[0], X.ALL[-1]))

    built, errs = {}, {}
    for name in UNITS:
        units, raw, gate = build(name, f, on, m, W, pm, others, base_units)
        built[name] = forecast(units)
        errs[name] = roster_errors(forward_values(units, raw, gate, f, m, W))
        print("built", name, flush=True)

    saved = pl.read_parquet(get_config().zone("outputs") / "war" / SHIPPED / "units.parquet")
    j = saved.join(built["v5"], on=["game_id", "team", "side"], suffix="_me")
    res["v5 weekly forecast against the saved run"] = {"rows": j.height, "saved rows": saved.height, "largest difference": float((j["mean"] - j["mean_me"]).abs().max())}
    for name in ("A", "B"):
        res[f"{name} weekly, offense 2021-2024"] = removed(built["v5"], built[name])
        e = errs["v5"].join(errs[name], on=["team", "season"], suffix="_new")
        res[f"{name} roster change, forward value 2021-2024"] = {
            "v5": float(1 - e["se1"].sum() / e["se0"].sum()),
            "diff": float((e["se1"].sum() - e["se1_new"].sum()) / e["se0"].sum()),
        }
    RES.mkdir(exist_ok=True)
    (RES / "rebuild.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    seal()
    main()
