# ruff: noqa: E501
"""N16, I561: yards after contact pulled with stabilization's k against N10b's 16-game mean
(N16_bets.md).

Run from pcf/:  python projects/retro/batches/n16_i561.py > projects/retro/batches/n16_i561.txt
"""

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

from pcf.baselines.crude import yardstick as Y  # noqa: E402
from pcf.config import get_config  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import n10b_common as C  # noqa: E402
import n10b_measures as M  # noqa: E402

warnings.filterwarnings("ignore")
c = pl.col
HERE = Path(__file__).parent
K = 149.0
WINDOW = 16


def windows(games: pl.DataFrame, roster: pl.DataFrame) -> pl.DataFrame:
    """unit, season, week, n (carries), rate: sums over his previous 16 games with a carry."""
    g = games.filter(c("den") > 0, c("num").is_not_null()).with_columns(t=c("season") * 100 + c("week")).sort("unit", "t")
    weeks = np.arange(1, C.WEEKS + 1)
    seasons: dict = {}
    for u, s in pl.concat([roster.select("unit", "season"), games.select("unit", "season")]).unique().sort("unit", "season").iter_rows():
        seasons.setdefault(u, []).append(s)
    out = []
    for (u,), part in g.partition_by("unit", as_dict=True, maintain_order=True).items():
        t = part["t"].to_numpy()
        num = np.concatenate([[0.0], np.cumsum(part["num"].to_numpy().astype(float))])
        den = np.concatenate([[0.0], np.cumsum(part["den"].to_numpy().astype(float))])
        for s in seasons[u]:
            hi = np.searchsorted(t, s * 100 + weeks, side="left")
            lo = np.maximum(hi - WINDOW, 0)
            n = den[hi] - den[lo]
            with np.errstate(invalid="ignore", divide="ignore"):
                rate = (num[hi] - num[lo]) / n
            out.append(pl.DataFrame({"unit": u, "season": s, "week": weeks, "n": n, "rate": rate}))
    return pl.concat(out).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32), c("rate").fill_nan(None))


def priors(games: pl.DataFrame) -> pl.DataFrame:
    """season, week, prior: the backs' rate in the seasons before; the first season with data uses
    its own earlier weeks."""
    first = games["season"].min()
    out = []
    for s in range(first, C.LAST + 1):
        for w in range(1, C.WEEKS + 1):
            past = games.filter(c("season") < s) if s > first else games.filter((c("season") == s) & (c("week") < w))
            p = float(past["num"].sum() / past["den"].sum()) if past.height else None
            out.append({"season": s, "week": w, "prior": p})
    return pl.DataFrame(out).with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))


def walk_k() -> dict[int, float]:
    """stabilization's saved k for yards after contact, by the season it is used in."""
    root = get_config().zone("outputs") / "stabilization" / "d835ef7928294f249059dc74f3862b2f"
    t = pl.scan_parquet(root / "player_season.parquet").filter(c("season") <= C.LAST, c("quantity").str.starts_with("yaco")).collect()
    return {int(s): float(k) for s, k in t.group_by("season").agg(c("k").mean()).sort("season").iter_rows()}


