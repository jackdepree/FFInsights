# ruff: noqa: E501
"""I1526 by TESTS_RULES.md. PCF_DATA_DIR=... PYTHONPATH=src python projects/war/causal/search/i1526.py
Planted check first; the real search runs only for a position list where it can find a planted pair."""
import itertools

import numpy as np
import polars as pl

from common import cross_fit, matrix, pbp, plays, rosters

GROUPS = ["end", "tackle", "linebacker"]
CREDIT = ["sack_player_id", "half_sack_1_player_id", "half_sack_2_player_id", "qb_hit_1_player_id", "qb_hit_2_player_id", "tackle_for_loss_1_player_id", "tackle_for_loss_2_player_id"]
TACKLE = ["solo_tackle_1_player_id", "solo_tackle_2_player_id", "assist_tackle_1_player_id", "assist_tackle_2_player_id", "tackle_with_assist_1_player_id"]
SITU = ["down", "ydstogo", "yardline_100", "score_differential", "game_seconds_remaining", "half_seconds_remaining", "shotgun", "no_huddle", "n_rb", "n_te", "n_wr"]


def build():
    p, ros = plays(), rosters()
    p = p.filter(pl.col("defense_players").str.len_chars() > 0).sort("season", "game_id", "play_id")
    # the offense's points a play before this game
    g = p.group_by("season", "posteam", "week").agg(s=pl.col("epa").sum(), n=pl.len()).sort("season", "posteam", "week")
    g = g.with_columns(off=(pl.col("s").cum_sum().over("season", "posteam") - pl.col("s")) / (pl.col("n").cum_sum().over("season", "posteam") - pl.col("n") + 100))
    p = p.join(g.select("season", "posteam", "week", "off"), on=["season", "posteam", "week"], how="left")
    pos = pl.col("depth_chart_position")
    grp = ros.with_columns(g=pl.when(pos.is_in(["DT", "NT"])).then(pl.lit("tackle")).when(pos.is_in(["DE", "OLB", "EDGE"])).then(pl.lit("end")).when(pos.is_in(["ILB", "MLB", "LB"])).then(pl.lit("linebacker"))).drop_nulls("g").select("season", pl.col("gsis_id").alias("p"), "g")
    long = p.select("season", "game_id", "play_id", "defteam", pl.col("defense_players").str.split(";").alias("p")).explode("p").join(grp, on=["season", "p"])
    long = long.filter(pl.len().over("season", "p") >= 300)
    stops = pl.concat([p.select("game_id", "play_id", pl.col(c).alias("p")) for c in CREDIT] + [p.filter(pl.col("success") == 0).select("game_id", "play_id", pl.col(c).alias("p")) for c in TACKLE]).drop_nulls("p").unique()
    long = long.join(stops.with_columns(y=pl.lit(1.0)), on=["game_id", "play_id", "p"], how="left").with_columns(pl.col("y").fill_null(0.0))
    # the team's best run tackle and best rusher, by the season before
    full = pbp()
    run = pl.concat([full.filter(pl.col("play_type") == "run").select("season", pl.col(c).alias("p")) for c in TACKLE + CREDIT[5:]]).drop_nulls("p").group_by("season", "p").len("v")
    rush = pl.concat([full.select("season", pl.col(c).alias("p")) for c in CREDIT[:5]]).drop_nulls("p").group_by("season", "p").len("v")
    best = {}
    for name, stat, want in (("run_tackle", run, "tackle"), ("rusher", rush, "end")):
        cand = long.filter(pl.col("g") == want).group_by("season", "defteam", "p").len("snaps").join(stat.with_columns(pl.col("season") + 1), on=["season", "p"])
        best[name] = cand.sort(["v", "p"], descending=True).unique(["season", "defteam"], keep="first", maintain_order=True).select("season", "defteam", pl.col("p").alias(name))
    b = p.join(best["run_tackle"], on=["season", "defteam"], how="left").join(best["rusher"], on=["season", "defteam"], how="left")
    b = b.with_columns(run_tackle_on=pl.col("defense_players").str.contains(pl.col("run_tackle"), literal=True).fill_null(False), rusher_on=pl.col("defense_players").str.contains(pl.col("rusher"), literal=True).fill_null(False))
    left = cross_fit_rate(b, long)
    # the front set: the ends, tackles and linebackers on the field
    front = long.sort("p").group_by("game_id", "play_id").agg(front=pl.col("p").str.join(";"))
    b = b.join(front, on=["game_id", "play_id"], how="left")
    return left.join(b, on=["game_id", "play_id"], suffix="_b")


