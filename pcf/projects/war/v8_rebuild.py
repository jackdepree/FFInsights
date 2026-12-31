# ruff: noqa: E501
"""Version 8 against version 7, rebuilt with no code from the package (V8_RULES.md, lines 1, 3, 4,
5 and 7, and the side finding). pandas and numpy on the play table's files (`tables/play/pbp`) and the two saved runs.

    python projects/war/v8_rebuild.py <version 8 run id>
"""

import glob
import os
import sys

import numpy as np
import pandas as pd

DATA = os.environ["PCF_DATA_DIR"]
V7, V8 = "2793e2786d7645f1a76142f18ca3629c", sys.argv[1]
SEASONS = range(2016, 2025)
COLS = ["game_id", "season", "week", "season_type", "posteam", "defteam", "play_type", "epa",
        "two_point_attempt", "passer_player_id", "receiver_player_id", "rusher_player_id"]  # fmt: skip


def run(rid, name):
    return pd.read_parquet(f"{DATA}/outputs/war/{rid}/{name}.parquet")


def plays():
    p = pd.concat(
        pd.read_parquet(f, columns=COLS)
        for s in SEASONS
        for f in glob.glob(f"{DATA}/tables/play/pbp/season={s}/*.parquet")
    )
    p = p[(p.season_type == "REG") & p.play_type.isin(["pass", "run"]) & (p.two_point_attempt.fillna(0) == 0) & p.epa.notna()]
    old = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
    return p.assign(posteam=p.posteam.replace(old), defteam=p.defteam.replace(old))


def own_base(p):
    """Each unit-game's value a play, last season's (`uv0`) and the season to date before it."""
    out = []
    for side, team, sign in (("o", "posteam", 1.0), ("d", "defteam", -1.0)):
        g = p.groupby([team, "season", "week", "game_id"]).epa.agg(["sum", "size"]).reset_index()
        g = g.rename(columns={team: "team"}).assign(side=side)
        g["sum"] *= sign
        out.append(g)
    g = pd.concat(out).sort_values(["team", "side", "season", "week"]).reset_index(drop=True)
    by = g.groupby(["team", "side", "season"])
    k = by["size"].cumsum() - g["size"]
    e = by["sum"].cumsum() - g["sum"]
    last = by[["sum", "size"]].sum().reset_index()
    last["uv0"] = last["sum"] / last["size"]
    last["season"] += 1
    g = g.merge(last[["team", "side", "season", "uv0"]], on=["team", "side", "season"], how="left")
    k, e = k.to_numpy(), e.to_numpy()
    g["std"] = np.where(k > 0, e / np.maximum(k, 1), g.uv0)
    g["uvg"] = g["sum"] / g["size"]
    return g[["team", "game_id", "side", "uvg", "uv0", "std"]]


def fit(u, cols):
    """Each season 2018-2024 by least squares on the seasons before."""
    X = np.c_[np.ones(len(u)), u.side == "o", u[cols].to_numpy()].astype(float)
    y, out = u.uvg.to_numpy(), np.full(len(u), np.nan)
    for s in range(2018, 2025):
        tr, te = (u.season < s).to_numpy(), (u.season == s).to_numpy()
        out[te] = X[te] @ np.linalg.lstsq(X[tr], y[tr], rcond=None)[0]
    return out


def opponent(u, own):
    """Defenses refit on their own forecast, the other offense's and (2020 on) its quarterback."""
    d = u.assign(own=own)
    off = d[d.side == "o"][["game_id", "team", "own", "qb"]].rename(columns={"team": "other", "own": "opp", "qb": "opp_qb"})
    x = d.reset_index().merge(off, on="game_id", how="left")
    x = x[(x.other != x.team) & (x.side == "d")]
    final, weights = d.own.to_numpy().copy(), {}
    for s in range(2019, 2025):
        cols = ["own", "opp"] + (["opp_qb"] if s >= 2020 else [])
        ok = x.opp.notna()
        tr, te = x[ok & (x.season < s)], x[ok & (x.season == s)]
        X = np.c_[np.ones(len(tr)), tr[cols].to_numpy()]
        b = np.linalg.lstsq(X, tr.uvg.to_numpy(), rcond=None)[0]
        final[te["index"].to_numpy()] = np.c_[np.ones(len(te)), te[cols].to_numpy()] @ b
        weights[s] = (dict(zip(cols, b[1:], strict=True)), len(tr))
    return final, weights


def share(y, a, b, unit, seed):
    """(share of a's squared error b removes, 5%, 95%), `unit` resampled."""
    g = pd.DataFrame({"u": unit, "a": (y - a) ** 2, "b": (y - b) ** 2}).groupby("u")[["a", "b"]].sum().to_numpy()
    pick = np.random.default_rng(seed).integers(0, len(g), (4000, len(g)))
    lo, hi = np.quantile(1 - g[pick, 1].sum(1) / g[pick, 0].sum(1), [0.05, 0.95])
    return f"{100 * (1 - g[:, 1].sum() / g[:, 0].sum()):+.3f}% (90% {100 * lo:+.3f} to {100 * hi:+.3f})"


