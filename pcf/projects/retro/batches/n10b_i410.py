# ruff: noqa: E501
"""N10b, I410: the ownership map (N10b_bets.md).

Team measures: next season's value on this season's, plus this season's x "stayed" for six owners
at once, standard errors clustered by team, Benjamini-Hochberg at 10% over every measure x owner.
"Stayed" is read as of week 1 of the next season. Player and QB measures: the movers reading
(`pcf.validation.owners`). Then the owner-change flag on the ten boards.

Run from pcf/:  python projects/retro/batches/n10b_i410.py > projects/retro/batches/n10b_i410.txt
"""

from pcf.core.seal import seal

seal()

import re  # noqa: E402
import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
from scipy import stats as sps  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.config import get_config  # noqa: E402
from pcf.validation import owners  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n7_coord  # noqa: E402
import n10b_common as C  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
M.SEASONS = list(range(2006, C.LAST + 1))
OWNERS = ("head_coach", "off_coord", "def_coord", "qb", "line", "receivers")


def person(v: str | None) -> str | None:
    if not v:
        return None
    v = v.rsplit("}", 1)[-1]  # a few pages leaked their style sheet
    return n7_coord.norm(n7_coord.last_name(v) or re.sub(r"\(.*?\)", "", v))


def stayed(sched: pl.DataFrame) -> pl.DataFrame:
    """team, season t, one flag per owner: still there at week 1 of t+1."""
    reg = sched.filter(c("game_type") == "REG")
    pre = reg.join(M.part("team_game", "pregame").select("game_id", "team", "coach", "qb_id"), on=["game_id", "team"]).sort("team", "season", "week")
    ts = pre.group_by("team", "season", maintain_order=True).agg(open_coach=c("coach").drop_nulls().first(), last_coach=c("coach").drop_nulls().last(), open_qb=c("qb_id").drop_nulls().first(), main_qb=c("qb_id").drop_nulls().mode().sort().first())
    k = pl.scan_parquet(get_config().zone("interim") / "coordinators" / "coordinators.parquet").filter(c("season") <= C.LAST).collect()
    names = [{"team": r["team"], "season": r["season"], "oc_open_n": person(r["oc_open"]), "dc_open_n": person(r["dc_open"]), "oc_last_n": person(r["oc_final"] or r["oc"]), "dc_last_n": person(r["dc_final"] or r["dc"])} for r in k.iter_rows(named=True)]
    ts = ts.join(pl.DataFrame(names, infer_schema_length=None).with_columns(c("season").cast(pl.Int32)), on=["team", "season"], how="left")
    nxt = ts.select("team", (c("season") - 1).alias("season"), c("open_coach").alias("coach_n"), c("open_qb").alias("qb_n"), c("oc_open_n").alias("oc_n"), c("dc_open_n").alias("dc_n"))
    p = ts.join(nxt, on=["team", "season"])
    hc = c("last_coach") == c("coach_n")

    def coord(last: str, new: str) -> pl.Expr:  # no coordinator named either year: the head coach's
        return pl.when(c(last).is_null() & c(new).is_null()).then(hc).otherwise((c(last) == c(new)).fill_null(False))

    p = p.with_columns(head_coach=hc, off_coord=coord("oc_last_n", "oc_n"), def_coord=coord("dc_last_n", "dc_n"), qb=c("main_qb") == c("qb_n"))
    # the line and the receivers: from snap counts (2012 on) and the next season's week-1 roster
    ro = M.part("player_game", "roster").select("gsis_id", "game_id", "season", "week", "team", "position")
    sn = M.part("player_game", "snaps", list(range(2012, C.LAST + 1))).select("gsis_id", "game_id", "offense_snaps")
    st = M.part("player_game", "stats").select("gsis_id", "game_id", "targets")
    use = ro.join(sn, on=["gsis_id", "game_id"]).filter(c("position").is_in(["OL", "T", "G", "C", "OT", "OG"]))
    five = use.group_by("team", "season", "gsis_id").agg(n=c("offense_snaps").sum()).sort(["team", "season", "n", "gsis_id"], descending=[False, False, True, False]).group_by("team", "season", maintain_order=True).head(5)
    rec = ro.join(st, on=["gsis_id", "game_id"]).filter(c("position").is_in(["WR", "TE"]), c("season") >= 2012)
    two = rec.group_by("team", "season", "gsis_id").agg(n=c("targets").sum()).sort(["team", "season", "n", "gsis_id"], descending=[False, False, True, False]).group_by("team", "season", maintain_order=True).head(2)
    wk1 = ro.filter(c("week") == 1).select("team", (c("season") - 1).alias("season"), "gsis_id", back=pl.lit(1)).unique()

    def back(top: pl.DataFrame, need: int, name: str) -> pl.DataFrame:
        j = top.with_columns(c("season").cast(pl.Int32)).join(wk1.with_columns(c("season").cast(pl.Int32)), on=["team", "season", "gsis_id"], how="left")
        return j.group_by("team", "season").agg((c("back").fill_null(0).sum() >= need).alias(name))

    p = p.join(back(five, 3, "line"), on=["team", "season"], how="left").join(back(two, 2, "receivers"), on=["team", "season"], how="left")
    return p.select("team", "season", *OWNERS)


