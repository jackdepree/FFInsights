# ruff: noqa: E501
"""dline-run, the fifth look (2026-12-03): the obvious-input check on the fourth look's clear adds (a check added
after seeing them, stated). Yards to go and field position's in-bin rates added up to +0.3% per run though they don't
repeat; the base enters yards to go and field position as straight lines, so a bin rate may carry the league's bin
baseline, not the front. Here the base gets each cut's bins as plain categories first, then the front's in-bin rate.
Run from pcf/ (PCF_DATA_DIR set):  python projects/dline-run/explore/fifth_look.py > projects/dline-run/explore/fifth_look.txt
"""

from __future__ import annotations

import runpy
import sys

import polars as pl

sys.argv = ["x"]
# reuse the fourth look's frame and helpers without its prints of results: execute up to the H175 loop
src_text = open("projects/dline-run/explore/fourth_look.py", encoding="utf-8").read()
head = src_text[: src_text.rindex(chr(10), 0, src_text.index("== H175: each cut"))]
ns: dict = {}
exec(compile(head, "fourth_look_head", "exec"), ns)
r, CUTS, MEAS, BASE, c, fmt, gain, loso_fit, in_bin_rate, halves = (ns[k] for k in ["r", "CUTS", "MEAS", "BASE", "c", "fmt", "gain", "loso_fit", "in_bin_rate", "halves"])
_ = runpy  # (kept for the reader: the fourth look runs whole on its own)

print("== The front's in-bin rate beside the cut's bins as plain categories")
for i, cut in enumerate(CUTS):
    key = f"cut{i}"
    bins = sorted(r[key].unique().to_list())
    rr = r.with_columns(*[(c(key) == b).cast(pl.Float64).alias(f"bin_{j}") for j, b in enumerate(bins[1:])])
    B2 = BASE + [f"bin_{j}" for j in range(len(bins) - 1)]
    for mname, (val, k) in MEAS.items():
        rt = in_bin_rate(rr, key, val, k)
        f = rr.join(rt, on=["defteam", "season", key, "game_id"], how="left").with_columns(c("rate").fill_null(c("rate").mean())).sort("game_id", "play_id")
        out = []
        for y in ["y", "succ"]:
            yv = f[y].to_numpy()
            a0 = (yv - loso_fit(f, BASE, y)) ** 2
            a = (yv - loso_fit(f, B2, y)) ** 2
            b = (yv - loso_fit(f, B2 + ["rate"], y)) ** 2
            g1, g2 = gain(a0, a, f["sw"].to_numpy()), gain(a, b, f["sw"].to_numpy())
            h = halves(a, b, f)
            out.append(f"{'yards' if y == 'y' else 'success'}: the bins alone {g1[0]:+.2f}%; the front's rate beside them {fmt(g2)} [halves {h[0][0]:+.3f}%, {h[1][0]:+.3f}%]")
        print(f"  {cut:15} {mname:17}: " + "; ".join(out))