def errors(p):
    print("== line 7: the forecasts and errors rebuilt ==")
    a, b = run(V7, "units"), run(V8, "units")
    print("version 8's units columns:", list(b.columns))
    keys = ["game_id", "team", "side"]
    u = b.merge(own_base(p), on=keys, how="left", validate="1:1")
    u = u.merge(a[keys + ["mean", "Pg", "P820", "Pgu", "qb", "own"]], on=keys, suffixes=("", "_7"), validate="1:1")
    print(f"unit-games {len(u)} (version 7: {len(a)}); largest gap in actual {np.abs(u.uvg - u.actual).max():.1e}")
    for k in ("Pg", "P820", "Pgu", "qb"):
        print(f"  {k} against version 7's: largest gap {np.abs(u[k] - u[f'{k}_7']).max():.1e}")
    # the fits need the training rows of 2017, which the saved tables leave out: add them
    early = EARLY.merge(own_base(p), on=keys, how="left")
    full = pd.concat([early, u], ignore_index=True).drop(columns=["own", "opp", "opp_qb", "mean"])
    cols = ["uv0", "std", "Pg", "P820", "Pgu", "qb"]
    own = fit(full, cols)
    final, _ = opponent(full, own)
    full["f"] = final
    u = u.merge(full[keys + ["f"]], on=keys, validate="1:1")
    print(f"my forecast against version 8's saved: largest gap {np.abs(u.f - u['mean']).max():.1e}")
    y = u.uvg.to_numpy()
    for label, side in (("offense", "o"), ("defense", "d")):
        for name, seasons in [("2020-24", range(2020, 2025)), ("without 2021", [2020, 2022, 2023, 2024]), *[(str(s), [s]) for s in range(2018, 2025)]]:
            q = ((u.side == side) & u.season.isin(seasons)).to_numpy()
            print(f"  {label} {name}: {share(y[q], u.mean_7.to_numpy()[q], u.f.to_numpy()[q], u.team.to_numpy()[q], 11)}")
    for label, side in (("offense", "o"), ("defense", "d")):
        q = (u.side == side).to_numpy()
        for what, v in (("v7", u.mean_7), ("v8", u.f)):
            print(f"  {label} {what}: root mean squared error by season "
                  + ", ".join(f"{s} {np.sqrt(np.mean((y - v.to_numpy())[q & (u.season == s).to_numpy()] ** 2)):.4f}" for s in range(2018, 2025)))
    print("\n== side finding: the opponent step's weights (defense), by the season forecast ==")
    for what, t in (("v7", a), ("v8", b.rename(columns={"actual": "uvg"}))):
        t = t.assign(uvg=t.actual if "actual" in t else t.uvg)
        for s in range(2019, 2026):
            x = t[(t.side == "d") & (t.season < s) & t.opp.notna()]
            cols = ["own", "opp"] + (["opp_qb"] if s >= 2020 else [])
            X = np.c_[np.ones(len(x)), x[cols].to_numpy()]
            w = np.linalg.lstsq(X, x.uvg.to_numpy(), rcond=None)[0][1:]
            label = str(s) if s < 2025 else "all seasons"
            print(f"  {what} {label}: " + ", ".join(f"{k} {v:+.2f}" for k, v in zip(cols, w, strict=True)) + f" (n {len(x)})")


def history():
    print("\n== line 3: the player-value history ==")
    a, b = run(V7, "history"), run(V8, "history")
    keys = ["gsis_id", "season", "side"]
    j = a.merge(b, on=keys, suffixes=("_7", "_8"), validate="1:1")
    print(f"rows {len(a)} and {len(b)}, matched {len(j)}")
    for k in a.columns:
        if k in keys:
            continue
        x, y = j[f"{k}_7"], j[f"{k}_8"]
        if x.dtype.kind == "f":
            d = np.abs(x - y)
            same = (d.fillna(0).max() < 1e-12) and (x.isna() == y.isna()).all()
            note = f"largest gap {d.max():.2e}"
        else:
            same, note = bool((x.astype(str) == y.astype(str)).all()), ""
        if not same:
            print(f"  DIFFERS {k}: {int((np.abs(x - y) > 1e-9).sum()) if x.dtype.kind == 'f' else int((x != y).sum())} rows {note}")
        else:
            print(f"  same {k}")


