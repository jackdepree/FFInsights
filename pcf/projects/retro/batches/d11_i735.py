# ruff: noqa: E501, I001, B905
"""Night batch D11, I735: niche overlap in a receiving room (design and pass rule: D11_bets.md)."""

from __future__ import annotations

import numpy as np
import polars as pl

from d11_common import COPIES, DRAWS, LAST, SEED, Out, Partial, c, codes, f_ci, history, table

SEASONS = range(2016, LAST + 1)
KEYS = [f"v{k}" for k in range(2, 8)]


def load() -> tuple[pl.DataFrame, pl.DataFrame]:
    """One row per player, game he played (offensive snaps) with targets; and week-1 rosters."""
    games = []
    for s in SEASONS:
        ro = table("player_game", [s], {"player_game": ("roster", "snaps", "stats")})
        g = ro.filter(
            (c("season").cast(pl.Int32) == s) & (c("offense_snaps").fill_null(0) > 0)
        ).select(
            "gsis_id",
            "game_id",
            "team",
            season=c("season").cast(pl.Int32),
            targets=c("targets").fill_null(0).cast(pl.Float64),
        )
        games.append(g)
    games = pl.concat(games)
    games = games.filter(
        c("game_id").str.split("_").list.get(1).cast(pl.Int32)
        <= pl.when(c("season") <= 2020).then(17).otherwise(18)
    )
    games = games.with_columns(team_tgt=c("targets").sum().over("team", "game_id"))
    wk = table("roster_week", SEASONS, {"roster_week": ("status",)}).with_columns(
        c("season").cast(pl.Int32)
    )
    wk = wk.join(table_game(), on="game_id", how="inner")
    return games, wk


def table_game() -> pl.DataFrame:
    """Regular-season game ids with their week number."""
    g = table("game", SEASONS, {"game": ("schedule",)})
    return g.filter(c("game_type") == "REG").select("game_id", w=c("week").cast(pl.Int32))


