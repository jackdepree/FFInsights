"""The commands that answer questions: from here, fake games and the vault."""

# ruff: noqa: E501

from __future__ import annotations

import argparse

import numpy as np

from pcf.composites.game_simulator import fromhere, harness, store, tell


def fromhere_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--season", type=int, required=True)
    p.add_argument("--home", required=True)
    p.add_argument("--away", required=True)
    p.add_argument("--half", type=int, choices=(1, 2, 3), required=True, help="3 is overtime")
    p.add_argument("--clock", type=int, required=True, help="seconds left in the half")
    p.add_argument("--off", choices=("home", "away"), required=True, help="who has the ball")
    p.add_argument("--down", type=int, default=0, help="1-4; 0 for a kickoff to the --off side")
    p.add_argument("--togo", type=int, default=10)
    p.add_argument("--yl", type=int, default=75, help="yards to the goal")
    p.add_argument("--score", default="0,0", help="home,away")
    p.add_argument("--timeouts", default="3,3", help="home,away")
    p.add_argument(
        "--gap", type=float, help="Elo's expected home margin, for an unscheduled matchup"
    )
    p.add_argument("--week", type=int)
    p.add_argument("--n", type=int, default=20_000)
    p.add_argument("--spec", default=harness.FINAL_SPEC)


def state(a) -> dict:
    return {
        "half": a.half,
        "clock": a.clock,
        "off": 0 if a.off == "home" else 1,
        "down": a.down,
        "togo": a.togo,
        "yl": a.yl,
        "score": [int(x) for x in a.score.split(",")],
        "timeouts": [int(x) for x in a.timeouts.split(",")],
    }


def fromhere_cmd(a) -> None:
    r = fromhere.from_here(a.spec, a.season, a.home, a.away, state(a), a.gap, a.week, a.n)
    print(
        f"{a.away} at {a.home}, {a.season}; Elo home margin {r['elo_home_margin']:+.1f}; {r['games']:,} fake games"
    )
    print(
        f"  {a.home} wins {r['home_wins']:.1%}, {a.away} wins {r['away_wins']:.1%}, tie {r['ties']:.1%}"
    )
    h, w = r["mean_score"]
    q = r["margin_q10_50_90"]
    print(
        f"  average final {h:.1f}-{w:.1f}; home margin 10th/50th/90th {q[0]:.0f} / {q[1]:.0f} / {q[2]:.0f}"
    )
    print(
        f"  overtime {r['overtime']:.1%}; a score in the last 2:00 {r['scored_in_last_2_min']:.1%}; ends on a kneel {r['kneel_ends_it']:.1%}"
    )
    print(
        "  most common finals (home-away): "
        + ", ".join(f"{s} {p:.1%}" for s, p in r["common_finals"])
    )


def games_cmd(season: int, n: int, seed: int, spec: str | None = None) -> str:
    """`n` of the season's matchups picked at random, each played once, told play by play."""
    spec = spec or harness.FINAL_SPEC
    d = store.inputs()
    games = harness.season_games(d, season)
    pick = np.sort(np.random.default_rng(seed).choice(games.height, n, replace=False))
    out = [f"# {n} fake games", "", f"{season} matchups drawn at random (seed {seed}), each played once; none was picked for how it came out. Home team first. There are no players, and \"pass, nothing gained\" covers incompletions.", ""]  # fmt: skip
    for i, row in enumerate(games[pick.tolist()].iter_rows(named=True)):
        home, away, gap = row["home_team"], row["away_team"], row["gap"]
        tilt, _ = fromhere.matchup_tilt(spec, season, home, away, gap, row["week"])
        ev = fromhere.play_on(spec, season, tilt, None, 1, seed + i)
        fav = home if gap >= 0 else away
        out += [
            f"## Game {i + 1}: {away} at {home} (week {row['week']}; {fav} favoured by {abs(gap):.1f} on Elo)"
        ]
        out += tell.tell(ev.to_dicts(), home, away) + [""]
    return "\n".join(out)


def vault_cmd(opened: bool) -> None:
    """Open the 2025 vault once, on the CEO's word, and score the shipped setup beside round one."""
    if not opened:
        raise SystemExit(
            "The 2025 vault stays closed until the CEO says to open it (--the-ceo-says-open)."
        )
    from pcf.config import get_config
    from pcf.core import tracking

    store.build(open_vault=True)
    specs = ["A", "base", harness.FINAL_SPEC]
    seeds = list(range(5))
    harness.run(specs, harness.WINDOWS["vault"], ["clean"], seeds)
    print(harness.show([harness.score("vault", s, seeds) for s in specs]))
    with tracking.attempt(
        "game-simulator", name="vault", params={"season": get_config().seasons.vault}
    ):
        tracking.mark_vault_opened("game-simulator")
