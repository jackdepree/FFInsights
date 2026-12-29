"""The deciding numbers again, from the parquet files, without common.py or build.py."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(os.environ["PCF_DATA_DIR"]) / "tables" / "play"
HERE = Path(__file__).parent
KEY = ["game_id", "play_id"]


def read(table, cols, first=2016):
    out = pd.concat(
        pd.read_parquet(D / table / f"season={y}" / "data.parquet", columns=cols)
        for y in range(first, 2025)
    )
    return out.astype({"play_id": "int64"})


p = read("pbp", KEY + [
    "season", "season_type", "posteam", "defteam", "play_type", "down", "ydstogo", "yardline_100",
    "goal_to_go", "qtr", "game_seconds_remaining", "half_seconds_remaining", "score_differential",
    "fixed_drive", "yards_gained", "air_yards", "qb_dropback", "rush_attempt", "pass_attempt",
    "sack", "complete_pass", "interception", "fumble", "fumble_lost", "aborted_play",
    "fumbled_1_team", "fumbled_1_player_id", "passer_player_id", "rusher_player_id",
    "receiver_player_id", "penalty", "touchdown", "epa", "pass_oe",
])  # fmt: skip
p = p[p.season_type == "REG"]
p = p.merge(read("ftn", KEY + ["is_interception_worthy", "n_pass_rushers"], 2022), how="left")
p = p.merge(read("participation", KEY + ["number_of_pass_rushers"]), how="left")
p = p.sort_values(KEY).reset_index(drop=True)


def ols(y, x, t, game):
    """Gap on t with x held, and its by-game standard error."""
    ok = np.isfinite(y) & np.isfinite(x).all(1)
    z = np.column_stack([t[ok], x[ok]]).astype(float)
    inv = np.linalg.pinv(z.T @ z)
    beta = inv @ z.T @ y[ok]
    scores = pd.DataFrame(z * (y[ok] - z @ beta)[:, None]).groupby(game[ok]).sum().to_numpy()
    g = len(scores)
    cov = inv @ (scores.T @ scores) @ inv * g / (g - 1)
    return float(beta[0]), float(np.sqrt(cov[0, 0]))


def dummies(frame):
    return pd.get_dummies(frame.astype("category"), drop_first=True).to_numpy(float)


# ---------- play readings, adjusted ----------
off = p.play_type.isin(["run", "pass"])
drop = off & (p.qb_dropback == 1)
sit = dummies(pd.DataFrame(dict(
    a=p.down.fillna(0), b=np.searchsorted([1, 2, 3, 6, 9, 10], p.ydstogo.fillna(0)),
    c=np.searchsorted([3, 10, 20, 35, 50, 65, 80, 90], p.yardline_100.fillna(0)),
    d=np.searchsorted([-15, -9, -4, -1, 0, 3, 8, 14], p.score_differential.fillna(0)),
    e=p.qtr * 10 + (p.half_seconds_remaining <= 120), f=p.season)))  # fmt: skip
sit = np.column_stack([np.ones(len(p)), sit]).astype("float32")


def adjusted(y, rows, key, situation=True):
    y = np.asarray(y, float)
    ok = np.asarray(rows) & np.isfinite(y)
    r = np.full(len(p), np.nan)
    if situation:
        a = sit[ok].astype(float)
        r[ok] = y[ok] - a @ np.linalg.lstsq(a.T @ a, a.T @ y[ok], rcond=1e-10)[0]
    else:
        r[ok] = y[ok]
    s = pd.Series(r)
    year = s.groupby([p.season, p[key]])
    game = s.groupby([p.season, p[key], p.game_id])
    n = year.transform("count") - game.transform("count")
    return s - (year.transform("sum") - game.transform("sum")) / n.where(n >= 20)


p["D"] = adjusted(p.air_yards, drop, "passer_player_id")
p["C"] = adjusted(p.pass_oe, off, "posteam", situation=False)
p["Rf"] = adjusted(p.n_pass_rushers.astype(float).replace(0, np.nan), drop, "defteam")
p["Rp"] = adjusted(p.number_of_pass_rushers.astype(float).replace(0, np.nan), drop, "defteam")

# ---------- test 1 ----------
mine = p.fumbled_1_team == p.posteam
fum = p[(p.fumble == 1) & mine & p.play_type.isin(["run", "pass", "qb_kneel", "qb_spike"])].copy()
fum["kind"] = None
for name, col in [
    ("run", "rush_attempt"),
    ("catch", "complete_pass"),
    ("sack", "sack"),
    ("snap", "aborted_play"),
]:
    fum.loc[fum[col] == 1, "kind"] = name  # later rows win: snap over sack over catch over run
fum = fum[fum.kind.notna()]
worthy = (p.play_type == "pass") & (p.is_interception_worthy == True) & p.passer_player_id.notna()  # noqa: E712
picks = p[worthy & (p.season >= 2022)].copy()


def window(ev, by_passer, later=True):
    plays = p[off][["game_id", "posteam", "fixed_drive", "play_id", "qb_dropback",
                    "passer_player_id", "D", "C", "Rf", "Rp"]]  # fmt: skip
    e = ev[["game_id", "posteam", "fixed_drive", "passer_player_id"]].reset_index(drop=True)
    e["ev"] = e.index
    m = e.merge(plays, on=["game_id", "posteam"], suffixes=("_e", ""))
    m = m[m.fixed_drive > m.fixed_drive_e] if later else m[m.fixed_drive < m.fixed_drive_e]
    m = m.sort_values(["ev", "play_id"], ascending=[True, later])
    drops = m[m.qb_dropback == 1]
    if by_passer:
        drops = drops[drops.passer_player_id == drops.passer_player_id_e]
    drops, calls = drops.groupby("ev").head(10), m.groupby("ev").head(20)
    out = drops.groupby("ev")[["D", "Rf", "Rp"]].mean().reindex(e.ev)
    out["C"] = calls.groupby("ev").C.mean()
    return out.reindex(e.ev)


def held(ev, fumble):
    cols = [np.ones(len(ev)), ev.down == 2, ev.down == 3, ev.down == 4, ev.ydstogo, ev.yardline_100,
            ev.score_differential, ev.game_seconds_remaining]  # fmt: skip
    cols += [ev.season == s for s in sorted(ev.season.unique())[1:]]
    if fumble:
        cols += [ev.kind == k for k in ("run", "sack", "snap")]
    else:
        a = ev.air_yards.astype(float)
        cols += [a.fillna(a.median()), a.isna()]
    return np.column_stack([np.asarray(c, float) for c in cols])


res = {}
for label, ev, lab, fumble in [
    ("int", picks, "interception", False),
    ("fumble", fum, "fumble_lost", True),
]:
    x, t, game = held(ev, fumble), ev[lab].to_numpy(float), ev.game_id.to_numpy()
    for later in (True, False):
        w = window(ev, not fumble, later)
        for n, col in [("D", "D"), ("C", "C"), ("R", "Rp" if fumble else "Rf")]:
            if label == "int" and n == "D":  # never opened
                continue
            b, se = ols(w[col].to_numpy(), x, t, game)
            res[f"{label} {n} {'after' if later else 'before'}"] = [round(b, 3), round(se, 3)]

# ---------- test 2 ----------
q = p[p.play_type.notna() & p.posteam.notna()]
before = q.groupby(["game_id", "fixed_drive", "posteam"])[["penalty", "play_type"]].shift()
g = p[off & (p.aborted_play != 1) & p.down.isin([1, 2]) & p.yardline_100.isin([1, 2])]
g = g.join(before.add_prefix("prev_"))
g = g[(g.prev_penalty == 0) & g.prev_play_type.isin(["run", "pass"])]
at1 = (g.yardline_100 == 1).to_numpy(float)
base = np.column_stack(
    [np.ones(len(g)), g.down == 2, g.score_differential, g.game_seconds_remaining]
    + [g.season == s for s in range(2017, 2025)]
).astype(float)
gm = g.game_id.to_numpy()
td = ((g.touchdown == 1) & (g.epa > 0)).to_numpy(float) * 100
is_pass = (g.qb_dropback == 1).to_numpy(float) * 100
for n, y in [("line call", is_pass), ("line touchdown", td)]:
    res[n] = [round(v, 3) for v in ols(y, base, at1, gm)]
for spot in (1, 2):
    k = (g.yardline_100 == spot).to_numpy()
    run = 1 - is_pass[k] / 100
    res[f"line runpass{spot}"] = [round(v, 3) for v in ols(td[k], base[k], run, gm[k])]

# ---------- test 3: counts and the dose ----------
c = p[off & p.down.isin([3, 4]) & p.ydstogo.between(1, 3) & (p.qtr <= 3) & (p.goal_to_go == 0)
      & (p.interception != 1) & (p.fumble_lost != 1)]  # fmt: skip
short = c.ydstogo - c.yards_gained
res["inches made, one short"] = [int((short == 0).sum()), int((short == 1).sum())]
c = c[short.isin([0, 1])].assign(made=lambda f: (f.ydstogo == f.yards_gained).astype(float))
unit = c.groupby(["season", "defteam", "game_id"]).agg(
    n=("made", "size"), made=("made", "sum"), field=("yardline_100", "mean"), togo=("ydstogo", "mean"))  # fmt: skip  # noqa: E501
faced = p[off & (p.qtr <= 3)].groupby(["season", "defteam", "game_id"]).size().reindex(unit.index)
u = unit.reset_index()
x = np.column_stack([np.ones(len(u)), dummies(u[["n", "season"]]), u.field, u.togo])
res["inches extra plays per made"] = [
    round(v, 3) for v in ols(faced.to_numpy(float), x, u.made.to_numpy(), u.game_id.to_numpy())
]

# ---------- I1710 ----------
touch = p[off & (p.aborted_play != 1)].copy()
touch["who"] = touch.rusher_player_id.where(touch.rush_attempt == 1).fillna(
    touch.receiver_player_id.where(touch.pass_attempt == 1))  # fmt: skip
touch = touch[touch.who.notna()]
f = fum[fum.kind.isin(["run", "catch"]) & fum.fumbled_1_player_id.notna()].reset_index(drop=True)
team = touch.groupby(["posteam", "game_id"]).size()
own = touch.groupby(["season", "posteam", "who", "game_id"]).size()
y = np.full(len(f), np.nan)
usual = np.zeros(len(f))
later_games = {k: v for k, v in touch.groupby(["game_id", "posteam"])}
for i, e in enumerate(f.itertuples()):
    try:
        m = own.loc[(e.season, e.posteam, e.fumbled_1_player_id)].drop(e.game_id, errors="ignore")
    except KeyError:
        continue
    if not len(m):
        continue
    usual[i] = 100 * m.sum() / team.loc[e.posteam].reindex(m.index).sum()
    w = later_games[(e.game_id, e.posteam)]
    w = w[w.fixed_drive > e.fixed_drive]
    if len(w) >= 3:
        y[i] = 100 * (w.who == e.fumbled_1_player_id).mean() - usual[i]
x = np.column_stack([held(f.assign(air_yards=0.0), True), usual])
res["coach later"] = [
    round(v, 3) for v in ols(y, x, f.fumble_lost.to_numpy(float), f.game_id.to_numpy())
]

(HERE / "rebuild.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res))