def season_values(sched: pl.DataFrame) -> dict[str, tuple[str, pl.DataFrame]]:
    """name -> (row side, team, season, v)."""
    out = {}
    for name, (side, g) in M.team_games(sched).items():
        out[name] = (side, g.group_by(c("unit").alias("team"), "season").agg(v=c("num").sum() / c("den").sum()).sort("team", "season"))
    ch = M.charted()
    for name, (side, col) in M.CHARTED.items():
        out[name] = (side, ch.select("team", "season", v=c(col).cast(pl.Float64)).sort("team", "season"))
    return out


def clustered(X: np.ndarray, y: np.ndarray, g: np.ndarray):
    inv = np.linalg.pinv(X.T @ X)
    b = inv @ X.T @ y
    e = y - X @ b
    groups = np.unique(g)
    meat = sum(np.outer(X[g == k].T @ e[g == k], X[g == k].T @ e[g == k]) for k in groups)
    G, n, p = len(groups), len(y), X.shape[1]
    V = inv @ meat @ inv * G / (G - 1) * (n - 1) / (n - p)
    return b, np.sqrt(np.diag(V)), G - 1


def team_map(sched: pl.DataFrame):
    flags = stayed(sched)
    values = season_values(sched)
    terms, shown = [], {}
    for name, (side, v) in values.items():
        v = v.with_columns(c("season").cast(pl.Int32), v=c("v").fill_nan(None)).drop_nulls("v")
        v = v.with_columns(v=c("v") - c("v").mean().over("season"))
        p = v.join(v.select("team", (c("season") - 1).alias("season"), nxt="v"), on=["team", "season"])
        if p.height < 40:
            continue
        r = float(np.corrcoef(p["v"], p["nxt"])[0, 1])
        shown[name] = {"side": side, "season_r": r, "pairs_all": p.height}
        if r < 0.2:
            continue
        q = p.join(flags, on=["team", "season"]).drop_nulls().sort("team", "season")
        x = q["v"].to_numpy()
        S = np.column_stack([q[o].cast(pl.Float64).to_numpy() for o in OWNERS])
        X = np.column_stack([np.ones(len(x)), x, S, x[:, None] * S])
        b, se, df = clustered(X, q["nxt"].to_numpy(), q["team"].to_numpy())
        shown[name] |= {"pairs": q.height, "base_slope": float(b[1])}
        for i, o in enumerate(OWNERS):
            j = 2 + len(OWNERS) + i
            terms.append({"measure": name, "owner": o, "term": float(b[j]), "lo": float(b[j] - sps.t.ppf(0.95, df) * se[j]), "hi": float(b[j] + sps.t.ppf(0.95, df) * se[j]), "p": float(sps.t.sf(b[j] / se[j], df)), "left": float(1 - S[:, i].mean())})
    t = pl.DataFrame(terms).sort("p")
    m = t.height
    ok = np.flatnonzero(t["p"].to_numpy() <= 0.10 * np.arange(1, m + 1) / m)
    t = t.with_columns(clear=pl.int_range(0, m) < (int(ok.max()) + 1 if len(ok) else 0))
    print(f"== I410, team measures: {len(shown)} measured, {t['measure'].n_unique()} carry season to season (r 0.2+); {m} owner terms; {int(t['clear'].sum())} clear after Benjamini-Hochberg at 10%")
    for name, s in sorted(shown.items(), key=lambda kv: -kv[1]["season_r"]):
        if "pairs" not in s:
            print(f"  {name:24s} season r {s['season_r']:+.2f}: not mapped (under 0.2)")
            continue
        mine = t.filter(c("measure") == name).sort("term", descending=True)
        clear = mine.filter(c("clear"))["owner"].to_list()
        top = " | ".join(f"{a['owner']} {a['term']:+.2f} ({a['lo']:+.2f} to {a['hi']:+.2f}) p {a['p']:.4f}" for a in mine.head(3).iter_rows(named=True))
        print(f"  {name:24s} season r {s['season_r']:+.2f} pairs {s['pairs']} OWNER {'+'.join(clear) or 'none clear'} :: {top}")
    t.write_csv(HERE / "n10b_i410_terms.csv")
    pl.DataFrame([{"measure": k, **v} for k, v in shown.items()], infer_schema_length=None).write_csv(HERE / "n10b_i410_measures.csv")
    return t, values, flags, shown