def counts(p):
    print("\n== line 4: play counts ==")
    v = pd.read_parquet(f"{DATA}/outputs/voe/{VOE}/history.parquet")
    v = v[v.season.isin(SEASONS)]
    now = []
    for job, kind, who in (("qb", "pass", "passer_player_id"), ("receiver", "pass", "receiver_player_id"), ("back", "run", "rusher_player_id")):
        n = p[p.play_type == kind].dropna(subset=[who]).groupby([who, "season"]).size().rename("now").reset_index()
        now.append(n.rename(columns={who: "gsis_id"}).assign(job=job))
    now = pd.concat(now)
    pooled = pd.concat(now.assign(season=now.season + b, now=now.now * w) for b, w in ((0, 1.0), (1, 0.5), (2, 0.25)))
    pooled = pooled.groupby(["gsis_id", "season", "job"]).now.sum().rename("pooled").reset_index()
    x = v.merge(pooled, on=["gsis_id", "season", "job"], how="left").merge(now, on=["gsis_id", "season", "job"], how="left")
    off = x[x.job.isin(["qb", "back", "receiver"])]
    gap = np.abs(off.chances - off.pooled)
    print(f"offense rows {len(off)}: VOE's saved chances equal my pooled counts in {np.mean(gap < 1e-9):.2%}; largest gap {gap.max():.2f}")
    m = off[(off.now >= 60) & (off.season >= 2018)]
    print(f"  saved chances over this season's plays, 60+ plays since 2018: median {np.median(m.chances / m.now):.2f}")
    on = pd.read_parquet(f"{DATA}/interim/voe/on_field.parquet", columns=["game_id", "play_id", "gsis_id", "side"])
    vp = pd.read_parquet(f"{DATA}/interim/voe/plays.parquet", columns=["game_id", "play_id", "season", "play_type"])
    d = on[on.side == "defense"].merge(vp, on=["game_id", "play_id"])
    snaps = d.groupby(["gsis_id", "season", "play_type"]).size().rename("n").reset_index()
    for job, kind in (("rush", "pass"), ("cover", "pass"), ("run_d", "run")):
        q = x[x.job == job].merge(snaps[snaps.play_type == kind], on=["gsis_id", "season"], how="left")
        print(f"  {job}: saved chances equal this season's snaps in {np.mean(np.abs(q.chances - q.n.fillna(0)) < 1e-9):.2%} of {len(q)} rows")


def board():
    print("\n== line 5 and the board ==")
    build = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
    a, b = pd.read_csv(f"{build}/board_2024_v4.csv"), pd.read_csv(f"{build}/board_2024_v5.csv")
    keys = ["name", "grp", "team"]
    j = a.merge(b, on=keys, suffixes=("_7", "_8"), validate="1:1")
    print(f"rows {len(a)} and {len(b)}, matched {len(j)}")
    for k in a.columns:
        if k not in keys and k not in ("voe_war", "disagree", "flag"):
            x, y = j[f"{k}_7"], j[f"{k}_8"]
            n = int((~((x == y) | (x.isna() & y.isna()))).sum())
            if n:
                print(f"  DIFFERS {k}: {n} rows")

    def flag(t, season, voe):
        r = lambda col: t.groupby("grp")[col].rank(method="average") / t.groupby("grp")[col].transform("size")  # noqa: E731
        d = r(season) - r(voe)
        return d, d.abs() >= 0.4 - 1e-9

    d, f = flag(b, "war_season", "voe_war")
    print(f"  my flags against the file's: {int((f != b.flag).sum())} rows differ; largest gap in disagree {np.abs(d - b.disagree).max():.1e}")
    _, timing = flag(a, "war_season", "voe_war")
    print(f"  flags: version 7's file {int(a.flag.sum())}; version 7's values, flagged on its final war_season {int(timing.sum())}; version 8 {int(b.flag.sum())}")
    print(f"  version 7 -> final season value: {int((timing & ~a.flag).sum())} added, {int((~timing & a.flag).sum())} removed")
    j = j.assign(move=j.voe_war_8 - j.voe_war_7)
    print(f"  total changed flags v7 -> v8: {int((j.flag_7 != j.flag_8).sum())} ({int((~j.flag_7 & j.flag_8).sum())} added, {int((j.flag_7 & ~j.flag_8).sum())} removed)")
    print(f"  VOE column changed (at 3 decimals): {int((j.move.abs() > 5e-4).sum())} of {len(j)}; by group {j[j.move.abs() > 5e-4].grp.value_counts().to_dict()}")
    top = j.reindex(j.move.abs().sort_values(ascending=False).index).head(20)
    print("  the 20 largest movers (VOE column, wins):")
    print(top[["name", "grp", "war_season_8", "war_forward_8", "voe_war_7", "voe_war_8", "disagree_7", "disagree_8", "flag_7", "flag_8"]].to_string(index=False, float_format="%.2f"))


if __name__ == "__main__":
    P = plays()
    # 2017's unit-games, training rows of the first forecasts, saved by v8_checks.py
    EARLY = pd.read_parquet(os.environ["V8_EARLY"])
    VOE = os.environ["V8_VOE_RUN"]
    errors(P)
    history()
    counts(P)
    board()
