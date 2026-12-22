"""Review checks (strategy chat). (1) I1080 beside real production: snaps by position and last season's box score, not only our value.
(2) I1081: is paying A about twice U what next season's value itself supports? (3) H289: is pay's edge everywhere only about who plays?"""
import sys, glob, numpy as np, pandas as pd, common as C, fitlib as F, dealprep as D
from concurrent.futures import ProcessPoolExecutor
RAW = C.D + "/raw/nflverse/"
BOX = ["targets", "receiving_yards", "receiving_tds", "receiving_air_yards", "carries", "rushing_yards", "rushing_tds", "passing_yards", "passing_tds",
       "def_sacks", "def_qb_hits", "def_tackles_solo", "def_tackles_for_loss", "def_interceptions", "def_pass_defended"]

def prod():
    s = pd.concat([pd.read_parquet(glob.glob(RAW + f"player_stats/season={y}/*.parquet")[0], columns=["player_id", "season", "season_type"] + BOX) for y in range(2017, 2024)])
    s = s[s.season_type == "REG"].groupby(["player_id", "season"])[BOX].sum().reset_index().rename(columns={"player_id": "gsis_id"})
    n = pd.concat([pd.read_parquet(glob.glob(RAW + f"snap_counts/season={y}/*.parquet")[0]) for y in range(2017, 2024)])
    n = n[n.game_type == "REG"]; n["sn"] = n.offense_snaps + n.defense_snaps; n["pc"] = n[["offense_pct", "defense_pct"]].max(axis=1)
    n = n[n.sn > 0].groupby(["pfr_player_id", "season"]).agg(snaps=("sn", "sum"), pct=("pc", "mean"), games=("sn", "size")).reset_index()
    ids = pd.read_parquet(RAW + "players/players.parquet")[["gsis_id", "pfr_id"]].dropna().drop_duplicates("pfr_id")
    n = n.merge(ids, left_on="pfr_player_id", right_on="pfr_id").drop(columns=["pfr_player_id", "pfr_id"]).drop_duplicates(["gsis_id", "season"])
    x = n.merge(s, on=["gsis_id", "season"], how="outer"); x["Y"] = x.season + 1
    return x.drop(columns="season")

def data():
    v, pc, rcols, rc, base, strong = D.load()
    v = v.merge(prod(), on=["gsis_id", "Y"], how="left", suffixes=("", "_box")).reset_index(drop=True)
    new = ["snaps", "pct", "games"] + BOX; print("snaps matched for %.1f%% of deals" % (100 * v.snaps.notna().mean())) if __name__ == "__main__" else None
    v[new] = v[new].fillna(0)
    ix = []
    for p in pc: v["ix_" + p] = v[p] * v.pct; v["iz_" + p] = v[p] * v.z_1; ix += ["ix_" + p, "iz_" + p]
    snap = ["snaps", "pct", "games", "z_2", "plays_2"] + ix; v[["z_2", "plays_2"]] = v[["z_2", "plays_2"]].fillna(0)
    return v, rcols + ["role_missing"], rc, base, strong, strong + snap, strong + snap + BOX

def job(a):
    b, kind, what, sd = a
    v, names, coords, *bs = data(); cols = bs[b]; add = {"names": names, "coords": coords, "all": names + coords}[what]
    if sd is not None: v = D.shuffle_within(v, names + coords, sd)
    pa = F.walk(v, cols, D.T, "Y", D.TEST, kind); pb = F.walk(v, cols + add, D.T, "Y", D.TEST, kind)
    r2 = 1 - ((v[D.T] - pa)[pa.notna()] ** 2).sum() / ((v[D.T] - v[D.T][pa.notna()].mean())[pa.notna()] ** 2).sum()
    g = D.cgain(v, pa, pb, B=400 if sd is None else 5); return a, r2, g

