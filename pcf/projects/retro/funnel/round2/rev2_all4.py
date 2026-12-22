"""Review: play discount, room budget, room kernel, shrunk mix."""

from collections import defaultdict
import math
import polars as pl

c = pl.col




def z0_forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    return now.select("gsis_id", "game_id", t_pd=c("shipped_targets") * p, c_pd=c("shipped_carries") * p)





def z1_out(r: pl.DataFrame) -> pl.DataFrame:
    adj = c("ratio") - 1.0
    return r.select(
        "gsis_id",
        "game_id",
        t_budget=c("shipped_targets").fill_null(0.0) * adj,
        c_budget=c("shipped_carries").fill_null(0.0) * adj,
    )


def z1_forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    p = past.filter(c("played") & c("snap_share").is_not_null())
    room_hist = (
        p.group_by("team", "pos", "game_id")
        .agg(tsum=c("snap_share").sum(), gw=c("gw").first())
        .sort("gw")
        .group_by("team", "pos")
        .agg(hist_sum=c("tsum").tail(8).mean())
    )
    r = now.join(room_hist, on=["team", "pos"], how="left", maintain_order="left")
    sh = c("snap_hat").fill_null(c("snap_r8")).clip(0.05, 1.0)
    exp_room = (c("p_active").fill_null(1.0) * sh).sum().over(["team", "pos", "game_id"])
    f = (c("hist_sum") / exp_room.clip(1e-9)).fill_null(1.0).clip(0.7, 1.4)
    r = r.with_columns(ratio=f)
    return z1_out(r)




z2_N = 8  # the last eight played games, fixed before any score
z2_FLD = {"t": ("targets", "team_targets", "team_targets_fc"), "c": ("carries", "team_carries", "team_carries_fc")}


def z2_jac(a, b):
    u = len(a | b)
    return len(a & b) / u if u else 0.0


def z2_prep(past, now):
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


def z2_entries(r, by, room, cur):
    me = r["gsis_id"]
    hist = by.get(me, [])[-z2_N:]
    cr = cur.get(r["team"], set()) - {me}
    out = {"t": [], "c": []}
    for h in hist:
        rg = room.get((h["team"], h["game_id"]), set()) - {me}
        j = z2_jac(cr, rg)
        same = 1.0 if h["team"] == r["team"] else 0.0
        for k, (f, tf, _) in z2_FLD.items():
            tv = h[tf] or 0
            out[k].append({"s": (h[f] or 0) / max(tv, 1), "j": j, "same": same, "tv": tv})
    return out


def z2_forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    by, room, pm, cur = z2_prep(past, now)
    out = []
    for r in now.to_dicts():
        row = {"gsis_id": r["gsis_id"], "game_id": r["game_id"]}
        ent = z2_entries(r, by, room, cur)
        for k, (f, tf, fc) in z2_FLD.items():
            e = ent[k]
            dep = 0.0
            if e:
                R = sum(x["s"] for x in e) / len(e)
                P = pm[k].get(r["pos"], 0.0)
                fcv = float(r[fc] or 0.0)
                dep = (z2_est(k, e, R, P, fcv) - R) * fcv
            row[k + "_" + "chg_room_kernel"] = dep
        out.append(row)
    return pl.DataFrame(out)


def z2_est(k, e, R, P, fc):
    w = [x["j"] ** 4 for x in e]
    sw = sum(w)
    if sw <= 0:
        return P
    return sum(wi * x["s"] for wi, x in zip(w, e)) / sw



z3_WEEKS = 8
z3_K = 4.0  # pseudo-games of league mix, set before scoring
z3_POS = ["RB", "WR", "TE"]


def z3_pie(df: pl.DataFrame, mixcol: str, name: str) -> pl.DataFrame:
    p = c("p_snap").fill_null(0.5)
    d = df.with_columns(sh=c("shipped_targets") * p)
    d = d.with_columns(w=c(mixcol) * c("sh") / c("sh").sum().over(["team", "game_id", "pos"]).clip(1e-9))
    return d.with_columns(**{name: c("w") / c("w").sum().over(["team", "game_id"]).clip(1e-9) * c("team_targets_fc")})


def z3_forecast(past: pl.DataFrame, now: pl.DataFrame) -> pl.DataFrame:
    g_now = now["gw"].max()
    recent = past.filter(c("played") & (c("gw") >= g_now - z3_WEEKS) & c("pos").is_in(z3_POS))
    tt = recent.group_by("team").agg(tt=c("targets").sum(), ng=c("game_id").n_unique())
    raw = (
        recent.group_by("team", "pos")
        .agg(tp=c("targets").sum())
        .join(tt, on="team", how="left")
        .with_columns(raw=c("tp") / c("tt").clip(1))
        .select("team", "pos", "raw", "ng")
    )
    lg = (
        recent.group_by("pos")
        .agg(lp=c("targets").sum())
        .with_columns(lmix=c("lp") / c("lp").sum())
        .select("pos", "lmix")
    )
    grid = tt.select("team", "ng").join(lg, how="cross").join(raw.select("team", "pos", "raw"), on=["team", "pos"], how="left")
    grid = grid.with_columns(
        raw=c("raw").fill_null(0.0),
        mix_s=(c("ng") * c("raw").fill_null(0.0) + z3_K * c("lmix")) / (c("ng") + z3_K),
    ).select("team", "pos", "raw", "mix_s")
    r = now.join(grid, on=["team", "pos"], how="left", maintain_order="left")
    r = r.with_columns(
        raw=c("raw").fill_null(0.0),
        mix_s=c("mix_s").fill_null(0.0),
    )
    r = z3_pie(r, "mix_s", "va")
    r = z3_pie(r, "raw", "vb")
    return r.select("gsis_id", "game_id", t_shr_mix=c("va") - c("vb"))


def forecast(past, now):
    r = z0_forecast(past, now)
    r = r.join(z1_forecast(past, now), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    r = r.join(z2_forecast(past, now), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    r = r.join(z3_forecast(past, now), on=["gsis_id", "game_id"], how="left", maintain_order="left")
    return r
