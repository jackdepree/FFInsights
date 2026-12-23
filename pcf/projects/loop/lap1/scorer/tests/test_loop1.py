import json

import numpy as np
import polars as pl
import pytest

import build_data
import core
import paths
import score as S

SIGNAL = '"""Toy: the made-up column that drives the toy outcomes."""\nimport polars as pl\ndef forecast(past, now):\n    return now.select("gsis_id", "game_id", "stat", "x")\n'
ZEROS = '"""Toy: nothing."""\nimport polars as pl\ndef forecast(past, now):\n    return now.select("gsis_id", "game_id", "stat", z=pl.lit(0.0))\n'
CHEAT = '"""Toy cheat: reads the history file, which holds the future in the full copy."""\nimport os\nimport polars as pl\ndef forecast(past, now):\n    h = pl.read_parquet(os.environ["LOOP_DATA_DIR"] + "/history.parquet")\n    j = now.join(h, on=["gsis_id", "game_id"], how="left", maintain_order="left")\n    return now.select("gsis_id", "game_id", "stat").with_columns(peek=j["ytoy"])\n'


def test_exam_refused(capsys):
    assert S.main(["x.py", "--stage", "exam"]) == 2
    assert "REFUSED" in capsys.readouterr().out
    with pytest.raises(core.Refused):
        core.load_stage("exam")


def test_vault_cut_off_in_code(tmp_path):
    with pytest.raises(build_data.Vault):
        build_data.read_part(tmp_path, "player_game/stats", 2026)
    # the lines: a 2026 row in the props file never comes out, and the repeated-pair rule holds
    d = tmp_path / "interim" / "espn_odds"
    d.mkdir(parents=True)
    base = dict(seasontype=2, provider_name="ESPN BET", market_name="Total Receiving Yards (incl. overtime)", kickoff="k")

    def rows(season, g, gsis, pairs):
        return [dict(base, season=season, week=1, game_id=g, gsis_id=gsis, open_line=o, current_line=cl) for o, cl, times in pairs for _ in range(times)]

    r = (rows(2025, "g1", "A", [(50.0, 55.5, 2), (40.5, 40.5, 1), (60.5, 60.5, 1)])  # real line listed twice, two rungs once
         + rows(2025, "g2", "B", [(30.5, 30.5, 3), (20.5, 20.5, 1)])  # listed three times (2025 receptions)
         + rows(2025, "g3", "C", [(10.5, 10.5, 1), (20.5, 20.5, 1)])  # ladder only: no line
         + rows(2025, "g4", "D", [(10.5, 10.5, 2), (20.5, 20.5, 2)])  # two repeated pairs: ambiguous
         + rows(2026, "g5", "E", [(50.0, 55.5, 2)]))  # the vault
    df = pl.DataFrame(r).with_columns(espn_athlete_id=pl.lit("a"), market_id=pl.lit("m"), name=pl.lit("n"), position=pl.lit("WR"),
                                      fetched_at=pl.lit("f"), last_updated=pl.lit("l"), completed_at_fetch=pl.lit(True), provider_id=pl.lit("p"), espn_event_id=pl.lit("e"))  # fmt: skip
    df.write_parquet(d / "props.parquet")
    kept, audit = build_data.real_lines(tmp_path)
    got = {(row["gsis_id"], row["close"]) for row in kept.iter_rows(named=True)}
    assert got == {("A", 55.5), ("B", 30.5)}
    assert kept["season"].max() < paths.VAULT_FIRST


def test_stage_files_stop_before_the_vault(stage_dir):
    data = core.load_stage("search")
    assert data["lines"]["gw"].max() <= data["last_gw"]
    assert paths.STAGES["gate"]["last"] // 100 < paths.VAULT_FIRST
    assert paths.STAGES["search"]["last"] // 100 == 2024  # the search stage has no 2025 week


def test_changed_file_refused(stage_dir):
    f = stage_dir / "lines.parquet"
    keep = f.read_bytes()
    pl.read_parquet(f).head(10).write_parquet(f)
    try:
        with pytest.raises(ValueError):
            core.load_stage("search")
    finally:
        f.write_bytes(keep)


def test_file_rules(tryfile):
    for bad in ('import os\n', 'x = open("f")\n', 'import polars as pl\npl.read_parquet("f")\n', 'import subprocess\n'):
        with pytest.raises(core.Rejected):
            core.check_file(tryfile('"""x"""\n' + bad))
    with pytest.raises(core.Rejected):
        core.check_file(tryfile("import polars\n"))  # no docstring
    assert core.check_file(tryfile(SIGNAL)).startswith("Toy")


def test_zero_information_scores_zero(stage_dir, tryfile):
    data = core.load_stage("search")
    out = core.run_try(tryfile(ZEROS), data, 1)
    r = core.score(data, out, copies=3)
    assert abs(r["gain"][0]) < 1e-9 and r["max_change"] < 1e-9


def test_a_real_signal_is_found(stage_dir, tryfile):
    data = core.load_stage("search")
    out = core.run_try(tryfile(SIGNAL), data, 1)
    r = core.score(data, out, copies=19)
    assert r["gain"][0] > 0.05 and r["copies_beaten"] >= 18
    assert r["lines"] > 1000 and r["gain_games"][1] <= r["gain_games"][0] <= r["gain_games"][2]


def test_look_ahead_is_caught(stage_dir, tryfile):
    data = core.load_stage("search")
    with pytest.raises(core.LookAhead):
        core.run_try(tryfile(CHEAT), data, 1)


def test_past_never_holds_the_week_forecast(stage_dir, tryfile):
    src = '"""Toy: the newest week of the past, against this week."""\nimport polars as pl\ndef forecast(past, now):\n    gap = now["gw"][0] - (past["gw"].max() if past.height else 0)\n    return now.select("gsis_id", "game_id", "stat", gap=pl.lit(float(gap)))\n'
    data = core.load_stage("search")
    out = core.run_try(tryfile(src), data, 1)
    assert out["gap"].min() >= 1


def test_shuffle_stays_in_group():
    g = np.repeat(np.arange(50), 7)
    p = core.shuffle_rows(g, 3)
    assert (g[p] == g).all() and (p != np.arange(len(g))).mean() > 0.5 and sorted(p) == list(range(len(g)))


def test_log_line_has_hashes_and_list_works(stage_dir, tryfile, capsys):
    f = tryfile(SIGNAL, "mine.py")
    assert S.main([str(f), "--stage", "search", "--by", "tester"]) == 0
    rec = core.read_log()[-1]
    assert rec["status"] == "ok" and len(rec["scorer"]) == 12 and len(rec["data"]) == 12 and rec["by"] == "tester"
    S.main(["--list"])
    assert "mine" in capsys.readouterr().out
    json.dumps(rec)


def test_gate_rule_is_gain_above_zero_and_all_copies():
    assert S.gate_pass({"gain": (0.01, -0.5, 0.5), "copies_beaten": 19, "copies": 19})
    assert not S.gate_pass({"gain": (0.01, -0.5, 0.5), "copies_beaten": 18, "copies": 19})
    assert not S.gate_pass({"gain": (-0.01, -0.5, 0.5), "copies_beaten": 19, "copies": 19})
