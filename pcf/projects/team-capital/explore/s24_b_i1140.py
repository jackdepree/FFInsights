"""B, the price forecaster, from the fullest baseline of s11 (R2 0.707 with trees), then I1140: does wear (career
snaps, last three seasons, games missed, a back's touches) forecast the deal beyond it? Saves B's walk-forward forecasts."""
import glob, numpy as np, pandas as pd, common as C, fitlib as F, dealprep as D, s11_review as R, s20_lib as L
from concurrent.futures import ProcessPoolExecutor
RAW = C.D + "/raw/nflverse/"
TEST = D.TEST
WEAR = ["career_snaps", "snaps_3", "missed_1", "missed_3", "missed_career", "rb_touches", "rb_touches_3"]
INJ = ["inj_out_3", "inj_listed_3"]


def seasons_long():
    n = pd.concat([pd.read_parquet(glob.glob(RAW + f"snap_counts/season={y}/*.parquet")[0]) for y in range(2012, 2024)])
    n = n[n.game_type == "REG"].copy()
    n["sn"] = n.offense_snaps + n.defense_snaps
    ids = pd.read_parquet(RAW + "players/players.parquet")[["gsis_id", "pfr_id"]].dropna().drop_duplicates("pfr_id")
    n = n.merge(ids, left_on="pfr_player_id", right_on="pfr_id")
    g = n.groupby(["gsis_id", "season"]).agg(sn=("sn", "sum"), g=("week", "size")).reset_index()
    s = []
    for f in glob.glob(RAW + "player_stats/season=*/*.parquet"):
        y = int(f.split("season=")[1][:4])
        if y <= 2023:
            x = pd.read_parquet(f, columns=["player_id", "season", "season_type", "carries", "receptions"])
            s.append(x[x.season_type == "REG"])
    s = pd.concat(s).groupby(["player_id", "season"])[["carries", "receptions"]].sum().sum(axis=1).rename("touch").reset_index().rename(columns={"player_id": "gsis_id"})
    inj = []
    for f in glob.glob(RAW + "injuries/**/*.parquet", recursive=True):
        x = pd.read_parquet(f, columns=["season", "game_type", "week", "gsis_id", "report_status"])
        inj.append(x[(x.season <= 2023) & (x.game_type == "REG") & x.report_status.notna()])
    inj = pd.concat(inj)
    inj["out"] = inj.report_status.isin(["Out", "Doubtful"]).astype(int)
    inj = inj.groupby(["gsis_id", "season"]).agg(out=("out", "sum"), listed=("week", "nunique")).reset_index()
    return g, s, inj


def add_wear(v):
    g, s, inj = seasons_long()
    ro = pd.read_parquet(RAW + "players/players.parquet")[["gsis_id", "rookie_season"]].drop_duplicates("gsis_id")
    v = v.merge(ro, on="gsis_id", how="left")
    by = {k: {r.season: (r.sn, r.g) for r in q.itertuples()} for k, q in g.groupby("gsis_id")}
    tby = {k: dict(zip(q.season, q.touch)) for k, q in s.groupby("gsis_id")}
    iby = {k: {r.season: (r.out, r.listed) for r in q.itertuples()} for k, q in inj.groupby("gsis_id")}
    rows = []
    for gid, Y, rk, pos in zip(v.gsis_id, v.Y, v.rookie_season, v.pos):
        h = by.get(gid, {}); t = tby.get(gid, {}); ih = iby.get(gid, {})
        rk = 2012 if pd.isna(rk) else int(rk)
        all_s = range(max(rk, 2012), Y); last3 = range(max(rk, 2012, Y - 3), Y)
        miss = lambda ss: sum(max((17 if a >= 2021 else 16) - h.get(a, (0, 0))[1], 0) for a in ss)
        rows.append((sum(h.get(a, (0, 0))[0] for a in all_s), sum(h.get(a, (0, 0))[0] for a in last3), miss(range(max(rk, 2012, Y - 1), Y)), miss(last3), miss(all_s),
                     sum(x for a, x in t.items() if a < Y) if pos == "RB" else 0, sum(t.get(a, 0) for a in range(Y - 3, Y)) if pos == "RB" else 0,
                     sum(ih.get(a, (0, 0))[0] for a in range(Y - 3, Y)), sum(ih.get(a, (0, 0))[1] for a in range(Y - 3, Y))))
    v = pd.concat([v, pd.DataFrame(rows, columns=WEAR + INJ, index=v.index)], axis=1)
    v["cut_short"] = (v.rookie_season < 2012).astype(int)
    v["years_in"] = v.Y - v.rookie_season
    return v


def data():
    v, names, coords, *bs = R.data()
    v = add_wear(v)
    full = bs[3]                                        # strong + snaps by position + box score
    return v, full, names


def shuffle(v, cols, seed):
    return D.shuffle_within(v, cols, seed)


def job(a):
    what, seed, plant, kind, base_extra = a
    v, full, names = data()
    full = full + base_extra
    y = D.T
    if plant:
        res = v.career_snaps - np.polyval(np.polyfit(v.age, v.career_snaps, 1), v.age)
        v["yp"] = v[y] + plant * res / res.std(); y = "yp"
    add = {"wear": WEAR, "inj": WEAR + INJ}[what]
    if seed is not None:
        v = shuffle(v, add, seed)
    pa = F.walk(v, full, y, "Y", TEST, kind); pb = F.walk(v, full + add, y, "Y", TEST, kind)
    return D.cgain(v, pa, pb, target=y, B=5)[0]


