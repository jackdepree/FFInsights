# ruff: noqa: E501
"""H388, the receivers' charge for checkdowns (RULES.md).
python projects/war/checkdowns/charge.py plant        planted check, no real answer read
python projects/war/checkdowns/charge.py open [fallback]"""
import sys

import numpy as np
import polars as pl
import scipy.sparse as sp

import common as C

c = pl.col
CS = [0, 0.1, 0.25, 0.5, 1, 2, 4]
DS = [0, 0.25, 0.5, 0.75, 1]
POS = ["WR", "TE"]
SCORED = range(2018, 2024)


def build():
    """Per receiver-season (today's rating, charge parts, team), and per season the dropback x player shares."""
    seasons, mats = [], {}
    d = C.dropbacks()
    check = d.filter(C.KINDS["D1"]).select("game_id", "play_id", cd=pl.lit(True))
    for y in C.YEARS:
        p = pl.read_parquet(C.one("pbp", y), columns=["season_type", "game_id", "play_id", "posteam", "play_type", "epa", "two_point_attempt", "qb_dropback", "receiver_player_id"])
        p = p.filter((c("season_type") == "REG") & c("play_type").is_in(["pass", "run"]) & (c("two_point_attempt").fill_null(0) == 0) & c("epa").is_not_null() & c("epa").is_not_nan())
        p = p.with_columns(c("play_id").cast(pl.Int64), c("posteam").replace(C.FRANCHISE))
        pa = pl.read_parquet(C.one("participation", y), columns=["nflverse_game_id", "play_id", "offense_players"]).with_columns(c("play_id").cast(pl.Int64))
        pos = pl.read_parquet(C.one("rosters", y), columns=["gsis_id", "position"]).drop_nulls().sort("gsis_id", "position").unique("gsis_id", keep="first", maintain_order=True)
        on = p.join(pa.unique(["nflverse_game_id", "play_id"]), left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "play_id"]).with_columns(gsis_id=c("offense_players").str.split(";")).explode("gsis_id")
        on = on.join(pos, on="gsis_id").filter(c("position").is_in(POS)).select("game_id", "play_id", "posteam", "gsis_id", "position", "qb_dropback")
        meta = on.group_by("gsis_id").agg(n=pl.len(), grp=c("position").first(), team=c("posteam").mode().sort().first())
        tg = p.filter((c("qb_dropback") == 1) & c("receiver_player_id").is_not_null()).group_by(gsis_id="receiver_player_id").agg(k=pl.len(), e=c("epa").mean())
        m = meta.join(tg, on="gsis_id", how="left").with_columns(c("k").fill_null(0), c("e").fill_null(0))
        repl = m.filter(c("k") >= 50).group_by("grp").agg(repl=c("e").quantile(0.25))
        m = m.join(repl, on="grp").with_columns(today=pl.when(c("k") > 0).then((c("e") - c("repl")) * c("k") / c("n")).otherwise(0.0), season=pl.lit(y))
        db = d.filter(c("season") == y).select("game_id", "play_id", "fast").join(check, on=["game_id", "play_id"], how="left").with_columns(c("cd").fill_null(False))
        rows = on.filter(c("qb_dropback") == 1).with_columns(share=1 / pl.len().over("game_id", "play_id"))
        plays = rows.select("game_id", "play_id").unique().sort("game_id", "play_id").join(db, on=["game_id", "play_id"], how="inner", maintain_order="left").with_row_index("i")
        m = m.sort("gsis_id").with_row_index("j")
        rows = rows.join(plays.select("game_id", "play_id", "i"), on=["game_id", "play_id"]).join(m.select("gsis_id", "j"), on="gsis_id")
        M = sp.csr_matrix((rows["share"].to_numpy(), (rows["i"].to_numpy(), rows["j"].to_numpy())), shape=(plays.height, m.height))
        cd, fast = plays["cd"].to_numpy(), plays["fast"].to_numpy()
        team = plays.join(on.select("game_id", "play_id", "posteam").unique(["game_id", "play_id"]), on=["game_id", "play_id"], how="left", maintain_order="left")["posteam"].to_numpy()
        mats[y] = (M, cd, fast, team)
        m = m.with_columns(A=pl.Series(M.T @ (cd & ~fast).astype(float)), B=pl.Series(M.T @ (cd & fast).astype(float)))
        tq = p.filter(c("qb_dropback") == 1).group_by(team="posteam").agg(tq=c("epa").mean())
        seasons.append(m.join(tq, on="team", how="left"))
    return pl.concat(seasons, how="diagonal_relaxed"), mats


