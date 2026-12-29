"""What the product reads, all through the `as_of` gateway.

`PINS` names each expert history by its pinned version in the registry.
`data_root` is the folder holding `tables/` and `outputs/` (a worktree reads the main
checkout's; nothing is written there).
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

from pcf.config import get_config
from pcf.core.vault import today_et, window
from pcf.data.gateway import END_OF_TIME, Gateway, TableSource, View, stored_outputs

# project (or project/variant) -> pinned version, as the registry's history_runs name them
PINS: dict[str, int] = {
    "player-opportunity": 3,
    "participation/trees_week": 1,
    "participation/active": 1,
    "availability/next_logit": 1,
    "td-expert/skill_next_volume_trees": 1,
    "td-expert/thrown_next_chances": 1,
    "elo/margin": 1,
    "elo/total": 1,
    "team-efficiency/off_next3_change": 1,
    "vacated-live/vacated-live": 1,
    "dline-play/in_season": 2,
    "crude-forecaster/receiving_next_lasso": 1,
    "crude-forecaster/rushing_next_lasso": 1,
    "crude-forecaster/passing_next_lasso": 1,
    "crude-forecaster/qb_rushing_next_lasso": 1,
}
TABLES = {
    "player_game": ("roster", "stats", "snaps", "ecr", "depth", "injury"),
    "team_game": ("schedule", "openers", "stats"),
    "drive": (),
}
INPUTS = {**TABLES, **PINS}


def outputs_reader(root: Path | None, last: int | None = None, runs: dict[str, str] | None = None):
    """The gateway's outputs callable: pinned histories from `root`/outputs, no season after
    `last` (default: the last season open from start to finish, so a partly open one is left
    out). `runs` names a saved run for a project in place of its pin."""
    base = None if root is None else Path(root) / "outputs"
    last = window(today_et()).last_full if last is None else last
    read = partial(stored_outputs, root=base, last=last)
    named = runs or {}

    def reader(project_id: str, version: int):
        return read(project_id, version, run_id=named.get(project_id))

    return reader


def gateway(
    data_root: Path | None = None, last: int | None = None, runs: dict[str, str] | None = None
) -> Gateway:
    """A gateway over `data_root`'s tables and saved histories (default: the configured data)."""
    root = Path(data_root) if data_root else get_config().data_dir
    return Gateway(TableSource(root / "tables"), outputs=outputs_reader(root, last, runs))


def view(gw: Gateway) -> View:
    """Everything known so far; each row's own `known_at` / `as_of` is checked against its game's
    prediction moment in `frame` (the walk-forward cutoff)."""
    return gw.view(END_OF_TIME, "in_season", INPUTS)
