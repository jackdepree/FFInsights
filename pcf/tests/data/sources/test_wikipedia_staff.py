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


def test_infobox_only_page():
    r = W.parse(FIX / "2006_BAL.html")
    assert r["oc_final"] is None and r["dc_final"] is None  # no final staff box
    assert (r["oc_open"], r["dc_open"]) == ("Jim Fassel", "Rex Ryan")
    assert r["oc_changed"] and not r["dc_changed"]
