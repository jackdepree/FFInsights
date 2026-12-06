"""The sealed season: a runtime guard that keeps the vault season out of scripts.

Decision 0079 (the CEO, 2026-12-06: "We should deploy a stricter check for the vault slip").
Night batch N8 read two lookup tables whole, with the vault season's rows in them, and filtered
later; nothing was scored on them, but the rule is that the vault season is never loaded at all.

Call ``seal()`` at the top of every batch or exploration script:

    from pcf.core.seal import seal
    seal()

From then on, every frame a script reads directly (polars ``read_*``, ``scan_*().collect()``,
pandas ``read_*``) is checked as it arrives: if it holds any row of the sealed season or later
(a ``season`` column, or a ``game_id`` that starts with that year), the read raises
``SealedSeason``.
Filter at the read instead: ``pl.scan_parquet(p).filter(pl.col("season") <= LAST).collect()``.

Reads made inside the ``pcf`` package itself are not checked here: its readers stop at their own
``LAST`` and have their own tests. The guard is for scripts, where the slip happened. The sealed
season is ``config.seasons.vault``; ``seal(open_vault=True)`` is not offered: opening the vault
goes through the CLI's ``--open-vault`` and is logged (``tracking.mark_vault_opened``).
"""

from __future__ import annotations

import functools
import sys
from typing import Any

import pandas as pd
import polars as pl

from pcf.config import get_config

__all__ = ["SealedSeason", "check", "seal", "sealed_year", "unseal"]

_INSTALLED: dict[str, Any] = {}


class SealedSeason(RuntimeError):
    """A script read rows of the sealed (vault) season."""


def sealed_year() -> int:
    """The first sealed season (the vault), from the project config."""
    return get_config().seasons.vault


def _season_cols(names: list[str]) -> list[str]:
    return [n for n in names if n == "season" or n.endswith("_season") or n.startswith("season_")]


def _msg(where: str, col: str, got: object, year: int) -> str:
    return f"{where}: '{col}' reaches {got} (sealed from {year}); filter at the read"


def check(frame: Any, where: str = "a read") -> Any:
    """Raise ``SealedSeason`` if ``frame`` (polars or pandas) holds a sealed row; else return it."""
    year = sealed_year()
    if isinstance(frame, pl.DataFrame):
        for col in _season_cols(frame.columns):
            if frame.schema[col].is_integer() and frame.height and (frame[col].max() or 0) >= year:
                raise SealedSeason(_msg(where, col, frame[col].max(), year))
        if "game_id" in frame.columns and frame.schema["game_id"] == pl.Utf8 and frame.height:
            bad = frame.select(
                pl.col("game_id").str.slice(0, 4).cast(pl.Int32, strict=False).max()
            ).item()
            if bad is not None and bad >= year:
                raise SealedSeason(_msg(where, "game_id", bad, year))
    elif isinstance(frame, pd.DataFrame):
        for col in _season_cols([str(c) for c in frame.columns]):
            s = frame[col]
            if pd.api.types.is_integer_dtype(s) and len(s) and s.max() >= year:
                raise SealedSeason(_msg(where, col, s.max(), year))
        if "game_id" in frame.columns and len(frame):
            yrs = pd.to_numeric(frame["game_id"].astype(str).str[:4], errors="coerce")
            if yrs.max() >= year:
                raise SealedSeason(_msg(where, "game_id", int(yrs.max()), year))
    return frame


def _from_script() -> bool:
    """True when the read was called from outside the pcf package and the data libraries."""
    f = sys._getframe(2)
    while f is not None:
        mod = f.f_globals.get("__name__", "")
        if mod.startswith(("polars", "pandas", "pcf.core.seal", "functools")):
            f = f.f_back
            continue
        return not (mod == "pcf" or mod.startswith("pcf."))
    return True


def _wrap(owner: Any, name: str) -> None:
    orig = getattr(owner, name)
    key = f"{getattr(owner, '__name__', owner)}.{name}"
    if key in _INSTALLED:
        return

    @functools.wraps(orig)
    def guarded(*args: Any, **kwargs: Any) -> Any:
        out = orig(*args, **kwargs)
        if _from_script():
            check(out, where=key)
        return out

    _INSTALLED[key] = orig
    setattr(owner, name, guarded)


def seal() -> int:
    """Install the guard on the readers scripts use. Idempotent. Returns the sealed year."""
    for name in (
        "read_parquet",
        "read_csv",
        "read_ipc",
        "read_json",
        "read_ndjson",
        "read_database",
    ):
        if hasattr(pl, name):
            _wrap(pl, name)
    _wrap(pl.LazyFrame, "collect")
    for name in ("read_parquet", "read_csv", "read_feather", "read_json"):
        _wrap(pd, name)
    return sealed_year()


def unseal() -> None:
    """Remove the guard (for tests only; scripts never call it)."""
    for key, orig in list(_INSTALLED.items()):
        owner_name, name = key.rsplit(".", 1)
        owner = {"polars": pl, "pandas": pd, "LazyFrame": pl.LazyFrame}[owner_name]
        setattr(owner, name, orig)
        del _INSTALLED[key]
