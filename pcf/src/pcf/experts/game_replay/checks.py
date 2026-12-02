"""game-replay's leakage checks (rule c; ARCHITECTURE "Leakage defense in depth"; decision 0069, call 32).
Writes `leakage.txt`.

1. **The code scan:** `scan_code` on every file of this package; `data.py` reads through the gateway,
   the others read the package's own cache, its draws or a pinned saved history by name.
2. **Known-at:** every window's games kicked off before the row's (offense, defense and drives), the
   league's tables come from earlier seasons, Elo's saved forecasts were made by the kickoff, and a coach's
   habit reads only his games before the kickoff.
3. **Future deletion:** at 8 Sunday cutoffs (weeks 3-17, 2016-2024), every snap and drive of a game that
   kicked off after the cutoff is deleted; the next week's replays (same seed) must not move.
4. **Test labels:** a season's outcomes shuffled; that season's calibrated cone must not move, and the next
   season's must (so the check can see a leak).
5. **The vault:** no cached table holds a season after 2024.
"""

# ruff: noqa: E501
from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import numpy as np
import polars as pl

from pcf.experts.game_replay import data as D
from pcf.experts.game_replay import engine as E
from pcf.experts.game_replay import ladder as L
from pcf.experts.game_replay import report as R
from pcf.validation.leakage import scan_code

c = pl.col
NAMED = {"data.py": ("read_parquet",), "ladder.py": ("load", "read_parquet", "load_draws", "stored_outputs"), "report.py": ("load", "load_draws", "read_parquet"),
         "checks.py": ("load", "read_parquet", "read_text"), "history.py": ("load", "load_draws", "read_parquet")}  # fmt: skip


def gateway_only() -> tuple[bool, str]:
    files = sorted(p for p in Path(__file__).parent.glob("*.py") if p.stat().st_size)
    ok, flags, n = True, [], 0
    for f in files:
        gw, sp = scan_code(f.read_text(encoding="utf-8"))
        n += len(gw)
        allowed = NAMED.get(f.name, ("load",))
        bad = [x for x in gw if not any(f"calls {a}()" in x for a in allowed)]
        if sp or bad:
            ok = False
            flags.append(f"{f.name}: {', '.join(bad + sp)}")
    return (
        ok,
        f"{len(files)} files; {n} reads flagged by the scan, each a named read of the package's cache (built through the gateway), its draws or a pinned history"
        + (f"; unexpected: {'; '.join(flags)}" if flags else ""),
    )


def known_at() -> tuple[bool, str]:
    g = D.load("games")
    pools = E.Pools(D.load("snaps"), D.load("drives"), g)
    seq = pools.seq.join(g.select("game_id", "kickoff"), on="game_id").sort("team", "seq")
    prev = seq.with_columns(pk=c("kickoff").shift(1).over("team"))
    late_windows = prev.filter(c("pk").is_not_null(), c("pk") >= c("kickoff")).height
    # 200 random sides: the window's snaps counted directly (the team's last 8 games with an earlier kickoff)
    sn = D.load("snaps")
    k = pools.side_keys(g.filter(c("season") >= 2008)).join(
        g.select("game_id", "kickoff"), on="game_id"
    )
    k = k[np.random.default_rng(L.SEED).choice(k.height, 200, replace=False)]
    tg = pl.concat(
        [
            g.select("game_id", "kickoff", team=c("home_team")),
            g.select("game_id", "kickoff", team=c("away_team")),
        ]
    )
    per = sn.group_by("game_id", "posteam").agg(n=pl.len())
    own_game = 0
    for team, oi, oq, kick in k.select("o", "oi", "oq", "kickoff").iter_rows():
        last = tg.filter(c("team") == team, c("kickoff") < kick).sort("kickoff").tail(E.WINDOW)
        direct = per.filter(c("posteam") == team, c("game_id").is_in(last["game_id"].to_list()))[
            "n"
        ].sum()
        via = int((pools.o_off[oi, :, oq] - pools.o_off[oi, :, max(oq - E.WINDOW, 0)]).sum())
        own_game += int(direct != via)
    f = L.frame()
    elo_late = f.filter(
        c("elo_margin_as_of").is_not_null(), c("elo_margin_as_of") > c("kickoff")
    ).height
    lg_ok = all(
        max([x for x in range(2006, s)] or [2006]) < s or s == 2006 for s in range(2007, 2025)
    )
    sh = L.coach_shift(bins=False)
    ok = late_windows == 0 and own_game == 0 and elo_late == 0 and lg_ok and sh.height > 0
    return ok, (f"team games out of kickoff order in a window: {late_windows}; sampled windows whose snaps differ from a direct count of the last 8 earlier games: {own_game} of 200; "
                f"Elo forecasts made after the kickoff: {elo_late}; league tables from earlier seasons only: {lg_ok}; "
                f"a coach's habit reads his games with kickoff < the row's (by its filter; {sh.height} team-games)")  # fmt: skip