def pairs(m):
    """Men with 200+ plays on the field in s and s+1, same position. Values are centred by season and position first."""
    q = m.filter(c("n") >= 200).with_columns(X0=(c("A") + c("B")) / c("n"), Xf=c("B") / c("n"))
    q = q.with_columns(team_A=(c("A").sum() / c("n").sum()).over("season", "team"), team_B=(c("B").sum() / c("n").sum()).over("season", "team"))
    q = q.with_columns(a=c("A") / c("n"), b=c("B") / c("n"))
    q = q.with_columns((c(k) - c(k).mean().over("season", "grp")).alias("z_" + k) for k in ("today", "a", "b"))
    q = q.with_columns(z_aw=(c("a") - c("team_A")), z_bw=(c("b") - c("team_B")))
    q = q.with_columns((c(k) - c(k).mean().over("season", "grp")) for k in ("z_aw", "z_bw"))
    keep = ["gsis_id", "season", "grp", "team", "n", "j", "today", "a", "b", "z_today", "z_a", "z_b", "z_aw", "z_bw", "tq"]
    q = q.select(keep)
    n = q.with_columns(season=c("season") - 1)
    j = q.join(n, on=["gsis_id", "season", "grp"], suffix="_n").sort("season", "grp", "gsis_id")
    return j.with_columns(mover=c("team") != c("team_n"))


def arrays(j):
    return {k: j[k].to_numpy() for k in j.columns}


def charged(a, coef, d, within=False, suf=""):
    ka, kb = ("z_aw", "z_bw") if within else ("z_a", "z_b")
    return a["z_today" + suf] - coef * (a[ka + suf] + (1 - d) * a[kb + suf])


def corr_stats(x, y, team, nt):
    return np.stack([np.bincount(team, v, nt) for v in (np.ones(len(x)), x, y, x * x, y * y, x * y)], 1)


def r_of(S):
    n, x, y, xx, yy, xy = np.moveaxis(S, -1, 0)
    return (xy - x * y / n) / np.sqrt((xx - x * x / n) * (yy - y * y / n))


def carry(a, x, y, mask, W=None):
    """WR and TE correlations averaged by pairs. W: (reps, teams) resampling weights."""
    team = np.unique(a["team"], return_inverse=True)[1]
    nt = team.max() + 1
    num, den = 0, 0
    for g in POS:
        k = mask & (a["grp"] == g)
        S = corr_stats(x[k], y[k], team[k], nt)
        S = S.sum(0) if W is None else W @ S
        num = num + S[..., 0] * r_of(S)
        den = den + S[..., 0]
    return num / den


def boot_weights(reps, nt=32, seed=3):
    return np.random.default_rng(seed).multinomial(nt, np.ones(nt) / nt, reps).astype(float)


def gain(a, x0, x1, y0, y1, mask, W=None):
    return carry(a, x1, y1, mask, W) - carry(a, x0, y0, mask, W)


