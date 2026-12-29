# ruff: noqa: E501
"""RULES.md: every defensive snap 2016-2024, each front man's rest habit from earlier games, and the predicted
chance he is on at each snap. No outcome column is read. Run from pcf/: python projects/natural-experiments/rest/habits.py"""
import glob
import os

import numpy as np
import polars as pl

D = os.environ["PCF_DATA_DIR"]
OUT = f"{D}/interim/planned_rest"
VOE = f"{D}/outputs/voe/1ac8bb36ae324e7fb24a2ab84b54a9e6/history.parquet"
FRONT = ["DT", "NT", "DE", "OLB", "EDGE"]
TEAMS = {"OAK": "LV", "SD": "LAC", "STL": "LA", "SL": "LA", "ARZ": "ARI", "BLT": "BAL", "CLV": "CLE", "HST": "HOU"}
OUT_STATUS = ["INA", "RES", "SUS", "PUP", "CUT", "DEV", "RET", "EXE", "TRD", "TRC", "TRT", "UFA", "RFA", "NWT"]
NON, NOFF = 6, 4  # longest stint and rest told apart
NS = NON + NOFF


def one(pat):
    return glob.glob(f"{D}/raw/nflverse/{pat}")[0]


def read(kind, years, cols):
    out = []
    for y in years:
        x = pl.read_parquet(one(f"{kind}/season={y}/*.parquet"), columns=cols)
        out.append(x.with_columns(pl.col(c).cast(pl.Int64) for c in ("season", "week", "play_id") if c in cols))
    return pl.concat(out, how="vertical_relaxed")


def rosters():
    r = read("rosters", range(2016, 2025), ["season", "gsis_id", "depth_chart_position", "position"]).drop_nulls("gsis_id")
    return r.sort("season", "gsis_id", "depth_chart_position").unique(["season", "gsis_id"], keep="first", maintain_order=True).rename({"gsis_id": "p"})


def eligible():
    """Front-man eligibility before kickoff: (season, week, team, p)."""
    w = read("weekly_rosters", range(2016, 2025), ["season", "week", "team", "gsis_id", "status"]).drop_nulls("gsis_id")
    w = w.with_columns(team=pl.col("team").replace(TEAMS)).rename({"gsis_id": "p"})
    inj = read("injuries", range(2016, 2025), ["season", "week", "team", "gsis_id", "report_status"]).drop_nulls("gsis_id")
    inj = inj.with_columns(team=pl.col("team").replace(TEAMS)).filter(pl.col("report_status").is_in(["Out", "Doubtful"])).rename({"gsis_id": "p"})
    w = w.with_columns(ruled_out=pl.col("status").is_in(["INA", "RES", "SUS", "PUP"]))
    w = w.join(inj.select("season", "week", "team", "p").unique().with_columns(rep=True), on=["season", "week", "team", "p"], how="left")
    w = w.with_columns(ruled_out=pl.col("ruled_out") | pl.col("rep").fill_null(False), ok=~pl.col("status").is_in(OUT_STATUS) & pl.col("rep").is_null())
    return w.select("season", "week", "team", "p", "ok", "ruled_out").sort("season", "week", "team", "p", "ok").unique(["season", "week", "team", "p"], keep="last", maintain_order=True)


def snaps():
    pbp = read("pbp", range(2016, 2025), ["season", "week", "game_id", "play_id", "defteam", "down", "play_type", "fixed_drive"])
    par = read("participation", range(2016, 2025), ["nflverse_game_id", "play_id", "defense_players"]).rename({"nflverse_game_id": "game_id"})
    s = pbp.filter(pl.col("play_type").is_in(["pass", "run", "qb_kneel", "qb_spike", "no_play"]) & pl.col("down").is_not_null())
    s = s.join(par, on=["game_id", "play_id"]).filter(pl.col("defense_players").str.len_chars() > 0).sort("game_id", "defteam", "play_id")
    s = s.with_columns(def_drive=pl.col("fixed_drive").rank("dense").over("game_id", "defteam").cast(pl.Int64))
    s = s.with_columns(snap=pl.int_range(pl.len()).over("game_id", "defteam"), nd=(pl.col("def_drive") != pl.col("def_drive").shift(1).over("game_id", "defteam")).fill_null(True))
    return s


class Counts:
    def __init__(self):
        self.on = np.zeros((NS, 2))
        self.n = np.zeros((NS, 2))
        self.d_on = np.zeros(10)
        self.d_n = np.zeros(10)
        self.first_on = 0.0
        self.first_n = 0.0

    def add(self, o, w=1.0):
        for k in ("on", "n", "d_on", "d_n"):
            getattr(self, k).__iadd__(w * getattr(o, k))
        self.first_on += w * o.first_on
        self.first_n += w * o.first_n


def game_counts(on, nd, dbin):
    """One man's counts in one game from his on/off flags, and his actual state before each snap."""
    c = Counts()
    state = np.empty(len(on), int)
    s = -1
    for k, o in enumerate(on):
        state[k] = s
        if k == 0:
            c.first_on, c.first_n = float(o), 1.0
        else:
            c.n[s, nd[k]] += 1
            c.on[s, nd[k]] += o
        c.d_n[dbin[k]] += 1
        c.d_on[dbin[k]] += o
        if o:
            s = min(s + 1, NON - 1) if 0 <= s < NON else 0
        else:
            s = min(s + 1, NS - 1) if s >= NON else NON
    return c, state