def mover_map(sched: pl.DataFrame):
    pos = M.positions_by_season()
    ro = M.part("player_game", "roster").select(pid="gsis_id", season="season", team="team")
    teams = ro.group_by("pid", "season").agg(team=c("team").mode().sort().first()).with_columns(c("season").cast(pl.Int32))
    games = {name: (p, g) for name, (p, g, _) in M.player_games(sched).items()}
    games |= {name: (("QB",), g) for name, g in M.qb_games(M.plays(sched), sched).items()}
    print("\n== I410, player and QB measures: the movers reading (share kept = movers' repeat over stayers')")
    out = []
    for name, (positions, g) in games.items():
        g = g.join(pos.filter(c("group").is_in(list(positions))).select("unit", "season"), on=["unit", "season"], how="semi")
        g = g.filter(c("num").is_finite() & c("den").is_finite()).rename({"unit": "pid"}).with_columns(c("season").cast(pl.Int32))
        floor = float(g.group_by("pid", "season").agg(c("den").sum())["den"].median())
        p = owners.season_pairs(g, ["num", "den"], "den", floor, {"x": ("num", "den")}, teams)
        k = owners.kept(p, "x", seed=C.SEED, draws=1000)
        lo, hi = owners.kept_interval(p, "x", seed=C.SEED, draws=1000)
        if k["repeat"] < 0.2:
            label = "does not carry (under 0.2)"
        elif lo >= 0.5:
            label = "player"
        elif hi <= 0.5:
            label = "team or scheme"
        else:
            label = "unsettled" + (", leans player" if k["share_kept"] >= 0.5 else ", leans team")
        print(f"  {name:22s} repeat {k['repeat']:+.2f} ({k['lo90']:+.2f} to {k['hi90']:+.2f}) pairs {k['pairs']} movers {k['movers']} kept {100 * k['share_kept']:+.0f}% ({100 * lo:+.0f} to {100 * hi:+.0f}) -> {label}")
        out.append({**k, "measure": name, "kept_lo": lo, "kept_hi": hi, "owner": label})
    pl.DataFrame(out).write_csv(HERE / "n10b_i410_movers.csv")


