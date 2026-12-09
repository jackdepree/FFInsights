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
        pr = T.walk(p, {"base": base_designs(p, F["tshr"], [])["base"], win: block_design(p, sb, cols_)}, TESTS).filter(c("moved"))
        return T.gains(pr, win, "base", draws=10)["gain"]

    allc = null(res[win]["movers"]["gain"], run_copy, f"shuffled null for the {win} block")
    clear = res[win]["movers"]["lo"] > 0 and allc
    out(f"  autoencoder against PCA on movers: {res['ae']['movers']['gain'] - res['pca']['movers']['gain']:+.2f} points (a tie goes to PCA)")
    verdict = found or clear
    out(f"\nR5 PROMISING: {verdict} (a new portable axis: {found}; a clear target gain beating every copy: {clear})")
    return verdict


if __name__ == "__main__":
    which = sys.argv[1]
    F = frames()
    out(f"frames: {F['s'].height:,} player-seasons; 2020 cell list {len(F['p20'])} cells; target pairs {F['pairs'].height:,}")
    globals()[which](F)
    (HERE / f"reopen_{which}.txt").write_text("\n".join(LINES) + "\n", encoding="utf-8")
