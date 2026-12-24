# ruff: noqa: E501
"""N30, H335: does a deeper slump go with more new injuries? (N30_METHOD.md)

    python projects/retro/batches/n30_h335.py visible   # smallest visible effect, shuffled weeks only
    python projects/retro/batches/n30_h335.py run       # rows the first step left standing
"""

from __future__ import annotations

import datetime as dt
import sys
from collections import defaultdict

import numpy as np
import polars as pl

from n30_common import DEF, HERE, SEED, World, c, part, team

CAP = 15.0
POSITIONS = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "DB"]

W = World()
REG = W.sched.filter(c("game_type") == "REG")
INFO = {(r["game_id"], r["team"]): r for r in REG.iter_rows(named=True)}
TEAM_REG: dict[str, list[dict]] = defaultdict(list)  # team -> regular games, all seasons, in order
for r in REG.iter_rows(named=True):
    TEAM_REG[r["team"]].append(r)
KICK = {r["game_id"]: r["kickoff"] for r in part("game", "schedule", ["game_id", "kickoff"]).iter_rows(named=True)}

# ---------------------------------------------------------------- slump
eff = part("team_game", "efficiency", ["game_id", "team", "eff_plays", "eff_epa"]).with_columns(team=team(c("team")))
EPA = {(g, t): v / n for g, t, n, v in eff.iter_rows() if n}


def slumps() -> dict[tuple[str, str, str], float]:
    """(game, team, side) -> how much worse the last 3 games are than the 16 before, in SDs."""
    value = {}  # (game, team, side) -> what that side did: offense scored, or defense allowed
    for (g, t), i in INFO.items():
        if (g, t) in EPA:
            value[(g, t, "offense")] = EPA[(g, t)]
        if (g, i["opponent"]) in EPA:
            value[(g, t, "defense")] = EPA[(g, i["opponent"])]
    at = {t: {x["game_id"]: j for j, x in enumerate(games)} for t, games in TEAM_REG.items()}
    adj = {}
    for (g, t, side), v in value.items():
        i = INFO[(g, t)]
        opp, j = i["opponent"], at[i["opponent"]][g]
        other = "defense" if side == "offense" else "offense"
        past = [value[(x["game_id"], opp, other)] for x in TEAM_REG[opp][max(0, j - 16) : j] if (x["game_id"], opp, other) in value]
        if len(past) >= 8:
            adj[(g, t, side)] = v - np.mean(past)
    raw = {}
    for t, games in sorted(TEAM_REG.items()):
        for side in ("offense", "defense"):
            seq = [adj.get((x["game_id"], t, side)) for x in games]
            for j, x in enumerate(games):
                recent = seq[max(0, j - 3) : j]
                older = [v for v in seq[max(0, j - 19) : max(0, j - 3)] if v is not None]
                if len(recent) == 3 and all(v is not None for v in recent) and len(older) >= 8:
                    change = np.mean(recent) - np.mean(older)
                    raw[(x["game_id"], t, side)] = float(-change if side == "offense" else change)
    sd = float(np.std(list(raw.values())))
    return {k: v / sd for k, v in raw.items()}


SLUMP = slumps()

# ---------------------------------------------------------------- quarterback plays
pbp = part("play", "pbp", ["game_id", "play_id", "season_type", "posteam", "qb_dropback", "qb_hit", "sack", "qb_scramble", "qb_kneel", "two_point_attempt", "passer_player_id", "rusher_player_id", "rush_attempt"])
pbp = pbp.filter((c("season_type") == "REG") & c("posteam").is_not_null() & (c("two_point_attempt").fill_null(0) == 0)).with_columns(team=team(c("posteam")), play_id=c("play_id").cast(pl.Int64))
drops = pbp.filter(c("qb_dropback") == 1)
TEAMQB = {(g, t): (n, h, s) for g, t, n, h, s in drops.group_by("game_id", "team").agg(n=pl.len(), h=c("qb_hit").fill_null(0).sum(), s=c("sack").fill_null(0).sum()).iter_rows()}
pa = part("play", "participation", ["game_id", "play_id", "time_to_throw"]).with_columns(play_id=c("play_id").cast(pl.Int64))
who = drops.with_columns(qb=pl.coalesce("passer_player_id", pl.when(c("qb_scramble") == 1).then("rusher_player_id"))).drop_nulls("qb").join(pa, on=["game_id", "play_id"], how="left")
own = who.group_by("game_id", "qb").agg(n=pl.len(), scr=c("qb_scramble").fill_null(0).sum(), hit=((c("qb_hit").fill_null(0) + c("sack").fill_null(0)) > 0).sum(), ttt=c("time_to_throw").mean())
OWN = {(r["game_id"], r["qb"]): r for r in own.iter_rows(named=True)}
runs = pbp.filter((c("rush_attempt") == 1) & (c("qb_scramble").fill_null(0) == 0) & (c("qb_kneel").fill_null(0) == 0)).group_by("game_id", "rusher_player_id").len()
RUNS = {(g, q): n for g, q, n in runs.iter_rows() if q}
STRAIN = ["designed_runs", "scramble_rate", "time_to_throw", "hit_rate"]


