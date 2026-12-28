# ruff: noqa: E501
"""The facts behind the ten case notes in RESULTS.md: what each model saw, what each single switch
does to WAR's percentile, and the next season.

    python projects/war/disagree/cases.py <scratch_dir>
"""

from __future__ import annotations

import sys
from pathlib import Path

import analyze as A
import polars as pl
import switches as S

from pcf.core.seal import seal
from pcf.experts.voe import data as VD

c = pl.col
HERE = Path(__file__).resolve().parent
CASES = (
    "Kyle Juszczyk", "Kareem Hunt", "Cooper Kupp", "Evan Engram", "David Onyemata",
    "Jeffery Simmons", "Deion Jones", "Jordan Poyer", "Jaire Alexander",
)  # fmt: skip


def main(scratch: Path) -> None:
    seal()
    pp = pl.read_parquet(scratch / "players.parquet")
    rt = pl.read_parquet(scratch / "ratings.parquet")
    fol = pl.read_parquet(scratch / "followed.parquet").select("pid", "season", "side", "success", "y1", "y3", "pW2", "pV2", "team2")
    qb = pp.filter((c("grp") == "QB") & (c("split") != "") & (c("season") < 2024)).with_columns(z=(c("pW") - c("pV")).abs()).sort("z", descending=True)["name"][0]
    lines = [f"quarterback case: {qb}, the widest quarterback split with a following season"]

    cache = VD.load()
    p = cache["plays"].filter(c("season").is_between(2017, 2024))
    ev = {
        "sacks+hits": VD.RUSH_IDS,
        "passes defended/interceptions": VD.COVER_IDS,
        "tackles for loss (runs)": VD.RUND_IDS,
    }
    for name in (*CASES, qb):
        rows = pp.filter(c("name") == name)
        want = rows.filter(c("split") != "").sort("season")
        lines.append(f"\n== {name}: split {want.height} of {rows.height} rated seasons")
        for x in want.iter_rows(named=True):
            side = A.side_frame(rt, x["side"])
            d = side.filter((c("season") == x["season"]) & (c("grp") == x["grp"]))
            me = d["pid"].to_list().index(x["pid"])
            P = A.ranks(d.select(A.MASKS).to_numpy(), [__import__("numpy").arange(d.height)])[me]
            names = S.OFF_SW if x["side"] == "o" else S.DEF_SW
            singles = ", ".join(f"{n} {100 * P[1 << i]:.0f}" for i, n in enumerate(names))
            f = fol.filter((c("pid") == x["pid"]) & (c("season") == x["season"]) & (c("side") == x["side"]))
            nxt = "no following season read" if not f.height else (
                f"next: success pct {100 * f['y1'][0]:.0f}, unit without him pct {'-' if f['y3'][0] != f['y3'][0] else round(100 * f['y3'][0])}, WAR pct {100 * f['pW2'][0]:.0f}, VOE pct {100 * f['pV2'][0]:.0f}, team {f['team2'][0]}")
            extra = ""
            if x["side"] == "d":
                q = p.filter(c("season") == x["season"])
                extra = "; " + ", ".join(
                    f"{k} {sum(q.filter(c(col) == x['pid']).height for col in cols if col in q.columns)}" for k, cols in ev.items())
            else:
                q = p.filter(c("season") == x["season"])
                run = q.filter((c("rusher_player_id") == x["pid"]) & (c("pass") == 0))
                tg = q.filter((c("receiver_player_id") == x["pid"]) & (c("pass") == 1))
                db = q.filter(c("passer_player_id") == x["pid"])
                extra = "; " + ", ".join(f"{k} {z.height} (EPA {z['epa'].mean() if z.height else 0:+.2f})" for k, z in (("dropbacks", db), ("runs", run), ("targets", tg)) if z.height)
            lines.append(
                f"{x['season']} {x['team']} {x['grp']} {x['split']}: WAR pct {100 * x['pW']:.0f}, VOE pct {100 * x['pV']:.0f}, plays {x['n']}{extra}\n"
                f"    WAR pct with one switch: {singles}; best pair {x['pair'] or '(under the flag line)'}\n    {nxt}")
    (HERE / "cases.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
