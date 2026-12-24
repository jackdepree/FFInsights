"""Second look, shared loaders over s20_panel.py's tables. Nothing here reads 2025."""
import numpy as np, pandas as pd, common as C
LAST = 2024
POS = C.POS14
OFF = ["QB", "RB", "WR", "TE", "LT", "LG", "C", "RG", "RT"]
NONQB = [p for p in POS if p != "QB"]


def deals():
    d = pd.read_pickle(C.OUT + "/deals.pkl")
    return d[~(d.year_signed > LAST)].copy()


def ages(df, col):
    p = C.load_players()[["gsis_id", "birth_date"]].drop_duplicates("gsis_id")
    x = df.merge(p, on="gsis_id", how="left")
    x["age"] = (pd.to_datetime(x[col].astype(str) + "-03-01") - x.birth_date).dt.days / 365.25
    return x.drop(columns="birth_date")


def season_table():
    """One row per player-season 2012-2024: OTC position, snaps (season share, share in games played, by half),
    qualified (half his side's snaps in 8+ games), single-season value (rate a snap, points, by half)."""
    d = deals()
    pm = C.pos_map(d).replace({"FB": "RB"})
    sn = pd.read_pickle(C.OUT + "/s20_snaps.pkl")
    tot = pd.read_pickle(C.OUT + "/s20_teamtot.pkl")
    sn = sn[sn.season <= LAST].copy()
    sn["pos"] = sn.gsis_id.map(pm)
    sn = sn[sn.pos.notna()]
    off = sn.pos.isin(OFF)
    sn["side_sn"] = np.where(off, sn.offense_snaps, sn.defense_snaps)
    sn["pct"] = np.where(off, sn.offense_pct, sn.defense_pct)
    sn["big"] = (sn.pct >= 0.5).astype(int)
    sn["half"] = np.where(sn.week % 2 == 1, "odd", "even")
    g = sn.groupby(["gsis_id", "season"])
    t = g.agg(pos=("pos", "first"), side_sn=("side_sn", "sum"), pct=("pct", "mean"), games=("side_sn", "size"),
              big=("big", "sum"), st=("st_snaps", "sum"), team=("team", lambda s: s.mode().iloc[0])).reset_index()
    h = sn.groupby(["gsis_id", "season", "half"]).pct.mean().unstack()
    t = t.merge(h.rename(columns={"odd": "pct_odd", "even": "pct_even"}), on=["gsis_id", "season"], how="left")
    den = tot.reset_index()
    t = t.merge(den, on="season", how="left") if "season" in den else t
    t["share"] = t.side_sn / np.where(t.pos.isin(OFF), t.to, t["td"])
    t["qual"] = t.big >= 8
    v = pd.read_pickle(C.OUT + "/s20_values.pkl")
    v = v[v.season <= LAST]
    side = np.where(v.gsis_id.map(pm).isin(OFF), "o", "d")
    v = v[v.side == side]
    a = v[v.half == "all"][["gsis_id", "season", "rate", "points", "n"]]
    o = v[v.half == "odd"][["gsis_id", "season", "rate"]].rename(columns={"rate": "rate_odd"})
    e = v[v.half == "even"][["gsis_id", "season", "rate"]].rename(columns={"rate": "rate_even"})
    t = t.merge(a, on=["gsis_id", "season"], how="left").merge(o, on=["gsis_id", "season"], how="left").merge(e, on=["gsis_id", "season"], how="left")
    return t


def value_sd(t):
    """sd of single-season points over replacement by position and season."""
    return t.dropna(subset=["points"]).groupby(["pos", "season"]).points.std().rename("psd").reset_index()


def vet_panel(seasons=range(2013, LAST + 1), in_force=True):
    """Veteran seasons on a deal signed in an EARLIER year. in_force=True: the deal still covers the season."""
    d = deals()
    v = C.vet_deals(d, LAST - 1)
    rows = []
    for s in seasons:
        a = v[v.year_signed <= s - 1]
        if in_force:
            a = a[a.end_year >= s]
        a = a.sort_values(["gsis_id", "year_signed", "apy"]).drop_duplicates("gsis_id", keep="last").assign(season=s)
        rows.append(a[["gsis_id", "season", "position", "player", "team_ab", "cap_pct", "year_signed", "end_year", "draft_overall"]])
    x = pd.concat(rows, ignore_index=True)
    x["pos"] = x.pop("position").replace({"FB": "RB"})
    x = x[x.pos.isin(POS)]
    ids = pd.read_pickle(C.OUT + "/s20_ids.pkl")
    x = x[x.gsis_id.isin(ids.gsis_id)]          # no PFR id: his snaps can't be seen, so he isn't counted as missing
    t = season_table()
    for lag, sfx in [(0, ""), (1, "_1"), (2, "_2")]:
        y = t[["gsis_id", "season", "share", "points", "rate", "n", "games", "team", "qual"]].copy()
        y["season"] += lag
        y = y.rename(columns={c: c + sfx for c in ["share", "points", "rate", "n", "games", "team", "qual"]})
        x = x.merge(y, on=["gsis_id", "season"], how="left")
    psd = value_sd(t)
    for lag, sfx in [(0, ""), (1, "_1"), (2, "_2")]:
        q = psd.copy(); q["season"] += lag
        x = x.merge(q.rename(columns={"psd": "psd" + sfx}), on=["pos", "season"], how="left")
        x["share" + sfx] = x["share" + sfx].fillna(0)        # a missed season is zero snaps
        x["val" + sfx] = (x["points" + sfx] / x["psd" + sfx]).fillna(0)     # and replacement value
    x["draft_overall"] = x.draft_overall.fillna(300.0)
    return ages(x, "season")


def pboot(pid, B, seed=0):
    """multiplicity weights for a player-clustered bootstrap"""
    u, inv = np.unique(np.asarray(pid), return_inverse=True)
    r = np.random.default_rng(seed)
    for _ in range(B):
        yield np.bincount(r.integers(0, len(u), len(u)), minlength=len(u))[inv].astype(float)


def q90(x):
    return np.nanquantile(x, [0.05, 0.95])