def main():
    L = ["our value + plays (as tested)", "+ draft slot, last deal", "+ snaps by position, two seasons of value", "+ box score"]; data()
    jobs = [(b, k, "all", None) for b in range(4) for k in ("ridge", "gbm")] + [(3, k, w, None) for k in ("ridge", "gbm") for w in ("names", "coords")] + [(3, "ridge", "all", s) for s in range(19)] + [(3, "gbm", "all", s) for s in range(6)]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(job, jobs))
    print("\n(1) I1080, role added beside a fuller and fuller baseline")
    for (b, k, w, s), r2, g in R:
        if s is None: print(f"  [{L[b]}] {k} {w}: baseline R2 {r2:.3f}; {D.fg(g)}")
    for k in ("ridge", "gbm"):
        real = [g[0] for a, _, g in R if a == (3, k, "all", None)][0]; sh = [g[0] for a, _, g in R if a[1] == k and a[3] is not None]
        print(f"  shuffled roles, {k}: mean {np.mean(sh):+.2f}, max {max(sh):+.2f}; real {real:+.2f} beats {sum(real > x for x in sh)} of {len(sh)}")
    # (2)
    from sklearn.linear_model import LinearRegression
    v, pc, *_ = D.load(); ps = pd.read_pickle(C.OUT + "/player_season.pkl")
    a = ps[["gsis_id", "season", "z", "plays"]].rename(columns={"z": "zp", "plays": "pp"}); a["season"] += 1
    pr = ps.merge(a, on=["gsis_id", "season"]).dropna(subset=["z", "zp"]); pr["lp"] = np.log1p(pr.pp); G = sorted(pr.group.unique())
    X = lambda z, l, g: np.column_stack([z, l] + [(g == q).astype(float) for q in G]); v["A"] = np.nan
    for Y in range(2020, 2025):
        t = pr[pr.season <= Y - 2]; m = LinearRegression().fit(X(t.zp, t.lp, t.group), t.z); i = v.Y == Y; x = v[i]
        v.loc[i, "A"] = m.predict(X(x.z_2.fillna(0), np.log1p(x.plays_2.fillna(0)), x.group_1))
    v = v[v.Y >= 2020].copy(); v["U"] = v.z_1 - v.A; v["rel"] = v[D.T] / v.groupby(["pos", "Y"])[D.T].transform("mean"); v["zn0"] = v.z_n.fillna(v.z0_1)
    ctl = pc + ["age", "age2", "lplays_1"]; k = len(ctl) + 1
    print("\n(2) I1081, weight on A against U, same controls")
    for lab, t, x in [("pay", "rel", v), ("next season's value, missed = replacement", "zn0", v), ("next season's value, played", "z_n", v[v.z_n.notna()])]:
        xx = x[ctl + ["A", "U"]].values; m = LinearRegression().fit(xx, x[t]); q = np.nanquantile(D.wls_boot(xx, x[t].values, x.gsis_id.values, lambda b: b[k] / b[k + 1], 400), [.05, .95])
        print(f"  {lab}: A {m.coef_[k-1]:+.3f}, U {m.coef_[k]:+.3f}, ratio {m.coef_[k-1]/m.coef_[k]:.2f} (90% {q[0]:.2f} to {q[1]:.2f}), n {len(x)}")
    # (3)
    h = pd.read_pickle(C.OUT + "/h289_panel.pkl").reset_index(drop=True).rename(columns={"s": "Y"}); g = [c for c in h if c.startswith("g_")]; ours = g + ["z_1", "lplays_1", "z_2", "age"]
    sn = prod(); h = h.merge(sn[["gsis_id", "Y", "snaps", "pct", "games"]], on=["gsis_id", "Y"], how="left").fillna({"snaps": 0, "pct": 0, "games": 0}); T = [2021, 2022, 2023, 2024]
    print("\n(3) H289, pay beside our value on all rows")
    for lab, x, t, o in [("value, missed season = replacement", h, "y", ours), ("same, snaps in the baseline", h, "y", ours + ["snaps", "pct", "games"]), ("only players who played", h[h.played == 1].reset_index(drop=True), "y", ours), ("only players who played, snaps in the baseline", h[h.played == 1].reset_index(drop=True), "y", ours + ["snaps", "pct", "games"]), ("whether he plays at all", h, "played", ours + ["snaps", "pct", "games"])]:
        pa = F.walk(x, o, t, "Y", T, "ridge"); pb = F.walk(x, o + ["lpay", "pay_pct"], t, "Y", T, "ridge")
        for ml, m in [("all", None), ("widest fifth", x.wide == 1)]:
            r = D.cgain(x, pa, pb, target=t, mask=m); print(f"  {lab} [{ml}]: {r[0]:+.2f}% ({r[1]:+.2f} to {r[2]:+.2f}); " + ", ".join(f"{a}:{b:+.1f}" for a, b in r[3].items()))
if __name__ == "__main__": main()
