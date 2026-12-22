"""Step 5, range shapes: I1017 (touchdown share), I1020 (opening spread), I1018 (far tail),
I1016 (scenario blend), I1019 (simulated stat lines). Arguments pick parts, e.g. `1017 1020`."""

from __future__ import annotations

import importlib
import sys

import numpy as np
import od
import polars as pl

c = pl.col
KEYS = od.KEYS
HL = od.HALF_LIFE
r2 = importlib.import_module("round2")
fpl = r2.ladder.line_points


def wq(values: np.ndarray, weights: np.ndarray, taus) -> np.ndarray:
    """Weighted quantiles (midpoint positions, linear between)."""
    order = np.argsort(values)
    v, w = values[order], weights[order]
    at = (np.cumsum(w) - 0.5 * w) / w.sum()
    return np.interp(taus, at, v)


def pin(y: np.ndarray, q: np.ndarray, tau: float) -> np.ndarray:
    return np.maximum(tau * (y - q), (tau - 1) * (y - q))


def base_rows(f: pl.DataFrame) -> pl.DataFrame:
    """Position-and-tier q10/q50/q90 on R1 for the test weeks (the reproduced base)."""
    return od.ranges(f.select(*KEYS, "mean"), f)


# ------------------------------------------------------------------ I1017
def i1017(f: pl.DataFrame) -> None:
    x = r2.parts(f.with_columns(mean=c("r1")))
    d = x.with_columns(tdshare=((6 * c("m_td") + 4 * c("m_pass_td")) / c("r1")).clip(0, 1))
    d = d.with_columns(tdshare=pl.when(c("r1") > 1).then(c("tdshare")).otherwise(0.0).fill_null(0).fill_nan(0))
    print(f"\n== I1017: touchdown share of the projection, mean {d['tdshare'].mean():.3f}, sd {d['tdshare'].std():.3f}")
    od.column_test("I1017 TD share of projection", d, ["tdshare"])
    od.planted("I1017", d, ["tdshare"])
    on = od.on_rows_keys()
    for pos in (["QB"], ["RB"], ["WR", "TE"]):
        keep = c("position").is_in(pos)
        od.column_test(f"I1017 {'+'.join(pos)}", d, ["tdshare"], keep=keep,
                       score=on.join(d.filter(keep).select(KEYS), on=KEYS, how="semi"))


# ------------------------------------------------------------------ I1020
def i1020(f: pl.DataFrame) -> None:
    sp = od.spread_open().select("game_id", "team", "exp_margin")
    d = f.join(sp, on=["game_id", "team"], how="left", maintain_order="left")
    print("\n== I1020: the expected margin (opener 2023 on, Elo before) as a shape column, "
          "projection with the opener total")
    on = od.on_rows_keys()
    od.column_test("I1020 all positions", d, ["exp_margin"], mean="mean_open", how="team")
    for pos in (["QB"], ["RB"], ["WR", "TE"]):
        keep = c("position").is_in(pos)
        rows = on.join(d.filter(keep).select(KEYS), on=KEYS, how="semi")
        kw = dict(keep=keep, score=rows, mean="mean_open", how="team")
        od.column_test(f"I1020 {'+'.join(pos)}", d, ["exp_margin"], **kw)
        od.planted(f"I1020 {'+'.join(pos)}", d, ["exp_margin"], **kw)


# ------------------------------------------------------------------ I1018
def gpd_tail(e: np.ndarray, w: np.ndarray, taus, base: float = 0.9) -> np.ndarray:
    """Quantiles above `base` from a generalized Pareto fit (weighted probability-weighted
    moments, Hosking and Wallis 1987) to the misses past the `base` quantile."""
    u = wq(e, w, [base])[0]
    over = e > u
    x, wx = e[over] - u, w[over]
    order = np.argsort(x)
    x, wx = x[order], wx[order]
    f = (np.cumsum(wx) - 0.5 * wx) / wx.sum()
    b0 = np.average(x, weights=wx)
    b1 = np.average(x * (1 - f), weights=wx)
    k = b0 / (b0 - 2 * b1) - 2
    k = float(np.clip(k, -0.4, 0.4))
    a = b0 * (1 + k)
    p = (np.asarray(taus) - base) / (1 - base)
    if abs(k) < 1e-4:
        return u - a * np.log(1 - p)
    return u + a / k * (1 - (1 - p) ** k)


