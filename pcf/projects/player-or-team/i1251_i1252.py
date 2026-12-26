# ruff: noqa: E501
"""Ideas I1251 and I1252 (rules: I1251_I1252_RULES.md). Parts: power1251 | run1251 | power1252 | run1252.
The power parts shuffle the column under test first, so they show nothing about the real link."""

import glob
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

D = os.environ.get("PCF_DATA_DIR", "C:/Users/jacka/Documents/GitHub/FFInsights/pcf/data") + "/raw/nflverse/"


def read(source, s, columns):
    assert s <= 2024, "the 2025 vault is closed"
    return pd.read_parquet(glob.glob(f"{D}{source}/season={s}/*.parquet")[0], columns=columns)


def plays(seasons, columns):
    def one(s):
        p = read("pbp", s, ["season", "season_type", "game_id", "posteam", "defteam", "play_type", "epa", "two_point_attempt", *columns])
        return p[(p.season_type == "REG") & p.play_type.isin(["pass", "run"]) & p.epa.notna() & (p.two_point_attempt.fillna(0) == 0)]

    with ThreadPoolExecutor(4) as ex:
        return pd.concat(ex.map(one, seasons), ignore_index=True)


# ---------------------------------------------------------------- I1251
W = {0: 1.0, 1: 0.5, 2: 0.25}
BASE = {"pt": ["own", "vol"], "yd": ["ypg_own", "tpg", "own"]}
SCORE = range(2013, 2025)


def pairs1251():
    P = plays(range(2009, 2025), ["receiver_player_id", "receiving_yards"])
    pos = pd.concat([read("rosters", s, ["season", "gsis_id", "position"]) for s in range(2009, 2025)]).dropna().drop_duplicates(["season", "gsis_id"])
    u = P[P.receiver_player_id.notna()].merge(pos[pos.position == "WR"], left_on=["season", "receiver_player_id"], right_on=["season", "gsis_id"])
    u["q"], u["v"] = u.receiver_player_id, u.epa - u.groupby("season").epa.transform("mean")
    u["yds"] = u.receiving_yards.fillna(0.0)
    g = u.groupby(["season", "posteam", "q"]).agg(sm=("v", "sum"), n=("v", "size"), yds=("yds", "sum"), games=("game_id", "nunique")).reset_index()
    tot = g.groupby(["season", "q"])[["sm", "n", "yds", "games"]].sum()
    main = g.sort_values(["n", "posteam"]).groupby(["season", "q"]).tail(1)
    nx = {(r.season, r.q): r for r in main.itertuples()}
    rows = []
    for (s, q), r in nx.items():
        y = nx.get((s + 1, q))
        if r.n < 40 or y is None or y.n < 30 or y.posteam != r.posteam:
            continue
        past = [(w, tot.loc[(s - b, q)]) for b, w in W.items() if (s - b, q) in tot.index]
        own = sum(w * x.sm for w, x in past) / (sum(w * x.n for w, x in past) + 60)
        ypg = sum(w * x.yds for w, x in past) / (sum(w * x.games for w, x in past) + 4)
        o = g[(g.posteam == r.posteam) & g.season.isin([s - 1, s]) & (g.q != q)]
        t = o.sm.sum() / (o.n.sum() + 200)
        now = tot.loc[(s, q)]
        rows.append((s, q, own, np.log(now.n), ypg, now.n / now.games, t, y.sm / y.n, y.n, y.yds / y.games, y.games))
    return pd.DataFrame(rows, columns=["s", "q", "own", "vol", "ypg_own", "tpg", "t", "pt", "pt_w", "yd", "yd_w"])


def errors(d, outcome, cols):
    """Squared error x weight for each scored pair, weights fit on earlier seasons only."""
    s, y, w = d.s.to_numpy(), d[outcome].to_numpy(), d[outcome + "_w"].to_numpy().astype(float)
    X = np.c_[np.ones(len(d)), d[cols].to_numpy()]
    out = np.full(len(d), np.nan)
    beta = None
    for season in SCORE:  # `season` is the target season; a pair with s = season - 1
        k, b = s + 1 < season, s + 1 == season
        r = np.sqrt(w[k])
        beta = np.linalg.lstsq(X[k] * r[:, None], y[k] * r, rcond=None)[0]
        out[b] = w[b] * (y[b] - X[b] @ beta) ** 2
    return out, beta


