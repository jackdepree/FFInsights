"""Step 4's gains for each test season (W13): every input of H260 and I873, the same forecasts as
`h260.py`, without the shuffled copies.

    python projects/expectation-audit/build/by_season.py
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from pcf.core.seal import seal

seal()

import h260 as H  # noqa: E402

c = pl.col
HERE = Path(__file__).parent


def seasons(new: pl.DataFrame, base: pl.DataFrame, keys: list[str], name: str, level: str) -> list:
    out = []
    for s in sorted(new["season"].unique().to_list()) if "season" in new.columns else []:
        rows = new.filter(c("season") == s).select(keys)
        g = H.Y.gain(new, base, keys, rows=rows, seed=H.SEED)
        out.append({"input": name, "level": level, "season": s, "gain": g.share})
    return out


def main() -> None:
    get = H.boards()
    out = []
    for level in ("play", "game"):
        for name, kind, *_ in H.OUTCOMES:
            board = get(kind)
            frame = H.history(name, board, kind, level)
            beside = ("elo",) if kind == "team" else ("participation",)
            col = f"{name}_{level}"
            feats = board.features.join(frame, on=board.keys, how="left").with_columns(
                c(col).fill_null(c(col).median())
            )
            new = board.forecast(beside, extra=[col], feats=feats)
            out += seasons(new, board.forecast(beside), board.keys, name, level)
        cases = [(n, b, before) for n, b, _, _, _, before, _ in H.GIVEN]
        for name, kind, before in [*cases, ("yac_given_catch", "receiving", "yac")]:
            board = get(kind)
            a = H.history(before, board, kind, level)
            b = H.history(name, board, kind, level)
            col_a, col_b = f"{before}_{level}", f"{name}_{level}"
            feats = board.features.join(a, on=board.keys, how="left").join(
                b, on=board.keys, how="left"
            )
            new = board.forecast(("participation",), extra=[col_a, col_b], feats=feats)
            base = board.forecast(("participation",), extra=[col_a], feats=feats)
            out += seasons(new, base, board.keys, f"{name} beside {before}", level)
        print(level, len(out), flush=True)
    assert out, "no season column on the forecasts"
    pl.DataFrame(out).write_csv(HERE / "gains_by_season.csv")


if __name__ == "__main__":
    main()
