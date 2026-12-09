"""player-style's reopening (2026-12-09): R5, R3, R1, R4, R2 in the CEO's order, stopping at the first
promising one. Odds and pass rules: projects/IDEAS.md I704-I708 (commit 7071293), before any run.

Reuses the build's frames (decision 0093): `data.games`, `cells.season_sums`, the movers design
(`cells.follows`), the shrunk table (`shrink.table`) and the target walk (`target.walk`, `target.gains`)
with the 2020 cell list. Struct rungs (roles' refit space) aren't used here: every design is the
baseline (own last season plus roles-archetypes' table and coordinates) plus one block.

Run from pcf/:  python projects/player-style/explore/reopen.py r5      (or r3, r1, r4, r2)
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.config import get_config  # noqa: E402
from pcf.experts.player_style import cells as C  # noqa: E402
from pcf.experts.player_style import data as D  # noqa: E402
from pcf.experts.player_style import ladder as L  # noqa: E402
from pcf.experts.player_style import shrink as S  # noqa: E402
from pcf.experts.player_style import target as T  # noqa: E402
from pcf.experts.player_style.measures import CELLS  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
RAW = get_config().zone("raw") / "nflverse"
ROLES_RUN = "696a3f0b827f48549dfc9e3393655df1"
TESTS = range(2021, 2025)
COPIES = 19
PC = ["WR", "TE", "RB"]
LINES: list[str] = []


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def fmt(gn: dict) -> str:
    return f"{gn['gain']:+.2f} points (90% {gn['lo']:+.2f} to {gn['hi']:+.2f}; n {gn['n']})"


# ---------------------------------------------------------------- the build's frames
def frames():
    g, pos = D.games(), D.positions()
    rh = pl.read_parquet(get_config().zone("outputs") / "roles-archetypes" / ROLES_RUN / "history.parquet")
    rfull = rh.sort(["gsis_id", "season", "snaps"], descending=[False, False, True]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
    s = C.season_sums(g, pos, rfull.select("gsis_id", c("season").cast(pl.Int32), "role"))
    hh = C.halves(g)
    tables = C.pair_tables(s)
    sort20 = pl.DataFrame([{"measure": m, "group": gp, **C.follows(p.filter(c("season") + 1 <= 2020))} for (m, gp), p in tables.items()])
    p20 = [(r["measure"], r["group"]) for r in sort20.filter(c("follows")).iter_rows(named=True)]
    tshr = S.table(s, hh, 0.5, range(2010, 2025))
    pairs_t = T.target_pairs(s, T.roles_rows(rh.filter(c("side") == "offense")))
    return {"g": g, "s": s, "hh": hh, "rh": rh, "tables": tables, "sort20": sort20, "p20": p20, "tshr": tshr, "pairs": pairs_t}


def base_designs(p: pl.DataFrame, tbl: pl.DataFrame, cells):
    return L.make_designs(p, tbl, cells, None, None, struct=False)


def block_design(p: pl.DataFrame, blk: pl.DataFrame, cols: list[str], with_table=None):
    """Baseline (plus the table's shrunk cells when `with_table` = (tbl, cells)) plus a per player-season
    block `blk` (gsis_id, season, *cols); NaN where a player has none."""
    def f(grp):
        q = p.filter(c("group") == grp)
        X = [q.select("eff_c", *T.TCOLS, *T.ZCOLS).to_numpy()]
        if with_table is not None:
            X.append(T.table_block(q, with_table[0], with_table[1], grp, "shrunk_c"))
        j = q.select("gsis_id", "season").join(blk, on=["gsis_id", "season"], how="left")
        X.append(j.select([c(k).cast(pl.Float64) for k in cols]).to_numpy())
        return np.hstack(X)
    return f


def shuffle_block(blk: pl.DataFrame, s: pl.DataFrame, seed: int) -> pl.DataFrame:
    """Each player's block handed to another player of the same group and season."""
    keys = blk.join(s.select("gsis_id", "season", "group"), on=["gsis_id", "season"], how="left").with_columns(c("group").fill_null("x"))
    rng = np.random.default_rng(seed)
    new = keys["gsis_id"].to_numpy().copy()
    for _, _, idx in keys.with_row_index().group_by("group", "season").agg(c("index")).iter_rows():
        i = np.array(idx)
        new[i] = new[i][rng.permutation(len(i))]
    return keys.with_columns(gsis_id=pl.Series(new)).drop("group")


def score(pred: pl.DataFrame, name: str, label: str, who=("movers",)):
    res = {}
    for w in who:
        q = pred.filter(c("moved")) if w == "movers" else pred.filter(~c("moved")) if w == "stayers" else pred
        res[w] = T.gains(q, name, "base")
        out(f"  {label}, {w}: {fmt(res[w])}")
    return res


def null(real: float, run_copy, label: str) -> bool:
    cps = [run_copy(500 + i) for i in range(COPIES)]
    beat = sum(real > x for x in cps)
    out(f"  {label}: real {real:+.2f}; copies' best {max(cps):+.2f}, median {np.median(cps):+.2f}; beats {beat} of {COPIES}")
    return beat == COPIES


# ================================================================ R5: a learned style (I704)
def r5(F):
    from sklearn.decomposition import PCA
    from sklearn.neural_network import MLPRegressor

    out("== R5 (I704): a learned style from each pass-catcher's targets (play-by-play 2009-2024; fit on seasons through 2020)")
    fs = [str(p) for y in range(2009, 2025) for p in sorted((RAW / "pbp" / f"season={y}").glob("*.parquet"))]
    cols = ["season", "season_type", "pass_attempt", "sack", "receiver_player_id", "air_yards", "pass_location", "down", "shotgun", "yardline_100"]
    t = pl.concat([pl.scan_parquet(p).select(cols) for p in fs], how="diagonal_relaxed").filter(
        (c("season") <= 2024) & (c("season_type") == "REG") & (c("pass_attempt") == 1) & (c("sack") == 0) & c("receiver_player_id").is_not_null() & c("air_yards").is_not_null()).collect()
    a = c("air_yards")
    t = t.with_columns(
        d0=(a <= 0), d1=(a > 0) & (a <= 5), d2=(a > 5) & (a <= 10), d3=(a > 10) & (a <= 20), d4=(a > 20),
        left=c("pass_location") == "left", mid=c("pass_location") == "middle", right=c("pass_location") == "right",
        dn1=c("down") == 1, dn2=c("down") == 2, dn3=c("down") >= 3, gun=c("shotgun") == 1, rz=c("yardline_100") <= 20)  # fmt: skip
    FE = ["d0", "d1", "d2", "d3", "d4", "left", "mid", "right", "dn1", "dn2", "dn3", "gun", "rz"]
    ps = t.group_by(gsis_id="receiver_player_id", season="season").agg(*[c(k).cast(pl.Float64).mean() for k in FE], n=pl.len())
    ps = ps.join(F["s"].select("gsis_id", "season", "group", "team", "role"), on=["gsis_id", "season"], how="inner").filter(c("group").is_in(PC) & (c("n") >= 30))
    X = ps.select(FE).to_numpy()
    tr = ps["season"].to_numpy() <= 2020
    mu, sd = X[tr].mean(0), X[tr].std(0) + 1e-9
    Z = (X - mu) / sd
    pca = PCA(3, random_state=0).fit(Z[tr])
    P = pca.transform(Z)
    best = None
    for seed in range(3):  # three seeds: the fitting noise (the noise ceiling's third part)
        ae = MLPRegressor(hidden_layer_sizes=(8, 3, 8), activation="tanh", max_iter=3000, random_state=seed, alpha=1e-3).fit(Z[tr], Z[tr])
        r2 = 1 - np.mean((ae.predict(Z[~tr]) - Z[~tr]) ** 2) / np.mean((Z[~tr] - Z[~tr].mean(0)) ** 2)
        out(f"  autoencoder seed {seed}: held-out reconstruction {100 * r2:.1f}% of the variance")
        if best is None or r2 > best[1]:
            best = (ae, r2)
    ae = best[0]
    h = np.tanh(Z @ ae.coefs_[0] + ae.intercepts_[0])
    A = np.tanh(h @ ae.coefs_[1] + ae.intercepts_[1])
    pr = 1 - np.mean((pca.inverse_transform(P[~tr]) - Z[~tr]) ** 2) / np.mean((Z[~tr] - Z[~tr].mean(0)) ** 2)
    out(f"  PCA (3 axes): held-out reconstruction {100 * pr:.1f}%; its loadings (largest two per axis): " + "; ".join(
        f"pc{k}: " + ", ".join(f"{FE[j]} {pca.components_[k, j]:+.2f}" for j in np.argsort(-np.abs(pca.components_[k]))[:2]) for k in range(3)))
    blk = ps.select("gsis_id", "season", "group", "team", "role", "n").with_columns(
        *[pl.Series(f"ae{k}", A[:, k]) for k in range(3)], *[pl.Series(f"pc{k}", P[:, k]) for k in range(3)])

    # does each axis follow the player? (training pairs, then held-out)
    hand = {gp: [m for m, g2 in CELLS if g2 == gp and m in ("air_target", "screen_share", "deep_share", "yac_catch", "yacoe_catch", "catch_oe")] for gp in PC}
    hs = F["s"]
    found = False
    out("  each axis by group: stayers' repeat, movers' repeat, share kept; training pairs (next season through 2020), then held-out (2021-2024); largest |r| with a hand cell or roles' depth")
    rt = F["rh"].filter(c("side") == "offense").select("gsis_id", c("season").cast(pl.Int32), "t3_adot").unique(["gsis_id", "season"])
    for gp in PC:
        for ax in [f"ae{k}" for k in range(3)] + [f"pc{k}" for k in range(3)]:
            a_ = blk.filter(c("group") == gp).select("gsis_id", "season", "team", "role", rate=c(ax), den=c("n").cast(pl.Float64))
            pp = C.pairs(a_)
            f1 = C.follows(pp.filter(c("season") + 1 <= 2020), draws=500)
            f2 = C.follows(pp.filter(c("season") + 1 >= 2021), draws=500)
            j = a_.join(rt, on=["gsis_id", "season"], how="left")
            rr = {"roles depth": abs(np.corrcoef(j.drop_nulls("t3_adot")["rate"], j.drop_nulls("t3_adot")["t3_adot"])[0, 1])}
            for m in hand[gp]:
                q = C.cell_rows(hs, m, gp).select("gsis_id", "season", hr="rate").join(a_, on=["gsis_id", "season"])
                if q.height > 30:
                    rr[m] = abs(np.corrcoef(q["hr"], q["rate"])[0, 1])
            top = max(rr, key=rr.get)
            new = f1["follows"] and f2["follows"] and rr[top] < 0.7
            found |= new
            out(f"    {gp} {ax}: train stay {f1['stayers']:+.2f} move {f1['movers_r']:+.2f} kept {100 * f1['kept']:4.0f}% {'F' if f1['follows'] else '-'} | held-out stay {f2['stayers']:+.2f} move {f2['movers_r']:+.2f} (lo {f2['mv_lo']:+.2f}) kept {100 * f2['kept']:4.0f}% {'F' if f2['follows'] else '-'} | max |r| {rr[top]:.2f} ({top}){'  <- NEW PORTABLE AXIS' if new else ''}")

    # the target walk: the axes as a block
    p = F["pairs"]
    out("  the target walk (movers' next-season yards; tests 2021-2024), the baseline plus each block:")
    res = {}
    for nm, cols_ in (("ae", [f"ae{k}" for k in range(3)]), ("pca", [f"pc{k}" for k in range(3)])):
        d = {"base": base_designs(p, F["tshr"], [])["base"], nm: block_design(p, blk, cols_)}
        pred = T.walk(p, d, TESTS)
        res[nm] = score(pred, nm, f"{nm} block", who=("movers", "stayers"))
    win = "ae" if res["ae"]["movers"]["gain"] > res["pca"]["movers"]["gain"] else "pca"
    cols_ = [f"pc{k}" for k in range(3)] if win == "pca" else [f"ae{k}" for k in range(3)]

    def run_copy(seed):
        sb = shuffle_block(blk.select("gsis_id", "season", *cols_), F["s"], seed)
        pr = T.walk(p, {"base": base_designs(p, F["tshr"], [])["base"], win: block_design(p, sb, cols_)}, TESTS).filter(c("moved"))  # noqa: B023
        return T.gains(pr, win, "base", draws=10)["gain"]

    allc = null(res[win]["movers"]["gain"], run_copy, f"shuffled null for the {win} block")
    clear = res[win]["movers"]["lo"] > 0 and allc
    out(f"  autoencoder against PCA on movers: {res['ae']['movers']['gain'] - res['pca']['movers']['gain']:+.2f} points (a tie goes to PCA)")
    verdict = found or clear
    out(f"\nR5 PROMISING: {verdict} (a new portable axis: {found}; a clear target gain beating every copy: {clear})")
    return verdict


# ================================================================ R3: the context moves, the player stays (I705)
def context_flags(s: pl.DataFrame) -> pl.DataFrame:
    """Per team and season S: did the main QB change from S to S+1 (qb_new), and did the opening head
    coach or play-caller (the opening offensive coordinator, else the head coach) change (coach_new)."""
    from pcf.data.sources import wikipedia_staff as W

    qb = (s.filter((c("group") == "QB") & c("team").is_not_null()).sort(["team", "season", "dropbacks"], descending=[False, False, True])
          .unique(["team", "season"], keep="first", maintain_order=True).select("team", "season", qb="gsis_id"))  # fmt: skip
    qb = qb.join(qb.select("team", season=c("season") - 1, qb_n="qb"), on=["team", "season"]).with_columns(qb_new=c("qb") != c("qb_n"))
    w = W.table().select("team", c("season").cast(pl.Int32), "hc_open", call=pl.coalesce("oc_open", "hc_open"))
    w = w.join(w.select("team", season=c("season") - 1, hc_n="hc_open", call_n="call"), on=["team", "season"])
    w = w.with_columns(coach_new=(c("hc_open") != c("hc_n")) | (c("call") != c("call_n")))
    return qb.select("team", c("season").cast(pl.Int32), "qb_new").join(w.select("team", "season", "coach_new"), on=["team", "season"], how="full", coalesce=True)


def midseason_pairs(g: pl.DataFrame, s: pl.DataFrame, m: str, grp: str) -> pl.DataFrame:
    """Players on two teams within a season: the rate on the first team (by first week) against the
    rate on the second, each over half the measure's floor; centred by season. Stayers: the same
    season's odd- and even-week halves of players on one team (the build's halves), same half floor."""
    from pcf.experts.player_style.measures import FIRST_PART, FIRST_PBP, MEASURES

    num, den, _, fcol, floor, part = MEASURES[m]
    first = FIRST_PART if part else FIRST_PBP
    skip = ("gsis_id", "game_id", "season", "week", "team", "half")
    sums = [k for k in g.columns if k not in skip]
    pt = g.filter(c("team").is_not_null()).group_by("gsis_id", "season", "team").agg(*[c(k).sum() for k in sums], wk=c("week").min())
    pt = pt.join(s.select("gsis_id", "season", "group"), on=["gsis_id", "season"]).filter(
        (c("group") == grp) & (c("season") >= first) & (c(fcol) >= floor / 2) & (c(den) > 0)).with_columns(rate=c(num) / c(den))
    two = pt.sort("wk").group_by("gsis_id", "season").agg(c("rate").first().alias("rate"), c("rate").last().alias("rate_n"), n=pl.len()).filter(c("n") == 2)
    return two.select("gsis_id", "season", "rate", "rate_n")


def r3(F):
    out("== R3 (I705): the context changes while the player stays; each cell's repeat across each change, against unchanged stayers")
    s, g = F["s"], F["g"]
    ctx = context_flags(s)
    out(f"  team-seasons with a new main QB the next season: {int(ctx['qb_new'].sum())} of {ctx['qb_new'].count()}; with a new head coach or play-caller: {int(ctx['coach_new'].sum())} of {ctx['coach_new'].count()}")
    hh = F["hh"].join(s.select("gsis_id", "season", "group"), on=["gsis_id", "season"])
    held = {(r["measure"], r["group"]): C.follows(p.filter(c("season") + 1 >= 2021), draws=500)["follows"] for (r, p) in
            ((r, F["tables"][(r["measure"], r["group"])]) for r in F["sort20"].filter(c("follows")).iter_rows(named=True))}
    failed = [k for k, v in held.items() if not v]
    out(f"  the 2020 list: {len(held)} cells; {len(failed)} failed the held-out movers re-check: {', '.join(f'{m} {gp}' for m, gp in failed)}")
    rows = []
    for (m, gp), p in F["tables"].items():
        st = p.filter(~c("moved")).join(ctx, on=["team", "season"], how="left").with_columns(c("qb_new").fill_null(False), c("coach_new").fill_null(False))
        base = st.filter(~c("qb_new") & ~c("coach_new"))
        res = {}
        for name, flag in (("qb", "qb_new"), ("coach", "coach_new")):
            d = pl.concat([base.with_columns(moved=pl.lit(False)), st.filter(c(flag)).with_columns(moved=pl.lit(True))]).select("gsis_id", "season", "rate", "rate_n", "moved")
            res[name] = (C.follows(d.filter(c("season") + 1 <= 2020), draws=300), C.follows(d.filter(c("season") + 1 >= 2021), draws=300))
        mp = midseason_pairs(g, s, m, gp)
        from pcf.experts.player_style.measures import MEASURES
        num, den, _, fcol, floor, _ = MEASURES[m]
        hv = hh.filter((c("group") == gp) & (c(fcol) >= floor / 2) & (c(den) > 0)).with_columns(r=c(num) / c(den))
        hv = hv.group_by("gsis_id", "season").agg(c("r").sort_by("half").first().alias("rate"), c("r").sort_by("half").last().alias("rate_n"), n=pl.len()).filter(c("n") == 2)
        hv = hv.join(mp.select("gsis_id", "season"), on=["gsis_id", "season"], how="anti")
        d = pl.concat([hv.select("gsis_id", "season", "rate", "rate_n", moved=pl.lit(False)), mp.with_columns(moved=pl.lit(True))])
        d = d.with_columns(c("rate") - c("rate").mean().over("season"), c("rate_n") - c("rate_n").mean().over("season"))
        res["mid"] = (C.follows(d.filter(c("season") <= 2020), draws=300), C.follows(d.filter(c("season") >= 2021), draws=300))
        rows.append({"measure": m, "group": gp, "in_list": (m, gp) in held, "failed_recheck": (m, gp) in failed,
                     **{f"{k}_{w}_{x}": res[k][i][x] for k in res for i, w in enumerate(("tr", "ho")) for x in ("movers", "kept", "mv_lo", "follows")}})
    t = pl.DataFrame(rows)
    t.write_csv(HERE / "reopen_r3_cells.csv")
    out("  per cell (held-out pairs 2021-2024): changers n, share of the stayers' repeat kept, F if it follows; a new QB | a new coach or play-caller | a mid-season trade (against same-season halves)")
    for r in t.sort("group", "measure").iter_rows(named=True):
        nho = sum(r[f"{k}_ho_follows"] for k in ("qb", "coach", "mid"))
        tag = "  <- FAILED the movers re-check, follows in 2+ context designs" if r["failed_recheck"] and nho >= 2 else ""
        out(f"    {r['measure']:16} {r['group']:3}{' *' if r['in_list'] else '  '} " + " | ".join(
            f"{r[f'{k}_ho_movers']:4d} {100 * r[f'{k}_ho_kept'] if r[f'{k}_ho_kept'] == r[f'{k}_ho_kept'] else float('nan'):5.0f}% {'F' if r[f'{k}_ho_follows'] else '-'}" for k in ("qb", "coach", "mid")) + tag)
    for k, lab in (("qb", "a new QB"), ("coach", "a new coach or play-caller"), ("mid", "a mid-season trade")):
        tr_, ho_ = int(t[f"{k}_tr_follows"].sum()), int(t[f"{k}_ho_follows"].sum())
        ho_l = int(t.filter(c("in_list"))[f"{k}_ho_follows"].sum())
        out(f"  {lab}: cells following on training pairs {tr_} of {t.height}; held-out {ho_} (of the 2020 list: {ho_l} of {len(held)})")
    rescued = t.filter(c("failed_recheck") & ((c("qb_ho_follows").cast(pl.Int8) + c("coach_ho_follows").cast(pl.Int8) + c("mid_ho_follows").cast(pl.Int8)) >= 2))
    out(f"  cells that failed the movers re-check and follow in 2+ context designs (held-out): {rescued.height}")

    # the target walk, scored on the enlarged held-out set (movers plus stayers whose QB or coach changed)
    p = F["pairs"].join(ctx, on=["team", "season"], how="left").with_columns(c("qb_new").fill_null(False), c("coach_new").fill_null(False))
    p = p.with_columns(ctx=c("moved") | c("qb_new") | c("coach_new"))
    d = base_designs(p, F["tshr"], F["p20"])
    pred = T.walk(p, {"base": d["base"], "shr": d["shr"]}, TESTS)
    flags = p.filter(c("y_t").is_in(list(TESTS))).select("gsis_id", "group", "y_t", "ctx", "qb_new", "coach_new")
    pred = pred.join(flags, on=["gsis_id", "group", "y_t"], how="left")
    out("\n  the target walk (the build's rung 3: the 2020 list's shrunk table beside the baseline), next-season yards, tests 2021-2024:")
    en = pred.filter(c("ctx"))
    gn = T.gains(en, "shr", "base")
    out(f"    the enlarged set (movers plus context-changers): {fmt(gn)}")
    for lab, q in (("movers", pred.filter(c("moved"))), ("stayers with a new QB", pred.filter(~c("moved") & c("qb_new"))),
                   ("stayers with a new coach or play-caller", pred.filter(~c("moved") & c("coach_new"))), ("unchanged stayers", pred.filter(~c("ctx")))):
        out(f"    {lab}: {fmt(T.gains(q, 'shr', 'base'))}")

    def run_copy(seed):
        sh = L.shuffled_ids(F["tshr"], seed)
        dd = base_designs(p, sh, F["p20"])
        pr = T.walk(p, {"base": dd["base"], "shr": dd["shr"]}, TESTS).join(flags, on=["gsis_id", "group", "y_t"], how="left").filter(c("ctx"))
        return T.gains(pr, "shr", "base", draws=10)["gain"]

    allc = null(gn["gain"], run_copy, "shuffled null on the enlarged set")
    clear = gn["lo"] > 0 and allc
    verdict = clear or rescued.height > 0
    out(f"\nR3 PROMISING: {verdict} (a clear gain on the enlarged set beating every copy: {clear}; failed cells rescued: {rescued.height})")
    return verdict


# ================================================================ R2: the target is the mover's usage on his new team (I708)
R2_MEASURES = {  # name -> numerator, denominator, first season, floor (targets)
    "air_target": ("r_air", "r_air_n", 2009),
    "screen_share": ("r_screen", "r_rt_n", 2016),
    "tgt_per_db": ("targets", "db", 2016),  # targets a dropback on the field: the stand-in for target share a route (no routes-run count in free data)
}


def r2(F):
    out("== R2 (I708): next season's usage of a pass-catcher on his (new) team: depth of target, screen share, targets a dropback on the field")
    out("  (a deviation from the idea's wording: free data has no routes-run count, so 'target share a route' is targets per dropback while on the field, 2016 on)")
    s = F["s"].filter(c("group").is_in(PC))
    verdicts = []
    for m, (num, den, first) in R2_MEASURES.items():
        a = s.filter((c("season") >= first) & (c(den) > 0))
        a = a.with_columns(rate=c(num) / c(den))
        team = a.group_by("team", "season", "group").agg(t_rate=c(num).sum() / c(den).sum())
        team = team.with_columns(t_c=c("t_rate") - c("t_rate").mean().over("season", "group"))
        pl_ = a.filter(c("targets") >= 30).with_columns(own=c("rate") - c("rate").mean().over("season", "group"))
        nx = pl_.select("gsis_id", season=c("season") - 1, y=c("own"), team_n=c("team"))
        p = pl_.select("gsis_id", "season", "team", "group", "own").join(nx, on=["gsis_id", "season"])
        # the new team's own rate for the group in season S (known before season S+1)
        p = p.join(team.select(team_n="team", season="season", group="group", tnew="t_c"), on=["team_n", "season", "group"], how="left")
        p = p.with_columns(moved=(c("team") != c("team_n")).fill_null(False), y_t=c("season") + 1, tnew=c("tnew").fill_null(0.0))
        p = p.with_columns(mt=c("moved").cast(pl.Float64))
        if m in {x for x, _ in CELLS}:  # the shrunk rate where the build's table has the cell
            sh = F["tshr"].filter(c("measure") == m).select("gsis_id", "season", "group", shr="shrunk_c")
            p = p.join(sh, on=["gsis_id", "season", "group"], how="left").with_columns(own=pl.coalesce("shr", "own")).drop("shr")
        p = p.sort("group", "gsis_id", "season")

        def mk(cols, pp):
            def f(grp):
                q = pp.filter(c("group") == grp).with_columns(own_m=c("own") * c("mt"), t_m=c("tnew") * c("mt"))
                return q.select(cols).to_numpy()
            return f

        team_cols, both_cols, own_cols = ["tnew", "mt", "t_m"], ["tnew", "mt", "t_m", "own", "own_m"], ["own", "mt", "own_m"]
        pred = T.walk(p, {"team": mk(team_cols, p), "both": mk(both_cols, p), "own": mk(own_cols, p)}, TESTS)
        mv = pred.filter(c("moved"))
        gb = T.gains(mv, "both", "team")
        go = T.gains(mv, "both", "own")
        out(f"\n  {m}: {p.height:,} pairs ({int(p['moved'].sum())} movers); held-out movers {mv.height}")
        out(f"    the new team's rate alone removes {gb['share_base']:.1f}% of the movers' squared error; the mover's own rate alone {go['share_base']:.1f}%; both {gb['share_model']:.1f}%")
        out(f"    the mover's rate beside the new team's: {fmt(gb)}")
        out(f"    the new team's rate beside the mover's: {fmt(go)}")
        st = pred.filter(~c("moved"))
        out(f"    (stayers, for scale: own rate alone {T.gains(st, 'both', 'own')['share_base']:.1f}%)")

        def run_copy(seed, p=p):
            rng = np.random.default_rng(seed)
            own = p["own"].to_numpy().copy()
            for idx in p.with_row_index().group_by("group", "season").agg(c("index"))["index"].to_list():
                i = np.array(idx)
                own[i] = own[i][rng.permutation(len(i))]
            q = p.with_columns(own=pl.Series(own))
            pr = T.walk(q, {"team": mk(team_cols, q), "both": mk(both_cols, q)}, TESTS).filter(c("moved"))  # noqa: B023
            return T.gains(pr, "both", "team", draws=10)["gain"]

        allc = null(gb["gain"], run_copy, f"shuffled null ({m}, the mover's rate shuffled among his group and season)")
        ok = gb["lo"] > 0 and allc
        verdicts.append(ok)
        out(f"    passes: {ok}")
    verdict = sum(verdicts) >= 2
    out(f"\nR2 PROMISING: {verdict} ({sum(verdicts)} of 3 measures pass)")
    return verdict


if __name__ == "__main__":
    which = sys.argv[1]
    F = frames()
    out(f"frames: {F['s'].height:,} player-seasons; 2020 cell list {len(F['p20'])} cells; target pairs {F['pairs'].height:,}")
    globals()[which](F)
    (HERE / f"reopen_{which}.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