def qb_window(q: str, games: list[dict]) -> list[float] | None:
    have = [x for x in games if (x["game_id"], q) in OWN]
    if not have:
        return None
    rows = [OWN[(x["game_id"], q)] for x in have]
    n = sum(r["n"] for r in rows)
    ttt = [r["ttt"] for r in rows if r["ttt"] is not None]
    return [np.mean([RUNS.get((x["game_id"], q), 0) for x in have]), sum(r["scr"] for r in rows) / n, np.mean(ttt) if ttt else np.nan, sum(r["hit"] for r in rows) / n]


# ---------------------------------------------------------------- the players
def build() -> pl.DataFrame:
    at = {t: {x["game_id"]: j for j, x in enumerate(games)} for t, games in TEAM_REG.items()}
    out = []
    for t, season in sorted(W.games):
        gs = W.games[(t, season)]
        for i, gm in enumerate(gs):
            if gm["game_type"] != "REG" or i + 1 >= len(gs) or gs[i + 1]["game_type"] != "REG" or i < 2:
                continue
            game, nxt = gm["game_id"], gs[i + 1]
            j = at[t][game]
            before3 = TEAM_REG[t][max(0, j - 3) : j]
            before16 = TEAM_REG[t][max(0, j - 16) : j]
            if len(before3) < 3:
                continue
            for side in ("offense", "defense"):
                z = SLUMP.get((game, t, side))
                if z is None:
                    continue
                for g, (usual, _) in W.usual(t, season, i, side).items():
                    r = W.box[(game, t)].get(g)
                    if usual < 0.5 or r is None or not (r[f"{side}_snaps"] or 0) > 0:
                        continue
                    pos = r["position"]
                    if pos not in POSITIONS or (pos in DEF) != (side == "defense"):
                        continue
                    if (g, game) in W.listed or any((g, x["game_id"]) in W.listed or (g, x["game_id"]) in W.hurt for x in before3):
                        continue
                    hurt = (g, game) in W.hurt
                    k = (g, nxt["game_id"])
                    misses = not W.played(t, nxt, g, side) and (k in W.report_out_injury or k in W.reserve or (k in W.inactive and k in W.listed))
                    half = (r[f"{side}_pct"] or 0.0) >= 0.5 * usual
                    age = None
                    if g in W.birth:
                        born = W.birth[g] if isinstance(W.birth[g], dt.date) else dt.date.fromisoformat(str(W.birth[g])[:10])
                        age = (KICK[game].date() - born).days / 365.25
                    row = {"gsis": g, "team": t, "season": season, "week": gm["week"], "game": game, "side": side, "pos": pos, "z": z, "y": int(hurt or misses), "y_alt": int((hurt and not half) or misses),
                           "age": age, "share": usual, "past": sum(1 for x in before16 if (g, x["game_id"]) in W.hurt or (g, x["game_id"]) in W.report_out_injury or (g, x["game_id"]) in W.reserve)}
                    prev = [TEAMQB.get((x["game_id"], t)) for x in before3]
                    prev = [p for p in prev if p]
                    for n, name in enumerate(("drop", "hits", "sacks")):
                        row[name] = float(np.mean([p[n] for p in prev])) if pos == "QB" and prev else None
                    strain = [None] * 4
                    if pos == "QB" and gm["qb_id"] == g:
                        starts = [x for x in before3 if x["qb_id"] == g]
                        base = [x for x in TEAM_REG[t][: max(0, j - 3)] if x["qb_id"] == g][-16:]
                        if len(starts) >= 2 and len(base) >= 4:
                            a, b = qb_window(g, starts), qb_window(g, base)
                            if a and b:
                                strain = [float(x - y) if np.isfinite(x - y) else None for x, y in zip(a, b)]
                    row |= dict(zip(STRAIN, strain, strict=True))
                    out.append(row)
    d = pl.DataFrame(out, infer_schema_length=None).sort("team", "season", "week", "side", "gsis")
    return d.with_columns(age=c("age").fill_null(c("age").median()))