def cosine(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    na, nb = np.linalg.norm(a, axis=-1), np.linalg.norm(b, axis=-1)
    return np.sum(a * b, axis=-1) / np.maximum(na * nb, 1e-12)


def player_codes(h: pl.DataFrame) -> pl.DataFrame:
    """Previous-season codes (v2..v7), raw and centred within position-season; `season` is the season used in."""
    d = (
        h.filter(c("pos").is_in(["WR", "TE"]))
        .sort("snaps", descending=True)
        .group_by("gsis_id", "season")
        .agg(c("pos").first(), *[c(k).first() for k in KEYS])
    )
    d = d.with_columns([(c(k) - c(k).mean().over("pos", "season")).alias(f"c_{k}") for k in KEYS])
    return d.with_columns(season=c("season") + 1)


def season_share(games: pl.DataFrame) -> pl.DataFrame:
    """Per player-season: share of team targets in the games he played, games, targets, main team."""
    return games.group_by("gsis_id", "season").agg(
        share=c("targets").sum() / c("team_tgt").sum(), n=pl.len(), tgt=c("targets").sum(), team=c("team").mode().sort().first()
    )  # fmt: skip


def movers(games: pl.DataFrame, wk: pl.DataFrame, pc: pl.DataFrame):
    ss = season_share(games)
    wk1 = (
        wk.filter(c("w") == 1)
        .select("gsis_id", "season", "team", "position")
        .unique(["gsis_id", "season"], keep="first")
    )
    prev = ss.with_columns(season=c("season") + 1).select(
        "gsis_id", "season", prev_share="share", prev_team="team"
    )
    now = games.join(
        wk1.select("gsis_id", "season", new_team="team"), on=["gsis_id", "season"]
    ).filter(c("team") == c("new_team"))
    now = now.group_by("gsis_id", "season", "new_team").agg(
        share=c("targets").sum() / c("team_tgt").sum(), games=pl.len()
    )
    m = (
        pc.join(prev, on=["gsis_id", "season"])
        .join(now, on=["gsis_id", "season"])
        .filter((c("new_team") != c("prev_team")) & (c("games") >= 4) & (c("season") >= 2017))
    )
    # the returning room: WRs and TEs on the new team's week-1 roster who played for it last season and have codes
    lastteam = ss.with_columns(season=c("season") + 1).select(
        "gsis_id", "season", "tgt", last_team="team"
    )
    room = (
        wk1.join(lastteam, on=["gsis_id", "season"])
        .filter(c("team") == c("last_team"))
        .join(pc, on=["gsis_id", "season"])
    )
    # vacated: share of the team's previous-season targets by WR/TE/RB not on its week-1 roster
    on = wk1.select("gsis_id", "season", "team", on=pl.lit(1))
    pt = games.join(
        wk.select("gsis_id", "season", "position").unique(["gsis_id", "season"], keep="first"),
        on=["gsis_id", "season"],
        how="left",
    )
    pt = (
        pt.group_by("team", "season", "gsis_id")
        .agg(tgt=c("targets").sum(), position=c("position").first())
        .with_columns(season=c("season") + 1)
    )
    total = pt.group_by("team", "season").agg(total=c("tgt").sum())
    gone = (
        pt.filter(c("position").is_in(["WR", "TE", "RB", "FB"]))
        .join(on, on=["gsis_id", "season", "team"], how="left")
        .filter(c("on").is_null())
    )
    vac = total.join(
        gone.group_by("team", "season").agg(gone=c("tgt").sum()), on=["team", "season"], how="left"
    ).with_columns(vacated=c("gone").fill_null(0) / c("total"))
    m = m.join(
        vac.select("team", "season", "vacated"),
        left_on=["new_team", "season"],
        right_on=["team", "season"],
    )
    return m.sort("season", "gsis_id"), room


def overlap(m: pl.DataFrame, rooms: dict, team_of: list, cols: list[str]) -> np.ndarray:
    A = m.select(cols).to_numpy()
    out = np.full(m.height, np.nan)
    for i, (s, t, g) in enumerate(zip(m["season"], team_of, m["gsis_id"])):
        r = rooms.get((s, t))
        if r is None:
            continue
        keep = (r["ids"] != g) & (r["w"] > 0)
        if keep.any():
            out[i] = np.average(cosine(A[i], r[cols[0]][keep]), weights=r["w"][keep])
    return out


def mover_test(out: Out, m: pl.DataFrame, room: pl.DataFrame):
    rooms = {}
    for (s, t), g in room.sort("season", "team", "gsis_id").group_by(
        ["season", "team"], maintain_order=True
    ):
        rooms[(s, t)] = {
            "ids": g["gsis_id"].to_numpy(),
            "w": g["tgt"].to_numpy(),
            f"c_{KEYS[0]}": g.select([f"c_{k}" for k in KEYS]).to_numpy(),
            KEYS[0]: g.select(KEYS).to_numpy(),
        }
    teams = m["new_team"].to_list()
    cc, raw = [f"c_{k}" for k in KEYS], KEYS
    ov = overlap(m, rooms, teams, cc)
    keep = np.isfinite(ov)
    m, ov, teams = m.filter(pl.Series(keep)), ov[keep], [t for t, k in zip(teams, keep) if k]
    rr = []
    for (s_, t_), r in rooms.items():
        if len(r["ids"]) > 1:
            k = r[f"c_{KEYS[0]}"]
            a, b_ = np.triu_indices(len(k), 1)
            rr.append(
                (
                    t_,
                    int(s_),
                    float(np.average(cosine(k[a], k[b_]), weights=r["w"][a] * r["w"][b_] + 1e-9)),
                )
            )
    rr = pl.DataFrame(rr, schema=["team", "season", "o"], orient="row")
    pair = rr.join(rr.with_columns(season=c("season") - 1), on=["team", "season"], suffix="_next")
    out(
        f"consistency: a receiving room's own niche overlap, season to season r {np.corrcoef(pair['o'], pair['o_next'])[0, 1]:+.3f} over {pair.height} pairs"
    )
    sd = ov.std()
    y = m["share"].to_numpy()
    base = np.column_stack(
        [
            m["prev_share"].to_numpy(),
            m["vacated"].to_numpy(),
            (m["pos"] == "TE").to_numpy().astype(float),
        ]
    )
    one = np.zeros(len(y), dtype=int)
    part = Partial(y, base, [one])
    res = part.slope_ci((ov - ov.mean()) / sd, np.arange(len(y)))
    out(
        f"movers 2017-2024 with a returning room: {len(y)} ({m['gsis_id'].n_unique()} players); mean share {y.mean():.3f}, sd {y.std():.3f}; overlap mean {ov.mean():+.3f}, sd {sd:.3f}"
    )
    X = np.column_stack([np.ones(len(y)), base])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    out(f"base: share = {b[0]:+.3f} {b[1]:+.3f} last share {b[2]:+.3f} vacated {b[3]:+.3f} TE")
    out("\nMAIN: overlap's coefficient beside last share, vacated and TE")
    out(f"  {f_ci(res, 100, ' points of target share')} per sd of overlap")

    rng = np.random.default_rng(SEED)
    cp = []
    for _ in range(COPIES):
        sh = list(teams)
        for s in np.unique(m["season"].to_numpy()):
            i = np.flatnonzero(m["season"].to_numpy() == s)
            pool = [t for (ss_, t) in rooms if ss_ == s]
            for j in i:
                sh[j] = rng.choice([t for t in pool if t != teams[j]])
        o = overlap(m, rooms, sh, cc)
        o = np.where(np.isfinite(o), o, np.nanmean(o))
        cp.append(part.slope((o - o.mean()) / sd))
    out(
        f"  19 copies (another team's room): lowest {100 * min(cp):+.2f}, highest {100 * max(cp):+.2f}"
    )
    passed = res[0] < 0 and res[2] < 0 and res[0] < min(cp)
    out(f"  PASS RULE (negative, interval below 0, below all copies): {'YES' if passed else 'no'}")
    for s in np.unique(m["season"].to_numpy()):
        i = m["season"].to_numpy() == s
        out.season(
            "main",
            {
                int(s): 100
                * Partial(y[i], base[i], [np.zeros(i.sum(), int)]).slope((ov[i] - ov.mean()) / sd)
            },
        )
    out(
        "  by season (points): "
        + " ".join(f"{r['season'] % 100:02d}:{r['gain']:+.2f}" for r in out.seasons)
    )

    o2 = overlap(m, rooms, teams, raw)
    out(
        f"  sensitivity, raw (uncentred) cosine: {f_ci(part.slope_ci((o2 - np.nanmean(o2)) / np.nanstd(o2), np.arange(len(y))), 100, ' points')} per sd"
    )

    # second outcome: walk-forward squared error with and without overlap
    season = m["season"].to_numpy()
    se = {0: np.full(len(y), np.nan), 1: np.full(len(y), np.nan)}
    for k in (0, 1):
        Xk = np.column_stack([X, (ov - ov.mean()) / sd]) if k else X
        for t in range(2020, LAST + 1):
            tr, te = season < t, season == t
            beta = np.linalg.lstsq(Xk[tr], y[tr], rcond=None)[0]
            se[k][te] = (y[te] - Xk[te] @ beta) ** 2
    ok = np.isfinite(se[0])
    w = np.random.default_rng(SEED).multinomial(
        ok.sum(), np.full(ok.sum(), 1 / ok.sum()), size=DRAWS
    )
    g = 100 * (1 - (w @ se[1][ok]) / (w @ se[0][ok]))
    out(
        f"  walk-forward 2020-2024 ({ok.sum()} movers): squared error gain {100 * (1 - se[1][ok].sum() / se[0][ok].sum()):+.2f}% (90% {np.quantile(g, 0.05):+.2f} to {np.quantile(g, 0.95):+.2f})"
    )

    out("\nPLANTED (W37): another team's room, then -1.5 points per sd of that overlap")
    sh = [
        rng.choice([t for (ss_, t) in rooms if ss_ == s and t != t0])
        for s, t0 in zip(season, teams)
    ]
    fake = overlap(m, rooms, sh, cc)
    fake = np.where(np.isfinite(fake), fake, np.nanmean(fake))
    fz = (fake - fake.mean()) / sd
    for size in (-0.015, 0.0):
        yy = y - part.slope((ov - ov.mean()) / sd) * (ov - ov.mean()) / sd + size * fz
        r = Partial(yy, base, [one]).slope_ci(fz, np.arange(len(y)))
        out(f"  planted {100 * size:+.1f}: found {f_ci(r, 100, ' points')}")


def absence_test(out: Out, games: pl.DataFrame, wk: pl.DataFrame, pc: pl.DataFrame):
    out("\nCAUSAL: when a niche twin misses a game (player-season fixed effects)")
    ss = games.group_by("team", "season", "gsis_id").agg(
        usual=c("targets").sum() / c("team_tgt").sum()
    )
    wk1 = (
        wk.filter(c("w") == 1)
        .select("gsis_id", "season", "team", "position")
        .unique(["gsis_id", "season"], keep="first")
    )
    mates = (
        wk1.filter(c("position").is_in(["WR", "TE"]))
        .join(ss, on=["gsis_id", "season", "team"])
        .filter((c("usual") >= 0.05) & (c("season") >= 2017))
        .sort("season", "team", "gsis_id")
    )
    cc = [f"c_{k}" for k in KEYS]
    codev = {
        (r[0], r[1]): np.array(r[2:], float)
        for r in pc.select("gsis_id", "season", *cc).iter_rows()
    }
    g17 = games.filter(c("season") >= 2017).sort("season", "team", "game_id", "gsis_id")
    played = {
        (t, g): set(ids)
        for (t, g), ids in (
            (k, v["gsis_id"].to_list()) for k, v in g17.group_by(["team", "game_id"])
        )
    }
    room: dict = {}
    for r in mates.iter_rows(named=True):
        room.setdefault((r["team"], r["season"]), []).append((r["gsis_id"], r["usual"]))
    pairs = []
    for key, men in room.items():
        for i, _ in men:
            for j, _u in men:
                if i != j and (i, key[1]) in codev and (j, key[1]) in codev:
                    pairs.append(
                        ((i, j, key[1]), float(cosine(codev[(i, key[1])], codev[(j, key[1])])))
                    )
    vals = np.array([v for _, v in pairs])
    mu, sd = vals.mean(), vals.std()
    ov = {k: (v - mu) / sd for k, v in pairs}
    rows = []
    for r in g17.join(
        mates.select("gsis_id", "season", "team"), on=["gsis_id", "season", "team"]
    ).iter_rows(named=True):
        i, s, t = r["gsis_id"], r["season"], r["team"]
        if (i, s) not in codev or r["team_tgt"] <= 0:
            continue
        absent = [(j, u) for j, u in room[(t, s)] if j != i and j not in played[(t, r["game_id"])]]
        V = sum(u for _, u in absent)
        W = sum(u * ov.get((i, j, s), 0.0) for j, u in absent)
        rows.append(
            (
                i,
                t,
                s,
                r["targets"] / r["team_tgt"],
                V,
                W,
                [(u, ov.get((i, j, s))) for j, u in absent],
            )
        )
    y = np.array([x[3] for x in rows])
    V = np.array([x[4] for x in rows])
    W = np.array([x[5] for x in rows])
    ps = codes(
        np.array([x[0] for x in rows]),
        np.array([x[2] for x in rows]),
        np.array([x[1] for x in rows]),
    )
    ts = codes(np.array([x[1] for x in rows]), np.array([x[2] for x in rows]))
    part = Partial(y, V[:, None], [ps])
    res = part.slope_ci(W, ts)
    plain = Partial(y, W[:, None], [ps]).slope_ci(V, ts)
    out(
        f"  player-games {len(y)}; with a room mate out {int((V > 0).sum())}; mean absent share {V[V > 0].mean():.3f}; overlap sd {sd:.2f}"
    )
    out(f"  plain: a game's share rises {f_ci(plain, 1, '')} per unit of absent share")
    out(f"  overlap's interaction: {f_ci(res, 1, '', 3)} of the absent share per sd of overlap")
    out(
        f"  reads as niche competition (above 0, interval above 0): {'YES' if res[1] > 0 else 'no'}"
    )

    # planted: overlap shuffled among pairs, then +0.10 per sd
    rng = np.random.default_rng(SEED)
    keys = list(ov)
    perm = dict(zip(keys, rng.permutation(np.array([ov[k] for k in keys]))))
    look = []
    for x in rows:
        i, t, s = x[0], x[1], x[2]
        look.append((i, t, s))
    W2 = []
    # rebuild W with shuffled overlap, in the same row order
    it = iter(
        g17.join(
            mates.select("gsis_id", "season", "team"), on=["gsis_id", "season", "team"]
        ).iter_rows(named=True)
    )
    for r in it:
        i, s, t = r["gsis_id"], r["season"], r["team"]
        if (i, s) not in codev or r["team_tgt"] <= 0:
            continue
        W2.append(
            sum(
                u * perm.get((i, j, s), 0.0)
                for j, u in room[(t, s)]
                if j != i and j not in played[(t, r["game_id"])]
            )
        )
    W2 = np.array(W2)
    obs_b = part.slope(W)
    for size in (0.10, 0.0):
        yy = y - obs_b * demeaned(W, ps) + size * W2
        r = Partial(yy, V[:, None], [ps]).slope_ci(W2, ts)
        out(f"  planted {size:+.2f}: found {f_ci(r, 1, '', 3)}")


def demeaned(v: np.ndarray, g: np.ndarray) -> np.ndarray:
    return v - (np.bincount(g, v) / np.bincount(g))[g]


def main() -> None:
    out = Out("d11_i735")
    games, wk = load()
    pc = player_codes(history())
    m, room = movers(games, wk, pc)
    mover_test(out, m, room)
    absence_test(out, games, wk, pc)
    out.save()


if __name__ == "__main__":
    main()
