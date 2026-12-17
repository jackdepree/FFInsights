# ruff: noqa: E501, I001
"""I881: do the dropback over-expected measures still pay with 2020 left out? The audit's h260.py,
unchanged (expectations, history, board, seeds); only the scored rows change. EA1_bets.md.

    python projects/retro/batches/ea1_i881.py main      # the dropback measures, the planted check
    python projects/retro/batches/ea1_i881.py h260      # all 18 outcomes without 2020, H260's rule
"""

from __future__ import annotations

import sys

import polars as pl
from scipy.stats import fisher_exact

from ea1_common import AUDIT, HERE, SEED, Out, Y, c, ci, pct, planted

sys.path.insert(0, str(AUDIT))
import h260 as H  # noqa: E402

YEARS = [2019, 2021, 2022, 2023, 2024]
MAIN = ["dropback_success", "dropback_yards", "dropback_first_down"]


def expectations(names: list[str], out) -> None:
    missing = [n for n in names if not (H.WORK / f"exp_{n}.parquet").exists()]
    if not missing:
        return
    d = H.load_plays()
    H.WORK.mkdir(parents=True, exist_ok=True)
    for name, board, rows, y, chance in H.OUTCOMES:
        if name not in missing:
            continue
        e = H.walk(d, rows, y, chance, H.SITUATION)
        e.write_parquet(H.WORK / f"exp_{name}.parquet")
        play, game = H.both_r2(e, board)
        old = pl.read_csv(AUDIT / "r2.csv").filter(c("outcome") == name).row(0, named=True)
        out(f"  expectation {name}: R² play {play:.3f} (audit {old['r2_play']:.3f}), game {game:.3f} (audit {old['r2_game']:.3f})")


def years(board: Y.Board, keep: list[int]) -> pl.DataFrame:
    return board.features.filter(c("step_season").is_in(keep)).select(board.keys)


def score(board: Y.Board, frame: pl.DataFrame, name: str, kind: str, rows: pl.DataFrame) -> dict:
    return Y.score_input(board, frame, name, beside=("elo",) if kind == "team" else ("participation",),
                         rows=rows, copies=19, seed=SEED, played=None if kind == "team" else Y.played_rows())


def main() -> None:
    out = Out("ea1_i881")
    out("I881: the dropback measures with 2020 left out of the scored rows (2019, 2021-2024)")
    expectations(MAIN, out)
    board = Y.load_board("passing", "next")
    old = pl.read_csv(AUDIT / "h260.csv")
    table = []
    for level in ("play", "game"):
        for name in MAIN:
            frame = H.history(name, board, "passing", level)
            col = f"{name}_{level}"
            r = score(board, frame, col, "passing", years(board, YEARS))
            full = score(board, frame, col, "passing", years(board, [*YEARS, 2020]))
            was = old.filter((c("outcome") == name) & (c("level") == level)).row(0, named=True)
            by = []
            feats = board.features.join(frame, on=board.keys, how="left").with_columns(c(col).fill_null(c(col).median()))
            base = board.forecast(("participation",))
            new = board.forecast(("participation",), extra=[col], feats=feats)
            for s in [2019, 2020, *YEARS[1:]]:
                by.append(f"{s}: {pct(Y.gain(new, base, board.keys, years(board, [s]), seed=SEED).share)}")
            table.append({"measure": col, "all_years": full["alone"], "audit": was["alone"], "no2020": r["alone"],
                          "lo": r["alone_lo"], "hi": r["alone_hi"], "copies_max": r["copies_max"], "counts": r["counts"]})
            out(f"- {col}: all years {pct(full['alone'])} (audit {pct(was['alone'])}); without 2020 {pct(r['alone'])} "
                f"(90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}), best copy {pct(r['copies_max'])} -> {'passes' if r['counts'] else 'fails'}")
            out(f"    by season: {', '.join(by)}")
            if name == "dropback_success" and level == "play":
                dropped = board.forecast(("participation",), extra=[col], feats=feats, drop_season=2020)
                dbase = board.forecast(("participation",), drop_season=2020)
                g = Y.gain(dropped, dbase, board.keys, years(board, YEARS), seed=SEED)
                out(f"    2020 also out of the training rows: {ci(g)}")
                for share in (0.005, 0.01):
                    res = planted(board, frame, col, years(board, YEARS), ("participation",), share)
                    out(f"    planted {pct(share)} of the error: found {', '.join(pct(a) for a, _ in res)}; "
                        f"interval above zero in {sum(lo > 0 for _, lo in res)} of {len(res)}")
            pl.DataFrame(table).write_csv(HERE / "ea1_i881_seasons.csv")
    out.done()


def whole() -> None:
    out = Out("ea1_i881_h260")
    out("H260 reread without 2020 (evidence only; H260 stays closed). Scored rows 2019, 2021-2024.")
    names = [n for n, *_ in H.OUTCOMES]
    expectations(names, out)
    boards = H.boards()
    old = pl.read_csv(AUDIT / "h260.csv")
    r2 = pl.read_csv(AUDIT / "r2.csv")
    rows = []
    for name, kind, *_ in H.OUTCOMES:
        for level in ("play", "game"):
            board = boards(kind)
            r = score(board, H.history(name, board, kind, level), f"{name}_{level}", kind, years(board, YEARS))
            was = old.filter((c("outcome") == name) & (c("level") == level)).row(0, named=True)
            rows.append({"outcome": name, "level": level, "alone": r["alone"], "lo": r["alone_lo"],
                         "copies_max": r["copies_max"], "counts": r["counts"], "counted_with_2020": was["counts"]})
            out(f"- {name} {level}: {pct(r['alone'])} counts {r['counts']} (with 2020: {was['counts']})")
            pl.DataFrame(rows).write_csv(HERE / "ea1_i881_h260.csv")
    h = pl.DataFrame(rows)
    for level in ("play", "game"):
        j = h.filter(c("level") == level).join(r2, on="outcome").with_columns(band=c(f"r2_{level}").is_between(0.20, 0.80))
        inb, outb = j.filter("band"), j.filter(~c("band"))
        a, na, z, nz = inb["counts"].sum(), inb.height, outb["counts"].sum(), outb.height
        p = fisher_exact([[a, na - a], [z, nz - z]], alternative="greater").pvalue
        reads = "holds" if (a / na > z / nz and p < 0.10) else "failed" if a / na <= z / nz else "unclear"
        out(f"{level}: in band {a} of {na}, outside {z} of {nz}; one-sided Fisher p {p:.3f} -> reads {reads}")
    out.done()


if __name__ == "__main__":
    {"main": main, "h260": whole}[sys.argv[1]]()
