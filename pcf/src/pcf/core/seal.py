"""The sealed season: a runtime guard that keeps the vault season out of scripts.

Decision 0079 (the CEO, 2026-12-06: "We should deploy a stricter check for the vault slip").
Night batch N8 read two lookup tables whole, with the vault season's rows in them, and filtered
later; nothing was scored on them, but the rule is that the vault season is never loaded at all.

Call ``seal()`` at the top of every batch or exploration script:

    from pcf.core.seal import seal
    seal()

From then on, every frame a script reads directly (polars ``read_*``, ``scan_*().collect()``,
pandas ``read_*``) is checked as it arrives. If it holds a sealed row, the read raises
``SealedSeason``. What is sealed rolls week by week (decision 0158, ``pcf.core.vault``):

- a ``season`` column is judged with its ``week`` (``x_season`` with ``x_week``);
- a ``game_id`` is judged by the season and week it starts with;
- a row of the vault season with no week (a season total) holds sealed weeks, so it stays
  sealed until the whole season is open. Rebuild it from the open weeks. So does week 0.

Filter at the read instead: ``pl.scan_parquet(p).filter(pl.col("season") <= LAST).collect()``.

Reads made inside the ``pcf`` package itself are not checked here: its readers stop at their own
``LAST`` and have their own tests. The guard is for scripts, where the slip happened.
``seal(open_vault=True)`` is not offered: opening the vault goes through the CLI's
``--open-vault`` and is logged (``tracking.mark_vault_opened``).
"""

from __future__ import annotations

import functools
import sys
from typing import Any

import pandas as pd
import polars as pl

from pcf.core import vault

__all__ = ["SealedSeason", "check", "seal", "sealed_year", "unseal"]

_INSTALLED: dict[str, Any] = {}


class SealedSeason(RuntimeError):
    """A script read rows of the sealed (vault) season."""


def _window() -> vault.Window:
    return vault.window(vault.today_et())


def sealed_year() -> int:
    """The first season holding any sealed row today."""
    return _window().last_full + 1


def _season_cols(names: list[str]) -> list[str]:
    return [n for n in names if n == "season" or n.endswith("_season") or n.startswith("season_")]


def _sealed(year: pl.Expr, week: pl.Expr, open_: vault.Window) -> pl.Expr:
    """Rows past what is open. In the vault season a null or 0 week is not open."""
    if open_.full:
        return year > open_.vault
    inside = week.is_between(1, open_.week).fill_null(False)
    return (year > open_.vault) | ((year == open_.vault) & ~inside)


def _find(frame: pl.DataFrame, open_: vault.Window) -> str | None:
    """What makes `frame` sealed, or None."""
    for col in _season_cols(frame.columns):
        if not frame.schema[col].is_integer():
            continue
        partner = col.replace("season", "week")
        paired = partner in frame.columns
        week = pl.col(partner).cast(pl.Int32, strict=False) if paired else pl.lit(None, pl.Int32)
        bad = frame.filter(_sealed(pl.col(col), week, open_))
        if not bad.height:
            continue
        what = f"'{col}' reaches {bad[col].max()}"
        if not paired and bad[col].min() == open_.vault:
            what += (
                f" with no '{partner}' column: a season-level row holds sealed weeks, so rebuild "
                "it from the open weeks"
            )
        return what
    if "game_id" in frame.columns:
        gid = pl.col("game_id").cast(pl.String)
        year = gid.str.slice(0, 4).cast(pl.Int32, strict=False)
        week = gid.str.slice(5, 2).cast(pl.Int32, strict=False)
        bad = frame.filter(_sealed(year, week, open_))
        if bad.height:
            return f"'game_id' reaches {bad['game_id'].cast(pl.String).max()}"
    return None


def _numbers(series: pd.Series) -> pl.Series:
    values = pd.to_numeric(series, errors="coerce").astype("float64").to_numpy()
    return pl.Series(str(series.name), values, nan_to_null=True).cast(pl.Int32, strict=False)


def _from_pandas(frame: pd.DataFrame) -> pl.DataFrame:
    """The columns the check reads, as polars."""
    out: dict[str, pl.Series] = {}
    for col in _season_cols([str(n) for n in frame.columns]):
        if pd.api.types.is_integer_dtype(frame[col]):
            out[col] = _numbers(frame[col])
            partner = col.replace("season", "week")
            if partner in frame.columns:
                out[partner] = _numbers(frame[partner])
    if "game_id" in frame.columns:
        ids = frame["game_id"].astype(str).to_list()
        out["game_id"] = pl.Series("game_id", ids, pl.String)
    return pl.DataFrame(list(out.values()))


def check(frame: Any, where: str = "a read") -> Any:
    """Raise ``SealedSeason`` if ``frame`` (polars or pandas) holds a sealed row; else return it."""
    if isinstance(frame, pl.DataFrame):
        data = frame
    elif isinstance(frame, pd.DataFrame):
        data = _from_pandas(frame)
    else:
        return frame
    if not data.height or not (_season_cols(data.columns) or "game_id" in data.columns):
        return frame
    open_ = _window()
    found = _find(data, open_)
    if found:
        raise SealedSeason(f"{where}: {found} ({open_.describe()}); filter at the read")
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
    """Install the guard on the readers scripts use. Idempotent. Returns ``sealed_year()``."""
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
