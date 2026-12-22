"""Version 1 (step 2), written before its score. If the room kernel only forgets games from before a change of team, his share over just the games with his current team (the position's average share when he has none) should give the same departure: (that share - his plain last-eight share) times the team's forecast total."""

from collections import defaultdict

import polars as pl

c = pl.col
N = 8
FLD = {"t": ("targets", "team_targets", "team_targets_fc"), "c": ("carries", "team_carries", "team_carries_fc")}


def forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    gmax = int(now["gw"].max())
    played = past.filter(c("played")).sort("gw")
    by = defaultdict(list)
    for h in played.select("gsis_id", "team", "targets", "carries", "team_targets", "team_carries").to_dicts():
        by[h["gsis_id"]].append(h)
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
    out = []
    for r in now.to_dicts():
        row = {"gsis_id": r["gsis_id"], "game_id": r["game_id"]}
        hist = by.get(r["gsis_id"], [])[-N:]
        for k, (f, tf, fc) in FLD.items():
            dep = 0.0
            if hist:
                s_all = [(h[f] or 0) / max(h[tf] or 0, 1) for h in hist]
                same = [s for s, h in zip(s_all, hist) if h["team"] == r["team"]]
                R = sum(s_all) / len(s_all)
                est = sum(same) / len(same) if same else pm[k].get(r["pos"], 0.0)
                dep = (est - R) * float(r[fc] or 0.0)
            row[k + "_kern_same"] = dep
        out.append(row)
    return pl.DataFrame(out)
