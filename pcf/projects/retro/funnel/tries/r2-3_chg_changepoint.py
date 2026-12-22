"""Changed circumstances: his share's best single break in the last eight games; if the two halves differ by more than 5 points of share, trust only the games after the break."""

import math
from collections import defaultdict

import polars as pl

c = pl.col
N = 8  # the last eight played games, fixed before any score
FLD = {"t": ("targets", "team_targets", "team_targets_fc"), "c": ("carries", "team_carries", "team_carries_fc")}


def _jac(a, b):
    u = len(a | b)
    return len(a & b) / u if u else 0.0


def _prep(past, now):
    gmax = int(now["gw"].max())
    played = past.filter(c("played")).sort("gw")
    rows = played.select("gsis_id", "team", "game_id", "gw", "targets", "carries", "team_targets", "team_carries").to_dicts()
    by = defaultdict(list)
    room = defaultdict(set)
    for h in rows:
        by[h["gsis_id"]].append(h)
        room[(h["team"], h["game_id"])].add(h["gsis_id"])
    rec = (
        played.filter(c("gw") >= gmax - 17)
        .with_columns(st=c("targets") / c("team_targets").clip(1), sc=c("carries") / c("team_carries").clip(1))
        .group_by("pos")
        .agg(pt=c("st").mean(), pc=c("sc").mean())
    )
    pm = {"t": {}, "c": {}}
    for p in rec.to_dicts():
        pm["t"][p["pos"]] = p["pt"] or 0.0
        pm["c"][p["pos"]] = p["pc"] or 0.0
    cur = defaultdict(set)
    for r in now.to_dicts():
        if r["p_active"] is None or r["p_active"] >= 0.5:
            cur[r["team"]].add(r["gsis_id"])
    return by, room, pm, cur


def _entries(r, by, room, cur):
    me = r["gsis_id"]
    hist = by.get(me, [])[-N:]
    cr = cur.get(r["team"], set()) - {me}
    out = {"t": [], "c": []}
    for h in hist:
        rg = room.get((h["team"], h["game_id"]), set()) - {me}
        j = _jac(cr, rg)
        same = 1.0 if h["team"] == r["team"] else 0.0
        for k, (f, tf, _) in FLD.items():
            tv = h[tf] or 0
            out[k].append({"s": (h[f] or 0) / max(tv, 1), "j": j, "same": same, "tv": tv})
    return out


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    by, room, pm, cur = _prep(past, now)
    out = []
    for r in now.to_dicts():
        row = {"gsis_id": r["gsis_id"], "game_id": r["game_id"]}
        ent = _entries(r, by, room, cur)
        for k, (f, tf, fc) in FLD.items():
            e = ent[k]
            dep = 0.0
            if e:
                R = sum(x["s"] for x in e) / len(e)
                P = pm[k].get(r["pos"], 0.0)
                fcv = float(r[fc] or 0.0)
                dep = (_est(k, e, R, P, fcv) - R) * fcv
            row[k + "_" + "chg_changepoint"] = dep
        out.append(row)
    return pl.DataFrame(out)


def _est(k, e, R, P, fc):
    s = [x["s"] for x in e]
    n = len(s)
    if n < 4:
        return R
    best, cut = 0.0, None
    for k2 in range(2, n - 1):
        d = sum(s[k2:]) / (n - k2) - sum(s[:k2]) / k2
        if abs(d) > abs(best):
            best, cut = d, k2
    if cut is not None and abs(best) > 0.05:
        return sum(s[cut:]) / (n - cut)
    return R
