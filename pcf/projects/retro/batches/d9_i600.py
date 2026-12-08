# ruff: noqa: E501, I001, B026
"""D9, I600: a QB's carry share against his group, shrunk, beside F561's raw share (D9_bets.md).
roles-archetypes names no QB role, so the group is all QBs.

Run from pcf/:  python projects/retro/batches/d9_i600.py > projects/retro/batches/d9_i600.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
WINDOW, LEAST = 16, 4
KS = [0.0, 10.0, 25.0, 50.0, 100.0, 200.0, 400.0]


def main() -> None:
    sched = M.schedule()
    pos = M.positions_by_season()
    qbs = pos.filter(c("group") == "QB").select("unit", "season")
    st = M.part("player_game", "stats").drop("season", "week", strict=False)
    st = st.join(sched.filter(c("game_type") == "REG").select("game_id", "season", "week").unique(), on="game_id")
    games = M._games(st.filter(c("attempts") >= 5), "gsis_id", c("carries"), c("attempts") + c("sacks_suffered") + c("carries"))
    games = games.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32)).filter(c("den") > 0)

    # windows: per QB, season and week, carries and chances over his previous 16 games
    g = games.with_columns(t=c("season") * 100 + c("week")).sort("unit", "t")
    seasons: dict = {}
    for u, s in pl.concat([qbs, games.select("unit", "season")]).unique().sort("unit", "season").iter_rows():
        seasons.setdefault(u, []).append(s)
    parts = {k[0]: v for k, v in g.partition_by("unit", as_dict=True, maintain_order=True).items()}
    weeks = np.arange(1, C.WEEKS + 1)
    out = []
    for u, their in seasons.items():
        p = parts.get(u)
        t = p["t"].to_numpy() if p is not None else np.array([], dtype=int)
        num = np.concatenate([[0.0], np.cumsum(p["num"].to_numpy().astype(float))]) if p is not None else np.zeros(1)
        den = np.concatenate([[0.0], np.cumsum(p["den"].to_numpy().astype(float))]) if p is not None else np.zeros(1)
        for s in their:
            hi = np.searchsorted(t, s * 100 + weeks, side="left")
            lo = np.maximum(hi - WINDOW, 0)
            n = den[hi] - den[lo]
            with np.errstate(invalid="ignore", divide="ignore"):
                raw = (num[hi] - num[lo]) / n
            raw[hi - lo < LEAST] = np.nan
            out.append(pl.DataFrame({"unit": u, "season": s, "week": weeks, "n": n, "g": hi - lo, "raw": raw}))
    w = pl.concat(out).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32), c("raw").fill_nan(None))
    grp = w.join(qbs, on=["unit", "season"], how="semi").group_by("season", "week").agg(grp=c("raw").mean())
    w = w.join(grp, on=["season", "week"], how="left")

    # k: the pull that best predicted a QB's next-game share in earlier seasons
    h = games.join(w, on=["unit", "season", "week"], how="inner").filter(c("grp").is_not_null(), c("raw").is_not_null())
    err = {k: h.select("season", e=c("den") * (c("num") / c("den") - (c("grp") + c("n") / (c("n") + k) * (c("raw") - c("grp")))) ** 2) for k in KS}
    ks = {}
    for s in range(2013, C.LAST + 1):
        ks[s] = min(KS, key=lambda k: float(err[k].filter(c("season") < s)["e"].sum()))
    ks[2012] = ks[2013]
    print(f"k (chances) chosen on earlier seasons, by season: {ks}")
    w = w.with_columns(k=c("season").replace_strict(ks, default=ks[2012], return_dtype=pl.Float64))
    pull = pl.when(c("raw").is_not_null()).then(c("n") / (c("n") + c("k")) * (c("raw") - c("grp"))).otherwise(0.0)
    w = w.with_columns(rel=pull, lvl=pull + c("grp"))

    def grid(name: str, col: str) -> C.Grid:
        return C.Grid(name, "player", w.select("unit", "season", "week", v=col), positions=("QB",), groups=pos)

    forms = {"raw": grid("raw", "raw"), "relative": grid("relative", "rel"), "shrunk_level": grid("shrunk_level", "lvl")}
    seas = []
    for horizon in ("next",):
        board = Y.load_board("qb_rushing", horizon)
        rows = C.board_rows(board, sched)
        groups = tuple(board.base.expert_groups())
        preds = {}
        for name, gd in forms.items():
            for label, beside in (("crude", ()), ("experts", groups)):
                s = C.score(board, rows, gd, beside=beside)
                print(f"  {name:13s} beside {label:8s} gain {100 * s['gain']:+.3f}% ({100 * s['lo']:+.3f} to {100 * s['hi']:+.3f}) range score {100 * s['range_gain']:+.3f}% ({100 * s['range_lo']:+.3f} to {100 * s['range_hi']:+.3f}) copies' max {100 * s['copies_max']:+.3f}% cover {s['coverage']:.2f}", flush=True)
                seas += [{"test": f"{name}|{label}", "season": a, "value": 100 * b, "unit": "gain_pct"} for a, b in s["seasons"].items()]
                f = C.frame_for(gd, rows, board.keys)
                feats = C.feats_with(board, [f], {name: float(f[name].median())})
                preds[(name, label)] = board.forecast(beside, extra=[name], feats=feats)
        for name in ("relative", "shrunk_level"):
            for label in ("crude", "experts"):
                new, base = preds[(name, label)], preds[("raw", label)]
                gn = Y.gain(new, base, board.keys)
                print(f"  HEAD TO HEAD {name:13s} over raw, beside {label:8s} {100 * gn.share:+.3f}% ({100 * gn.lo:+.3f} to {100 * gn.hi:+.3f}) range score {100 * gn.range_share:+.3f}% ({100 * gn.range_lo:+.3f} to {100 * gn.range_hi:+.3f}) rows {gn.rows}")
                wk = Y._weekly(new, base, board.keys, None).group_by("season").agg(a=c("se_a").sum(), b=c("se_b").sum()).sort("season")
                by = {int(s): float(100 * (1 - a / b)) for s, a, b in wk.iter_rows()}
                print("      by season: " + " ".join(f"{s % 100}:{v:+.2f}" for s, v in by.items()))
                seas += [{"test": f"{name}_over_raw|{label}", "season": s, "value": v, "unit": "gain_pct"} for s, v in by.items()]
    pl.DataFrame(seas).write_csv(HERE / "d9_i600_seasons.csv")


if __name__ == "__main__":
    main()
