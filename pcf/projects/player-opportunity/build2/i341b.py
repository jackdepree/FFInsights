# ruff: noqa: E501
"""G3: the line beside the shipped forecast AND opportunity-quality's yards a chance (eff history c95835de), receiving and rushing next-game boards.
Run from pcf/:  python -W ignore projects/player-opportunity/build2/i341b.py > projects/player-opportunity/build2/i341b.txt"""
import json
import polars as pl
from pcf.baselines.crude import yardstick as Y
from pcf.composites.player_opportunity import build as B, frame as F
from pcf.config import get_config
import importlib.util, pathlib
spec = importlib.util.spec_from_file_location("ng", pathlib.Path(__file__).with_name("nextgame.py").as_posix())
c = pl.col
SEED = get_config().seed
pct = lambda x: f"{100 * x:+.2f}%"  # noqa: E731
src = pathlib.Path(__file__).with_name("nextgame.py").read_text(encoding="utf-8")
ns = {}
exec(src.split("def main")[0].replace("# ruff", "#"), ns)
walk_preds = ns["walk_preds"]
d = pl.read_parquet(F.cache_dir() / "rows_hat.parquet")
picks = json.loads((F.cache_dir() / "picks.json").read_text())["rung1"]["2019"]
pred = walk_preds(d, picks, "_sat")
p = d.select(*B.KEYS, p_use=c("p_snap").fill_null(c("p_si")))
h = pl.read_parquet(get_config().zone("outputs") / "opportunity-quality" / "eff" / "c95835de1df14da399a4024853e9ddd2" / "history.parquet")
print("opportunity-quality eff history: quantities", h["quantity"].unique().to_list(), "rows", h.height)
played = Y.played_rows()
for target, side, q in (("receiving", "targets", None), ("rushing", "carries", None)):
    quants = ["xfp_ppr"]
    if not quants:
        print(target, "no matching quantity"); continue
    hq = h.filter(c("quantity") == quants[0]).sort("as_of").unique(B.KEYS, keep="last").select(*B.KEYS, oq=c("mean"))
    board = Y.load_board(target, "next")
    base_fr = pred.join(p, on=B.KEYS).select(*B.KEYS, (c(f"{side}_pred") * c("p_use")).alias("po_r2s"))
    chk = Y.coverage_check(board, hq, played)
    print(f"{target}: oq quantity {quants[0]}; coverage played/not {chk['columns']}; leak {chk['leak']}")
    feats = board.features.join(base_fr, on=board.keys, how="left").join(hq, on=board.keys, how="left").join(d.select(*B.KEYS, "spread", "total_line"), on=board.keys, how="left")
    feats = feats.with_columns(c(k).fill_null(c(k).median()) for k in ("po_r2s", "oq", "spread", "total_line"))
    added = ("participation",)
    f0 = board.forecast(added, extra=["po_r2s", "oq"], feats=feats)
    f1 = board.forecast(added, extra=["po_r2s", "oq", "spread", "total_line"], feats=feats)
    gn = Y.gain(f1, f0, board.keys, None)
    best = max(Y.gain(board.forecast(added, extra=["po_r2s", "oq", "spread", "total_line"], feats=Y.shuffle_within_weeks(feats, ["spread", "total_line"], seed=SEED + 1000 + sd)), f0, board.keys, None).share for sd in range(1, 20))
    print(f"  the line beside the shipped forecast, opportunity-quality's yards a chance and participation: {pct(gn.share)} (90% {pct(gn.lo)} to {pct(gn.hi)}); copies' best {pct(best)}")
