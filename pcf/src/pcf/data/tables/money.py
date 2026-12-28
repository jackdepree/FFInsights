"""Veteran money and the transaction wire (team-capital, decision 0127).

`contract.terms`: the position, cap share and contract type beside `contract.signed`, row for row.
`cap_year.cash`: what each player was actually paid in a season by a team, from the career cap
table inside OverTheCap's rows. **Known once that season has ended** (a current copy: a restructure
can have changed how an earlier year reads).
`transaction.wire`: ESPN's daily transaction sentences, known at the end of their day. They are
what dates a signing, since OverTheCap gives only the year.
"""

from pathlib import Path

import polars as pl

from pcf.config import get_config
from pcf.data.tables.draft import NICKNAMES, contract_base
from pcf.data.timeline import Calendar, known_at

c = pl.col
ESPN_CODES = {"WSH": "WAS", "LAR": "LA", "STL": "LA", "SD": "LAC", "OAK": "LV"}


def contract_term_rows(raw: pl.DataFrame, cal: Calendar) -> pl.DataFrame:
    """The raw contracts file → `contract.terms` (same contract_id and known_at as `signed`)."""
    kind = c("contract_history").list.eval(
        pl.element().struct.field("contract_type").cast(pl.String)
    )
    base = contract_base(raw).with_columns(
        history=c("contract_history"),
        any_kind=kind,
    )
    rows = base.select(
        "contract_id",
        "season",
        player=c("player"),
        position=c("position"),
        cap_pct=(c("apy_cap_pct") * 100).cast(pl.Float64),
        contract_type=pl.struct("history", "season", "value").map_elements(
            _contract_type, return_dtype=pl.String
        ),
    )
    return known_at("draft_picks", rows, cal)


def _contract_type(r: dict) -> str | None:
    """The history entry of the same year and value, else of the same year."""
    history = r["history"] or []
    value = r["value"]
    same = [h for h in history if h["year_signed"] == r["season"]]
    for h in same:
        if value is not None and abs((h["total"] or 0) - value) < 0.01:
            return h["contract_type"]
    return same[0]["contract_type"] if same else None


def cash_rows(raw: pl.DataFrame, cal: Calendar) -> pl.DataFrame:
    """The raw contracts file → `cap_year.cash` (keys gsis_id, season, team). Each row of the
    source repeats the player's whole career table: the latest signed row's copy is used."""
    rows = (
        raw.filter(c("gsis_id").is_not_null() & (c("year_signed") > 0))
        .sort("year_signed", "value", nulls_last=False)
        .select("gsis_id", "year_signed", "value", "season_history")
        .filter(c("season_history").is_not_null())
        .group_by("gsis_id", maintain_order=True)
        .agg(c("season_history").last())
        .explode("season_history")
        .unnest("season_history")
    )
    rows = rows.filter(c("year").str.contains(r"^\d{4}$")).select(
        "gsis_id",
        season=c("year").cast(pl.Int32),
        team=c("team").replace(NICKNAMES),
        cash_paid=c("cash_paid").cast(pl.Float64),
        guaranteed_salary=c("guaranteed_salary").cast(pl.Float64),
        cap_number=c("cap_number").cast(pl.Float64),
    )
    rows = rows.filter(c("team").is_not_null() & (c("team") != "")).unique(
        ["gsis_id", "season", "team"], keep="first", maintain_order=True
    )
    ended = cal.games.filter(c("game_type") == "SB").select("season").unique()
    rows = rows.join(ended, on="season", how="semi")
    return known_at("season_cash", rows.sort("season", "gsis_id", "team"), cal)


def wire_rows(raw: pl.DataFrame, cal: Calendar) -> pl.DataFrame:
    """ESPN's transaction files → `transaction.wire`."""
    rows = raw.filter(c("description").is_not_null() & c("date").is_not_null()).select(
        date=c("date").str.slice(0, 10).str.to_date(),
        team=c("team").replace(ESPN_CODES),
        description=c("description"),
    )
    rows = rows.unique(maintain_order=True).sort("date", "team", "description")
    rows = rows.with_columns(season=c("date").dt.year().cast(pl.Int32))
    rows = rows.with_row_index("transaction_id").with_columns(c("transaction_id").cast(pl.Int32))
    return known_at("espn_transactions", rows, cal)


def read_wire(root: Path | None = None) -> pl.DataFrame:
    """Every local ESPN transaction file (`raw/espn_transactions`)."""
    folder = (root or get_config().zone("raw")) / "espn_transactions"
    found = sorted(folder.glob("year=*.parquet"))
    if not found:
        raise FileNotFoundError(f"No ESPN transaction files in {folder}")
    return pl.concat([pl.read_parquet(p) for p in found], how="diagonal_relaxed")