def build():
    os.makedirs(OUT, exist_ok=True)
    s = snaps()
    ros = rosters()
    el = eligible()
    front = ros.filter(pl.col("depth_chart_position").is_in(FRONT)).select("season", "p")
    front_set = {(a, b) for a, b in front.iter_rows()}
    elig = {}
    for season, week, team, p, ok, _ in el.iter_rows():
        if ok and (season, p) in front_set:
            elig.setdefault((season, week, team), []).append(p)
    league = Counts()
    hist = {}  # (team, season) -> {p: Counts}, "" is the team's pooled front
    keep = s.select("season", "week", "game_id", "play_id", "defteam", "def_drive", "snap", "nd", "defense_players")
    games = sorted(keep.partition_by(["game_id", "defteam"], maintain_order=True), key=lambda g: (g["season"][0], g["week"][0], g["game_id"][0]))
    out_g, out_play, out_p, out_z1, out_z2, out_z3 = [], [], [], [], [], []
    for g in games:
        season, week, team, gid = g["season"][0], g["week"][0], g["defteam"][0], g["game_id"][0]
        now = hist.setdefault((team, season), {})
        before = hist.get((team, season - 1), {})
        on_field = [set(x.split(";")) for x in g["defense_players"].to_list()]
        nd = g["nd"].to_numpy().astype(int)
        dbin = np.minimum(g["def_drive"].to_numpy(), 10) - 1
        pool = elig.get((season, week, team), [])
        seen = {p for f in on_field for p in f if (season, p) in front_set}
        if season >= 2017 and pool:
            plays = g["play_id"].to_numpy()
            merged = {}
            for p in [*pool, ""]:
                c = Counts()
                if p in now:
                    c.add(now[p])
                if p in before:
                    c.add(before[p], 0.3)
                merged[p] = c
            t = merged[""]
            lg_p = (league.on + 1) / (league.n + 2)
            tm_p = (t.on + 30 * lg_p) / (t.n + 30)
            lg_d = (league.d_on + 1) / (league.d_n + 2)
            tm_q = t.d_on.sum() / max(t.d_n.sum(), 1) if t.d_n.sum() else league.d_on.sum() / max(league.d_n.sum(), 1)
            tm_d = (t.d_on + 100 * lg_d) / (t.d_n + 100)
            q = np.array([(merged[p].d_on.sum() + 20 * 0.2) / (merged[p].d_n.sum() + 20) for p in pool])
            # S1: drive-number share
            P1 = np.stack([(merged[p].d_on + 15 * np.clip(q[i] + tm_d - tm_q, 0.01, 0.99)) / (merged[p].d_n + 15) for i, p in enumerate(pool)])
            # S2: the stint chain
            H = np.stack([(merged[p].on + 10 * np.clip(q[i] + tm_p - tm_q, 0.01, 0.99)) / (merged[p].n + 10) for i, p in enumerate(pool)])
            p0 = np.array([(merged[p].first_on + 2 * q[i]) / (merged[p].first_n + 2) for i, p in enumerate(pool)])
            m = len(pool)
            K = len(on_field)
            st = np.zeros((m, NS))
            st[:, 0] = p0
            st[:, NS - 1] = 1 - p0
            P2 = np.empty((K, m))
            P2[0] = p0
            for k in range(1, K):
                pr = H[:, :, nd[k]]
                go = st * pr
                stay = st * (1 - pr)
                new = np.zeros((m, NS))
                new[:, 0] = go[:, NON:].sum(1)
                new[:, 1:NON] += go[:, : NON - 1]
                new[:, NON - 1] += go[:, NON - 1]
                new[:, NON] = stay[:, :NON].sum(1)
                new[:, NON + 1 :] += stay[:, NON : NS - 1]
                new[:, NS - 1] += stay[:, NS - 1]
                P2[k] = go.sum(1)
                st = new
            # S3 (labelled variant): the habit applied to today's actual state
            P3 = np.empty((K, m))
            for i, p in enumerate(pool):
                on = np.array([p in f for f in on_field])
                _, state = game_counts(on, nd, dbin)
                P3[:, i] = H[i, state, nd]
                P3[0, i] = p0[i]
            out_g += [gid] * (K * m)
            out_play.append(np.repeat(plays, m))
            out_p += pool * K
            out_z1.append(P1[:, dbin].T.ravel())
            out_z2.append(P2.ravel())
            out_z3.append(P3.ravel())
        # add today's game to the history, after predicting it
        team_c = now.setdefault("", Counts())
        for p in sorted(seen | set(pool)):
            on = np.array([p in f for f in on_field])
            c, _ = game_counts(on, nd, dbin)
            now.setdefault(p, Counts()).add(c)
            if p in seen:
                team_c.add(c)
                league.add(c)
    pl.DataFrame({"game_id": out_g, "play_id": np.concatenate(out_play), "p": out_p, "s1": np.concatenate(out_z1).astype(np.float32),
                  "s2": np.concatenate(out_z2).astype(np.float32), "s3": np.concatenate(out_z3).astype(np.float32)}).write_parquet(f"{OUT}/habit.parquet")
    s.drop("fixed_drive").write_parquet(f"{OUT}/snaps.parquet")
    print("snaps", s.height, "habit rows", len(out_p))


if __name__ == "__main__":
    build()
