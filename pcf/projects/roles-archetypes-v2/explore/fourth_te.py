"""Rerun of the fourth look's named pair (H213 a) and I722 after the 0/0 fix (2026-12-10); the
H213 family verdict reads the four code members from fourth_look.txt plus this member."""
# ruff: noqa: E501, I001, E402
from pcf.core.seal import seal

seal()
import re
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).parent))
import fourth_look as FL4
import second_look as SL

c = pl.col
HERE = Path(__file__).parent
s, h = FL4.frames()
x = SL.plays_with_xpass().filter(c("season") >= 2017)
on = SL.onfield(x)
offp, defp, recp, rec_m = SL.priors(x)
xb = x.join(offp, on=["posteam", "season"], how="left").join(defp, on=["defteam", "season"], how="left").with_columns(*[c(k).fill_null(c(k).mean()) for k in ("o_pass", "o_run", "d_pass", "d_run")])
fam = []
for line in (HERE / "fourth_look.txt").read_text(encoding="utf-8").splitlines():
    m = re.match(r"  (EPA a \w+ · .+?): ([+-][\d.]+)% of squared error \(90% ([+-][\d.]+) to ([+-][\d.]+); 98% ([+-][\d.]+) to .+copies' best ([+-][\d.]+)%", line)
    if m:
        fam.append((m.group(1), *[float(m.group(i)) / 100 for i in (2, 3, 4, 5)], float(m.group(6)) / 100))
FL4.out("# fourth look: the named pair and I722, rerun after the fix (TE targets 2019-2024, test 2021-2024)")
FL4.te_pair(s, on, xb, recp, rec_m, fam, range(2021, 2025))
(HERE / "fourth_te.txt").write_text("\n".join(FL4.LOG), encoding="utf-8")
