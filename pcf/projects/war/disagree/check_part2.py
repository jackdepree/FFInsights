# ruff: noqa: E501
"""An independent rebuild of I1594's and I1595's deciding numbers, in pandas, sharing no code with
switches.py, analyze.py or who.py: it reads the saved WAR and VOE histories and the play tables.

    PCF_DATA_DIR=... python projects/war/disagree/check_part2.py
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(os.environ["PCF_DATA_DIR"])
WAR = DATA / "outputs" / "war" / "2793e2786d7645f1a76142f18ca3629c"
VOE = DATA / "outputs" / "voe" / "dbad2fdd4a5d4363808b90ba7ce8955f"
SEASONS = range(2016, 2025)
K = {"qb": 200, "back": 100, "receiver": 60}


def table(name: str, cols: list[str]) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(DATA / "tables" / name / f"season={s}" / "data.parquet", columns=cols) for s in SEASONS], ignore_index=True)


def main() -> None:
    pbp = table("play/pbp", ["game_id", "play_id", "season", "week", "season_type", "play_type", "epa", "two_point_attempt", "qb_dropback", "aborted_play",
                             "passer_player_id", "receiver_player_id", "rusher_player_id", "sack_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id",
                             "half_sack_1_player_id", "half_sack_2_player_id"])  # fmt: skip
    pbp = pbp[(pbp.season_type == "REG") & pbp.play_type.isin(["pass", "run"]) & (pbp.two_point_attempt.fillna(0) == 0) & pbp.epa.notna()].copy()
    on = table("player_play/on_field", ["game_id", "play_id", "season", "side", "gsis_id"])
    on = on.merge(pbp[["game_id", "play_id", "week", "epa", "qb_dropback"]], on=["game_id", "play_id"]).dropna(subset=["gsis_id"])
    on["side"] = on.side.map({"offense": "o", "defense": "d"})
    listed = on[["game_id", "play_id"]].drop_duplicates()
    field = pbp.merge(listed, on=["game_id", "play_id"])

    h = pd.read_parquet(WAR / "history.parquet").rename(columns={"gsis_id": "pid", "group": "grp"})
    grp = h[h.side == "o"][["pid", "season", "grp"]]
    d = h[(h.season >= 2017) & (h.plays >= 200) & h.grp.isin(["QB", "RB", "WR", "TE", "DL", "LB", "DB"])][["pid", "season", "side", "grp", "team", "plays", "season_points"]].copy()
    d["W"] = d.season_points / d.plays

    # ---- WAR's split value for passers and receivers, from the plays
    backs = grp[grp.grp == "RB"][["pid", "season"]].rename(columns={"pid": "receiver_player_id"}).assign(back=True)
    p = field.merge(backs, on=["receiver_player_id", "season"], how="left")
    db = p[p.qb_dropback.fillna(0) == 1]
    q = db.dropna(subset=["passer_player_id"])
    qw = np.where(q.receiver_player_id.isna(), 1.0, 0.5)
    qbs = grp[grp.grp == "QB"][["pid", "season"]]
    runs = p[p.passer_player_id.isna() & p.rusher_player_id.notna() & (p.aborted_play.fillna(0) == 0)]
    runs = runs.merge(qbs, left_on=["rusher_player_id", "season"], right_on=["pid", "season"])
    r = db.dropna(subset=["receiver_player_id"])
    r = r[r.back.isna()]
    touches = pd.concat([
        pd.DataFrame({"pid": q.passer_player_id, "season": q.season, "v": q.epa * qw, "as_": "QB"}),
        pd.DataFrame({"pid": runs.rusher_player_id, "season": runs.season, "v": runs.epa * 0.5, "as_": "QB"}),
        pd.DataFrame({"pid": r.receiver_player_id, "season": r.season, "v": r.epa * 0.5, "as_": "R"}),
    ])
    t = touches.groupby(["pid", "season", "as_"]).v.agg(["sum", "size"]).reset_index()
    t = t.merge(h[h.side == "o"][["pid", "season", "grp", "plays"]], on=["pid", "season"])
    t = t[((t.as_ == "QB") & (t.grp == "QB")) | ((t.as_ == "R") & t.grp.isin(["WR", "TE"]))].copy()
    t["e"] = t["sum"] / t["size"]
    repl = t[t["size"] >= 50].groupby(["season", "grp"]).e.quantile(0.25, interpolation="nearest").rename("repl").reset_index()
    t = t.merge(repl, on=["season", "grp"])
    t["split"] = (t["sum"] - t.repl * t["size"]) / t.plays
    d = d.merge(t[["pid", "season", "split", "repl", "size"]], on=["pid", "season"], how="left")
    sp = d.grp.isin(["QB", "WR", "TE"]) & d.split.notna()
    d.loc[sp, "W"] = d.loc[sp, "split"]

    # ---- VOE: published points a chance x this season's chances
    voe = pd.read_parquet(VOE / "history.parquet") if (VOE / "history.parquet").exists() else pd.read_parquet(next(VOE.glob("*.parquet")))
    voe = voe[voe.job.isin(["qb", "back", "receiver", "rush", "cover", "run_d"])].rename(columns={"gsis_id": "pid"})
    is_pass = pbp.play_type == "pass"
    jobs = {"qb": ("passer_player_id", is_pass), "receiver": ("receiver_player_id", is_pass), "back": ("rusher_player_id", ~is_pass)}
    now = pd.concat([pbp[mask].dropna(subset=[who]).groupby([who, "season"]).size().rename("nn").reset_index().rename(columns={who: "pid"}).assign(job=j) for j, (who, mask) in jobs.items()])
    voe = voe.merge(now, on=["pid", "season", "job"], how="left")
    voe["nn"] = np.where(voe.job.isin(list(K)), voe.nn.fillna(0), voe.chances)
    voe["side"] = np.where(voe.job.isin(list(K)), "o", "d")
    voe["tot"] = voe.points * voe.nn
    d = d.merge(voe.groupby(["pid", "season", "side"]).tot.sum().reset_index(), on=["pid", "season", "side"], how="left")
    d["V"] = d.tot.fillna(0) / d.plays
    d = d.dropna(subset=["W"]).reset_index(drop=True)

    by = ["season", "grp"]
    d["pW"] = d.groupby(by).W.rank(pct=True)
    d["pV"] = d.groupby(by).V.rank(pct=True)
    d["flag"] = (d.pW - d.pV).abs() >= 0.4
    d["dw"] = d.W - d.groupby(by).W.transform("mean")
    d["dv"] = d.V - d.groupby(by).V.transform("mean")
    d["split_as"] = np.where((d.pW >= 0.7) & (d.dv < 0), "WAR up", np.where((d.pV >= 0.7) & (d.dw < 0), "VOE up", ""))
    print(f"rated {len(d)}, flagged {int(d.flag.sum())}: " + ", ".join(f"{g} {int(v)}" for g, v in d.groupby("grp").flag.sum().items()))

    # ---- the deciding switches
    def half_closed(col: np.ndarray, mask) -> float:
        x = d[by].assign(x=col)
        pct = x.groupby(by).x.rank(pct=True)
        g0, g = (d.pW - d.pV)[mask], (pct - d.pV)[mask]
        return float((1 - g.abs() / g0.abs() >= 0.5).mean())

    off, dfn = (d.side == "o") & d.flag, (d.side == "d") & d.flag
    # baseline: WAR without the replacement level (offense)
    base = d.W.copy()
    bk = d.grp.isin(["QB", "WR", "TE"]) & d.split.notna()
    base[bk] = d.W[bk] + d.repl[bk] * d["size"][bk] / d.plays[bk]
    # backs: their replacement is read off the saved history's parts, count = runs + half the targets
    # backs: runs whole and targets half, from the plays (the saved repl column is 0 for touch groups)
    nd = field[field.qb_dropback.fillna(0) != 1].dropna(subset=["rusher_player_id"])
    tg = field[field.qb_dropback.fillna(0) == 1].dropna(subset=["receiver_player_id"])
    b_ = pd.concat([pd.DataFrame({"pid": nd.rusher_player_id, "season": nd.season, "v": nd.epa, "w": 1.0}),
                    pd.DataFrame({"pid": tg.receiver_player_id, "season": tg.season, "v": tg.epa * 0.5, "w": 0.5})])
    b_ = b_.groupby(["pid", "season"]).agg(tot=("v", "sum"), w=("w", "sum"), k=("w", "size")).reset_index()
    b_ = b_.merge(grp[grp.grp == "RB"], on=["pid", "season"])
    b_["e"] = b_.tot / b_.w
    bq = b_[b_.k >= 50].groupby("season").e.quantile(0.25, interpolation="nearest").rename("q").reset_index()
    b_ = b_.merge(bq, on="season")
    rb = d.grp == "RB"
    got = d[["pid", "season"]].merge(b_[["pid", "season", "tot", "w", "q"]], on=["pid", "season"], how="left")
    print(f"  backs' WAR rebuilt from the plays: largest gap {np.nanmax(np.abs((got.tot - got.q * got.w).to_numpy()[rb] / d.plays[rb].to_numpy() - d.W[rb].to_numpy())):.1e}")
    base[rb] = got.tot.to_numpy()[rb] / d.plays[rb].to_numpy()
    print(f"offense flagged {int(off.sum())}: the replacement level alone closes half for {half_closed(base.to_numpy(), off):.0%}")

    # seasons: each job's rate pooled over three seasons (1, 0.5, 0.25), times this season's plays
    # the saved history starts in 2017: a season it lacks takes the player's usual position
    usual = grp.groupby("pid").grp.agg(lambda x: x.mode().iloc[0])
    every = pd.MultiIndex.from_product([usual.index, list(SEASONS)], names=["pid", "season"]).to_frame(index=False)
    every = every.merge(grp, on=["pid", "season"], how="left")
    every["grp"] = every.grp.fillna(every.pid.map(usual))
    parts = pd.concat([
        pd.DataFrame({"pid": q.passer_player_id, "season": q.season, "job": "qb", "v": q.epa * qw, "w": 1.0}),
        pd.DataFrame({"pid": runs.rusher_player_id, "season": runs.season, "job": "back", "v": runs.epa * 0.5, "w": 1.0}),
        pd.DataFrame({"pid": r.receiver_player_id, "season": r.season, "job": "receiver", "v": r.epa * 0.5, "w": 1.0}),
    ]).merge(every[every.grp.isin(["QB", "WR", "TE"])], on=["pid", "season"])
    parts = parts[((parts.grp == "QB") & (parts.job != "receiver")) | ((parts.grp != "QB") & (parts.job == "receiver"))]
    bparts = pd.concat([pd.DataFrame({"pid": nd.rusher_player_id, "season": nd.season, "job": "back", "v": nd.epa, "w": 1.0}),
                        pd.DataFrame({"pid": tg.receiver_player_id, "season": tg.season, "job": "receiver", "v": tg.epa * 0.5, "w": 0.5})]).merge(every[every.grp == "RB"], on=["pid", "season"])
    a_ = pd.concat([parts, bparts]).groupby(["pid", "season", "job"]).agg(x=("v", "sum"), n=("v", "size"), w=("w", "sum")).reset_index()
    old = pd.concat([a_[["pid", "season", "job", "x", "n"]].assign(season=a_.season + lag, x=a_.x * wt, n=a_.n * wt) for lag, wt in ((0, 1.0), (1, 0.5), (2, 0.25))])
    old = old.groupby(["pid", "season", "job"])[["x", "n"]].sum().reset_index()
    z = a_[["pid", "season", "job", "n", "w"]].rename(columns={"n": "nn"}).merge(old, on=["pid", "season", "job"])
    z["tot"] = z.x / z.n * z.nn
    z = z.groupby(["pid", "season"])[["tot", "nn", "w"]].sum().reset_index().merge(grp, on=["pid", "season"])
    z["count"] = np.where(z.grp == "RB", z.w, z.nn)
    z["e"] = z.tot / z["count"]
    zr = z[z.nn >= 50].groupby(["season", "grp"]).e.quantile(0.25, interpolation="nearest").rename("q").reset_index()
    z = z.merge(zr, on=["season", "grp"])
    z["over"] = z.tot - z.q * z["count"]
    got = d[["pid", "season"]].merge(z[["pid", "season", "over"]], on=["pid", "season"], how="left").over / d.plays
    pooled = d.W.where(got.isna(), got)
    print(f"offense flagged {int(off.sum())}: three pooled seasons alone closes half for {half_closed(pooled.to_numpy(), off):.0%}")

    # defense: events only (V itself has no hits bonus); and events with the bonus kept
    hit_cols = ["qb_hit_1_player_id", "qb_hit_2_player_id", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id"]
    dbk = field[field.qb_dropback.fillna(0) == 1]
    ev = pd.concat([dbk[["game_id", "play_id", c]].dropna().rename(columns={c: "gsis_id"}) for c in hit_cols]).drop_duplicates()
    snaps = on[(on.side == "d") & (on.qb_dropback.fillna(0) == 1)].merge(ev.assign(hit=1.0), on=["game_id", "play_id", "gsis_id"], how="left")
    rates = snaps.groupby(["gsis_id", "season"]).hit.apply(lambda x: x.fillna(0).mean()).rename("hr").reset_index().rename(columns={"gsis_id": "pid"})
    pr = h[(h.side == "d") & h.grp.isin(["DL", "LB"])][["pid", "season", "grp", "plays"]].merge(rates, on=["pid", "season"])
    q25 = pr[pr.plays.between(100, 400)].groupby(by).hr.quantile(0.25, interpolation="nearest").rename("q").reset_index()
    pr = pr.merge(q25, on=by)
    m = pd.read_parquet(WAR / "multipliers.parquet")
    m = m[m.term == "hits"][["through", "m"]].rename(columns={"through": "season"})
    pr = pr.merge(m, on="season")
    pr["bonus"] = (pr.hr - pr.q) * pr.m
    bonus = d.merge(pr[["pid", "season", "bonus"]], on=["pid", "season"], how="left").bonus.fillna(0).to_numpy()
    print(f"defense flagged {int(dfn.sum())}: named events with the hits bonus kept close half for {half_closed(d.V.to_numpy() + bonus * (d.side == 'd'), dfn):.0%}; with it dropped too, {half_closed(d.V.to_numpy(), dfn):.0%}")

    # ---- I1595: does next season's success on his plays side with WAR?
    pbp["s"] = (pbp.epa > 0).astype(float)
    mine = pd.concat([pbp[["game_id", "play_id", "season", "s", c]].dropna().rename(columns={c: "pid"}) for c in ("passer_player_id", "receiver_player_id", "rusher_player_id")])
    mine = mine.drop_duplicates(["game_id", "play_id", "pid"]).groupby(["pid", "season"]).s.mean().reset_index().assign(side="o")
    dd = on[on.side == "d"].assign(s=lambda x: (x.epa > 0).astype(float)).rename(columns={"gsis_id": "pid"})
    dd = (1 - dd.groupby(["pid", "season"]).s.mean()).reset_index().assign(side="d")
    suc = pd.concat([mine, dd])
    nxt = d[["pid", "season", "side"]].merge(suc, on=["pid", "season", "side"], how="left")
    nxt["season"] -= 1
    f = d.merge(nxt, on=["pid", "season", "side"], how="inner")
    f = f[f.season <= 2023].copy()
    f["y"] = f.groupby(by).s.rank()
    f["y"] = (f.y - 0.5) / f.groupby(by).s.transform("size")
    sp_ = f[f.split_as != ""]
    with_war = np.where(sp_.split_as == "WAR up", sp_.y > 0.5, ~(sp_.y > 0.5))
    print(f"next season: {len(f)} followed, {len(sp_)} split; side with WAR {with_war.mean():.0%}; "
          + ", ".join(f"{n} {with_war[m_].mean():.0%} of {int(m_.sum())}" for n, m_ in (("offense", (sp_.side == 'o').to_numpy()), ("defense", (sp_.side == 'd').to_numpy()), ("LB", (sp_.grp == 'LB').to_numpy()))))  # fmt: skip


if __name__ == "__main__":
    main()