def show(lab, g):
    print(f"  {lab}: {D.fg(g)}")


def main():
    v, full, names = data()
    t = v[v.Y.isin(TEST)]
    r2 = lambda p: 1 - ((t[D.T] - p[t.index]) ** 2).sum() / ((t[D.T] - t[D.T].mean()) ** 2).sum()
    print(f"deals {len(v)}, test signing years 2020-2024: {len(t)}; entered before 2012 (career snaps cut short): {t.cut_short.mean():.0%} of test deals")
    print("wear on the test deals (median): " + ", ".join(f"{c} {t[c].median():.0f}" for c in WEAR[:5]))
    print("\nplanted checks (first)")
    with ProcessPoolExecutor(4) as ex:
        for kind in ["gbm", "ridge"]:
            real = job(("wear", None, 0, kind, []))
            sh = list(ex.map(job, [("wear", s, 0, kind, []) for s in range(19)]))
            print(f"  [{kind}] nothing planted (wear shuffled within position and year, 19): mean {np.mean(sh):+.2f}%, range {min(sh):+.2f} to {max(sh):+.2f}; real {real:+.2f}% beats {sum(real > x for x in sh)} of 19")
            for d in [0.15, 0.3]:
                got = job(("wear", None, d, kind, []))
                base = F.walk(v, full, D.T, "Y", TEST, kind); e = ((v[D.T] - base) ** 2)[base.notna()].mean()
                lost = np.mean(list(ex.map(job, [("wear", s, d, kind, []) for s in range(5)])))
                res = t.career_snaps - np.polyval(np.polyfit(v.age, v.career_snaps, 1), t.age)
                var = d * d * (res / (v.career_snaps - np.polyval(np.polyfit(v.age, v.career_snaps, 1), v.age)).std()).var()
                print(f"  [{kind}] planted {d} cap points per sd of career snaps beyond age: {got:+.2f}% (worth up to about {100 * var / (e + var):+.1f}% if found whole); with wear shuffled, {lost:+.2f}%")
    print("\nI1140 (pass: interval above zero and beyond shuffled wear; judged on trees, the stronger baseline)")
    keep = {}
    for kind in ["gbm", "ridge"]:
        pa = F.walk(v, full, D.T, "Y", TEST, kind)
        for lab, add, extra in [("wear", WEAR, []), ("wear + injury listings", WEAR + INJ, []), ("wear beside years in the league too", WEAR, ["years_in"])]:
            base = F.walk(v, full + extra, D.T, "Y", TEST, kind) if extra else pa
            pb = F.walk(v, full + extra + add, D.T, "Y", TEST, kind)
            show(f"[{kind}] {lab} (baseline R2 {r2(base):.3f})", D.cgain(v, base, pb))
        pb = F.walk(v, full + WEAR, D.T, "Y", TEST, kind)
        for lab, m in [("entered 2012 or later, scored only", v.cut_short == 0), ("running backs", v.pos == "RB"), ("aged 29 or more", v.age >= 29), ("corners", v.pos == "CB")]:
            g = D.cgain(v, pa, pb, mask=m); print(f"      {lab}: {g[0]:+.2f}% ({g[1]:+.2f} to {g[2]:+.2f}), {int((m & v.Y.isin(TEST)).sum())} deals")
        # repeat on players who entered 2012 or later, fit and scored
        w = v[v.cut_short == 0].reset_index(drop=True)
        a = F.walk(w, full, D.T, "Y", TEST, kind); b = F.walk(w, full + WEAR, D.T, "Y", TEST, kind)
        show(f"[{kind}] fitted and scored on players who entered 2012 or later ({int(w.Y.isin(TEST).sum())} deals)", D.cgain(w, a, b))
        print(f"      role added beside the full baseline + wear: " + D.fg(D.cgain(v, pb, F.walk(v, full + WEAR + names, D.T, 'Y', TEST, kind))))
    # B's forecasts, walk-forward, for I1089 and the named deals: everything B reads (role and wear with it)
    B_cols = full + WEAR + names
    v["B"] = F.walk(v, B_cols, D.T, "Y", list(range(2019, 2025)), "gbm")
    o = v[v.Y.isin(TEST)]
    print(f"\nB as used downstream (full baseline + wear + role, trees): R2 {1 - ((o[D.T] - o.B) ** 2).sum() / ((o[D.T] - o[D.T].mean()) ** 2).sum():.3f}, RMSE {np.sqrt(((o[D.T] - o.B) ** 2).mean()):.3f} cap points, mean miss {(o[D.T] - o.B).abs().mean():.3f}")
    print("  by year R2: " + ", ".join(f"{y}: {1 - ((q[D.T] - q.B) ** 2).sum() / ((q[D.T] - q[D.T].mean()) ** 2).sum():.3f}" for y, q in o.groupby("Y")))
    print("  mean miss by size of the real deal: " + ", ".join(f"{lab} {(o[D.T] - o.B)[m].mean():+.2f} (abs {(o[D.T] - o.B)[m].abs().mean():.2f}, n {int(m.sum())})" for lab, m in
          [("under 1%", o[D.T] < 1), ("1-5%", (o[D.T] >= 1) & (o[D.T] < 5)), ("5%+", o[D.T] >= 5)]))
    pd.to_pickle({"v": v, "B_cols": B_cols}, C.OUT + "/s24_b.pkl")


if __name__ == "__main__":
    main()
