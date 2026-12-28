"""The `draft_pick` and `contract` tables (draft-slot, decision 0096).

`draft_pick`: one row per pick, known the day after the draft. **The source's career summaries
(games, Pro Bowls, approximate value...) are hindsight and are never carried.**

`contract`: one row per OverTheCap contract. The source gives only the year signed, so a row is
dated like that year's draft: **approximate**. A contract signed after the draft of its year is
dated early, so only a model predicting at or after the draft of a later year, or one that
accepts that leak and says so, should read it (draft-slot does, decision 0096).
"""

import polars as pl

from pcf.data.clean.standard import standard_teams
from pcf.data.timeline import Calendar, known_at

c = pl.col
PICK_COLUMNS = ["round", "team", "gsis_id", "pfr_player_id", "position", "age", "college"]
# OverTheCap names teams by nickname; a player who moved during a deal reads "NYJ/GB"
NICKNAMES = {
    "49ers": "SF", "Bears": "CHI", "Bengals": "CIN", "Bills": "BUF", "Broncos": "DEN",
    "Browns": "CLE", "Buccaneers": "TB", "Cardinals": "ARI", "Chargers": "LAC", "Chiefs": "KC",
    "Colts": "IND", "Commanders": "WAS", "Cowboys": "DAL", "Dolphins": "MIA", "Eagles": "PHI",
    "Falcons": "ATL", "Giants": "NYG", "Jaguars": "JAX", "Jets": "NYJ", "Lions": "DET",
    "Packers": "GB", "Panthers": "CAR", "Patriots": "NE", "Raiders": "LV", "Rams": "LA",
    "Ravens": "BAL", "Redskins": "WAS", "Saints": "NO", "Seahawks": "SEA", "Steelers": "PIT",
    "Texans": "HOU", "Titans": "TEN", "Vikings": "MIN", "Washington": "WAS",
}  # fmt: skip


def draft_pick_rows(raw: pl.DataFrame, cal: Calendar) -> pl.DataFrame:
    """The raw draft file → the `draft_pick.pick` part (keys season, pick)."""
    rows = raw.select(c("season").cast(pl.Int32), c("pick").cast(pl.Int32), *PICK_COLUMNS)
    rows = standard_teams(rows, "team").with_columns(c("round", "age").cast(pl.Int32))
    return known_at("draft_picks", rows, cal)


def _codes(team: pl.Expr) -> pl.Expr:
    """"NYJ/GB" or a nickname → PCF codes joined by "/". Unknown pieces are kept as they are."""
    return team.str.split("/").list.eval(pl.element().replace(NICKNAMES)).list.join("/")


def contract_base(raw: pl.DataFrame) -> pl.DataFrame:
    """The raw contracts file's rows with a player and a year, numbered: `contract_id` is the
    key every contract part shares."""
    rows = raw.filter(c("gsis_id").is_not_null() & (c("year_signed") > 0)).with_columns(
        season=c("year_signed").cast(pl.Int32),
        team=_codes(c("team")),
        value=c("value").cast(pl.Float64),
    )
    rows = rows.sort("season", "gsis_id", "team", "value", nulls_last=True, maintain_order=True)
    return rows.with_row_index("contract_id").with_columns(c("contract_id").cast(pl.Int32))


def contract_rows(raw: pl.DataFrame, cal: Calendar) -> pl.DataFrame:
    """The raw contracts file → the `contract.signed` part (key contract_id, season = year
    signed). Rows with no player id or year are dropped."""
    rows = contract_base(raw).select(
        "contract_id",
        "gsis_id",
        "season",
        "team",
        years=c("years").cast(pl.Int32),
        value="value",
        apy=c("apy").cast(pl.Float64),
        guaranteed=c("guaranteed").cast(pl.Float64),
    )
    return known_at("draft_picks", rows, cal)
