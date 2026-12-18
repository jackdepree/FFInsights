# ruff: noqa: E501, I001
"""I880: does the next-season pass-rate-over-expected forecast add to early pass yards? EA1_bets.md."""

from __future__ import annotations

import polars as pl

from ea1_common import HERE, SEED, Out, Y, c, ci, pct, planted
from pcf.experts.stabilization import data as D
from pcf.experts.stabilization import evaluate as E
from pcf.experts.stabilization import walks as W
from pcf.experts.stabilization import rates as R

EARLY = 4


def forecasts(out) -> pl.DataFrame:
    """stabilization's team next-season off_proe, shipped rung `pull`, rebuilt from today's tables."""
    tg = D.team_games(refresh=True).filter((c("side") == "off") & (c("measure") == "proe"))
    games = tg.with_columns(gsis_id=c("team"), pos=c("side"))
    rows = R.season_rows(games)
    sm = W.N.season_m1(rows, games)
    p = W.N.pairs(sm, rows, open_last=True)
    p = W.N.features(p, {}, None, None, sm, None, None)
    f = W.next_rungs(p, [], [], {})
    te = f.filter(c("target").is_between(2018, 2024))
    out(f"  sanity: pull against the average, targets 2018-2024: {E.gain(te, 'pull', 'avg', seed=SEED).fmt()} (audit: +22%)")
    return f.filter(c("pull").is_not_null()).select(team="gsis_id", season=c("target"), proe_ns="pull")


def main() -> None:
    out = Out("ea1_i880")
    out("I880: the next-season pass-rate-over-expected forecast, weeks 1-4")
    fc = forecasts(out)
    res = []
    for target, beside, label in (
        ("passing", ("participation",), "passing board beside participation (primary)"),
        ("passing", ("participation", "pace"), "passing board beside participation + pace"),
        ("team", ("elo",), "team board (all yards) beside Elo"),
        ("team", ("elo", "pace"), "team board beside Elo + pace"),
    ):
        board = Y.load_board(target, "next")
        feats = board.features
        frame = feats.select(*board.keys, "team", "season", "week") if "team" not in board.keys else feats.select(*board.keys, "season", "week")
        frame = frame.join(fc.with_columns(c("season").cast(frame["season"].dtype)), on=["team", "season"], how="left")
        missing = frame.filter((c("week") <= EARLY) & c("proe_ns").is_null()).height
        frame = frame.with_columns(proe_ns=pl.when(c("week") <= EARLY).then(c("proe_ns").fill_null(0.0)).otherwise(0.0)).select(*board.keys, "proe_ns")
        rows = feats.filter((c("week") <= EARLY) & c("step_season").is_between(2019, 2024)).select(board.keys)
        r = Y.score_input(board, frame, "proe_ns", beside=beside, rows=rows, copies=19, seed=SEED,
                          played=None if target == "team" else Y.played_rows())
        base = board.forecast(tuple(sorted(beside)))
        new = board.forecast(tuple(sorted(beside)), extra=["proe_ns"], feats=feats.join(frame, on=board.keys, how="left"))
        by = []
        for s in range(2019, 2025):
            by.append(f"{s}: {pct(Y.gain(new, base, board.keys, rows.join(feats.filter(c('step_season') == s).select(board.keys), on=board.keys, how='semi'), seed=SEED).share)}")
        res.append({"board": label, "gain": r["alone"], "lo": r["alone_lo"], "hi": r["alone_hi"], "copies_max": r["copies_max"], "counts": r["counts"]})
        out(f"- {label}: {rows.height} rows ({missing} early rows with no forecast): {pct(r['alone'])} "
            f"(90% {pct(r['alone_lo'])} to {pct(r['alone_hi'])}), best copy {pct(r['copies_max'])} -> {'passes' if r['counts'] else 'fails'}")
        out(f"    by season: {', '.join(by)}")
        if beside in (("participation",), ("elo",)):
            for share in (0.005, 0.015, 0.03):
                got = planted(board, frame, "proe_ns", rows, tuple(sorted(beside)), share)
                out(f"    planted {pct(share)} of the error: found {', '.join(pct(a) for a, _ in got)}; "
                    f"interval above zero in {sum(lo > 0 for _, lo in got)} of {len(got)}")
        pl.DataFrame(res).write_csv(HERE / "ea1_i880_seasons.csv")
    out.done()


if __name__ == "__main__":
    main()