def main() -> None:
    sched = M.schedule()
    pos = M.positions_by_season()
    backs = pos.filter(c("group") == "RB").select("unit", "season")
    _, games, _ = M.player_games(sched)["pl_after_contact"]
    games = games.with_columns(c("season").cast(pl.Int32), c("week").cast(pl.Int32))
    mine = games.join(backs, on=["unit", "season"], how="semi").filter(c("den") > 0, c("num").is_not_null())

    pad = pos.join(games.select("unit", "season").unique(), on=["unit", "season"], how="anti")
    pad = pad.join(games.select("unit").unique(), on="unit", how="semi").select("unit", "season", week=pl.lit(None, pl.Int32), num=None, den=None)
    plain = C.rolled(pl.concat([games, pad], how="diagonal_relaxed"))

    w = windows(games, pos).join(priors(mine), on=["season", "week"], how="left")
    pulled = w.with_columns(v=pl.when(c("n") > 0).then(c("prior") + c("n") / (c("n") + K) * (c("rate") - c("prior"))))
    pulled = pulled.select("unit", "season", "week", "v")
    ks = walk_k()
    print(f"stabilization's saved k by season: {ks}")
    wk = w.with_columns(k=c("season").replace_strict(ks, default=None, return_dtype=pl.Float64))
    wk = wk.with_columns(k=c("k").fill_null(pl.lit(ks[min(ks)]) if ks else K))
    walked = wk.with_columns(v=pl.when(c("n") > 0).then(c("prior") + c("n") / (c("n") + c("k")) * (c("rate") - c("prior")))).select("unit", "season", "week", "v")
    same = pulled.join(plain.rename({"v": "p"}), on=["unit", "season", "week"], how="left").with_columns(v=pl.when(c("p").is_not_null()).then(c("v"))).select("unit", "season", "week", "v")

    def grid(name: str, table: pl.DataFrame) -> C.Grid:
        return C.Grid(name, "player", table, positions=("RB",), groups=pos)

    forms = {"plain": grid("plain", plain), "pulled": grid("pulled", pulled), "pulled_same_rows": grid("pulled_same_rows", same), "pulled_walk_k": grid("pulled_walk_k", walked)}
    run = M.plays(sched).filter((c("play_type") == "run") & (c("qb_kneel").fill_null(0) != 1))
    ypc = C.Grid("opp_ypc", "opponent", C.rolled(M._games(run, "defteam", c("yards_gained"), pl.lit(1.0))))
    seas = []
    for horizon in C.HORIZONS:
        board = Y.load_board("rushing", horizon)
        rows = C.board_rows(board, sched)
        groups = tuple(board.base.expert_groups())
        ypc_f = C.frame_for(ypc, rows, board.keys)
        ypc_fill = float(ypc_f["opp_ypc"].median())
        print(f"\n== rushing {horizon}")
        preds = {}
        for name, g in forms.items():
            for label, beside, extra in (("crude", (), []), ("experts+opp_ypc", groups, [ypc_f])):
                s = C.score(board, rows, g, beside=beside, extra_frames=extra)
                print(f"  {name:17s} beside {label:16s} gain {100 * s['gain']:+.3f}% ({100 * s['lo']:+.3f} to {100 * s['hi']:+.3f}) range score {100 * s['range_gain']:+.3f}% copies' max {100 * s['copies_max']:+.3f}% cover {s['coverage']:.2f}", flush=True)
                seas += [{"horizon": horizon, "test": f"{name}|{label}", "season": a, "gain": b} for a, b in s["seasons"].items()]
            # the forecasts, for the head-to-head
            f = C.frame_for(g, rows, board.keys)
            fill = float(f[name].median())
            for label, beside, extra, fills in (("crude", (), [], {}), ("experts+opp_ypc", groups, [ypc_f], {"opp_ypc": ypc_fill})):
                feats = C.feats_with(board, [*extra, f], {**fills, name: fill})
                preds[(name, label)] = board.forecast(beside, extra=[*fills, name], feats=feats)
        for name in list(forms)[1:]:
            for label in ("crude", "experts+opp_ypc"):
                new, base = preds[(name, label)], preds[("plain", label)]
                g = Y.gain(new, base, board.keys)
                print(f"  HEAD TO HEAD {name:17s} over plain, beside {label:16s} {100 * g.share:+.3f}% ({100 * g.lo:+.3f} to {100 * g.hi:+.3f}) range score {100 * g.range_share:+.3f}% ({100 * g.range_lo:+.3f} to {100 * g.range_hi:+.3f})")
                wk_ = Y._weekly(new, base, board.keys, None).group_by("season").agg(a=c("se_a").sum(), b=c("se_b").sum()).sort("season")
                by = {int(s): float(1 - a / b) for s, a, b in wk_.iter_rows()}
                print("      by season: " + " ".join(f"{s % 100}:{100 * v:+.2f}" for s, v in by.items()))
                seas += [{"horizon": horizon, "test": f"{name}_over_plain|{label}", "season": s, "gain": v} for s, v in by.items()]
    pl.DataFrame(seas).write_csv(HERE / "n16_i561_seasons.csv")


if __name__ == "__main__":
    main()
