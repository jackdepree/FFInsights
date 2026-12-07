"""Build a project's features once for all its live variants (decision 0088).

The variants of one expert mostly call the same feature function at the same moments and only filter
or add to what it returns, so a live run that gives each variant its own process builds the same
frames many times over. Variants that share one run in one process, and the shared function
remembers what it returned for each moment, games and declared inputs. Nothing about how a feature
is computed changes.
"""

from __future__ import annotations

import functools
import importlib
import sys

# project → the shared functions `f(view, games, *rest)`: (module, name, the inputs it reads)
SHARED: dict[str, tuple[tuple[str, str, tuple[str, ...]], ...]] = {
    "participation": (("pcf.experts.participation.features", "features", ("player_game",)),),
    "team-efficiency": (
        ("pcf.experts.team_efficiency.features", "at_moment", ("team_game", "player_game")),
    ),
    "td-expert": (
        ("pcf.experts.td_expert.features", "features", ("player_game", "team_game")),
        ("pcf.experts.td_expert.features", "team_features", ("team_game",)),
    ),
    "opportunity-quality": (
        ("pcf.experts.opportunity_quality.features", "features", ("player_game",)),
    ),
    "availability": (
        (
            "pcf.experts.availability.features",
            "features",
            ("player_game", "roster_week", "team_game", "participation/active"),
        ),
    ),
}


def remembering(function, reads: tuple[str, ...]):
    """`function(view, games, *rest)`, computed once per moment, games (in their order, which a
    fit's rows follow), further arguments and the declared parts of the tables it reads."""
    seen: dict = {}

    @functools.wraps(function)
    def cached(view, games, *rest):
        key = (
            view.at,
            view.cadence,
            tuple(games["game_id"].to_list()),
            repr(rest),
            repr([view.inputs.get(name) for name in reads]),
        )
        if key not in seen:
            seen[key] = function(view, games, *rest)
        return seen[key]

    return cached


def share(project: str) -> None:
    """Swap the project's shared functions for remembering ones, wherever the package has imported
    them. Call after the project's experts are imported, in a process that runs only them."""
    for module, name, reads in SHARED.get(project, ()):
        original = getattr(importlib.import_module(module), name)
        cached = remembering(original, reads)
        for loaded in [m for key, m in list(sys.modules.items()) if key.startswith("pcf.")]:
            for attribute, value in list(vars(loaded).items()):
                if value is original:
                    setattr(loaded, attribute, cached)