def plant(a, fallback):
    rng = np.random.default_rng(11)
    mask = np.isin(a["season"], SCORED) & (np.ones(len(a["season"]), bool) if fallback else a["mover"])
    within = fallback
    X = charged(a, -1, 0, within) - a["z_today"]  # charge rate at d = 0
    Xn = charged(a, -1, 0, within, "_n") - a["z_today_n"]
    zx, sdt, rho, coef = np.zeros(len(X)), np.zeros(len(X)), np.zeros(len(X)), np.zeros(len(X))
    for g in POS:
        k = a["grp"] == g
        m = k & mask
        sdt[k] = a["z_today"][m].std()
        zx[k] = X[k] / X[m].std()
        rho[k] = np.corrcoef(a["z_today"][m], a["z_today_n"][m])[0, 1]
        coef[k] = 0.25 * a["z_today"][m].std() / X[m].std()
        print(f"  {g}: {m.sum()} pairs; today's real carry {rho[k][0]:.3f}; charge sd {X[m].std():.4f}, rating sd {a['z_today'][m].std():.4f}")
    zt = a["z_today"] / sdt
    x0, x1 = a["z_today"], a["z_today"] - coef * X

    def draw(beta, noise):
        y = rho * zt - beta * zx + np.sqrt(np.clip(1 - rho**2 - beta**2, 0, None)) * noise
        y0 = y * sdt
        return y0, y0 - coef * Xn

    noises = rng.standard_normal((2000, len(X)))

    def mean_gain(beta):
        return np.mean([gain(a, x0, x1, *draw(beta, e), mask) for e in noises])

    W = boot_weights(1000)
    for target in (0.0, 0.01, 0.03):
        lo, hi = -0.6, 0.6
        for _ in range(14):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if mean_gain(mid) < target else (lo, mid)
        beta = (lo + hi) / 2
        found, got, sim = [], [], np.random.default_rng(100)
        for _ in range(300):
            y0, y1 = draw(beta, sim.standard_normal(len(X)))
            boot = gain(a, x0, x1, y0, y1, mask, W)
            found.append(np.quantile(boot, 0.05) > 0)
            got.append(gain(a, x0, x1, y0, y1, mask))
        print(f"  planted {target:+.2f} (beta {beta:+.3f}, mean gain {mean_gain(beta):+.4f}, sd {np.std(got):.4f}): found {np.mean(found):.2f}", flush=True)


def with_charges(m, mats, rng, same_team):
    """The same number of charges, with their fast flags, on random dropbacks of the season (or of the same team)."""
    out = []
    for y in C.YEARS:
        M, cd, fast, team = mats[y]
        ncd, nfast = np.zeros(len(cd), bool), np.zeros(len(cd), bool)
        groups = [np.flatnonzero(team == t) for t in np.unique(team)] if same_team else [np.arange(len(cd))]
        for rows in groups:
            k, kf = cd[rows].sum(), (cd & fast)[rows].sum()
            pick = rng.choice(rows, k, replace=False)
            ncd[pick] = True
            nfast[pick[:kf]] = True
        x = m.filter(c("season") == y).sort("j")
        out.append(x.with_columns(A=pl.Series(M.T @ (ncd & ~nfast).astype(float)), B=pl.Series(M.T @ (nfast).astype(float))))
    return pl.concat(out, how="diagonal_relaxed")


def choose(a, within):
    """c and d for each scored pair, from the pairs that end by its season."""
    best = {}
    for s in SCORED:
        mask = a["season"] < s
        grid = [(carry(a, charged(a, k, d, within), charged(a, k, d, within, "_n"), mask), -k, -d, k, d) for k in CS for d in (DS if k else [0])]
        top = max(grid)
        best[s] = (top[3], top[4], top[0], carry(a, a["z_today"], a["z_today_n"], mask))
    return best


def values(a, best, within, d_off=False):
    x = a["z_today"].copy()
    y = a["z_today_n"].copy()
    for s, (k, d, *_) in best.items():
        r = a["season"] == s
        x[r] = charged(a, k, 0 if d_off else d, within)[r]
        y[r] = charged(a, k, 0 if d_off else d, within, "_n")[r]
    return x, y


def qb_out(a, v, suf, mask):
    out = v.copy()
    q = a["tq" + suf].astype(float)
    for s in np.unique(a["season"]):
        r = a["season"] == s
        q[r] = q[r] - q[r].mean()
    for g in POS:
        k = mask & (a["grp"] == g)
        X = np.column_stack([np.ones(k.sum()), q[k]])
        out[k] = v[k] - X @ np.linalg.lstsq(X, v[k], rcond=None)[0]
    return out