def cross_fit_rate(b, long):
    """Each man-snap's play less what the situation gives a man at his position."""
    x = long.join(b.select("game_id", "play_id", *SITU), on=["game_id", "play_id"], how="left").sort("g", "p", "game_id", "play_id")
    out = np.zeros(len(x))
    for g in GROUPS:
        i = x["g"].to_numpy() == g
        v = x.filter(pl.Series(i))
        out[i] = v["y"].to_numpy() - cross_fit(matrix(v, SITU), v["y"].to_numpy(), v["game_id"].to_numpy(), iters=100, leaf=2000, depth=3)
    return x.with_columns(left=pl.Series(out)).select("season", "game_id", "play_id", "p", "g", "defteam", "y", "left")


def conditions(x, g):
    c = {"1st down": pl.col("down") == 1, "2nd down": pl.col("down") == 2, "3rd or 4th down": pl.col("down") >= 3, "2 yards or less": pl.col("ydstogo") <= 2, "7 yards or more": pl.col("ydstogo") >= 7,
         "red zone": pl.col("yardline_100") <= 20, "offense backed up": pl.col("yardline_100") >= 80, "offense ahead 8+": pl.col("score_differential") >= 8, "offense behind 8+": pl.col("score_differential") <= -8,
         "second half": pl.col("game_seconds_remaining") <= 1800, "last 2 min of a half": pl.col("half_seconds_remaining") <= 120, "one back one tight end": (pl.col("n_rb") == 1) & (pl.col("n_te") == 1),
         "2+ tight ends": pl.col("n_te") >= 2, "2+ backs": pl.col("n_rb") >= 2, "4+ receivers": pl.col("n_wr") >= 4, "shotgun": pl.col("shotgun") == 1, "no huddle": pl.col("no_huddle") == 1,
         "defense at home": pl.col("defteam") == pl.col("home_team"), "strong offense": pl.col("off") > 0.02, "strong passer": pl.col("qb_prior") > 0.08, "pass very likely": pl.col("xpass") >= 0.75, "run likely": pl.col("xpass") < 0.45, "week 10 on": pl.col("week") >= 10}
    if g != "tackle":
        c["team's best run tackle on"] = pl.col("run_tackle_on")
    if g != "end":
        c["team's best rusher on"] = pl.col("rusher_on")
    return x.select([v.fill_null(False).cast(pl.Float32).alias(k) for k, v in c.items()])