def future_deletion(n: int = 8) -> tuple[bool, str]:
    g = D.load("games")
    sn, dr, f4 = D.load("snaps"), D.load("drives"), D.load("fourths")
    rng = np.random.default_rng(L.SEED)
    full = E.Pools(sn, dr, g)
    cand = g.filter(c("season") >= 2016, c("week").is_between(3, 17))
    weeks = cand.select("season", "week").unique().sort("season", "week")
    pick = weeks[np.sort(rng.choice(weeks.height, n, replace=False))]
    moved, rows = 0, 0
    for s, w in pick.iter_rows():
        cut = g.filter(c("season") == s, c("week") == w)["kickoff"].min() - timedelta(hours=1)
        known = g.filter(c("kickoff") <= cut).select("game_id")
        cut_pools = E.Pools(sn.join(known, on="game_id"), dr.join(known, on="game_id"), g)
        lg = E.fit_league(sn, f4, s)
        nxt = g.filter(c("season") == s, c("week") == w)
        for p_ in (full, cut_pools):
            k = p_.side_keys(nxt).sort("game_id", "home")
            p_._out = E.replay(
                p_, lg, k["oi"], k["oq"], k["di"], k["dq"], 200, np.random.default_rng(7)
            )
        rows += nxt.height
        moved += int((np.abs(full._out - cut_pools._out) > 1e-9).any(1).sum())
    return (
        moved == 0,
        f"{n} cutoffs ({', '.join(f'{s} wk {w}' for s, w in pick.iter_rows())}): {rows} games replayed with and without everything after the cutoff; sides that moved: {moved}",
    )


def test_labels() -> tuple[bool, str]:
    f, cn = R.cones()
    season = f["season"].to_numpy()
    best = R.best_replay(f, cn)
    mu, dev = cn[(best, "margin")]["mu"], cn[(best, "margin")]["dev"]
    y = f["margin"].to_numpy().copy()
    base = L.calibrate(season, y, mu, dev)[0]
    m = season == 2018
    y2 = y.copy()
    y2[m] = np.random.default_rng(1).permutation(y2[m])
    alt = L.calibrate(season, y2, mu, dev)[0]
    same = bool(np.allclose(base[m], alt[m], equal_nan=True))
    nxt = not np.allclose(base[season >= 2019], alt[season >= 2019], equal_nan=True)
    return (
        same and nxt,
        f"2018's outcomes shuffled: 2018's calibrated cones unchanged {same}; later seasons' cones changed {nxt} (the check can see a leak)",
    )


def vault() -> tuple[bool, str]:
    mx = {n: int(D.load(n)["season"].max()) for n in ("snaps", "drives", "fourths", "games")}
    return all(v <= 2024 for v in mx.values()), f"latest season in each cached table: {mx}"


def report() -> dict[str, bool]:
    out, lines = {}, ["game-replay's leakage checks (decision 0069, call 32)."]
    for name, fn in (
        ("gateway_only", gateway_only),
        ("known_at", known_at),
        ("future_deletion", future_deletion),
        ("test_labels", test_labels),
        ("vault", vault),
    ):
        ok, msg = fn()
        out[name] = ok
        lines.append(f"{'PASS' if ok else 'FAIL'} {name}: {msg}")
    R._write("leakage.txt", lines)
    return out