def rng90(a, x0, x1, y0, y1, mask, W):
    v = gain(a, x0, x1, y0, y1, mask)
    b = gain(a, x0, x1, y0, y1, mask, W)
    return v, np.quantile(b, 0.05), np.quantile(b, 0.95)


def f(t):
    return f"{t[0]:+.4f} ({t[1]:+.4f} to {t[2]:+.4f})"


def opened(m, mats, a):
    """The fallback (movers couldn't be seen, plant_charge.txt): all receivers, team checkdown rate taken off."""
    W = boot_weights(2000)
    mask = np.isin(a["season"], SCORED)
    t0, t1 = a["z_today"], a["z_today_n"]
    for within, label in ((True, "DECIDING: all receivers, team rate taken off"), (False, "shown: all receivers, raw charge (carries the team's habit: the trap)")):
        best = choose(a, within)
        x, y = values(a, best, within)
        print(f"\n{label}")
        print("  chosen (s: c, d, carry on earlier pairs: charged / today):", {s: (b[0], b[1], round(float(b[2]), 4), round(float(b[3]), 4)) for s, b in best.items()})
        print(f"  today's carry {carry(a, t0, t1, mask):.4f}; charged {carry(a, x, y, mask):.4f}; gain {f(rng90(a, t0, x, t1, y, mask, W))}")
        for g in POS:
            k = mask & (a["grp"] == g)
            print(f"    {g}: {k.sum()} pairs, today {np.corrcoef(t0[k], t1[k])[0, 1]:.4f}, charged {np.corrcoef(x[k], y[k])[0, 1]:.4f}")
        for s in SCORED:
            k = a["season"] == s
            print(f"    {s}->{s + 1}: {f(rng90(a, t0, x, t1, y, k, W))}")
        x0d, y0d = values(a, best, within, d_off=True)
        print(f"  discount alone (chosen d against d = 0, same c): {f(rng90(a, x0d, x, y0d, y, mask, W))}")
        qt0, qt1 = qb_out(a, t0, "", mask), qb_out(a, t1, "_n", mask)
        qx, qy = qb_out(a, x, "", mask), qb_out(a, y, "_n", mask)
        print(f"  team's quarterback EPA a dropback regressed out: today {carry(a, qt0, qt1, mask):.4f}, gain {f(rng90(a, qt0, qx, qt1, qy, mask, W))}")
        real = gain(a, t0, x, t1, y, mask)
        for same in (False, True):
            rng = np.random.default_rng(21)
            null = []
            for _ in range(200):
                an = arrays(pairs(with_charges(m, mats, rng, same)))
                assert (an["gsis_id"] == a["gsis_id"]).all()
                xn, yn = values(an, best, within)
                null.append(gain(an, an["z_today"], xn, an["z_today_n"], yn, mask))
            q = np.quantile(null, [0.05, 0.5, 0.95])
            if not same:
                q95 = q[2]
            print(f"  null, random dropbacks of the {'same team' if same else 'season'}: median {q[1]:+.4f}, 5th {q[0]:+.4f}, 95th {q[2]:+.4f}; share of draws at or above the real gain {np.mean(np.array(null) >= real):.2f}", flush=True)
        if within:
            v, lo, hi = rng90(a, t0, x, t1, y, mask, W)
            used = any(b[0] > 0 for b in best.values())
            call = "failed (never used)" if not used else "held" if lo > 0 and v > q95 else "failed" if hi < 0.01 else "unclear"
            print(f"  CALL: {call}")


def main():
    m, mats = build()
    j = pairs(m)
    a = arrays(j)
    print(f"pairs {j.height}, movers {int(a['mover'].sum())}, scored movers {int((a['mover'] & np.isin(a['season'], SCORED)).sum())}")
    if sys.argv[1] == "plant":
        for fallback in (False, True):
            print("\nfallback: all receivers, within team" if fallback else "\ndeciding: movers")
            plant(a, fallback)
    else:
        opened(m, mats, a)


if __name__ == "__main__":
    main()
