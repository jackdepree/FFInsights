# ruff: noqa: E501, I001, E402
"""Retro 11, step 5 (2026-12-10): two cheap re-runs of conflicting readings, with other floors.
(1) I717: a back's carries a run snap don't follow movers (kept 0.00 at 80+ run snaps). Re-run at 150+ and 250+.
(2) I720 against F650: a QB's depth of throw just missed as a rate (kept 0.52, lower -0.02 at 120+ air-yard throws),
while D10 found it travels (kept 79%). Re-run at 200+ and 300+, and on 2016-2020 and 2021-2024 pairs apart.
Run from pcf/:  python projects/retro/explore/retro11_rehearsal.py > projects/retro/explore/retro11_rehearsal.txt"""
from pcf.core.seal import seal

seal()
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path("projects/roles-archetypes-v2/explore").resolve()))
import first_look as FL
import frames as F
from pcf.experts.player_style import cells as C

c = pl.col
s, h = F.season_frames()
s = FL.derive(s)


def follow(grp, num, den, floor, seasons=None):
    a = s.filter((c("group") == grp) & (c(den) >= floor))
    if seasons:
        a = a.filter(c("season").is_in(seasons))
    a = a.select("gsis_id", "season", "team", role=pl.lit("x"), rate=c(num) / c(den))
    f = C.follows(C.pairs(a), draws=300)
    return f"stayers {f['stayers']:.2f}, movers {f['movers_r']:.2f} (n {f['movers']}), kept {f['kept']:.2f}, lower {f['mv_lo']:.2f} -> {'follows' if f['follows'] else 'does not follow'}"


print("(1) RB carries a run snap")
for fl in (80, 150, 250):
    print(f"  {fl}+ run snaps: {follow('RB', 'carries', 'run_snaps', fl)}")
print("(2) QB depth of throw (air yards an attempt)")
for fl in (120, 200, 300):
    print(f"  {fl}+ throws with air yards: {follow('QB', 'q_air', 'q_air_n', fl)}")
for name, ss in (("2016-2020 pairs", list(range(2016, 2021))), ("2020-2024 pairs", list(range(2020, 2025)))):
    print(f"  200+, {name}: {follow('QB', 'q_air', 'q_air_n', 200, ss)}")
