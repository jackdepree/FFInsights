# ruff: noqa: E501
"""H377a and H378 again from the raw files, in other code (no kit, no saved tables).

    PCF_DATA_DIR=<data> python -X utf8 projects/shifts/h377_h380_rebuild.py"""

import glob
import os

import numpy as np
import polars as pl

c = pl.col
D = os.environ["PCF_DATA_DIR"] + "/raw/nflverse/"
CR = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id"]
STAR = [*CR, "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]


def read(kind: str, year: int, cols: list[str]) -> pl.DataFrame:
    return pl.read_parquet(sorted(glob.glob(f"{D}{kind}/season={year}/*.parquet"))[0], columns=cols)


plays, stars = [], {}
for y in range(2017, 2025):
    b = read("pbp", y, ["game_id", "play_id", "defteam", "play_type", "qb_kneel", "qb_spike", "down", "xpass", "ydstogo", "score_differential", "game_seconds_remaining", "yardline_100", "qb_dropback", *CR])
    b = b.filter(c("play_type").is_in(["run", "pass"]) & (c("qb_kneel") == 0) & (c("qb_spike") == 0) & c("down").is_not_null() & c("xpass").is_not_null())
    p = read("participation", y, ["nflverse_game_id", "play_id", "offense_personnel", "defense_players", "time_to_throw", "was_pressure"])
    b = b.with_columns(c("play_id").cast(pl.Int64)).join(p.rename({"nflverse_game_id": "game_id"}).with_columns(c("play_id").cast(pl.Int64)), on=["game_id", "play_id"])
    plays.append(b.filter(c("defense_players").str.len_chars() > 0).with_columns(season=pl.lit(y)))
    ro = read("rosters", y, ["gsis_id", "depth_chart_position"]).drop_nulls("gsis_id").sort("gsis_id").unique("gsis_id", keep="first", maintain_order=True)
    group = {g: ("interior" if d in ("DT", "NT") else "edge") for g, d in ro.iter_rows() if d in ("DT", "NT", "DE", "OLB", "EDGE")}
    old = read("pbp", y - 1, STAR)
    n: dict = {}
    for row in old.iter_rows():
        for p_ in row:
            if p_:
                n[p_] = n.get(p_, 0) + 1
    for side in ("edge", "interior"):
        men = sorted((m for m, g in group.items() if g == side), key=lambda m: (-n.get(m, 0), m))
        for i, m in enumerate(men):
            stars[y, m] = (side, int(i < 40))
d = pl.concat(plays, how="vertical_relaxed").sort("season", "game_id", "defteam", "play_id")
db = d["qb_dropback"].to_numpy() == 1
press = d["was_pressure"].cast(pl.Float64).fill_null(0).to_numpy()
ttt = d["time_to_throw"].cast(pl.Float64).to_numpy()
quick, late = press * (ttt <= 2.5), press * (ttt >= 3.5)
z = quick / quick[db].mean() - late / late[db].mean()
x = d["xpass"].to_numpy().astype(float)
down, togo = d["down"].to_numpy(), np.minimum(d["ydstogo"].to_numpy(), 20)
pers = d["offense_personnel"].fill_null("")
H = np.column_stack([x, x**2, down == 2, down == 3, down == 4, togo, (down == 3) & (togo >= 6), d["score_differential"].fill_null(0).to_numpy() / 10, d["game_seconds_remaining"].fill_null(0).to_numpy() / 900, d["yardline_100"].to_numpy() / 50]
                    + [pers.str.contains(k).to_numpy() for k in ("1 RB, 1 TE", "1 RB, 2 TE", "2 RB", "1 RB, 0 TE")]).astype(float)  # fmt: skip
on = [set(v.split(";")) for v in d["defense_players"].to_list()]
front, got = [], []
for season, here, who in zip(d["season"].to_list(), on, d.select(CR).iter_rows(), strict=True):
    f = {m for m in here if (season, m) in stars}
    front.append(f)
    got.append(f & set(who))
games = d.select("season", "game_id", "defteam").with_row_index("i").group_by("season", "game_id", "defteam", maintain_order=True).agg(a=c("i").min(), n=pl.len())

X = {"z": [], "o": []}
Y = {"z": [], "o": []}
G, gid = [], {}
for season, game, _, a, n_ in games.iter_rows():
    for m in sorted(set().union(*on[a : a + n_])):
        if (season, m) not in stars:
            continue
        off = np.array([m not in on[i] for i in range(a, a + n_)], float)
        played = np.flatnonzero(off == 0)
        lo, hi = played[0], played[-1] + 1
        off = off[lo:hi]
        if not 0.10 <= off.mean() <= 0.60:
            continue
        use = db[a + lo : a + hi]
        if use.sum() < 2:
            continue
        ix = a + lo + np.flatnonzero(use)
        side, star = stars[season, m]
        t = off[use]
        cols = np.column_stack([t * star, t * (side == "edge"), t * (side == "interior"), H[ix]])
        other = np.array([len(got[i] - {m}) / max(len(front[i] - {m}), 1) for i in ix])
        for key, y_ in (("z", z[ix]), ("o", other)):
            X[key].append(cols - cols.mean(0))
            Y[key].append(y_ - y_.mean())
        G.append(np.full(len(ix), gid.setdefault(game, len(gid))))
g = np.concatenate(G)
for key, name in (("z", "H377a quick's share change less late's"), ("o", "H378 others' sacks and hits a man")):
    A, v = np.vstack(X[key]), np.concatenate(Y[key])
    inv = np.linalg.pinv(A.T @ A)
    b = inv @ (A.T @ v)
    u = (A * (v - A @ b)[:, None]) @ inv[:, 0]
    se = np.sqrt((np.bincount(g, u) ** 2).sum())
    print(f"{name}: {b[0]:+.5f} ({b[0] - 1.645 * se:+.5f} to {b[0] + 1.645 * se:+.5f}; error by game only), {len(v):,} rows")
