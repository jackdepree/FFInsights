"""The coordinator table's parser, on three saved Wikipedia fragments (no network)."""

from pathlib import Path

import pytest

from pcf.data.sources import wikipedia_staff as W

FIX = Path(__file__).parents[2] / "fixtures" / "wikipedia_staff"


def test_team_names_follow_relocations():
    assert W.title("LA", 2015) == "2015 St. Louis Rams season"
    assert W.title("LA", 2016) == "2016 Los Angeles Rams season"
    assert W.team_name("LAC", 2016) == "San Diego Chargers"
    assert W.team_name("LV", 2020) == "Las Vegas Raiders"
    assert W.team_name("WAS", 2021) == "Washington Football Team"
    assert W.team_name("WAS", 2022) == "Washington Commanders"
    with pytest.raises(KeyError):
        W.team_name("OAK", 2010)


def test_a_settled_season():
    r = W.parse(FIX / "2013_NE.html")
    assert (r["team"], r["season"]) == ("NE", 2013)
    assert (r["hc_open"], r["oc_open"], r["dc_open"]) == (
        "Bill Belichick",
        "Josh McDaniels",
        "Matt Patricia",
    )
    assert not (r["hc_changed"] or r["oc_changed"] or r["dc_changed"])
    assert r["dc_final"] == "Matt Patricia"


def test_mid_season_changes_are_flagged():
    r = W.parse(FIX / "2023_LV.html")
    assert r["hc_open"] == "Josh McDaniels" and r["hc_changed"]
    assert r["oc_open"] == "Mick Lombardi" and r["oc_changed"]
    assert r["dc_open"] == "Patrick Graham" and not r["dc_changed"]


def test_a_wrong_infobox_name_is_corrected():
    row = {"team": "MIA", "season": 2022, "dc_open": "Vic Fangio", "dc": "Vic Fangio", "oc": "x"}
    assert W.correct(row) == row | {"dc_open": "Josh Boyer", "dc": "Josh Boyer"}
    other = row | {"season": 2023}
    assert W.correct(other) == other


def test_infobox_only_page():
    r = W.parse(FIX / "2006_BAL.html")
    assert r["oc_final"] is None and r["dc_final"] is None  # no final staff box
    assert (r["oc_open"], r["dc_open"]) == ("Jim Fassel", "Rex Ryan")
    assert r["oc_changed"] and not r["dc_changed"]


def test_a_coach_page_gives_his_nfl_coordinator_stints():
    rows = W.career(FIX / "coaches" / "Mike_Heimerdinger.html")
    got = {(r["team"], r["season"], r["role"]) for r in rows}
    assert got == {("TEN", 2008, "oc"), ("TEN", 2009, "oc"), ("TEN", 2010, "oc")}
    assert {r["start"] for r in rows} == {2008}
    assert W._years("2008–2010") == [2008, 2009, 2010]
    assert W._years("2005, 2007–2008") == [2005, 2007, 2008]
    assert W._years("2022–present")[-1] == W.LAST


def test_fill_only_touches_missing_names():
    import polars as pl

    t = pl.DataFrame(
        {
            "team": ["TEN", "NE"], "season": [2009, 2013],
            "oc_open": [None, "Josh McDaniels"], "dc_open": [None, "Matt Patricia"],
            "oc_changed": [False, False], "dc_changed": [False, False],
            "oc": [None, "Josh McDaniels"], "dc": [None, "Matt Patricia"],
        }
    )  # fmt: skip
    st = pl.DataFrame(
        {
            "team": ["TEN", "NE", "TEN", "TEN"], "season": [2009, 2013, 2009, 2009],
            "role": ["oc", "oc", "dc", "dc"],
            "name": ["Mike Heimerdinger", "Someone Else", "A B", "C D"],
            "start": [2008, 2013, 2007, 2009],
        }
    )  # fmt: skip
    f = W.fill(t, st).sort("team")
    ne, ten = f.row(0, named=True), f.row(1, named=True)
    assert ne["oc_open"] == "Josh McDaniels" and ne["oc_src"] == "season page"
    assert ten["oc_open"] == "Mike Heimerdinger" and ten["oc_src"] == "coach pages"
    assert ten["dc_open"] == "A B" and ten["dc"] == "A B; C D" and ten["dc_changed"]
