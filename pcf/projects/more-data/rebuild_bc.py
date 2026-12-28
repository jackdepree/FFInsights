# ruff: noqa: E501, E731, B007, B023, B026, B905, SIM905  (exploration scripts)
"""Second rebuild of parts B and C's deciding numbers, in pandas from the raw files. Shares no code.

Deciding numbers: whether each planted check reaches 60% (B: the filled-pressure forecast; C: both
college claims), plus the headline measurements. Run from pcf/ with PCF_DATA_DIR set.
"""

import glob
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

DATA = os.environ["PCF_DATA_DIR"]
RAW = DATA + "/raw/nflverse"
rng = np.random.default_rng(77)
OUT = {}


def first(path):
    return glob.glob(path, recursive=True)[0]


# ------------------------------------------------------------------ B: filled pressure
FEATS = ["qb_hit", "qb_scramble", "air_yards", "down", "ydstogo", "yardline_100", "qtr",
         "half_seconds_remaining", "score_differential", "shotgun", "no_huddle"]  # fmt: skip


def plays(season):
    cols = [
        *FEATS,
        "sack",
        "qb_dropback",
        "season_type",
        "season",
        "week",
        "game_id",
        "play_id",
        "defteam",
        "passer_player_id",
        "rusher_player_id",
    ]
    d = pd.read_parquet(first(f"{RAW}/pbp/season={season}/*.parquet"), columns=cols)
    d = d[(d.qb_dropback == 1) & (d.season_type == "REG")]
    f = pd.read_parquet(
        first(f"{RAW}/participation/season={season}/*.parquet"),
        columns=["nflverse_game_id", "play_id", "was_pressure"],
    )
    d = d.merge(
        f.rename(columns={"nflverse_game_id": "game_id"}), on=["game_id", "play_id"], how="left"
    )
    d["truth"] = np.where(
        d.sack == 1, 1.0, pd.to_numeric(d.was_pressure.astype("float"), errors="coerce")
    )
    d["qb"] = d.passer_player_id.fillna(d.rusher_player_id)
    return d[d.truth.notna()]


def fit(train):
    t = train[train.sack == 0]
    m = HistGradientBoostingClassifier(
        max_iter=200,
        learning_rate=0.05,
        max_leaf_nodes=15,
        min_samples_leaf=200,
        early_stopping=False,
        random_state=0,
    )
    return m.fit(t[FEATS].to_numpy(float), t.truth)


def filled(m, d):
    return d.assign(
        fill=np.where(d.sack == 1, 1.0, m.predict_proba(d[FEATS].to_numpy(float))[:, 1])
    )


def part_b():
    late = {s: plays(s) for s in range(2020, 2025)}
    main = fit(pd.concat(late.values()))
    early = pd.concat([filled(main, plays(s)) for s in range(2016, 2020)])
    cross = pd.concat(
        [filled(fit(pd.concat([v for k, v in late.items() if k != s])), late[s]) for s in late]
    )
    d = pd.concat([early, cross])
    no_sack = early[early.sack == 0]
    res = {"auc": float(roc_auc_score(no_sack.truth, no_sack.fill)), "plays": len(no_sack)}
    for group, unit in (("qb", "qb"), ("rush", "defteam")):
        g = (
            d.dropna(subset=[unit])
            .groupby([unit, "season", "week"])
            .agg(
                t=("truth", "sum"),
                f=("fill", "sum"),
                h=("qb_hit", "sum"),
                k=("sack", "sum"),
                n=("truth", "size"),
            )
            .reset_index()
            .rename(columns={unit: "unit"})
        )
        # A: a season beside the next one
        y = g.groupby(["unit", "season"])[["t", "f", "h", "k", "n"]].sum().reset_index()
        if group == "qb":
            y = y[y.n >= 150]
        y = y.assign(**{c: y[c] / y.n for c in "tfhk"})
        a = y.merge(
            y[["unit", "season", "t"]].assign(season=y.season - 1).rename(columns={"t": "y"}),
            on=["unit", "season"],
        )
        a = a.assign(block=a.season, fit=a.season >= 2020, score=a.season <= 2018)
        # B: a game beside the trailing 8
        w = g[g.n >= 15].sort_values(["unit", "season", "week"]).reset_index(drop=True)
        by = [w.unit, w.season >= 2020]
        roll = {
            c: w[c].groupby(by).transform(lambda x: x.shift(1).rolling(8, min_periods=4).sum())
            for c in "fhkn"
        }
        b = w.assign(
            y=w.t / w.n, f=roll["f"] / roll["n"], h=roll["h"] / roll["n"], k=roll["k"] / roll["n"]
        ).dropna(subset=["f"])
        b = b.assign(block=b.season * 100 + b.week, fit=b.season >= 2020, score=b.season <= 2019)
        for test, t in (("A", a), ("B", b)):
            t = t.copy()
            cols = ["h", "k", "f", "y"]
            t[cols] = t[cols] - t.groupby("block")[cols].transform("mean")
            tr, te = t[t.fit], t[t.score]
            res[f"{test}:{group}"] = {
                "n": len(te),
                "found_0.3": power(tr, te, 0.003),
                "found_1": power(tr, te, 0.01),
            }
    return res