# ---------------------------------------------------------------- the model
def controls(d: pl.DataFrame, extra: list[str] = ()) -> np.ndarray:
    """Intercept, position, age, age squared, snap share, past injuries, week and season dummies, plus `extra`."""
    cols = [np.ones(d.height)]
    age = d["age"].to_numpy() - 27.0
    cols += [age, age**2, d["share"].to_numpy(), d["past"].to_numpy().astype(float)]
    for name in ("pos", "week", "season"):
        v = d[name].to_numpy()
        cols += [(v == u).astype(float) for u in sorted(set(v.tolist()))[1:]]
    cols += [np.nan_to_num(d[e].to_numpy().astype(float)) for e in extra]
    return np.column_stack(cols)


class Fit:
    """y on the slump and fixed controls, by partialling the controls out once."""

    def __init__(self, d: pl.DataFrame, extra: list[str] = ()):
        self.X = controls(d, extra)
        self.Q, _ = np.linalg.qr(self.X)
        ids = d.select(pl.struct("team", "season").rank("dense")).to_series().to_numpy() - 1
        self.cluster, self.n = ids, int(ids.max()) + 1

    def res(self, v: np.ndarray) -> np.ndarray:
        return v - self.Q @ (self.Q.T @ v)

    def coef(self, z: np.ndarray, ry: np.ndarray) -> tuple[float, float]:
        """(coefficient, cluster-robust standard error)."""
        rz = self.res(z)
        sxx = rz @ rz
        b = rz @ ry / sxx
        e = ry - b * rz
        score = np.bincount(self.cluster, weights=rz * e, minlength=self.n)
        return float(b), float(np.sqrt(score @ score * self.n / (self.n - 1)) / sxx)

    def boot(self, z: np.ndarray, y: np.ndarray, reps: int = 2000) -> np.ndarray:
        """Bootstrap coefficients by team-season (controls partialled on the full sample)."""
        rz, ry = self.res(z), self.res(y)
        xy = np.bincount(self.cluster, weights=rz * ry, minlength=self.n)
        xx = np.bincount(self.cluster, weights=rz * rz, minlength=self.n)
        counts = np.random.default_rng(SEED).multinomial(self.n, np.full(self.n, 1 / self.n), size=reps)
        return (counts @ xy) / (counts @ xx)


class Shuffle:
    """Move the slump between weeks within a team-season and side."""

    def __init__(self, d: pl.DataFrame):
        keys = d.select("team", "season", "side", "week", "z").unique(["team", "season", "side", "week"], maintain_order=True).sort("team", "season", "side", "week")
        keys = keys.with_row_index("cell")
        self.values = keys["z"].to_numpy()
        self.block = keys.select(pl.struct("team", "season", "side").rank("dense")).to_series().to_numpy()
        self.cell = d.join(keys.select("team", "season", "side", "week", "cell"), on=["team", "season", "side", "week"], how="left", maintain_order="left")["cell"].to_numpy()

    def draw(self, rng) -> np.ndarray:
        order = np.lexsort((rng.random(len(self.values)), self.block))
        home = np.lexsort((np.arange(len(self.values)), self.block))
        out = np.empty_like(self.values)
        out[home] = self.values[order]
        return out[self.cell]


ROWS = [("all", None, ()), *[(p, p, ()) for p in POSITIONS]]


def subset(d: pl.DataFrame, pos: str | None) -> tuple[pl.DataFrame, tuple]:
    if pos is None:
        return d, ()
    return d.filter(c("pos") == pos), ("drop", "hits", "sacks") if pos == "QB" else ()


def smallest(d: pl.DataFrame, extra: tuple, column: str = "y", draws: int = 1000) -> dict:
    f, sh = Fit(d, list(extra)), Shuffle(d)
    y = d[column].to_numpy().astype(float)
    ry, rate = f.res(y), y.mean()
    rng = np.random.default_rng(SEED)
    fits = [f.coef(sh.draw(rng), ry) for _ in range(draws)]
    spread = np.std([b for b, _ in fits])
    se = np.median([s for _, s in fits[:200]])
    return {"players_weeks": d.height, "rate_pct": round(100 * rate, 2), "slump_sd": round(float(d["z"].std()), 2), "spread_se": round(100 * spread / rate, 2),
            "cluster_se": round(100 * se / rate, 2), "smallest_visible_pct": round(100 * 2.49 * max(spread, se) / rate, 1), "cap": CAP}