def flag_tests(t, values, flags, sched):
    """For each clear (measure, owner): last season's value zeroed where the owner left, beside the
    plain value. Copies relabel which teams lost the owner, within season."""
    clear = t.filter(c("clear")).select("measure", "owner").rows()
    print(f"\n== I410, the owner-change flag: {len(clear)} measure-owner pairs on 10 boards")
    if not clear:
        return
    tests = []
    weeks = pl.DataFrame({"week": pl.arange(1, C.WEEKS + 1, eager=True).cast(pl.Int32)})
    for horizon in C.HORIZONS:
        for target in C.TARGETS:
            board = Y.load_board(target, horizon)
            rows = C.board_rows(board, sched)
            for name, owner in clear:
                side, v = values[name]
                v = v.with_columns(c("season").cast(pl.Int32), v=c("v").fill_nan(None)).drop_nulls("v")
                v = v.with_columns(v=c("v") - c("v").mean().over("season"))
                d = v.join(flags.select("team", "season", s=c(owner)), on=["team", "season"]).with_columns(c("season") + 1).filter(c("season") <= C.LAST).drop_nulls().sort("season", "team")

                def grid(col: str, frame: pl.DataFrame) -> C.Grid:
                    g = frame.select(unit="team", season="season", v=col).join(weeks, how="cross")
                    return C.Grid(col, side, g.select("unit", "season", "week", "v"))

                plain = C.frame_for(grid("plain", d.rename({"v": "plain"})), rows, board.keys)
                base_f = C.feats_with(board, [plain], {"plain": 0.0})
                base = board.forecast((), extra=["plain"], feats=base_f)

                def run(frame: pl.DataFrame):
                    f = C.frame_for(grid("flag", frame), rows, board.keys)
                    return board.forecast((), extra=["plain", "flag"], feats=C.feats_with(board, [plain, f], {"plain": 0.0, "flag": 0.0}))

                new = run(d.with_columns(flag=c("v") * c("s").cast(pl.Float64)))
                g = Y.gain(new, base, board.keys)
                _, z = C.stat(new, base, board.keys)
                rng = np.random.default_rng(C.SEED)
                null = []
                for _ in range(C.COPIES):
                    e = d.with_columns(r=pl.Series(rng.random(d.height))).with_columns(s2=c("s").sort_by("r").over("season"))
                    null.append(C.stat(run(e.with_columns(flag=c("v") * c("s2").cast(pl.Float64))), base, board.keys))
                w = Y._weekly(new, base, board.keys, None).group_by("season").agg(a=c("se_a").sum(), b=c("se_b").sum())
                tests.append({"input": f"{name}|{owner}", "board": target, "horizon": horizon, "kind": "team", "gain": g.share, "lo": g.lo, "hi": g.hi, "range_gain": g.range_share, "z": z, "copies_max": max(x for x, _ in null), "null_z": [x for _, x in null], "seasons": {int(s): float(1 - a / b) for s, a, b in w.iter_rows()}})
            print(f"  done {target} {horizon}", file=sys.stderr, flush=True)
    res = C.control(tests)
    print(f"  tests {res.height}; Benjamini-Hochberg survivors {int(res['bh'].sum())}; discoveries {int(res['discovery'].sum())}")
    for r in res.sort("p").head(20).iter_rows(named=True):
        print(f"  {r['input']:34s} {r['board']:10s} {r['horizon']:4s} gain {100 * r['gain']:+.3f}% ({100 * r['lo']:+.3f} to {100 * r['hi']:+.3f}) copies' max {100 * r['copies_max']:+.3f}% p {r['p']:.4f} discovery {r['discovery']}")
    res.write_csv(HERE / "n10b_i410_flag_tests.csv")
    pl.DataFrame([{"input": x["input"], "board": x["board"], "horizon": x["horizon"], "season": s, "gain": g} for x in tests for s, g in x["seasons"].items()]).write_csv(HERE / "n10b_i410_seasons.csv")


def main() -> None:
    sched = M.schedule()
    t, values, flags, _ = team_map(sched)
    print("  share of team-season pairs where each owner stayed: " + ", ".join(f"{o} {flags[o].mean():.2f}" for o in OWNERS))
    mover_map(sched)
    flag_tests(t, values, flags, sched)


if __name__ == "__main__":
    main()
