"""The build's run (decision 0093): the sort (walk-forward), rung 2, the target ladder with its
shuffled nulls, the earlier-seasons and held-out checks, the saved table and the report.

    python -m pcf.experts.player_style.run             # everything, logged to MLflow
    python -m pcf.experts.player_style.run --no-log    # the report only
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import polars as pl

from pcf.config import get_config
from pcf.experts.player_style import cells as C
from pcf.experts.player_style import data as D
from pcf.experts.player_style import ladder as L
from pcf.experts.player_style import shrink as S
from pcf.experts.player_style import target as T
from pcf.experts.player_style.measures import CELLS, START

c = pl.col
PROJECT = "player-style"
ROLES_RUN = "696a3f0b827f48549dfc9e3393655df1"  # roles-archetypes' pinned history
REPORT = Path(__file__).resolve().parents[4] / "projects" / PROJECT / "build"
TESTS = range(2021, 2025)
EARLIER = (2019, 2020)
COPIES = 19


class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.metrics: dict[str, float] = {}

    def __call__(self, *text: str) -> None:
        for t in text:
            self.lines.append(t)
            print(t, flush=True)

    def metric(self, name: str, value: float) -> None:
        if np.isfinite(value):
            self.metrics[name] = float(value)


def fmt(g: dict) -> str:
    return f"{g['gain']:+.2f} points (90% {g['lo']:+.2f} to {g['hi']:+.2f}; {g['n']} rows)"


def roles_history() -> pl.DataFrame:
    return pl.read_parquet(get_config().zone("outputs") / "roles-archetypes" / ROLES_RUN / "history.parquet")


def known_at(rh: pl.DataFrame) -> pl.DataFrame:
    """Each season's known-at: roles-archetypes' (the day after the Super Bowl) where it has the season."""
    have = rh.group_by("season").agg(as_of=c("as_of").max()).with_columns(c("season").cast(pl.Int32))
    miss = [s for s in D.SEASONS if s not in have["season"].to_list()]
    est = pl.DataFrame({"season": miss, "as_of": [datetime(s + 1, 2, 6, 23, 30, tzinfo=timezone.utc) for s in miss]}, schema={"season": pl.Int32, "as_of": have.schema["as_of"]})
    return pl.concat([have, est])


def main(argv: Sequence[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--no-yardstick", action="store_true")
    args = ap.parse_args(argv)
    out = Report()
    g, pos = D.games(), D.positions()
    rh = roles_history()
    roles = rh.filter(c("side") == "offense")
    rfull = rh.sort(["gsis_id", "season", "snaps"], descending=[False, False, True]).unique(["gsis_id", "season"], keep="first", maintain_order=True)
    s = C.season_sums(g, pos, rfull.select("gsis_id", c("season").cast(pl.Int32), "role"))
    hh = C.halves(g)
    out(f"player-style build: {g.height:,} player-game rows, seasons 2009-2024 (participation's measures 2016 on; over-expected measures refit on earlier seasons, 2011 on); "
        f"{s.height:,} player-seasons; the 2025 vault closed")

    # ---------------------------------------------------------------- the sort
    out("\n== The sort, walk-forward: for each season S the cells that follow the player, from pairs whose next season is S or earlier")
    tables = C.pair_tables(s)
    sort = C.sort_walk(tables, range(2010, 2025))
    portable = L.portable_lists(sort)
    p20 = portable[2020]
    final = portable[2024]
    st20 = sort.filter(c("as_of_season") == 2020)
    out(f"  {len(CELLS)} candidate cells (RB personnel cells out); portable as of 2020 (the training seasons): {len(p20)}; as of 2024: {len(final)}")
    for m, gp in CELLS:
        r = st20.filter((c("measure") == m) & (c("group") == gp))
        if r.is_empty():
            continue
        r = r.row(0, named=True)
        out(f"  {m:16} {gp:3} pairs {r['pairs']:5d} movers {r['movers']:4d} stayers {r['stayers']:+.2f} movers {r['movers_r']:+.2f} (lo {r['mv_lo']:+.2f}) kept {100 * r['kept']:5.0f}% {'PORTABLE' if r['follows'] else '--------'}{'  (starting table)' if (m, gp) in START else ''}")
    start_keep = [x for x in START if x in p20]
    new_cells = [x for x in p20 if x not in START]
    out(f"  B7: starting cells kept as portable as of 2020: {len(start_keep)} of {len(START)} (bet: 8+ of the 10-11 listed); lost: {sorted(set(START) - set(p20))}")
    out(f"  B8: portable cells outside the starting table: {len(new_cells)}: {new_cells}")
    out.metric("n_portable_2020", len(p20))
    out.metric("starting_kept_2020", len(start_keep))

    # ---------------------------------------------------------------- shrinkage: one season or several
    out("\n== Rung 2: the shrunk rate, one season against three (decay 0.5), forecasting each measure's own next season (pairs with next season 2021-2024, the 2020 cell list)")
    tbl = {d: S.table(s, hh, d, range(2010, 2025)) for d in (0.5, 0.0)}
    rf = {d: L.rate_forecasts(tbl[d], s, p20) for d in tbl}
    one, multi = rf[0.0], rf[0.5]
    both = one.select("gsis_id", "season", "measure", "group", shrunk1="shrunk_c").join(multi, on=["gsis_id", "season", "measure", "group"]).rename({"shrunk_c": "shrunkM"})
    for a, b, label in (("rate_c", "shrunk1", "one-season shrunk against raw"), ("rate_c", "shrunkM", "three-season shrunk against raw"), ("role_c", "shrunkM", "three-season shrunk against the position-and-role mean"),
                        ("shrunk1", "shrunkM", "three seasons against one")):
        gg, lo, hi = L.gain_vs(both, b, a)
        out(f"  {label}: {gg:+.1f}% of weighted squared error (90% {lo:+.1f} to {hi:+.1f}; {both.height} cell-rows)")
        out.metric(f"rung2_{b}_vs_{a}", gg)
    multi_wins = L.gain_vs(both, "shrunkM", "shrunk1")
    decay = 0.5 if multi_wins[1] > 0 else 0.0  # a tie goes to the simpler one season (rule k)
    out(f"  shipped variant: {'three seasons (decay 0.5)' if decay else 'one season'} (a tie goes to one season)")
    pick = both
    cell_wins = []
    for m, gp in p20:
        q = pick.filter((c("measure") == m) & (c("group") == gp))
        if q.height < 20:
            continue
        gr = L.gain_vs(q, "shrunkM" if decay else "shrunk1", "rate_c", draws=200)
        gm = L.gain_vs(q, "shrunkM" if decay else "shrunk1", "role_c", draws=200)
        cell_wins.append((m, gp, q.height, gr, gm))
        out(f"    {m:16} {gp:3} rows {q.height:4d}: against raw {gr[0]:+6.1f}% ({gr[1]:+.1f} to {gr[2]:+.1f}); against the role mean {gm[0]:+6.1f}% ({gm[1]:+.1f} to {gm[2]:+.1f})")
    nb = sum(1 for x in cell_wins if x[3][1] > 0)
    nm = sum(1 for x in cell_wins if x[4][1] > 0)
    out(f"  B4: shrunk clearly beats raw in {nb} of {len(cell_wins)} cells; B5: clearly beats the role mean in {nm} of {len(cell_wins)}")
    out.metric("b4_cells_beating_raw", nb / max(len(cell_wins), 1))
    out.metric("b5_cells_beating_mean", nm / max(len(cell_wins), 1))
    tshr = tbl[decay]

    # ---------------------------------------------------------------- the target ladder
    from pcf.experts.roles_archetypes import data as RD

    cnt, _ = RD.counts()
    feats = RD.walk_features(cnt)
    pairs_t = T.target_pairs(s, T.roles_rows(roles))
    zctrl = L.zprime(feats, tshr, [], range(2016, 2025), False)
    out(f"\n== The no-noise target: movers' next-season yards in the crude yardstick's units, test seasons 2021-2024; {pairs_t.height} pairs 2016-2024 "
        f"({', '.join(f'{k} {n}' for k, n in pairs_t.group_by('group').len().sort('group').iter_rows())}); the 2020 cell list")

    def designs_for(table: pl.DataFrame, cells: Sequence[tuple[str, str]], struct: bool = True):
        return L.make_designs(pairs_t, table, cells, feats, zctrl, struct)

    pred = T.walk(pairs_t, designs_for(tshr, p20), TESTS)
    mv, stay = pred.filter(c("moved")), pred.filter(~c("moved"))
    out(f"  held-out rows: {mv.height} movers, {stay.height} stayers")
    res = {}
    for name, label in (("raw", "rung 1, last season's raw rates beside the baseline"), ("shr", "rung 3, ridge on the shrunk table beside the baseline"),
                        ("ctrl", "roles-archetypes' space refit without the table (control)"), ("struct", "rung 4, the table as extra coordinates in the refit space")):
        for who, df in (("movers", mv), ("stayers", stay)):
            res[(name, who)] = T.gains(df, name, "base")
            out(f"  {label} against the baseline, {who}: {fmt(res[(name, who)])}")
            out.metric(f"{name}_{who}", res[(name, who)]["gain"])
    out(f"  baseline's share of the movers' squared error removed: {res[('shr', 'movers')]['share_base']:.1f}%")
    out(f"  rung 4 against rung 3, movers: {fmt(T.gains(mv, 'struct', 'shr'))}; rung 4 against the refit without the table, movers: {fmt(T.gains(mv, 'struct', 'ctrl'))}; "
        f"rung 4 against the shipped roles-archetypes (the baseline), movers: {fmt(res[('struct', 'movers')])}")
    out(f"  rung 3 (shrunk) against rung 1 (raw), movers: {fmt(T.gains(mv, 'shr', 'raw'))}")
    out.metric("struct_vs_shr", T.gains(mv, "struct", "shr")["gain"])

    # per group and per season (W13)
    out("\n  gains by group and by season, movers (rung 3; rung 4 beside)")
    for grp in T.GROUPS:
        q = mv.filter(c("group") == grp)
        if q.height >= 8:
            out(f"    {grp}: rung 3 {fmt(T.gains(q, 'shr', 'base', draws=500))}; rung 4 {fmt(T.gains(q, 'struct', 'base', draws=500))}")
    seas_rows = []
    for t_ in TESTS:
        q = mv.filter(c("y_t") == t_)
        a, b = T.gains(q, "shr", "base", draws=300), T.gains(q, "struct", "base", draws=300)
        seas_rows.append({"season": t_, "movers": q.height, "shr": a["gain"], "shr_lo": a["lo"], "shr_hi": a["hi"], "struct": b["gain"], "struct_lo": b["lo"], "struct_hi": b["hi"]})
        out(f"    {t_}: {q.height} movers; rung 3 {a['gain']:+.2f} ({a['lo']:+.2f} to {a['hi']:+.2f}); rung 4 {b['gain']:+.2f} ({b['lo']:+.2f} to {b['hi']:+.2f})")
    out(f"  seasons where rung 3 is above zero: {sum(1 for r in seas_rows if r['shr'] > 0)} of {len(seas_rows)}")
    # drop the RB (the brief's failure rule)
    norb = mv.filter(c("group") != "RB")
    out(f"  without the RB group (the brief's flag): rung 3 {fmt(T.gains(norb, 'shr', 'base'))}; rung 4 {fmt(T.gains(norb, 'struct', 'base'))}")
    for grp in ("WR", "TE", "QB"):
        pass

    # the shuffled null
    out(f"\n  shuffled null: {COPIES} copies (a player's table handed to another player of his group and season, in training and test rows), each through the same walk; the real gain must be above zero and beat every copy")
    copies = {"shr": [], "struct": []}
    for i in range(COPIES):
        sh = L.shuffled_ids(tshr, 500 + i)
        pr = T.walk(pairs_t, L.make_designs(pairs_t, sh, p20, feats, zctrl, True), TESTS).filter(c("moved"))
        copies["shr"].append(T.gains(pr, "shr", "base", draws=10)["gain"])
        copies["struct"].append(T.gains(pr, "struct", "base", draws=10)["gain"])
    for name in ("shr", "struct"):
        real = res[(name, "movers")]
        best = max(copies[name])
        beat = sum(1 for x in copies[name] if real["gain"] > x)
        out(f"  {name}: real {real['gain']:+.2f}; copies {', '.join(f'{x:+.2f}' for x in sorted(copies[name])[-5:])} (top 5 of {COPIES}); beats {beat} of {COPIES}; "
            f"counts: {bool(real['lo'] > 0 and real['gain'] > best)}")
        out.metric(f"{name}_null_best", best)
        out.metric(f"{name}_null_beaten", beat)

    # absolute-error check (no noise: B16)
    y, b0, b1 = mv["y"].to_numpy(), mv["base"].to_numpy(), mv["shr"].to_numpy()
    mae0, mae1 = np.mean(np.abs(y - b0)), np.mean(np.abs(y - b1))
    out(f"  absolute error on movers: baseline {mae0:.4f}, with the table {mae1:.4f} ({100 * (mae0 - mae1) / mae0:+.2f}%)")
    out.metric("b16_abs_gain_pct", 100 * (mae0 - mae1) / mae0)

    # ---------------------------------------------------------------- earlier seasons (W14)
    out("\n== The earlier-seasons check (W14): movers whose next season is 2019 or 2020, each season's cell list from the sort through the season before, training pairs from 2016")
    pe = []
    for t_ in EARLIER:
        cells_t = portable[t_ - 1]
        pe.append(T.walk(pairs_t, L.make_designs(pairs_t, tshr, cells_t, feats, zctrl, True), [t_]))
    pe = pl.concat(pe)
    mve = pe.filter(c("moved"))
    ge, gs = T.gains(mve, "shr", "base"), T.gains(mve, "struct", "base")
    out(f"  rung 3 against the baseline: {fmt(ge)}; rung 4: {fmt(gs)}; reverses (interval wholly below zero): rung 3 {ge['hi'] < 0}, rung 4 {gs['hi'] < 0}")
    out.metric("earlier_shr", ge["gain"])
    out.metric("earlier_struct", gs["gain"])

    # ---------------------------------------------------------------- held-out re-check of every portable measure
    out("\n== Does each portable cell (the 2020 list) still follow on the held-out pairs (next season 2021-2024)?")
    rc = L.recheck(tables, p20)
    for r in rc.iter_rows(named=True):
        out(f"  {r['measure']:16} {r['group']:3} movers {r['movers']:4d} stayers {r['stayers']:+.2f} movers {r['movers_r']:+.2f} (lo {r['mv_lo']:+.2f}) kept {100 * r['kept']:5.0f}% {'follows' if r['follows'] else 'does not'}")
    nfol = int(rc["follows"].sum())
    out(f"  B9/B10: {nfol} of {rc.height} still follow ({100 * nfol / max(rc.height, 1):.0f}%)")
    out.metric("recheck_follow_share", nfol / max(rc.height, 1))

    # ---------------------------------------------------------------- interval coverage (B15)
    cov = rf[decay].filter(c("measure").is_in([m for m, _ in p20]))
    lohi = tshr.select("gsis_id", "season", "measure", "group", "shrunk_lo", "shrunk_hi", "shrunk", "mu")
    k = cov.join(lohi, on=["gsis_id", "season", "measure", "group"])
    inside = ((k["y"] + k["mu"] >= k["shrunk_lo"]) & (k["y"] + k["mu"] <= k["shrunk_hi"])).mean()
    out(f"\n== B15: the 80% interval on a shrunk rate holds next season's measured (season-mean-adjusted) rate in {100 * inside:.0f}% of held-out rows (an interval for the true rate, so next season's own noise is not in it)")
    out.metric("b15_coverage", float(inside))

    # ---------------------------------------------------------------- the crude yardstick (B14)
    if not args.no_yardstick:
        yardstick(tshr, p20, out)

    # ---------------------------------------------------------------- the saved table
    table = ship(tshr, sort, s, rfull, known_at(rh))
    cell_table = sort.filter(c("as_of_season") == 2024).with_columns(portable=c("follows"), in_start=pl.struct("measure", "group").map_elements(lambda r: (r["measure"], r["group"]) in START, return_dtype=pl.Boolean))
    out(f"\n== The table: {table.height:,} rows, {table['gsis_id'].n_unique():,} players, seasons {table['season'].min()}-{table['season'].max()}; {len(final)} portable cells as of 2024")
    out("  cells as of 2024: " + "; ".join(f"{m} {gp}" for m, gp in final))
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "report.txt").write_text("\n".join(out.lines) + "\n", encoding="utf-8")
    pl.DataFrame(seas_rows).write_csv(REPORT / "gains_by_season.csv")
    sort.write_csv(REPORT / "sort_walk.csv")
    if args.no_log:
        table.write_parquet(D.cache_dir() / "history_preview.parquet")
        return
    from pcf.core import tracking

    with tracking.attempt(PROJECT, train_end=table["train_end"].max(), name="player-style v1", params={"cells": len(CELLS), "decay": decay, "copies": COPIES}) as run:
        folder = get_config().zone("outputs") / PROJECT / run.info.run_id
        folder.mkdir(parents=True, exist_ok=True)
        table.write_parquet(folder / "history.parquet")
        cell_table.write_parquet(folder / "cells.parquet")
        tracking.log_metrics(out.metrics)
        tracking.log_text("\n".join(out.lines), "report.txt")
        print(f"\nhistory: {folder / 'history.parquet'} ({table.height:,} rows); run {run.info.run_id}")


def yardstick(tshr: pl.DataFrame, cells: Sequence[tuple[str, str]], out: Report, copies: int = COPIES) -> None:
    """The deployed use (B14): the pass-catchers' portable cells, last season's shrunk values, as extra
    columns on the crude forecaster's receiving rest-of-season board beside participation, against
    copies shuffled within season (decision 0037 call 13)."""
    from pcf.baselines.crude import yardstick as Y

    pc = [(m, g) for m, g in cells if g in ("WR", "TE", "RB")]
    t = tshr.filter(pl.struct("measure", "group").is_in([{"measure": m, "group": g} for m, g in pc]))
    t = t.with_columns(col=c("measure") + pl.lit("_") + c("group")).pivot(on="col", index=["gsis_id", "season"], values="shrunk_c")
    t = t.with_columns(season=c("season") + 1).rename({k: f"ps_{k}" for k in t.columns if k not in ("gsis_id", "season")})
    cols = [k for k in t.columns if k not in ("gsis_id", "season")]
    out(f"\n== B14, the crude yardstick (receiving, rest of season, beside participation): last season's shrunk table for {len(pc)} pass-catcher cells as extra columns; {copies} copies shuffled within season")
    board = Y.load_board("receiving", "rest")
    rows = board.features.select(*board.keys, "season")
    frame = rows.join(t, on=["gsis_id", "season"], how="left").drop("season")
    r = Y.score_input(board, frame, "player-style table", beside=("participation",))
    nulls = []
    for i in range(copies):
        rng = np.random.default_rng(700 + i)
        key = t["season"].to_numpy()
        order = np.arange(t.height)
        for sv in np.unique(key):
            idx = np.flatnonzero(key == sv)
            order[idx] = idx[rng.permutation(len(idx))]
        sh = pl.concat([t.select("gsis_id", "season"), t.select(cols)[order]], how="horizontal")
        fr = rows.join(sh, on=["gsis_id", "season"], how="left").drop("season")
        nulls.append(Y.score_input(board, fr, f"copy {i}", beside=("participation",))["alone"])
    counts = r["alone_lo"] > 0 and r["alone"] > max(nulls)
    out(f"  adds {100 * r['alone']:+.2f}% of the squared error (90% {100 * r['alone_lo']:+.2f} to {100 * r['alone_hi']:+.2f}); range score {100 * r['range_alone']:+.2f}%; copies' best {100 * max(nulls):+.2f}%; {r['verdict']}; counts: {counts} ({r['rows']} rows)")
    out.metric("b14_yardstick_alone", r["alone"])


def ship(tshr: pl.DataFrame, sort: pl.DataFrame, s: pl.DataFrame, rfull: pl.DataFrame, known: pl.DataFrame) -> pl.DataFrame:
    """The published table: a row per player-season and portable cell (portable by the sort through
    that season), raw rate and chances, the shrunk rate with its 80% interval, the cell's share kept
    and movers behind it, known-at and train-end."""
    t = tshr.join(sort.select(season="as_of_season", measure="measure", group="group", portable="follows", share_kept="kept", movers_behind="movers", stayers_repeat="stayers"),
                  on=["season", "measure", "group"], how="inner").filter(c("portable"))
    t = t.join(known.rename({"as_of": "as_of"}), on="season", how="left")
    return t.select("gsis_id", "season", "team", "group", "role", "measure", "chances", raw=c("rate"), mu="mu", k="k", reliability="reliability", shrunk="shrunk",
                    shrunk_lo="shrunk_lo", shrunk_hi="shrunk_hi", shrunk_c="shrunk_c", share_kept="share_kept", movers_behind="movers_behind", stayers_repeat="stayers_repeat",
                    as_of="as_of", train_end="as_of", cadence=pl.lit("retrospective"))


if __name__ == "__main__":
    main()
