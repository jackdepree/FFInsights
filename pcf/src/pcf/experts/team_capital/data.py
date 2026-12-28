"""What team-capital reads, only through the as_of gateway."""

from datetime import datetime

import polars as pl

from pcf.data.gateway import View
from pcf.experts.team_capital.dating import date_deals

c = pl.col
ROOKIE_TYPES = ("Drafted", "UDFA")
TABLES = {
    "contract": ("signed", "terms"),
    "cap_year": ("cash",),
    "transaction": ("wire",),
}
GROUPS = {
    "QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE", "LT": "OL", "LG": "OL", "C": "OL",
    "RG": "OL", "RT": "OL", "ED": "DL", "IDL": "DL", "LB": "LB", "CB": "DB", "S": "DB",
}  # fmt: skip


def deals(view: View) -> pl.DataFrame:
    """Every contract known at the view's moment, dated where the wire says, with its position
    group. `veteran`: not a rookie-scale or practice-squad deal, at a position with a group."""
    out = view.table("contract")
    out = out.with_columns(
        group=c("position").replace_strict(GROUPS, default=None, return_dtype=pl.String),
        veteran=c("contract_type").is_in([*ROOKIE_TYPES, "Practice"]).fill_null(False).not_(),
    )
    out = out.with_columns(veteran=c("veteran") & c("group").is_not_null())
    dated = date_deals(out.filter("veteran"), view.table("transaction"))
    return out.join(dated, on="contract_id", how="left")


def cash(view: View) -> pl.DataFrame:
    """Cash paid by player, season and team, for finished seasons."""
    return view.table("cap_year")


def before(frame: pl.DataFrame, moment: datetime) -> pl.DataFrame:
    """Dated deals announced before `moment`'s day."""
    return frame.filter(c("signed_on") < moment.date())
