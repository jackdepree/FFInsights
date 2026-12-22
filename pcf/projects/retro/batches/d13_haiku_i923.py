# ruff: noqa: E501, I001, B905
"""D13 Haiku, I923: injury aftershocks (new onsets only). Design and pass rule: D13_haiku_bets.md (committed first)."""

from __future__ import annotations

import numpy as np
import polars as pl

from d13h_common import B, COPIES, SEED, Out, c, f_ci, gain_ci, ols, rd

O = Out("d13_haiku_i923")
GROUPS = {"QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5, "DL": 4, "LB": 3, "DB": 4}
MAP = {"CB": "DB", "FS": "DB", "SS": "DB", "S": "DB", "DE": "DL", "DT": "DL", "NT": "DL", "OLB": "LB", "ILB": "LB", "MLB": "LB",
       "T": "OL", "G": "OL", "C": "OL", "FB": "RB"}
LAGS = 6


def build() -> pl.DataFrame:
    a = rd(B + "interim/availability/player_games.parquet")
    a = a.filter(c("game_id").str.split("_").list.get(1).cast(pl.Int32) <= pl.when(c("season") <= 2020).then(17).otherwise(18))
    a = a.with_columns(grp=c("position").replace(MAP)).filter(c("grp").is_in(list(GROUPS)))
    a = a.with_columns(snaps=c("offense_snaps").fill_null(0) + c("defense_snaps").fill_null(0), out=(c("report_status") == "Out"))
    # a team's game number among the games its players have rows for
    gn = a.select("team", "season", "game_id", "week").unique().sort("team", "season", "week").with_columns(g=pl.int_range(pl.len()).over("team", "season") + 1)
    a = a.join(gn.select("team", "season", "game_id", "g"), on=["team", "season", "game_id"])
    tot = a.group_by("gsis_id", "team", "season", "grp").agg(tot=c("snaps").sum()).with_columns(rk=c("tot").rank("ordinal", descending=True).over("team", "season", "grp"))
    k = pl.DataFrame({"grp": list(GROUPS), "k": list(GROUPS.values())})
    st = tot.join(k, on="grp").filter(c("rk") <= c("k")).select("gsis_id", "team", "season", "grp")
    a = a.join(st, on=["gsis_id", "team", "season", "grp"]).sort("gsis_id", "team", "season", "g")
    a = a.with_columns(prev_out=c("out").shift(1).over("gsis_id", "team", "season").fill_null(False))
    a = a.with_columns(onset=(c("out") & ~c("prev_out")).cast(pl.Float64))
    a = a.with_columns(on_g=pl.when(c("onset") > 0).then(c("g")))
    a = a.with_columns(last_on=c("on_g").shift(1).forward_fill().over("gsis_id", "team", "season"))
    a = a.with_columns(fresh=((c("onset") > 0) & (c("last_on").is_null() | (c("g") - c("last_on") > LAGS))).cast(pl.Float64))
    cnt = a.group_by("team", "season", "grp", "g").agg(y=c("onset").sum(), yn=c("fresh").sum())
    games = gn.select("team", "season", "g").unique()
    grid = games.join(pl.DataFrame({"grp": list(GROUPS)}), how="cross")
    f = grid.join(cnt, on=["team", "season", "grp", "g"], how="left").with_columns(c("y", "yn").fill_null(0.0)).sort("team", "season", "grp", "g")
    return f


def add_lags(f: pl.DataFrame, y: str = "y") -> pl.DataFrame:
    f = f.with_columns([c(y).shift(k).over("team", "season", "grp").fill_null(0.0).alias(f"L{k}") for k in range(1, LAGS + 1)])
    return f.with_columns(C=sum(c(f"L{k}") / k for k in range(1, 5)))


def baseline_cols(f: pl.DataFrame) -> pl.DataFrame:
    """Group league rate and the team-group's own earlier-season rate (shrunk), from earlier seasons only."""
    tg = f.group_by("team", "season", "grp").agg(r=c("y").mean(), n=pl.len())
    lg = tg.group_by("season", "grp").agg(lr=c("r").mean())
    # earlier seasons' league group rate (expanding mean over seasons before)
    lg = lg.sort("grp", "season").with_columns(gl=c("lr").cum_sum().over("grp") - c("lr")).with_columns(gl=c("gl") / (c("season") - 2013).clip(lower_bound=1))
    tg = tg.sort("team", "grp", "season").with_columns(ps=(c("r") * c("n")).cum_sum().over("team", "grp") - c("r") * c("n"), pn=c("n").cum_sum().over("team", "grp") - c("n"))
    tg = tg.join(lg.select("season", "grp", "gl"), on=["season", "grp"]).with_columns(tr=(c("ps") + 300 * c("gl")) / (c("pn") + 300))
    return f.join(tg.select("team", "season", "grp", "gl", "tr"), on=["team", "season", "grp"])


def design(f: pl.DataFrame, extra: list[str]) -> np.ndarray:
    g = f["g"].to_numpy().astype(float)
    cols = [np.ones(f.height), f["gl"].to_numpy(), f["tr"].to_numpy(), g / 17, (g / 17) ** 2]
    cols += [(f["grp"] == k).to_numpy().astype(float) for k in GROUPS if k != "QB"]
    cols += [f[e].to_numpy() for e in extra]
    return np.column_stack(cols)


def walk_gain(f: pl.DataFrame, extra: list[str], first: int = 2015):
    ea, eb, keys, seas = [], [], [], []
    for T in range(first, 2025):
        tr, te = f.filter(c("season") < T), f.filter(c("season") == T)
        b0, b1 = ols(design(tr, []), tr["y"].to_numpy()), ols(design(tr, extra), tr["y"].to_numpy())
        y = te["y"].to_numpy()
        eb.append((y - design(te, []) @ b0) ** 2)
        ea.append((y - design(te, extra) @ b1) ** 2)
        keys.append((te["team"] + te["season"].cast(pl.Utf8)).hash().to_numpy() % (2**31))
        seas.append(np.full(te.height, T))
    ea, eb, keys, seas = map(np.concatenate, (ea, eb, keys, seas))
    by = {int(s): float(1 - ea[seas == s].sum() / eb[seas == s].sum()) for s in np.unique(seas)}
    return gain_ci(ea, eb, keys), by


def shuffled(f: pl.DataFrame, seed: int) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    f = f.sort("team", "season", "grp", "g")
    keys = f.select(pl.struct("team", "season", "grp").rank("dense").alias("k"))["k"].to_numpy()
    y = f["y"].to_numpy().copy()
    out = y.copy()
    order = np.argsort(keys, kind="stable")
    ks = keys[order]
    cut = np.flatnonzero(np.diff(ks)) + 1
    for idx in np.split(order, cut):
        out[idx] = rng.permutation(y[idx])
    return add_lags(f.with_columns(y=pl.Series(out)))


def lag_coefs(f: pl.DataFrame) -> np.ndarray:
    return ols(design(f, [f"L{k}" for k in range(1, LAGS + 1)]), f["y"].to_numpy())[-LAGS:]


def omori(f: pl.DataFrame, keys: np.ndarray | None = None, ps=np.linspace(-0.5, 3.0, 15)) -> float:
    """The decay exponent p: y on controls plus sum_k k^-p L_k, best p on a grid (least squared error)."""
    L = np.column_stack([f[f"L{k}"].to_numpy() for k in range(1, LAGS + 1)])
    D = design(f, [])
    y = f["y"].to_numpy()
    best, bp = np.inf, np.nan
    ks = np.arange(1, LAGS + 1)
    for p in ps:
        s = L @ (ks.astype(float) ** (-p))
        X = np.column_stack([D, s])
        b = ols(X, y)
        e = float(((y - X @ b) ** 2).sum())
        if e < best:
            best, bp = e, float(p)
    return bp


def main() -> None:
    f = baseline_cols(add_lags(build()))
    O(f"== I923: {f.height:,} team-group-games, {f['season'].min()}-{f['season'].max()}; starters by group {GROUPS}; mean new onsets a game {f['y'].mean():.4f}")
    O(f"   by group: " + ", ".join(f"{g} {f.filter(c('grp') == g)['y'].mean():.3f}" for g in GROUPS))
    # raw lag bumps with controls, all data
    b = lag_coefs(f)
    O("   extra onsets in a game per onset k games before (controls: group, team-group history, week):", ", ".join(f"k{k + 1} {v:+.4f}" for k, v in enumerate(b)))
    for lab, q in (("2013-2018", f.filter(c("season") <= 2018)), ("2019-2024", f.filter(c("season") >= 2019))):
        bq = lag_coefs(q)
        O(f"   {lab}: lag-1 {bq[0]:+.4f}, lags 1-4 mean {bq[:4].mean():+.4f}")
    # added after the first run (not in the odds): lags 2-4 were positive and lag 1 negative; is it the same man returning and going out again?
    def lag24(q: pl.DataFrame, tgt: str) -> np.ndarray:
        q = q.with_columns(y=c(tgt))
        return lag_coefs(q)
    rng0 = np.random.default_rng(SEED + 3)
    tsk = f.select(pl.struct("team", "season").rank("dense").alias("k"))["k"].to_numpy()
    mem = [np.flatnonzero(tsk == i) for i in range(tsk.max() + 1)]
    for tgt, lab in (("y", "all onsets"), ("yn", "first onsets only (no onset by the same man in the 6 games before)")):
        est = lag24(f, tgt)
        bs = []
        for _ in range(100):
            pick = rng0.integers(0, len(mem), len(mem))
            bs.append(lag24(f[np.concatenate([mem[i] for i in pick])], tgt))
        bs = np.array(bs)
        m24 = est[1:4].mean()
        bm = bs[:, 1:4].mean(axis=1)
        O(f"   [added after the run] target = {lab}: lag-1 {est[0]:+.4f} (90% {np.quantile(bs[:, 0], 0.05):+.4f} to {np.quantile(bs[:, 0], 0.95):+.4f}); lags 2-4 mean {m24:+.4f} ({np.quantile(bm, 0.05):+.4f} to {np.quantile(bm, 0.95):+.4f}); base {f[tgt].mean():.4f}")
    # decay exponent with a team-season resample
    p0 = omori(f)
    rng = np.random.default_rng(SEED)
    ts = f.select(pl.struct("team", "season").rank("dense").alias("k"))["k"].to_numpy()
    nts = ts.max() + 1
    members = [np.flatnonzero(ts == i) for i in range(nts)]
    ps = []
    for _ in range(150):
        pick = rng.integers(0, nts, nts)
        idx = np.concatenate([members[i] for i in pick])
        ps.append(omori(f[idx.tolist()] if False else f[idx]))
    ps = np.array(ps)
    O(f"   decay exponent p (excess ~ k^-p; best of grid -0.5..3.0): {p0:+.2f} (90% {np.quantile(ps, 0.05):+.2f} to {np.quantile(ps, 0.95):+.2f}; 150 resamples of team-seasons)")
    # walk-forward gain with the cluster term
    g, by = walk_gain(f, ["C"])
    O(f"   cluster term C = sum L_k / k (k 1-4): walk-forward gain in squared error, test 2015-2024: {f_ci(g, 100, '%')}")
    O("   by season: " + ", ".join(f"{s} {100 * v:+.2f}" for s, v in by.items()))
    O.season("cluster", by)
    for lab, lo, hi in (("2013-2018 (test 2015-2018)", 2015, 2018), ("2019-2024", 2019, 2024)):
        gg, _ = walk_gain(f.filter(c("season") <= hi), ["C"], first=lo) if lo >= 2015 else (None, None)
        O(f"   {lab}: {f_ci(gg, 100, '%')}")
    # copies
    cp = []
    for k in range(COPIES):
        fc = baseline_cols(shuffled(f.select("team", "season", "grp", "g", "y"), SEED + k))
        gc, _ = walk_gain(fc, ["C"])
        cp.append(gc[0])
    O(f"   19 shuffled copies (each team-group-season's onsets permuted across games): gain best {100 * max(cp):+.2f}%, mean {100 * np.mean(cp):+.2f}%")
    # W37 planted: in a copy world, plant 5% extra chance of an onset after an onset
    fc = baseline_cols(shuffled(f.select("team", "season", "grp", "g", "y"), SEED + 99))
    bc = lag_coefs(fc)
    rng = np.random.default_rng(SEED + 7)
    yp = fc["y"].to_numpy() + ((fc["L1"].to_numpy() > 0) & (rng.random(fc.height) < 0.05)).astype(float)
    fp = add_lags(fc.with_columns(y=pl.Series(yp)))
    bp_ = lag_coefs(fp)
    O(f"   W37: copy world lag-1 {bc[0]:+.4f} (none planted); +5% planted after an onset: lag-1 {bp_[0]:+.4f}")
    gp, _ = walk_gain(fp, ["C"])
    O(f"        planted world gain {f_ci(gp, 100, '%')}")
    planted_ok = bp_[0] >= 0.03 and abs(bc[0]) < 0.01
    O(f"        planted check passes (>= +0.03 recovered, copy lag-1 within 0.01 of zero): {planted_ok}")
    # second outcome: the team's next-game offense miss
    try:
        import n4_common as N

        h = N.history("team-efficiency", "off_next3_ridge")
        tc = f.group_by("team", "season", "g").agg(C=c("C").sum())
        gm = f.select("team", "season", "g").unique()
        # map game number to game_id via the history's own order
        h = h.sort("team", "season", "week").with_columns(g=pl.int_range(pl.len()).over("team", "season") + 1)
        x = h.join(tc, on=["team", "season", "g"], how="inner").filter(c("season") >= 2016)
        xc, yc = (x["C"] - x["C"].mean()).to_numpy(), (x["miss"] - x["miss"].mean()).to_numpy()
        key = (x["season"] * 100 + x["week"]).to_numpy()
        from d13h_common import slope_ci

        s = slope_ci(xc, yc, key)
        O(f"   second outcome: team's offense miss (EPA a play) on its groups' summed cluster term: {f_ci(s, 1, '', 4)}; {x.height:,} team-games, 2016-2024")
    except Exception as e:  # noqa: BLE001
        O(f"   second outcome could not be read: {type(e).__name__}: {str(e)[:120]}")
    # verdict lines
    O("== pass rule: exponent interval above zero:", bool(np.quantile(ps, 0.05) > 0), "| gain >= 2% with interval above zero:", bool(g[0] >= 0.02 and g[1] > 0), "| beats best copy:", bool(g[0] > max(cp)), "| planted check:", planted_ok)
    O.save()


if __name__ == "__main__":
    main()