def judge(d, outcome="pt", draws=2000, seed=0, shuffles=19):
    e0, _ = errors(d, outcome, BASE[outcome])
    e1, beta = errors(d, outcome, [*BASE[outcome], "t"])
    k = ~np.isnan(e0)
    g = 100 * (1 - e1[k].sum() / e0[k].sum())
    _, i = np.unique(d.q.to_numpy()[k], return_inverse=True)
    E0, E1 = np.bincount(i, e0[k]), np.bincount(i, e1[k])
    M = np.random.default_rng(seed).multinomial(len(E0), np.ones(len(E0)) / len(E0), draws)
    lo, hi = np.quantile(100 * (1 - (M @ E1) / (M @ E0)), [0.05, 0.95])
    rg, beat = np.random.default_rng(seed + 1), 0
    for _ in range(shuffles):
        f = d.assign(t=d.groupby("s").t.transform(lambda x: rg.permutation(x.to_numpy())))
        e, _ = errors(f, outcome, [*BASE[outcome], "t"])
        beat += g > 100 * (1 - e[k].sum() / e0[k].sum())
    by = {int(s) + 1: 100 * (1 - e1[k & (d.s == s)].sum() / e0[k & (d.s == s)].sum()) for s in np.unique(d.s[k])}
    return dict(g=g, lo=lo, hi=hi, beat=int(beat), n=int(k.sum()), weight=float(beta[-1]), by=by)


def passes(r):
    return r["lo"] > 0 and r["beat"] >= 18


def power1251():
    d = pairs1251()
    e0, _ = errors(d, "pt", BASE["pt"])
    k = ~np.isnan(e0)
    resid = e0[k].sum() / d.pt_w.to_numpy()[k].sum()
    print(f"{int(k.sum())} scored pairs, {len(d)} with training")
    for want in (0.0, 0.5, 1.0, 2.0, 4.0):
        got, gains = 0, []
        for rep in range(100):
            rg = np.random.default_rng(1000 + rep)
            f = d.assign(t=d.groupby("s").t.transform(lambda x, rg=rg: rg.permutation(x.to_numpy())))
            z = (f.t - f.t.mean()) / f.t.std()
            f = f.assign(pt=f.pt + np.sqrt(want / 100 * resid) * z)
            r = judge(f, draws=400, seed=rep)
            got += passes(r)
            gains.append(r["g"])
        print(f"planted {want:.1f}% of error: passes {got} of 100; gain found, mean {np.mean(gains):+.2f}%", flush=True)


def run1251():
    d = pairs1251()
    for outcome, lab in (("pt", "DECIDES points a target"), ("yd", "yards a game (second outcome)")):
        r = judge(d, outcome)
        print(f"{lab}: {r['n']} pairs, error removed {r['g']:+.2f}% ({r['lo']:+.2f} to {r['hi']:+.2f}), beats {r['beat']} of 19, last weight on teammates {r['weight']:+.3f}: {'PASSES' if passes(r) else 'does not pass'}")
        print("   by target season: " + ", ".join(f"{s} {v:+.1f}" for s, v in r["by"].items()))


# ---------------------------------------------------------------- I1252
SEASONS2 = (2013, 2014, 2015)  # 2012's snap counts file is empty
CODES = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
LINE = ["DE", "DT", "NT", "DL"]
RUSH = {"sack_player_id": 1.0, "half_sack_1_player_id": 0.5, "half_sack_2_player_id": 0.5, "qb_hit_1_player_id": 1.0, "qb_hit_2_player_id": 1.0}
K_SNAPS, MIN_SNAPS = 350, 170


def frame1252():
    """(top third?, loss when out, weight, loss the game before, weight) per lineman-season."""
    P = plays(SEASONS2, list(RUSH))
    off = P.groupby(["season", "game_id", "posteam", "defteam"]).epa.sum().rename("e").reset_index()
    k = off.groupby(["season", "posteam"]).e
    off["adj"] = -(off.e - (k.transform("sum") - off.e) / (k.transform("size") - 1))  # higher = better defense
    off["wk"] = off.game_id.str[5:7].astype(int)
    made = pd.concat([P[["season", c]].rename(columns={c: "gsis_id"}).assign(h=w) for c, w in RUSH.items()]).dropna()
    made = made.groupby(["season", "gsis_id"]).h.sum().reset_index()
    sn = pd.concat([read("snap_counts", s, ["game_id", "season", "team", "game_type", "pfr_player_id", "position", "defense_snaps", "defense_pct"]) for s in SEASONS2])
    sn = sn[(sn.game_type == "REG") & sn.position.isin(LINE)].assign(team=lambda x: x.team.replace(CODES))
    ids = pd.read_parquet(f"{D}players/players.parquet", columns=["gsis_id", "pfr_id"]).dropna().drop_duplicates("pfr_id")
    g = sn.groupby(["season", "pfr_player_id"]).defense_snaps.sum().rename("snaps").reset_index()
    g = g.merge(ids, left_on="pfr_player_id", right_on="pfr_id", how="left").merge(made, on=["season", "gsis_id"], how="left")
    g = g[g.snaps >= MIN_SNAPS].fillna({"h": 0.0})
    mean = g.groupby("season").h.transform("sum") / g.groupby("season").snaps.transform("sum")
    g["r"] = (g.h + K_SNAPS * mean) / (g.snaps + K_SNAPS)
    g["top"] = g.groupby("season").r.rank(pct=True) > 2 / 3
    top = dict(zip(zip(g.season, g.pfr_player_id, strict=True), g.top, strict=True))
    G = {key: v.sort_values("wk") for key, v in off.groupby(["season", "defteam"])}
    assert set(zip(sn.season, sn.team, strict=True)) <= set(G), "a snap-count team code didn't join"
    rows = []
    for (s, t, q), v in sn.groupby(["season", "team", "pfr_player_id"]):
        if (v.defense_pct >= 0.6).sum() < 4 or (s, q) not in top:
            continue
        o = G[(s, t)]
        sh = o.game_id.map(dict(zip(v.game_id, v.defense_pct, strict=True))).fillna(0).to_numpy()
        pr = pd.Series(sh).shift(1).rolling(3, min_periods=2).mean().to_numpy()
        out = np.zeros(len(sh), bool)
        for i in range(1, len(sh)):
            out[i] = sh[i] == 0 and (out[i - 1] or pr[i] >= 0.6)
        before = np.r_[out[1:] & ~out[:-1], False] & (sh > 0)
        base, e = (sh >= 0.6) & ~before, o.adj.to_numpy()
        row = [s, q, bool(top[(s, q)])]
        for m in (out, before):
            if base.sum() >= 3 and m.any():
                a, b = m.sum(), base.sum()
                row += [e[base].mean() - e[m].mean(), a * b / (a + b)]
            else:
                row += [0.0, 0.0]
        rows.append(row)
    return pd.DataFrame(rows, columns=["s", "q", "top", "out", "out_w", "bef", "bef_w"])