def effect(d: pl.DataFrame, extra: tuple, column: str = "y", draws: int = 1000) -> dict:
    f, sh = Fit(d, list(extra)), Shuffle(d)
    z, y = d["z"].to_numpy(), d[column].to_numpy().astype(float)
    ry, rate = f.res(y), y.mean()
    b, se = f.coef(z, ry)
    boot = f.boot(z, y)
    rng = np.random.default_rng(SEED + 1)
    fake = np.array([f.coef(sh.draw(rng), ry)[0] for _ in range(draws)])
    return {"pct_per_sd": 100 * b / rate, "lo": 100 * np.quantile(boot, 0.05) / rate, "hi": 100 * np.quantile(boot, 0.95) / rate, "shuffle_share_at_or_above": float((fake >= b).mean()), "shuffle_mean_pct": 100 * fake.mean() / rate,
            "rate_pct": 100 * rate, "rows": d.height}


def planted(d: pl.DataFrame, extra: tuple, size: float = 0.15, draws: int = 500) -> dict:
    """Shuffled slumps, with an extra risk of `size` of the mean rate per SD written into the outcomes."""
    f, sh = Fit(d, list(extra)), Shuffle(d)
    y = d["y"].to_numpy().astype(float)
    rate = y.mean()
    rng = np.random.default_rng(SEED + 2)
    found, est, empty = 0, [], 0
    for _ in range(draws):
        z = sh.draw(rng)
        b0, se0 = f.coef(z, f.res(y))
        shift = size * rate * z
        u = rng.random(len(y))
        new = np.where((shift > 0) & (y == 0) & (u < shift / (1 - rate)), 1.0, y)
        new = np.where((shift < 0) & (y == 1) & (u < -shift / rate), 0.0, new)
        b, se = f.coef(z, f.res(new))
        found += b - 1.645 * se > 0
        empty += abs(b0) - 1.645 * se0 > 0
        est.append(b)
    return {"found_share": found / draws, "mean_planted_estimate_pct": 100 * float(np.mean(est)) / rate, "false_clear_share": empty / draws}


def main(mode: str) -> None:
    pl.Config.set_tbl_rows(40)
    d = build()
    if mode == "visible":
        print(d.height, "player-games;", d.group_by("season").len().sort("season").rows())
        rows = []
        for name, pos, _ in ROWS:
            sub, extra = subset(d, pos)
            rows.append({"row": name, **smallest(sub, extra)})
            print(rows[-1], flush=True)
        pl.DataFrame(rows).write_csv(HERE / "n30_h335_visible.csv")
        return
    vis = {r["row"]: r["smallest_visible_pct"] for r in pl.read_csv(HERE / "n30_h335_visible.csv").iter_rows(named=True)}
    rows = []
    if vis["all"] > CAP:
        raise SystemExit("couldn't see it: the pooled smallest visible effect is above the cap")
    for name, pos, _ in ROWS:
        sub, extra = subset(d, pos)
        seen = vis[name] <= CAP
        # a row that can't see the cap is stopped: its effect is never computed (METHOD, "Cap")
        r = {"row": name, "can_see_cap": seen, "smallest_visible_pct": vis[name], "rows": sub.height, **(effect(sub, extra) if seen else {})}
        rows.append(r)
        print(r, flush=True)
    rows.append({"row": "all, in-game mentions he played through left out", **effect(d, (), "y_alt")})
    print(rows[-1])
    pl.DataFrame(rows, infer_schema_length=None).write_csv(HERE / "n30_h335_effect.csv", float_precision=3)
    check = planted(d, ())
    pl.DataFrame([check]).write_csv(HERE / "n30_h335_planted.csv", float_precision=3)
    print("planted 15%, all:", check)
    strain(d)


def strain(d: pl.DataFrame) -> None:
    """QBs: do the strain measures rise in a slump, and does the slump's risk shrink when they're held?"""
    q = d.filter(c("pos") == "QB").drop_nulls(STRAIN)
    print("QB games with all four strain measures:", q.height)
    rows = []
    for m in STRAIN:
        f = Fit(q.with_columns(age=pl.lit(27.0), share=pl.lit(0.0), past=pl.lit(0)), [])
        z, v = q["z"].to_numpy(), q[m].to_numpy().astype(float)
        b, _ = f.coef(z, f.res(v))
        boot = f.boot(z, v)
        rows.append({"measure": m, "rise_per_sd": b, "lo": np.quantile(boot, 0.05), "hi": np.quantile(boot, 0.95), "mean_change": v.mean(), "sd_change": v.std()})
    pl.DataFrame(rows).write_csv(HERE / "n30_h335_strain.csv", float_precision=4)
    print(pl.DataFrame(rows))


if __name__ == "__main__":
    main(sys.argv[1])
