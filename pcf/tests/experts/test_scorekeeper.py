"""scorekeeper on made-up cells: it finds a planted lean, uses earlier seasons only, and reads
data only through the gateway."""

from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import polars as pl
import pytest

import pcf.experts.scorekeeper as package
from pcf.experts.scorekeeper import breaks, checks, clean, crew, data, score
from pcf.validation.leakage import scan_code

c = pl.col
TEAMS = [f"T{i}" for i in range(8)]
SEASONS = range(2009, 2017)
LEAN = 0.10  # T0's stadium counts this much more


def make_cells(lean: float = LEAN, seed: int = 1, name: str = "run_end") -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for season in SEASONS:
        for home in TEAMS:
            for away in TEAMS:
                if home == away:
                    continue
                game = f"{season}_{away}_{home}"
                for off, de in ((home, away), (away, home)):
                    s = float(rng.binomial(200, 0.3 + (lean if home == "T0" else 0.0)))
                    rows.append(
                        {
                            "game_id": game, "season": season, "posteam": off, "defteam": de,
                            "home_team": home, "stadium_id": f"ST_{home}", "neutral": False,
                            "s": s, "n": 200, "ss": s, "column": name,
                            "known_at": datetime(season, 12, 1, tzinfo=UTC),
                        }
                    )  # fmt: skip
    return pl.DataFrame(rows, schema_overrides={"season": pl.Int32, "n": pl.UInt32})


def test_planted_lean_is_found_and_nothing_planted_is_not():
    for lean in (LEAN, 0.0):
        obs = crew.observed(make_cells(lean))
        got = obs.filter(c("team") == "T0")["C"].mean()
        assert got == pytest.approx(lean, abs=0.025)
    eff = crew.walk(make_cells(), ["run_end"], [2014])
    for rung in (3, 4):
        e = dict(eff.filter(c("rung") == rung).select("stadium_id", "e").iter_rows())
        assert e["ST_T0"] > 0.05
        assert abs(e["ST_T1"]) < 0.04


def test_effects_use_earlier_seasons_only():
    cells = make_cells()
    changed = cells.with_columns(
        s=pl.when(c("season") >= 2014).then(c("n") - c("s")).otherwise(c("s"))
    )
    years = [2012, 2013, 2014]
    a, b = (crew.walk(x, ["run_end"], years) for x in (cells, changed))
    assert a.equals(b)
    cut = crew.walk(cells.filter(c("season") < 2013), ["run_end"], [2013])
    assert cut.equals(a.filter(c("season") == 2013))


def test_cleaned_rate_takes_the_stadiums_out():
    cells = make_cells()
    f = score.frame(cells, "run_end", first=2012, last_target=2016)
    eff = crew.walk(cells, ["run_end"], list(range(2012, 2016)))
    got = score.cleaned(f, score.effect_matrix(f, eff, 3))["clean"]
    t0 = f.keys["team"].to_numpy() == "T0"
    assert got[t0].mean() == pytest.approx(f.plain[t0].mean() - 0.5 * LEAN, abs=0.02)


def test_clean_plays_and_history():
    cells = make_cells()
    eff = crew.walk(cells, ["run_end"], [2012]).filter(c("rung") == 3)
    plays = pl.DataFrame(
        {
            "game_id": ["a", "b", "c"],
            "play_id": [1, 2, 3],
            "season": pl.Series([2012] * 3, dtype=pl.Int32),
            "stadium_id": ["ST_T0", "ST_T0", "ST_T0"],
            "neutral": [False, True, False],
            "known_at": [datetime(2012, 9, 9, tzinfo=UTC)] * 3,
            "play_type": ["run", "run", "pass"],
            "qb_scramble": [0, 0, 0],
            "run_location": ["left", "right", None],
            "run_gap": ["end", "end", None],
        }
    )
    got = clean.clean_plays(plays, eff, ["run_end"])["run_end_clean"].to_list()
    e = eff.filter(c("stadium_id") == "ST_T0")["e"].item()
    assert got[0] == pytest.approx(1 - e)
    assert got[1] == 1.0  # a neutral site is left as charted
    assert got[2] is None
    out = clean.history(eff, cells, "test")
    assert (out["train_end"] < out["as_of"]).all()
    assert (out["q10"] <= out["q90"]).all()


def test_break_table_separates_recorder_from_football_and_handles_none():
    rng = np.random.default_rng(3)

    def build(shift: float, reader_shift: float) -> pl.DataFrame:
        rows = []
        for season in range(2012, 2019):
            late = season >= 2016
            for g in range(200):
                key = {"season": season, "game_id": f"{season}_{g}", "neutral": False}
                s = float(rng.binomial(100, 0.25 * (1 + shift * late)))
                y = float(rng.normal(4.3 * (1 + reader_shift * late) * 100, 30))
                rows.append(key | {"column": "assisted", "s": s, "n": 100})
                rows.append(key | {"column": "o_ypc", "s": y, "n": 100})
        return pl.DataFrame(rows)

    def at_2016(table: pl.DataFrame) -> str:
        return table.filter(c("column") == "assisted", c("season") == 2016)["verdict"].item()

    assert at_2016(breaks.table(build(0.2, 0.0))).startswith("recorder")
    assert at_2016(breaks.table(build(0.2, 0.2))) == "football"
    empty = breaks.table(build(0.0, 0.0).filter(c("season") < 2014))
    assert empty.height == 0


def test_assumption_checks_run():
    obs = crew.observed(make_cells())
    twins = obs.with_columns(
        stadium_id=pl.when(c("team").is_in(["T0", "T1"])).then(pl.lit("S")).otherwise("stadium_id")
    )
    assert checks.tenants(twins)["pairs"].item() == len(SEASONS)
    far = checks.crew_changes(crew.by_stadium(obs))
    assert far["z"].is_finite().all()


def test_the_vault_stays_closed():
    with pytest.raises(ValueError, match="2025 vault"):
        data.cells(last=2025)


def test_reads_data_only_through_the_gateway():
    for path in sorted(Path(package.__file__).parent.glob("*.py")):
        assert scan_code(path.read_text(encoding="utf-8")) == ([], []), path.name