def power(tr, te, share, sims=100):
    xb, xa = tr[["h", "k"]].to_numpy(), tr[["h", "k", "f"]].to_numpy()
    vb, va = te[["h", "k"]].to_numpy(), te[["h", "k", "f"]].to_numpy()
    on = np.linalg.lstsq(xb, xa[:, 2], rcond=None)[0]
    w = np.linalg.lstsq(xb, tr.y.to_numpy(), rcond=None)[0]
    rf, r = tr.y.to_numpy() - xb @ w, te.y.to_numpy() - vb @ w
    zf, z = xa[:, 2] - xb @ on, va[:, 2] - vb @ on
    size = np.sqrt(share / (1 - share) * np.mean(r**2) / np.mean(z**2))
    ids, inv = np.unique(te.unit.to_numpy().astype(str), return_inverse=True)
    W = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=400)
    hit = 0
    for _ in range(sims):
        yf = xb @ w + size * zf + rng.permutation(rf)
        yv = vb @ w + size * z + rng.permutation(r)
        e0 = (yv - vb @ np.linalg.lstsq(xb, yf, rcond=None)[0]) ** 2
        e1 = (yv - va @ np.linalg.lstsq(xa, yf, rcond=None)[0]) ** 2
        g = 1 - (W @ np.bincount(inv, e1)) / (W @ np.bincount(inv, e0))
        hit += np.quantile(g, 0.05) > 0
    return hit / sims


# ------------------------------------------------------------------ C: rookies (I1592)
def key(s):
    s = re.sub(r"[^a-z ]", " ", str(s).lower().replace("'", "").replace(".", ""))
    return " ".join(w for w in s.split() if w not in {"jr", "sr", "ii", "iii", "iv", "v"})


def college_school(s):
    s = str(s).lower().replace("&", "and").replace(".", "").replace("-", " ")
    s = re.sub(r"\bst$", "state", s)
    s = re.sub(r" col$", " college", s)
    return " ".join(re.sub(r"[^a-z ]", "", s.replace("(fl)", "")).split()).replace(
        "miami fl", "miami"
    )


def college_seasons():
    want = {("passing", "ATT"): "att", ("passing", "YDS"): "pyd", ("passing", "TD"): "ptd", ("passing", "INT"): "pint",
            ("rushing", "CAR"): "car", ("receiving", "REC"): "rec", ("receiving", "YDS"): "recyd", ("defensive", "TOT"): "tot",
            ("defensive", "TFL"): "tfl", ("defensive", "SACKS"): "sk", ("defensive", "PD"): "pd", ("interceptions", "INT"): "intc"}  # fmt: skip
    frames = []
    for f in glob.glob("data/raw/cfbd/player_*.json"):
        frames.append(pd.DataFrame(json.loads(Path(f).read_text(encoding="utf-8"))))
    d = pd.concat(frames, ignore_index=True)
    d["k"] = [want.get(x) for x in zip(d.category, d.statType)]
    d = d[d.k.notna() & (d.playerId.astype(int) > 0)]
    d = (
        d.assign(v=d.stat.astype(float))
        .pivot_table(
            index=["season", "playerId", "player", "team"],
            columns="k",
            values="v",
            aggregate_function="sum",
        )
        .fillna(0)
        .reset_index()
        if False
        else d.assign(v=d.stat.astype(float))
    )
    d = d.pivot_table(
        index=["season", "playerId", "player", "team"],
        columns="k",
        values="v",
        aggfunc="sum",
        fill_value=0,
    ).reset_index()
    total = d.groupby(["season", "team"])[
        ["car", "rec", "recyd", "tot", "tfl", "sk", "pd", "intc"]
    ].transform("sum")
    for name, num in (("carry_share", "car"), ("catch_share", "rec"), ("rec_yard_share", "recyd"), ("tfl_share", "tfl"),
                      ("sack_share", "sk"), ("pd_share", "pd"), ("int_share", "intc")):  # fmt: skip
        d[name] = d[num] / total[num].where(total[num] > 0)
    d["pass_yards_att"] = d.pyd / d.att.where(d.att > 0)
    d["td_int"] = (d.ptd - d.pint) / d.att.where(d.att > 0)
    d["yards_catch"] = d.recyd / d.rec.where(d.rec > 0)
    d["nm"], d["sch"] = d.player.map(key), d.team.map(college_school)
    return d