def did(top, out, ow, bef, bw):
    """(top's loss out - the rest's) - (the same the game before)."""

    def mean(v, w, m):
        return (v[m] * w[m]).sum() / w[m].sum()

    return (mean(out, ow, top) - mean(out, ow, ~top)) - (mean(bef, bw, top) - mean(bef, bw, ~top))


def judge1252(d, draws=2000, perms=1000, seed=0):
    cols = [d[c].to_numpy() for c in ("top", "out", "out_w", "bef", "bef_w")]
    est = did(*cols)
    rg = np.random.default_rng(seed)
    _, i = np.unique(d.q.to_numpy(), return_inverse=True)
    groups = [np.flatnonzero(i == j) for j in range(i.max() + 1)]
    boot = []
    for _ in range(draws):
        pick = np.concatenate([groups[j] for j in rg.integers(0, len(groups), len(groups))])
        boot.append(did(*[c[pick] for c in cols]))
    by_season = [np.flatnonzero(d.s.to_numpy() == s) for s in np.unique(d.s)]
    beat = 0
    for _ in range(perms):
        top = cols[0].copy()
        for ix in by_season:
            top[ix] = rg.permutation(top[ix])
        beat += est > did(top, *cols[1:])
    lo, hi = np.nanquantile(boot, [0.05, 0.95])
    return est, lo, hi, beat / perms if perms else np.nan


def passes1252(r):
    return r[1] > 0 and r[3] >= 0.95


def power1252():
    d = frame1252()
    print(f"{len(d)} lineman-seasons, {int((d.out_w > 0).sum())} with a game out ({int(((d.out_w > 0) & d.top).sum())} top third), {int((d.bef_w > 0).sum())} with a game before")
    for want in (0.0, 1.0, 2.0, 4.0, 6.0):
        got, found = 0, []
        for rep in range(100):
            rg = np.random.default_rng(2000 + rep)
            top = d.top.to_numpy().copy()
            for s in np.unique(d.s):
                ix = np.flatnonzero(d.s.to_numpy() == s)
                top[ix] = rg.permutation(top[ix])
            f = d.assign(top=top, out=d.out + want * (top & (d.out_w > 0).to_numpy()))
            r = judge1252(f, draws=300, perms=300, seed=rep)
            got += passes1252(r)
            found.append(r[0])
        print(f"planted {want:.1f} points: passes {got} of 100; found, mean {np.mean(found):+.2f} (spread {np.std(found):.2f})", flush=True)


def run1252():
    d = frame1252()
    r = judge1252(d)
    print(f"DECIDES: top third less the rest, out less the game before: {r[0]:+.2f} points a game ({r[1]:+.2f} to {r[2]:+.2f}), above {100 * r[3]:.0f}% of shuffled labels: {'PASSES' if passes1252(r) else 'does not pass'}")
    for lab, top in (("top third", True), ("the rest", False)):
        x = d[d.top == top]
        o, b = (np.average(x[c][x[c + "_w"] > 0], weights=x[c + "_w"][x[c + "_w"] > 0]) for c in ("out", "bef"))
        print(f"  {lab}: out {o:+.2f} ({int((x.out_w > 0).sum())}), the game before {b:+.2f} ({int((x.bef_w > 0).sum())}), left {o - b:+.2f}")
    for s in SEASONS2:
        x = d[d.s == s]
        print(f"  {s}: {did(*[x[c].to_numpy() for c in ('top', 'out', 'out_w', 'bef', 'bef_w')]):+.2f}")


if __name__ == "__main__":
    {"power1251": power1251, "run1251": run1251, "power1252": power1252, "run1252": run1252}[sys.argv[1]]()
