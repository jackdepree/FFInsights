"""team-capital: the new tables, dating, the gate's groups, walk-forward and leakage."""

from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from pcf.data.gateway import FrameSource, Gateway
from pcf.data.schemas import check_part
from pcf.data.tables.money import cash_rows, contract_term_rows, wire_rows
from pcf.data.timeline import calendar
from pcf.experts.team_capital import data as D
from pcf.experts.team_capital import fit as F
from pcf.experts.team_capital import gate as G
from pcf.experts.team_capital.dating import date_deals, normalize, says_signed, sentences
from pcf.validation.leakage import scan_code

from ..data.timeline.toy import OFFSEASON, SEASON, utc

CAL = calendar(SEASON.with_columns(old_game_id=pl.col("game_id") + "_old"), OFFSEASON)


def test_a_name_belongs_to_the_verb_before_it():
    said = sentences("Released WR Bo Jones and signed QB Al Ray Jr. to a two-year contract.")
    assert any(says_signed(s, "al ray") for s in said)
    assert not any(says_signed(s, "bo jones") for s in said)


def test_practice_squad_signings_and_tags():
    ps = sentences("Signed RB Al Ray to the practice squad.")[0]
    assert not says_signed(ps, "al ray")
    both = sentences("Signed LB Al Ray to an extension and WR Bo Jones from the practice squad")[0]
    assert says_signed(both, "al ray")
    tag = sentences("Placed the franchise tag on DT Al Ray.")[0]
    assert says_signed(tag, "al ray", tag=True)
    assert not says_signed(tag, "al ray")
    assert normalize("Extended QB Al Ray's contract.") == "extended qb al ray contract."


def test_dating_takes_the_first_sentence_and_leaves_the_rest_undated():
    wire = pl.DataFrame({
        "season": [2024, 2024], "team": ["KC", "KC"],
        "date": [date(2024, 3, 9), date(2024, 6, 1)],
        "description": ["Re-signed DT Al Ray.", "Signed DT Al Ray."],
    })  # fmt: skip
    deals = pl.DataFrame({
        "contract_id": pl.Series([1, 2], dtype=pl.Int32), "gsis_id": ["a", "b"],
        "player": ["Al Ray", "Bo Jones"], "season": [2024, 2024], "team": ["KC", "KC"],
        "apy": [5.0, 1.0], "contract_type": ["UFA", "UFA"],
    })  # fmt: skip
    out = date_deals(deals, wire).sort("contract_id")
    assert out["signed_on"].to_list() == [date(2024, 3, 9), None]


def _contracts():
    history = [{"year": "2025", "team": "Jets", "cash_paid": 4.0, "guaranteed_salary": 1.0,
                "cap_number": 3.0},
               {"year": "2026", "team": "Jets", "cash_paid": 9.0, "guaranteed_salary": 0.0,
                "cap_number": 5.0}]  # fmt: skip
    return pl.DataFrame({
        "gsis_id": ["a"], "player": ["Al Ray"], "position": ["WR"], "year_signed": [2024],
        "team": ["Jets"], "value": [8.0], "apy": [4.0], "apy_cap_pct": [0.015],
        "contract_history": [[{"contract_type": "UFA", "year_signed": 2024, "total": 8.0}]],
        "season_history": [history],
    })  # fmt: skip


def test_the_new_parts_keep_keys_and_known_at():
    terms = contract_term_rows(_contracts(), CAL)
    check_part(terms, "contract", "terms")
    assert terms["contract_type"].item() == "UFA"
    assert abs(terms["cap_pct"].item() - 1.5) < 1e-9
    cash = cash_rows(_contracts(), CAL)
    check_part(cash, "cap_year", "cash")
    # only a finished season's cash is carried, and it is known after it
    assert cash["season"].to_list() == [2025]
    assert cash["team"].item() == "NYJ"


def test_the_gateway_hides_what_happened_later():
    raw = pl.DataFrame({
        "date": ["2025-03-01T08:00Z", "2025-06-01T07:00Z"], "team": ["WSH", "LAR"],
        "description": ["Signed A.", "Signed B."],
    })  # fmt: skip
    wire = wire_rows(raw, CAL)
    check_part(wire, "transaction", "wire")
    assert wire["team"].to_list() == ["WAS", "LA"]
    view = Gateway(FrameSource({("transaction", "wire"): wire}), CAL).view(
        utc(2025, 4, 1), "offseason_events", D.TABLES
    )
    assert view.table("transaction")["description"].to_list() == ["Signed A."]


def test_the_gate_splits_on_the_guarantee():
    deals = pl.DataFrame({
        "gsis_id": ["used", "running", "older"], "season": [2023, 2023, 2021],
        "years": [3, 3, 4], "guaranteed": [5.0, 20.0, 5.0], "group": ["WR"] * 3,
        "team": ["NYJ"] * 3, "cap_pct": [2.0] * 3, "apy": [4.0] * 3,
        "signed_on": pl.Series([None] * 3, dtype=pl.Date),
    })  # fmt: skip
    cash = pl.DataFrame({
        "gsis_id": ["used", "running", "older", "older", "older"],
        "season": [2023, 2023, 2021, 2022, 2023], "cash_paid": [6.0, 6.0, 6.0, 1.0, 1.0],
    })  # fmt: skip
    out = {r["gsis_id"]: r for r in G.standing(deals, cash, 2024).iter_rows(named=True)}
    assert out["used"]["treated"] and not out["used"]["control"]
    assert out["running"]["control"]
    assert "older" not in out  # used up two seasons earlier: neither


def test_fits_read_earlier_seasons_only():
    rng = np.random.default_rng(0)
    season = np.repeat([2018, 2019, 2020], 200)
    x = rng.normal(size=(600, 2))
    y = x[:, 0] + rng.normal(size=600)
    later = np.where(season >= 2020, y + 100, y)
    for walk in (F.ols_walk, lambda *a: F.trees_walk(*a, fits=2)):
        first, second = walk(x, y, season, [2020]), walk(x, later, season, [2020])
        assert np.allclose(first[season == 2020], second[season == 2020])
        assert np.isnan(first[season < 2020]).all()


def test_gain_is_positive_for_the_better_forecast():
    y = np.arange(100.0)
    g = F.gain(y, y + 2, y + 1, np.arange(100), np.repeat([1, 2], 50), draws=50)
    assert g["gain"] == 75.0 and g["lo"] > 0 and set(g["by"]) == {1, 2}
    keys = np.repeat(["a", "b"], 50)
    mixed = F.shuffle_within(y, keys, 1)
    assert sorted(mixed[:50]) == list(y[:50])


def test_the_package_reads_only_through_the_gateway():
    folder = Path(__file__).resolve().parents[2] / "src" / "pcf" / "experts" / "team_capital"
    for path in folder.glob("*.py"):
        gateway, splitters = scan_code(path.read_text(encoding="utf-8"))
        assert not gateway and not splitters, (path.name, gateway, splitters)