def i1018(f: pl.DataFrame) -> None:
    taus = (0.95, 0.99)
    print("\n== I1018: a fitted far tail against counted quantiles, q95 and q99")
    rng = np.random.default_rng(1)
    for n in (150, 600):
        err = {"counted": [], "gpd": []}
        true = None
        for _ in range(500):
            s = rng.gamma(2.0, 4.0, n)
            true = 4.0 * np.array([4.7439, 6.6384])
            err["counted"].append(wq(s, np.ones(n), taus) - true)
            err["gpd"].append(gpd_tail(s, np.ones(n), taus) - true)
        print(f"   synthetic gamma, n {n}: rmse q95/q99 counted "
              f"{np.sqrt(np.mean(np.square(err['counted']), 0)).round(2)}, fitted "
              f"{np.sqrt(np.mean(np.square(err['gpd']), 0)).round(2)}")
    d = od.tiers(f.filter(c("mean").is_not_null()).select(
        *KEYS, "position", "season", "week_id", "y", "mean")).sort("week_id", *KEYS)
    rows = od.on_rows_keys()
    pos, tier = d["position"].to_numpy(), d["tier"].to_numpy()
    week, season = d["week_id"].to_numpy(), d["season"].to_numpy()
    y, m = d["y"].to_numpy().astype(float), d["mean"].to_numpy().astype(float)
    usable = ~np.isnan(y)
    out = {k: np.full((d.height, 2), np.nan) for k in ("counted", "gpd")}
    for step in np.unique(week[np.isin(season, od.TEST)]):
        for p in od.POSITIONS:
            for t in (1, 2, 3, 4):
                cell = (pos == p) & (tier == t)
                tr, te = cell & usable & (week < step), cell & (week == step)
                if tr.sum() < 100 or not te.any():
                    continue
                e = y[tr] - m[tr]
                w = 0.5 ** ((step // 100 - season[tr]) / HL)
                out["counted"][te] = m[te, None] + wq(e, w, taus)
                out["gpd"][te] = m[te, None] + gpd_tail(e, w, taus)
    got = {}
    for name, q in out.items():
        g = d.with_columns(pl.Series("a", q[:, 0]), pl.Series("b", q[:, 1]))
        g = g.join(rows, on=KEYS, how="semi").filter(c("a").is_not_nan() & c("y").is_not_null())
        yy = g["y"].to_numpy()
        la, lb = pin(yy, g["a"].to_numpy(), 0.95), pin(yy, g["b"].to_numpy(), 0.99)
        got[name] = g.with_columns(l95=pl.Series(la), l99=pl.Series(lb),
                                   loss=pl.Series((la + lb) / 2),
                                   cover=pl.Series(yy <= g["a"].to_numpy()))
        print(f"   {name:7s}: share at or below q95 {np.mean(yy <= g['a'].to_numpy()):.3f}, below q99 "
              f"{np.mean(yy <= g['b'].to_numpy()):.3f}")
    od.record("I1018 fitted tail vs counted (q95+q99 score; cover = share below q95)",
              got["gpd"], got["counted"])
    for col in ("l95", "l99"):
        cmp = od.compare(got["gpd"], got["counted"], value=col)
        print(f"   {col}: {od.fmt(cmp)}")


# ------------------------------------------------------------------ I1016
def doubt_table(f: pl.DataFrame) -> pl.DataFrame:
    """Frame rows with the pre-game doubt kind (q: listed questionable or doubtful; back: a regular
    who missed the team's last game; mate: a teammate ahead at his position is q or doubtful), the
    chance of the full-role story, and (for past rows only) which story came true."""
    sched = od.table("team_game/schedule").select("game_id", "team", "season", "kickoff")
    snaps = od.table("player_game/snaps").select(*KEYS, share="offense_pct", snaps="offense_snaps")
    inj = od.table("player_game/injury", range(2019, 2025)).select(*KEYS, "report_status", "known_at")
    d = f.join(inj, on=KEYS, how="left", maintain_order="left")
    d = d.with_columns(status=pl.when(c("known_at") <= c("kickoff")).then(c("report_status")))
    d = d.drop("report_status", "known_at").unique(KEYS, keep="first", maintain_order=True)
    played = snaps.filter(c("snaps") > 0).join(
        sched.unique("game_id").drop("team"), on="game_id").sort("gsis_id", "kickoff")
    played = played.with_columns(usual=c("share").rolling_mean(4, min_samples=1).over("gsis_id", "season"))
    # his usual share before this kickoff, this season
    d = d.sort("kickoff").join_asof(
        played.select("gsis_id", "season", "kickoff", "usual").sort("kickoff"), on="kickoff",
        by=["gsis_id", "season"], strategy="backward", allow_exact_matches=False, check_sortedness=False)
    prev = sched.sort("team", "kickoff").with_columns(
        prev_game=c("game_id").shift(1).over("team", "season"))
    d = d.join(prev.select("game_id", "team", "prev_game"), on=["game_id", "team"], how="left")
    d = d.join(snaps.select("gsis_id", prev_game="game_id", prev_snaps="snaps"),
               on=["gsis_id", "prev_game"], how="left")
    d = d.join(snaps.select(*KEYS, now="share", now_snaps="snaps"), on=KEYS, how="left")
    d = d.with_columns(
        usual=c("usual").fill_null(0),
        q=c("status").is_in(["Questionable", "Doubtful"]).fill_null(False))
    d = d.with_columns(back=(c("usual") >= 0.5) & c("prev_game").is_not_null()
                       & (c("prev_snaps").fill_null(0) == 0) & (c("status") != "Out").fill_null(True))
    mates = d.filter(c("q") & (c("usual") >= 0.3)).select(
        "game_id", "team", "position", mate="gsis_id", mate_usual="usual", mate_p="p_active",
        mate_now=c("now_snaps").fill_null(0))
    ahead = d.select(*KEYS, "team", "position", "usual").join(mates, on=["game_id", "team", "position"])
    ahead = ahead.filter((c("mate") != c("gsis_id")) & (c("mate_usual") > c("usual"))).sort(
        "mate_usual", descending=True).unique(KEYS, keep="first", maintain_order=True)
    d = d.join(ahead.select(*KEYS, "mate_p", "mate_now"), on=KEYS, how="left")
    d = d.with_columns(kind=pl.when(c("q")).then(pl.lit("q")).when(c("back")).then(pl.lit("back"))
                       .when(c("mate_p").is_not_null()).then(pl.lit("mate")))
    d = d.with_columns(plays=c("now_snaps").fill_null(0) > 0,
                       full=pl.when(c("kind") == "mate").then(c("mate_now") > 0)
                       .otherwise(c("now").fill_null(0) >= 0.7 * c("usual")))
    return d


def blend_scores(d: pl.DataFrame, with_dnp: bool) -> dict:
    """Tier ranges, one pool per doubt kind, and the blend of the two stories, on the doubt rows."""
    d = d.filter(c("mean").is_not_null())
    d = d.with_columns(yy=pl.when(with_dnp).then(c("y").fill_null(0)).otherwise(c("y")))
    d = od.tiers(d).sort("week_id", *KEYS)
    pos, tier = d["position"].to_numpy(), d["tier"].to_numpy()
    week, season = d["week_id"].to_numpy(), d["season"].to_numpy()
    y, m = d["yy"].to_numpy().astype(float), d["mean"].to_numpy().astype(float)
    kind = d["kind"].fill_null("").to_numpy()
    full = d["full"].fill_null(False).to_numpy()
    plays = d["plays"].to_numpy()
    p_act = d["p_active"].to_numpy().astype(float)
    mate_p = d["mate_p"].fill_null(1).to_numpy().astype(float)
    scale = np.sqrt(np.clip(m, 0, None) + 3)
    usable = ~np.isnan(y)
    bins = np.digitize(p_act, [0.6, 0.85])
    taus = np.array(od.LEVELS)
    out = {k: np.full((d.height, 3), np.nan) for k in ("tier", "kind", "blend")}
    for step in np.unique(week[np.isin(season, od.TEST)]):
        past = usable & (week < step)
        wt = 0.5 ** ((step // 100 - season) / HL)
        now = (week == step) & (kind != "")
        for p in od.POSITIONS:
            for t in (1, 2, 3, 4):
                tr = past & (pos == p) & (tier == t)
                te = now & (pos == p) & (tier == t)
                if te.any() and tr.sum() >= 100:
                    out["tier"][te] = m[te, None] + wq(y[tr] - m[tr], wt[tr], taus)
            for k in ("q", "back", "mate"):
                te = np.flatnonzero(now & (pos == p) & (kind == k))
                if not len(te):
                    continue
                tr = past & (pos == p) & (kind == k)
                if tr.sum() < 40:
                    tr = past & (kind == k)
                if tr.sum() < 40:
                    continue
                played = tr & plays
                e = (y - m) / scale
                out["kind"][te] = m[te, None] + scale[te, None] * wq(e[tr], wt[tr], taus)
                a, b, z = played & full, played & ~full, tr & ~plays
                if a.sum() < 10 or b.sum() < 10:
                    out["blend"][te] = out["kind"][te]
                    continue
                for i in te:
                    if k == "mate":
                        pf = mate_p[i]
                    else:
                        near = played & (bins == bins[i])
                        near = near if near.sum() >= 20 else played
                        pf = np.average(full[near], weights=wt[near])
                    p_out = (1 - p_act[i]) if with_dnp and z.sum() else 0.0
                    parts = [(a, (1 - p_out) * pf), (b, (1 - p_out) * (1 - pf))]
                    vals = [m[i] + scale[i] * e[s] for s, _ in parts]
                    ws = [share * wt[s] / wt[s].sum() for s, share in parts]
                    if p_out > 0:
                        vals.append(np.zeros(1))
                        ws.append(np.array([p_out]))
                    out["blend"][i] = wq(np.concatenate(vals), np.concatenate(ws), taus)
    got = {}
    for name, q in out.items():
        g = d.select(*KEYS, "season", "week_id", "position", "kind", y="yy").with_columns(
            q10=pl.Series(q[:, 0]), q50=pl.Series(q[:, 1]), q90=pl.Series(q[:, 2]))
        got[name] = g.filter(c("q10").is_not_nan() & c("y").is_not_null() & (c("kind") != "")
                             & c("season").is_in(od.TEST))
    keys = got["tier"].select(KEYS)
    for n in ("kind", "blend"):
        keys = keys.join(got[n].select(KEYS), on=KEYS, how="semi")
    return {n: od.with_loss(g.join(keys, on=KEYS, how="semi")) for n, g in got.items()}


def i1016(f: pl.DataFrame) -> None:
    d = doubt_table(f)
    on = od.on_rows_keys()
    print("\n== I1016: scenario blend where the role is in doubt")
    print(d.filter(c("season").is_in(od.TEST) & c("kind").is_not_null()).group_by("kind").agg(
        n=pl.len(), plays=c("plays").mean(), full_if_plays=c("full").filter(c("plays")).mean()).sort("kind"))
    for with_dnp, label in ((False, "players who played"), (True, "all listed, no-show = 0")):
        got = blend_scores(d, with_dnp)
        if not with_dnp:
            got = {n: g.join(on, on=KEYS, how="semi") for n, g in got.items()}
        nulls = []
        for s in range(1, od.COPIES + 1):
            rng = np.random.default_rng(s)
            g = d.with_columns(_r=pl.Series(rng.random(d.height))).with_row_index("_i")
            cols = ["kind", "mate_p"]
            vals = g.sort("week_id", "position", "_r").select(cols).with_columns(
                g.sort("week_id", "position", "_i")["_i"]).sort("_i")
            fake = blend_scores(d.with_columns(vals[x] for x in cols), with_dnp)
            if not with_dnp:
                fake = {n: h.join(on, on=KEYS, how="semi") for n, h in fake.items()}
            nulls.append(od.compare(fake["blend"], fake["tier"])["gain"])
        od.record(f"I1016 blend vs tier ranges ({label})", got["blend"], got["tier"], nulls)
        print(f"   {od.by_level(got['blend'], got['tier'])}")
        od.record(f"I1016 one pool per doubt kind vs tier ({label})", got["kind"], got["tier"])
        od.record(f"I1016 blend vs one pool per kind ({label})", got["blend"], got["kind"])
        for k in ("q", "back", "mate"):
            a, b = (got[n].filter(c("kind") == k) for n in ("blend", "tier"))
            print(f"   {k}: rows {a.height}, {od.fmt(od.compare(a, b))}, cover {a['cover'].mean():.3f}"
                  f" vs {b['cover'].mean():.3f}")
    # planted: the two stories made far apart
    fake = d.with_columns(y=pl.when(c("kind").is_not_null() & c("y").is_not_null()).then(
        c("mean") * pl.when(c("full")).then(1.6).otherwise(0.2)).otherwise(c("y")))
    got = blend_scores(fake, True)
    print(f"   planted far-apart stories: blend vs tier {od.fmt(od.compare(got['blend'], got['tier']))}, "
          f"blend vs one pool {od.fmt(od.compare(got['blend'], got['kind']))}")


# ------------------------------------------------------------------ I1019
STATS = {"points": None, "rec_yds": "m_rec_yds", "rush_yds": "m_rush_yds",
         "pass_yds": "m_pass_yds", "rec": "m_rec"}


def i1019(f: pl.DataFrame, draws: int = 3000) -> None:
    print("\n== I1019: stat lines simulated from past games, same middle (q50) as past misses")
    x = r2.parts(f.with_columns(mean=c("r1")))
    acts = ["a_targets", "a_carries", "a_attempts", "a_rec", "a_rec_yds", "a_rush_yds",
            "a_pass_yds", "a_td", "a_pass_td"]
    proj = ["l_targets", "l_carries", "l_att", "m_rec", "m_rec_yds", "m_rush_yds", "m_pass_yds",
            "m_td", "m_pass_td", "m_int", "m_fum", "m_two"]
    d = x.filter(c("mean").is_not_null()).select(
        *KEYS, "position", "season", "week_id", "y", "mean", *proj, *acts)
    d = od.tiers(d).with_columns(
        [c(n).cast(pl.Float64).fill_null(0).fill_nan(0) for n in proj + acts]).sort("week_id", *KEYS)
    a = {n: d[n].to_numpy().astype(float) for n in proj + acts}
    pos, tier = d["position"].to_numpy(), d["tier"].to_numpy()
    week, season = d["week_id"].to_numpy(), d["season"].to_numpy()
    y, m = d["y"].to_numpy().astype(float), d["mean"].to_numpy().astype(float)
    usable = ~np.isnan(y)
    # per past row: volume ratio and yards-a-touch residual for each branch
    branches = {"rec": ("l_targets", "a_targets", "m_rec_yds", "a_rec_yds"),
                "rush": ("l_carries", "a_carries", "m_rush_yds", "a_rush_yds"),
                "pass": ("l_att", "a_attempts", "m_pass_yds", "a_pass_yds")}
    ratio, resid = {}, {}
    for b, (pv, av, py, ay) in branches.items():
        ratio[b] = np.where(a[pv] > 0.5, a[av] / np.maximum(a[pv], 0.5), np.nan)
        per = a[py] / np.maximum(a[pv], 0.5)
        resid[b] = np.where(a[av] > 0, a[ay] / np.maximum(a[av], 1) - per, 0.0)
    catch = np.where(a["a_targets"] > 0, a["a_rec"] / np.maximum(a["a_targets"], 1)
                     - a["m_rec"] / np.maximum(a["l_targets"], 0.5), 0.0)
    taus = np.array(od.LEVELS)
    sim = {s: np.full((d.height, 3), np.nan) for s in STATS}
    past_q = {s: np.full((d.height, 3), np.nan) for s in STATS}
    raw = {s: np.full((d.height, 3), np.nan) for s in STATS}  # the simulation's own middle
    actual = {"points": y, "rec_yds": np.where(usable, a["a_rec_yds"], np.nan),
              "rush_yds": np.where(usable, a["a_rush_yds"], np.nan),
              "pass_yds": np.where(usable, a["a_pass_yds"], np.nan),
              "rec": np.where(usable, a["a_rec"], np.nan)}
    middle = {"points": m, **{s: a[col] for s, col in STATS.items() if col}}
    rng = np.random.default_rng(0)
    for step in np.unique(week[np.isin(season, od.TEST)]):
        for p in od.POSITIONS:
            for t in (1, 2, 3, 4):
                cell = (pos == p) & (tier == t)
                tr = np.flatnonzero(cell & usable & (week < step))
                te = np.flatnonzero(cell & (week == step))
                if len(tr) < 100 or not len(te):
                    continue
                w = 0.5 ** ((step // 100 - season[tr]) / HL)
                for s in STATS:
                    past_q[s][te] = middle[s][te, None] + wq(actual[s][tr] - middle[s][tr], w, taus)
                pick = rng.choice(tr, size=(len(te), draws), p=w / w.sum())
                line = {}
                for b, (pv, _, py, _) in branches.items():
                    r = ratio[b][pick]
                    r = np.where(np.isnan(r), 0.0, r)
                    vol = rng.poisson(np.maximum(a[pv][te, None] * r, 0))
                    per = a[py][te] / np.maximum(a[pv][te], 0.5)
                    line[b] = vol * (per[:, None] + resid[b][pick])
                    if b == "rec":
                        rate = a["m_rec"][te] / np.maximum(a[pv][te], 0.5)
                        line["catches"] = rng.binomial(vol, np.clip(rate[:, None] + catch[pick], 0, 1))
                td = rng.poisson(np.maximum(a["m_td"][te, None], 0) * np.ones((1, draws)))
                ptd = rng.poisson(np.maximum(a["m_pass_td"][te, None], 0) * np.ones((1, draws)))
                pts = (0.1 * (line["rec"] + line["rush"]) + 0.04 * line["pass"] + 6 * td + 4 * ptd
                       + 0.5 * line["catches"] - 2 * (a["m_int"][te] + a["m_fum"][te])[:, None]
                       + 2 * a["m_two"][te][:, None])
                for s, v in (("points", pts), ("rec_yds", line["rec"]), ("rush_yds", line["rush"]),
                             ("pass_yds", line["pass"]), ("rec", line["catches"])):
                    q = np.quantile(v, taus, axis=1).T
                    sim[s][te] = q - q[:, [1]] + past_q[s][te][:, [1]]
                    raw[s][te] = q
    rows = od.on_rows_keys()
    wanted = {"points": od.POSITIONS, "rec_yds": ["RB", "WR", "TE"], "rush_yds": ["QB", "RB"],
              "pass_yds": ["QB"], "rec": ["RB", "WR", "TE"]}
    for s in STATS:
        got = {}
        for name, q in (("sim", sim[s]), ("past", past_q[s]), ("raw", raw[s])):
            g = d.select(*KEYS, "position", "season", "week_id").with_columns(
                y=pl.Series(actual[s]), q10=pl.Series(q[:, 0]), q50=pl.Series(q[:, 1]),
                q90=pl.Series(q[:, 2]))
            g = g.filter(c("position").is_in(wanted[s]) & c("q10").is_not_nan() & c("y").is_not_nan())
            got[name] = od.with_loss(g.join(rows, on=KEYS, how="semi"))
        od.record(f"I1019 simulated vs past misses, same middle, {s}", got["sim"], got["past"])
        print(f"   {od.by_level(got['sim'], got['past'])}")
        od.record(f"I1019 simulated, its own middle, {s}", got["raw"], got["past"])
        print(f"   {od.by_level(got['raw'], got['past'])}")


def main() -> None:
    f = od.frame()
    parts = sys.argv[1:] or ["1017", "1020", "1018", "1016", "1019"]
    for p in parts:
        globals()[f"i{p}"](f)
        od.save_results(f"shapes_{p}")
        od.RESULTS.clear()


if __name__ == "__main__":
    main()
