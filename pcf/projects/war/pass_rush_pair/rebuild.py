"""The deciding numbers a second way, sharing no code with core.py: pass snaps from participation's own
player lists (not the on_field table), numpy for the rest. Development seasons from raw files; 2025 from
the table the one read saved (the raw 2025 files are not opened again).
`python .../rebuild.py > .../rebuild.txt`"""

from __future__ import annotations

import os
from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl

D = Path(os.environ["PCF_DATA_DIR"])
FIRST = 2017


def season_from_raw(y: int) -> dict:
    """gsis_id -> [snaps, hit-or-sack plays, pfr pressures or None, {team: snaps}]."""
    pbp = pl.read_parquet(D / f"raw/nflverse/pbp/season={y}")
    pbp = pbp.filter(
        (pl.col("season_type") == "REG") & (pl.col("qb_dropback") == 1) & (pl.col("qb_kneel") == 0)
        & (pl.col("qb_spike") == 0) & (pl.col("two_point_attempt").fill_null(0) == 0)
    )  # fmt: skip
    par = pl.read_parquet(D / f"raw/nflverse/participation/season={y}", columns=["nflverse_game_id", "play_id", "defense_players"])
    lists = {(g, int(p)): s for g, p, s in par.iter_rows() if s}
    out: dict = defaultdict(lambda: [0, 0, None, defaultdict(int)])
    cols = ["game_id", "play_id", "defteam", "sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id"]
    for g, p, team, *credit in pbp.select(cols).iter_rows():
        for man in filter(None, lists.get((g, int(p)), "").split(";")):
            rec = out[man]
            rec[0] += 1
            rec[1] += man in credit
            rec[3][team] += 1
    if y >= 2018:
        ids = dict(pl.read_parquet(D / "raw/nflverse/players/players.parquet", columns=["pfr_id", "gsis_id"]).drop_nulls().iter_rows())
        w = pl.read_parquet(D / f"raw/nflverse/pfr_week_def/season={y}").filter(pl.col("game_type") == "REG")
        total: dict = defaultdict(int)
        for pid, n in w.select("pfr_player_id", "def_pressures").iter_rows():
            if pid in ids and n is not None:
                total[ids[pid]] += n
        have = set(ids.values())
        for man, rec in out.items():
            if man in have:
                rec[2] = total.get(man, 0)
    return out


def saved_2025() -> dict:
    x = pl.read_parquet(D / "interim/pass_rush_pair/man_game_2025.parquet").filter(pl.col("season") == 2025)
    out: dict = defaultdict(lambda: [0, 0, 0, defaultdict(int)])
    for man, team, snaps, hs, pfr in x.select("gsis_id", "team", "snaps", "hs", "pfr").iter_rows():
        rec = out[man]
        rec[0] += snaps
        rec[1] += hs
        rec[2] = None if pfr is None or rec[2] is None else rec[2] + pfr
        rec[3][team] += snaps
    return out


def zed(values: np.ndarray, keys: list) -> np.ndarray:
    out = np.full(len(values), np.nan)
    for k in set(keys):
        ix = np.array([i for i, kk in enumerate(keys) if kk == k])
        v = values[ix]
        out[ix] = (v - np.nanmean(v)) / np.nanstd(v, ddof=1)
    return out


def main() -> None:
    seasons = {y: season_from_raw(y) for y in range(FIRST, 2025)}
    seasons[2025] = saved_2025()
    # the groups and the bar are taken from core's tables' definitions only through RULES.md
    men = pl.read_parquet(D / "interim/pass_rush_pair/men_2025.parquet", columns=["gsis_id", "season", "grp"])
    grp = {(g, s): k for g, s, k in men.iter_rows()}
    voe = pl.read_parquet(D / "outputs/voe/dbad2fdd4a5d4363808b90ba7ce8955f/history.parquet").filter(pl.col("job") == "rush")
    voe = {(g, s): v for g, s, v in voe.select("gsis_id", "season", "value").iter_rows()}
    war = pl.read_parquet(D / "outputs/war/2793e2786d7645f1a76142f18ca3629c/history.parquet").filter((pl.col("side") == "d") & (pl.col("plays") > 0))
    war = {(g, s): f / n for g, s, f, n in war.select("gsis_id", "season", "forward_points", "plays").iter_rows()}

    rows = []  # S, man, group, zv, zw, y_hs, y_pfr, mover
    for s in range(FIRST, 2025):
        rated = [m for m, r in seasons[s].items() if r[0] >= 150 and (m, s) in grp and (m, s) in voe and (m, s) in war]
        keys = [grp[m, s] for m in rated]
        zv = zed(np.array([voe[m, s] for m in rated]), keys)
        zw = zed(np.array([war[m, s] for m in rated]), keys)
        nxt = seasons[s + 1]
        keep = [i for i, m in enumerate(rated) if m in nxt and nxt[m][0] >= 150 and (m, s + 1) in grp]
        k2 = [keys[i] for i in keep]
        yh = zed(np.array([nxt[rated[i]][1] / nxt[rated[i]][0] for i in keep]), k2)
        yp = zed(np.array([np.nan if nxt[rated[i]][2] is None else nxt[rated[i]][2] / nxt[rated[i]][0] for i in keep]), k2)
        for j, i in enumerate(keep):
            m = rated[i]
            team = max(sorted(seasons[s][m][3].items()), key=lambda kv: kv[1])[0]
            team1 = max(sorted(nxt[m][3].items()), key=lambda kv: kv[1])[0]
            rows.append((s, m, keys[i], zv[i], zw[i], yh[j], yp[j], team != team1))

    season = np.array([r[0] for r in rows])
    X = np.array([[r[3], r[4]] for r in rows])
    Y = np.array([[r[5], r[6]] for r in rows])
    comp = np.nanmean(Y, axis=1)
    pair = np.full(len(rows), np.nan)
    for s in range(2018, 2025):
        past, now = season < s, season == s
        b = np.linalg.lstsq(np.column_stack([np.ones(past.sum()), X[past]]), comp[past], rcond=None)[0]
        pair[now] = X[now] @ b[1:]
        print(f"S {s}: weights VOE {b[1]:.3f}, WAR {b[2]:.3f} ({past.sum()} past pairs)")

    rng = np.random.default_rng(99)
    for label, folds in (("development S 2018-2023", range(2018, 2024)), ("2025 (S 2024)", [2024])):
        for who in ("movers", "all men"):
            ix = np.array([i for i, r in enumerate(rows) if r[0] in folds and (r[7] or who == "all men") and not np.isnan(Y[i]).any()])
            models = {"voe": X[:, 0], "war": X[:, 1], "pair": pair}
            r = lambda v, i: np.mean([np.corrcoef(v[i], Y[i, k])[0, 1] for k in (0, 1)])  # noqa: E731, B023
            players = np.array([rows[i][1] for i in ix])
            uniq = sorted(set(players))
            where = {p: ix[players == p] for p in uniq}
            boots = []
            for _ in range(2000):
                pick = np.concatenate([where[uniq[j]] for j in rng.integers(0, len(uniq), len(uniq))])
                boots.append(r(pair, pick) - max(r(X[:, 0], pick), r(X[:, 1], pick)))
            point = r(pair, ix) - max(r(X[:, 0], ix), r(X[:, 1], ix))
            lo, hi = np.quantile(boots, [0.05, 0.95])
            print(f"{label}, {who} (n {len(ix)}): " + ", ".join(f"{m} {r(v, ix):.3f}" for m, v in models.items()) + f"; pair minus better {point:+.3f} ({lo:+.3f} to {hi:+.3f})")


if __name__ == "__main__":
    main()
