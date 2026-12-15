# ruff: noqa: E501, E402
"""known-truths' AKM look: I862's stand-in (2026-12-15). A player × coach term can't be estimated (it's the player × team-season unless the coach moves too),
so the test reads movers who follow their head coach to a new team against movers who don't, on akm.py's per-season player-only credit (alpha 3000)."""
import sys
import types
from pathlib import Path

p = Path(__file__).with_name("akm.py")
src = p.read_text(encoding="utf-8")
src = src.split('out(f"\\n== I854')[0] + "\n" + src[src.index("def per_season(alpha):"):src.index("for al in (1000, 10000):")]
sys.path.insert(0, str(p.parent))
mod = types.ModuleType("akm"); mod.__file__ = str(p); exec(compile(src, str(p), "exec"), mod.__dict__)
import numpy as np
import polars as pl
c = pl.col
_, A = mod.per_season(3000)
gm = mod.games().filter(c("season").is_between(2016, 2024) & (c("game_type") == "REG"))
hc = pl.concat([gm.select("season", team=mod.fr("home_team"), coach="home_coach"), gm.select("season", team=mod.fr("away_team"), coach="away_coach")]).group_by("season", "team").agg(coach=c("coach").mode().first())
co = {(t, s): k for s, t, k in hc.iter_rows()}
M = A.filter(c("mover")).with_columns(c0=pl.struct("team", "season").map_elements(lambda r: co.get((r["team"], r["season"])), return_dtype=pl.Utf8),
                                       c1=pl.struct("team_n", "season").map_elements(lambda r: co.get((r["team_n"], r["season"] + 1)), return_dtype=pl.Utf8))
for lab, T in (("followed his head coach", M.filter(c("c0") == c("c1"))), ("new head coach", M.filter(c("c0") != c("c1")))):
    a, b = T["solo"].to_numpy(), T["solo_n"].to_numpy()
    r = np.corrcoef(a, b)[0, 1] if len(a) > 3 else np.nan
    ci = mod.boot(len(a), lambda i: np.corrcoef(a[i], b[i])[0, 1]) if len(a) > 3 else (np.nan, np.nan)
    mod.out(f"  movers who {lab}: n {T.height}, carry r {r:+.3f} (90% {ci[0]:+.3f} to {ci[1]:+.3f})")
mod.out("  I862 as written (held-out error with a player × coach term) can't be run: the term is the player × team-season unless the coach moves too; this is the stand-in")
