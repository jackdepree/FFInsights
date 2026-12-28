"""The stacking tool on made-up files."""

from __future__ import annotations

import zipfile

import polars as pl
import pytest

from pcf.products.stacking import __main__, tool

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def made_up() -> pl.DataFrame:
    """Two teams: a QB, 3 RB, 4 WR and 2 TE each, salary and projection falling with depth."""
    rows = []
    for team, lift in (("AAA", 1.0), ("BBB", 0.0)):
        for pos, n, salary, proj in (
            ("QB", 1, 6500, 18),
            ("RB", 3, 6000, 13),
            ("WR", 4, 6000, 13),
            ("TE", 2, 4500, 9),
        ):
            for i in range(n):
                rows.append(
                    (f"{team} {pos}{i} Jr.", pos, team, salary - 900 * i, proj - 2.0 * i + lift)
                )
    return pl.DataFrame(rows, schema=["player", "position", "team", "salary", "proj"], orient="row")


def write_csv(path, players: pl.DataFrame) -> None:
    head = "Position,Name + ID,Name,ID,Roster Position,Salary,Game Info,TeamAbbrev\n"
    body = "".join(
        f"{r['position']},x,{r['player']},1,x,{r['salary']},x,{r['team']}\n"
        for r in players.iter_rows(named=True)
    )
    path.write_text(head + body + "DST,x,AAA D,9,x,2500,x,AAA\n", encoding="utf-8")


def test_reads_draftkings_csv_and_builds_a_stack(tmp_path):
    players = made_up()
    path = tmp_path / "DKSalaries.csv"
    write_csv(path, players)
    salaries = tool.read_salaries(path)
    assert salaries.height == players.height + 1
    got, missing = tool.pool(salaries, players.drop("salary"))
    assert got.height == players.height and not missing
    lineups = tool.stacked_lineups(got, salaries, receivers=1)
    best = lineups[0]
    assert best.height == 8
    assert best["salary"].sum() <= tool.CAP - 2500
    stacked = best.filter(pl.col("stacked"))
    assert stacked["team"].n_unique() == 1
    assert sorted(stacked["position"].to_list()) == ["QB", "WR"]
    assert best.filter(pl.col("position") == "QB").height == 1
    two = tool.stacked_lineups(got, salaries, receivers=2)[0]
    assert two.filter(pl.col("stacked")).height == 3


def test_lineup_is_the_best_one_under_the_cap():
    players = made_up()
    got = tool.best_lineup(players, [0], cap=100_000)
    top = players[got]
    assert top["proj"].sum() == pytest.approx(
        players[tool.best_lineup(players, [0], 10**6)]["proj"].sum()
    )
    assert tool.best_lineup(players, [0], cap=10_000) is None


def test_reads_the_hand_filled_xlsx(tmp_path):
    def row(n, values):
        cells = "".join(
            f'<c r="{chr(65 + i)}{n}" t="inlineStr"><is><t>{v}</t></is></c>'
            for i, v in enumerate(values)
            if v != ""
        )
        return f'<row r="{n}">{cells}</row>'

    rows = [
        ("Date copied (YYYY-MM-DD)",),
        ("Player", "Position", "Team", "Opponent", "Salary"),
        ("A Passer", "QB", "LAR", "@ KC", "$6,400"),
        ("No Price", "WR", "KC", "vs LAR", ""),
    ]
    xml = (
        f'<worksheet xmlns="{NS}"><sheetData>'
        + "".join(row(i + 1, v) for i, v in enumerate(rows))
        + "</sheetData></worksheet>"
    )
    path = tmp_path / "draftkings_salaries.xlsx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/worksheets/sheet1.xml", xml)
    got = tool.read_salaries(path)
    assert got.rows() == [("A Passer", "QB", "LA", 6400)]


def test_without_salaries_the_stacks_are_ranked(tmp_path, capsys):
    path = tmp_path / "proj.csv"
    made_up().drop("salary").write_csv(path)
    __main__.main([str(path)])
    out = capsys.readouterr().out
    assert out.index("AAA QB0") < out.index("BBB QB0")
    assert "not a promise of profit" in out


def test_the_tool_cannot_reach_the_network():
    source = "".join(
        p.read_text(encoding="utf-8")
        for p in (tool.Path(tool.__file__), tool.Path(__main__.__file__))
    )
    for name in ("requests", "urllib", "httpx", "socket", "http.client"):
        assert f"import {name}" not in source and f"from {name}" not in source