INDEX = {"QB": ["pass_yards_att", "td_int"], "RB": ["carry_share", "catch_share"], "WR": ["rec_yard_share", "yards_catch"],
         "TE": ["rec_yard_share", "yards_catch"], "DL": ["tfl_share", "sack_share"], "LB": ["tfl_share", "sack_share"],
         "DB": ["pd_share", "int_share"]}  # fmt: skip


def part_c():
    p = pd.read_parquet(first(f"{RAW}/draft_picks/**/*.parquet"))
    p = p[p.season.between(2016, 2024) & p.category.isin(list(INDEX))].reset_index(drop=True)
    col = college_seasons()
    feats = sorted({f for v in INDEX.values() for f in v})
    rows = []
    look = {k: v for k, v in col.groupby(["season", "nm"])}
    for r in p.itertuples():
        c = look.get((r.season - 1, key(r.pfr_player_name)))
        row = {}
        if c is not None:
            same = c[c.sch == college_school(r.college)]
            pick = same if len(same) else (c if c.playerId.nunique() == 1 else c.iloc[0:0])
            if len(pick):
                row = pick.sort_values("playerId").iloc[0][feats].to_dict()
                row["found"] = True
        rows.append(row)
    p = pd.concat([p, pd.DataFrame(rows)], axis=1)
    for f in feats:
        g = p.groupby(["season", "category"])[f]
        p[f"z_{f}"] = (p[f] - g.transform("mean")) / g.transform("std")
    p["index"] = 0.0
    for grp, fs in INDEX.items():
        m = p.category == grp
        p.loc[m, "index"] = p.loc[m, [f"z_{f}" for f in fs]].mean(axis=1)
    p["index"] = p["index"].fillna(0.0)
    voe = pd.read_parquet(f"{DATA}/outputs/voe/5d26b18289d74b24b9430fca2c84cdad/history.parquet")
    voe = (
        voe[voe.shipped]
        .assign(v=lambda x: x.points * x.chances)
        .groupby(["gsis_id", "season"])
        .v.sum()
        .rename("voe")
    )
    war = pd.read_parquet(f"{DATA}/outputs/war/2793e2786d7645f1a76142f18ca3629c/history.parquet")
    war = war.groupby(["gsis_id", "season"]).season_points.sum().rename("war")
    p = p.join(voe, on=["gsis_id", "season"]).join(war, on=["gsis_id", "season"])
    p[["voe", "war"]] = p[["voe", "war"]].fillna(0.0)
    res = {"rookies": len(p), "matched": float(p["found"].fillna(False).mean())}
    for target, start in (("voe", 2016), ("war", 2017)):
        d = p[p.season >= start].reset_index(drop=True)
        lp = np.log(d.pick.to_numpy(float))
        X = [lp, d.pick.to_numpy() / 100]
        for grp in INDEX:
            m = (d.category == grp).to_numpy(float)
            X += [m, m * lp]
        X = np.column_stack(X)
        res[target] = rookie_power(
            X, d["index"].to_numpy(), d[target].to_numpy(), d.season.to_numpy(), start
        )
    return res


def rookie_power(X, idx, y, season, start, sims=200):
    def off(v):
        return v - X @ np.linalg.lstsq(X, v, rcond=None)[0]

    z, r = off(idx), off(y)
    full = np.column_stack([X, idx])
    test = season >= start + 2
    W = rng.multinomial(test.sum(), np.full(test.sum(), 1 / test.sum()), size=400)
    out = {"tested": int(test.sum())}
    for share in (0.002, 0.01, 0.03):
        g = np.sqrt(share / (1 - share) * np.mean(r**2) / np.mean(z**2))
        hit = 0
        for _ in range(sims):
            fake = (y - r) + g * z + rng.permutation(r)
            err = []
            for M in (X, full):
                e = np.zeros(len(fake))
                for year in range(start + 2, 2025):
                    tr, te = season < year, season == year
                    e[te] = (
                        fake[te] - M[te] @ np.linalg.lstsq(M[tr], fake[tr], rcond=None)[0]
                    ) ** 2
                err.append(e[test])
            hit += np.quantile(1 - (W @ err[1]) / (W @ err[0]), 0.05) > 0
        out[f"found_{share * 100:g}"] = hit / sims
    return out


