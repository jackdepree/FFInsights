"""Batch C4, I734: a scrambler's sacks and his new line, added.

Two findings point at the same outcome: a QB's scramble rate belongs to him and travels when he moves, with 99% kept (F650); line-play rates each offensive line's pass protection before the season. Sacks are partly the QB's and partly the line's. This card asks whether the two together forecast next season's sack rate better than either alone.

Odds: "45%; +3% of the squared error (80% -1% to +8%)". Holds if both together beat the better one alone with an interval above zero.

Pass rule (written before the run): PASS if the pooled gain of both together over the better one alone has its 90% interval above 0. Otherwise FAIL.
"""

# ruff: noqa: E501, I001

from pcf.core.seal import seal

seal()

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from d10_common import LAST, Out, by_season, gain_ci, main_team, passers, plays, walk  # noqa: E402
from pcf.config import get_config  # noqa: E402

HERE = Path(__file__).parent
c = pl.col


def main() -> None:
    out = Out("c4_i734_sacks_line")
    d = passers(plays(2016))
    s = d.group_by("pid", "season").agg(db=c("db").sum(), sack=c("sack").sum(), scr=c("scr").sum())
    s = s.join(main_team(d, "db"), on=["pid", "season"], how="left").filter(c("db") >= 200)
    s = s.with_columns(sack_rate=c("sack") / c("db"), scr_rate=c("scr") / c("db"))

    nxt = s.select("pid", (c("season") - 1).alias("season"), team_n="team", y="sack_rate")
    q = s.join(nxt, on=["pid", "season"], how="inner").with_columns(season_n=c("season") + 1)
    f = get_config().zone("outputs") / "line-play" / "between_seasons" / "bfc3af4e70a144eeb4364f4c3dcb7414" / "history.parquet"
    try:
        line = pl.scan_parquet(f).filter((c("season") <= LAST) & (c("quantity") == "line_pass_next_season")).collect().select("team", ls="season", line="mean")
    except Exception as exc:
        out(f"BLOCKED: line-play file missing or unreadable: {exc}")
        out.save()
        return
    q = q.join(line, left_on=["team_n", "season_n"], right_on=["team", "ls"], how="inner")
    q = q.rename({"season": "src_season", "season_n": "season"}).sort("pid", "season")

    out(f"QB pairs: {q.height}")
    counts = q.group_by("season").agg(n=pl.len()).sort("season")
    by = " ".join(f"{r['season']}:{r['n']}" for r in counts.iter_rows(named=True))
    out(f"by target season: {by}")
    if q.height != 159 or by != "2019:25 2020:27 2021:24 2022:30 2023:25 2024:28":
        out("BLOCKED: reproduce counts differ")
        out.save()
        return

    tests = range(2020, LAST + 1)

    def compare(a_cols: list[str], b_cols: list[str], ab_cols: list[str]) -> dict:
        pa = walk(q, "y", a_cols, tests, min_rows=20)
        pb = walk(q, "y", b_cols, tests, min_rows=20)
        pab = walk(q, "y", ab_cols, tests, min_rows=20)
        ok = np.isfinite(pa) & np.isfinite(pb) & np.isfinite(pab)
        y = q["y"].to_numpy()[ok]
        pid = q["pid"].to_numpy()[ok]
        season = q["season"].to_numpy()[ok]
        sa, sb, sab = (y - pa[ok]) ** 2, (y - pb[ok]) ** 2, (y - pab[ok]) ** 2
        sums = {"a": float(sa.sum()), "b": float(sb.sum())}
        label = "a" if sums["a"] <= sums["b"] else "b"
        best = sa if label == "a" else sb
        g = gain_ci(best, sab, pid)
        return {"rows": int(ok.sum()), "sums": sums, "label": label, "gain": g, "by_season": by_season(best, sab, season)}

    r = compare(["scr_rate"], ["line"], ["scr_rate", "line"])
    out(f"scored rows: {r['rows']}")
    if r["rows"] < 80:
        out("BLOCKED: fewer than 80 rows scored in step 4")
        out.save()
        return
    out(f"single sums: scr_rate {r['sums']['a']:.6f}; line {r['sums']['b']:.6f}; better {r['label']}")
    g = r["gain"]
    out(f"pooled gain: {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f})")
    out("per-season gain: " + " ".join(f"{s}:{v:+.1f}" for s, v in sorted(r["by_season"].items())))
    ps = r["by_season"]
    pl.DataFrame({"season": sorted(ps), "gain": [ps[s] for s in sorted(ps)]}).write_csv(HERE / "c4_i734_sacks_line_seasons.csv")

    side = compare(["scr_rate", "sack_rate"], ["line", "sack_rate"], ["scr_rate", "line", "sack_rate"])
    sg = side["gain"]
    out(f"SIDE (own sack_rate added): rows {side['rows']}, better {side['label']}, gain {sg[0]:+.2f}% (90% {sg[1]:+.2f} to {sg[2]:+.2f})")

    out(f"PASS RULE (gain interval above 0): {'YES' if g[1] > 0 else 'no'} (gain {g[0]:+.2f}% (90% {g[1]:+.2f} to {g[2]:+.2f}))")
    out.save()


if __name__ == "__main__":
    main()