class Group:
    def __init__(self, d, g):
        x = d.filter(pl.col("g") == g)
        C = conditions(x, g)
        names = C.columns
        M = C.to_numpy()
        self.names, cols, self.mate = [], [], []
        for a in range(len(names)):
            self.names.append((names[a],))
        self.names += [(names[a], names[b]) for a, b in itertools.combinations(range(len(names)), 2)]
        ix = {n: i for i, n in enumerate(names)}
        self.disc = x["season"].to_numpy() <= 2020
        self.base = float(x["y"].mean())
        self.y, self.left = x["y"].to_numpy(), x["left"].to_numpy()
        _, self.cell = np.unique((x["p"] + x["season"].cast(pl.String) + x["front"]).to_numpy(), return_inverse=True)
        _, self.mg = np.unique((x["p"] + x["game_id"]).to_numpy(), return_inverse=True)
        _, tg = np.unique((x["defteam"] + x["game_id"]).to_numpy(), return_inverse=True)
        self.by = np.argsort(tg, kind="stable")
        self.edge = np.concatenate([[0], np.flatnonzero(np.diff(tg[self.by])) + 1])
        raw, keep, mate, V = [], [], [], []
        for names_k in self.names:
            v = M[:, ix[names_k[0]]] if len(names_k) == 1 else M[:, ix[names_k[0]]] * M[:, ix[names_k[1]]]
            if not (0.03 <= v[self.disc].mean() <= 0.97 and 0.03 <= v[~self.disc].mean() <= 0.97):
                continue
            is_mate = any("team's best" in n for n in names_k)
            keep.append(names_k)
            mate.append(is_mate)
            raw.append(v.astype(np.int8))
            V.append(self.demean(v, self.mg if is_mate else self.cell).astype(np.float32))
        self.names, self.mate, self.raw = keep, np.array(mate), raw
        self.V = np.column_stack(V)
        # every team-game's pull on every condition, kept apart for the two periods
        z = {False: self.demean(self.left, self.cell), True: self.demean(self.left, self.mg)}
        self.U = {k: self.sums(np.where(self.mate, (z[True] * m)[:, None], (z[False] * m)[:, None]), self.V) for k, m in (("disc", self.disc), ("conf", ~self.disc))}
        self.sq = {k: np.maximum((u**2).sum(0), 1e-12) for k, u in self.U.items()}

    def sums(self, Z, V):
        out = np.empty((len(self.edge), V.shape[1]), np.float32)
        for a in range(0, V.shape[1], 16):
            out[:, a : a + 16] = np.add.reduceat((V[:, a : a + 16] * Z[:, a : a + 16]).astype(np.float32)[self.by], self.edge, axis=0)
        return out

    def demean(self, v, g):
        return v - (np.bincount(g, v) / np.bincount(g))[g]

    def search(self, rng=None, pair=None, lift=None):
        """Best on 2016-2020, and its score on 2021-2024 in the same direction. rng: every team-game's sign flipped
        (no real effect survives, the noise keeps its size). pair: a lift of that size planted on top."""
        out = {}
        for k, m in (("disc", self.disc), ("conf", ~self.disc)):
            U = self.U[k]
            sq = self.sq[k]
            if rng is not None:
                flip = rng.choice(np.array([-1.0, 1.0], np.float32), len(U))
                num = flip @ U
                if pair is not None:
                    v = (self.raw[pair] - self.raw[pair].mean()).astype(float)
                    a, b = self.demean(v, self.cell) * m * lift, self.demean(v, self.mg) * m * lift
                    add = self.sums(np.where(self.mate, b[:, None], a[:, None]), self.V)
                    new = U * flip[:, None] + add
                    num, sq = new.sum(0), np.maximum((new**2).sum(0), 1e-12)
            else:
                num = U.sum(0)
            out[k] = num / np.sqrt(sq)
        d, c = out["disc"], out["conf"]
        best = int(np.argmax(np.abs(d)))
        return best, float(np.sign(d[best]) * c[best]), d, c


def effect(g, i, left, m):
    v = g.V[m, i]
    z = g.demean(left, g.mg if g.mate[i] else g.cell)[m]
    return float((v * z).sum() / (v**2).sum())


if __name__ == "__main__":
    d = build()
    G = {g: Group(d, g) for g in GROUPS}
    for g, q in G.items():
        print(f"{g}s: {len(q.y):,} man-snaps, a stop, sack or hit on {q.base:.1%}; {len(q.names)} conditions and pairs", flush=True)
    rng = np.random.default_rng(4)
    bar = np.percentile([max(q.search(rng)[1] for q in G.values()) for _ in range(200)], 95)
    print(f"\none bar for the whole list (95th percentile of the best carried score in 200 shuffled searches): {bar:.2f}")
    seen = {}
    for g, q in G.items():
        line = []
        for size in (0.036, 0.108, 0.18, 0.36):
            hit = 0
            sims = 50
            for _ in range(sims):
                pairs = [i for i, n in enumerate(q.names) if len(n) == 2 and q.raw[i].mean() >= 0.08]
                i = int(rng.choice(pairs))
                best, score, _, _ = q.search(rng, pair=i, lift=size * q.base)
                hit += bool(set(q.names[best]) & set(q.names[i])) and score > bar
            seen[g, size] = hit / sims
            line.append(f"{size:.1%} found {hit / sims:.0%}")
        print(f"  planted pair, {g}s: " + "; ".join(line), flush=True)
    print(f"  nothing planted: {np.mean([max(q.search(rng)[1] for q in G.values()) > bar for _ in range(100)]):.0%} false alarms")
    for g, q in G.items():
        if seen[g, 0.036] < 0.60:
            print(f"\n{g}s: CAN'T SEE a pair of H356's size; the real search is not run.")
            continue
        best, score, ds, _ = q.search()
        print(f"\n{g}s: carried {' + '.join(q.names[best])}: 2016-2020 t {ds[best]:+.1f}, effect {effect(q, best, q.left, q.disc) / q.base:+.1%}; 2021-2024 score {score:+.2f} against bar {bar:.2f}, effect {effect(q, best, q.left, ~q.disc) / q.base:+.1%}")