# ------------------------------------------------------------------ C: movers (I1591), the headline links
def movers_links():
    """Receiving-yard share and tackle share: the movers' and stayers' year-to-year links, both leagues."""
    col = college_seasons()
    conf = {}
    for f in glob.glob("data/raw/cfbd/team_*.json"):
        for r in json.loads(Path(f).read_text(encoding="utf-8")):
            conf[(r["season"], r["team"])] = r["conference"]
    pos = {}
    for f in glob.glob("data/raw/cfbd/player_*.json"):
        for r in json.loads(Path(f).read_text(encoding="utf-8")):
            pos[(r["season"], str(r["playerId"]))] = r["position"]
    groups = {"FB": "RB", "DE": "DL", "DT": "DL", "NT": "DL", "EDGE": "DL", "ILB": "LB", "OLB": "LB", "MLB": "LB",
              "CB": "DB", "S": "DB", "SAF": "DB", "FS": "DB", "SS": "DB"}  # fmt: skip
    col["group"] = [
        groups.get(pos.get(k), pos.get(k)) for k in zip(col.season, col.playerId.astype(str))
    ]
    col.loc[~col.group.isin(["QB", "RB", "WR", "TE", "DL", "LB", "DB"]), "group"] = "other"
    col["power"] = [
        conf.get(k) in {"ACC", "Big 12", "Big Ten", "Pac-12", "SEC"} or k[1] == "Notre Dame"
        for k in zip(col.season, col.team)
    ]
    col["fbs"] = [k in conf for k in zip(col.season, col.team)]
    cols = [
        "player_id",
        "position_group",
        "season",
        "week",
        "season_type",
        "team",
        "receptions",
        "receiving_yards",
        "def_tackles_solo",
        "def_tackles_with_assist",
    ]
    n = pd.concat(
        [
            pd.read_parquet(first(f"{RAW}/player_stats/season={y}/*.parquet"), columns=cols)
            for y in range(2010, 2025)
        ]
    )
    n = n[n.season_type == "REG"].fillna(
        {"def_tackles_solo": 0, "def_tackles_with_assist": 0, "receiving_yards": 0, "receptions": 0}
    )
    n = n.assign(tot=n.def_tackles_solo + n.def_tackles_with_assist)
    n = (
        n.groupby(["player_id", "season", "team"])
        .agg(
            rec=("receptions", "sum"),
            recyd=("receiving_yards", "sum"),
            tot=("tot", "sum"),
            group=("position_group", "first"),
            games=("week", "nunique"),
        )
        .reset_index()
    )
    total = n.groupby(["season", "team"])[["recyd", "tot"]].transform("sum")
    n["rec_yard_share"], n["tackle_share"] = n.recyd / total.recyd, n.tot / total.tot
    n = n.sort_values("games", ascending=False, kind="stable").drop_duplicates(
        ["player_id", "season"]
    )
    n = n.rename(columns={"player_id": "playerId"}).assign(power=True, fbs=True)
    ctot = col.groupby(["season", "team"])[["recyd", "tot"]].transform("sum")
    col["tackle_share"] = col.tot / ctot.tot.where(ctot.tot > 0)
    res = {}
    for league, d in (("college", col), ("nfl", n)):
        for stat, need, least in (("rec_yard_share", "rec", 20), ("tackle_share", "tot", 20)):
            q = d[(d[need] >= least) & d[stat].notna() & d.fbs & d.group.notna()]
            g = q.groupby(["season", "group", "power"])[stat]
            q = q.assign(
                z=(q[stat] - g.transform("mean")) / g.transform("std"), size=g.transform("size")
            )
            q = q[(q["size"] >= 3) & np.isfinite(q.z)][["playerId", "season", "team", "z"]]
            j = q.merge(
                q.assign(season=q.season - 1), on=["playerId", "season"], suffixes=("", "_n")
            )
            m = j.team != j.team_n
            res[f"{league}:{stat}"] = {
                "movers": int(m.sum()),
                "movers_link": float(np.corrcoef(j.z[m], j.z_n[m])[0, 1]),
                "stayers_link": float(np.corrcoef(j.z[~m], j.z_n[~m])[0, 1]),
            }
    return res


if __name__ == "__main__":
    for name, fn in (("B", part_b), ("C_rookies", part_c), ("C_movers", movers_links)):
        OUT[name] = fn()
        print(name, json.dumps(OUT[name]), flush=True)
    Path(__file__).parent.joinpath("explore/rebuild_bc.json").write_text(json.dumps(OUT, indent=1))
