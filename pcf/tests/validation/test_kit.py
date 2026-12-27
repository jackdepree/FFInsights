"""The autopilot's test kit on made-up data: what it refuses, when it stops, and what it logs."""

import json
import subprocess
from datetime import UTC, datetime, timedelta

import numpy as np
import polars as pl
import pytest
import yaml

from pcf.validation import audit, kit, on_off, see

SEASONS, WEEKS, TEAMS = range(2019, 2023), range(1, 13), 30
TABLE = "outputs/t/0123456789abcdef/table.parquet"
SOURCE = "outputs/s/fedcba9876543210/history.parquet"


@pytest.fixture
def world(tmp_path):
    """A target driven by `base` and, for real, by the source's `x`; `junk` is noise."""
    rng = np.random.default_rng(3)
    rows = [(s, w, t) for s in SEASONS for w in WEEKS for t in range(TEAMS)]
    n = len(rows)
    kickoff = [datetime(s, 9, 1, 17, tzinfo=UTC) + timedelta(weeks=w - 1) for s, w, _ in rows]
    base, x = rng.standard_normal(n), rng.standard_normal(n)
    y = base + 0.4 * x + rng.standard_normal(n)
    table = pl.DataFrame(
        {
            "season": [r[0] for r in rows],
            "week": [r[1] for r in rows],
            "team": [f"T{r[2]}" for r in rows],
            "base": base,
            "junk": rng.standard_normal(n),
            "y": y,
            "kickoff": kickoff,
            "as_of": [k - timedelta(hours=1) for k in kickoff],
        }
    )
    source = table.select("season", "week", "team", "as_of", value=pl.Series(x))
    for rel, frame in ((TABLE, table), (SOURCE, source)):
        (tmp_path / rel).parent.mkdir(parents=True)
        frame.write_parquet(tmp_path / rel)
    return tmp_path


def card(**over):
    out = {
        "id": "T1",
        "question": "does x help?",
        "kind": "columns",
        "target": {"table": TABLE, "key": ["season", "week", "team"], "y": "y"},
        "baseline": ["base"],
        "add": [
            {
                "name": "x",
                "source": SOURCE,
                "column": "value",
                "as_of": "as_of",
                "on": {"season": "season", "week": "week", "team": "team"},
                "missing": 0,
            }
        ],
        "seasons": {"train_from": 2019, "test": [2020, 2021], "exam": [2022]},
        "unit": "team",
        "effect": 0.03,
    }
    out.update(over)
    if "odds" not in over:  # the rule: effect is the size of odds.middle
        size = out["effect"]
        out["odds"] = {"claude": 0.5, "middle": size, "range": [-size, 3 * size]}
    return out


def go(world, spec, **kw):
    path = world / f"{spec.get('id', 'card')}.yaml"
    path.write_text(yaml.safe_dump(spec), encoding="utf-8")
    kw.setdefault("plants", 8)
    return kit.run(path, world / "log.jsonl", world / "reports", root=world, **kw)


@pytest.mark.parametrize(
    "over, why",
    [
        ({"odds": {}}, "no odds"),
        ({"seasons": {"train_from": 2019, "test": [2024, 2025]}}, "stay closed"),
        ({"seasons": {"train_from": 2019, "test": [2021], "exam": [2020]}}, "exam seasons"),
        ({"kind": "cause"}, "can't run"),
    ],
)
def test_refuses_the_card(world, over, why):
    row = go(world, card(**over))
    assert row["verdict"] == "refused" and why in row["why"]
    assert "gain" not in row


def test_stamp_after_kickoff_is_refused_and_at_kickoff_is_not(world):
    src = pl.read_parquet(world / SOURCE)
    src.with_columns(as_of=pl.col("as_of") + pl.duration(hours=1)).write_parquet(world / SOURCE)
    assert go(world, card())["verdict"] == "pass"
    src.with_columns(as_of=pl.col("as_of") + pl.duration(hours=2)).write_parquet(world / SOURCE)
    row = go(world, card())
    assert row["verdict"] == "refused" and "after kickoff" in row["why"]


def test_unversioned_and_repeated_keys_are_refused(world):
    bad = card()
    bad["add"][0]["source"] = "outputs/s/history.parquet"
    assert "version folder" in go(world, bad)["why"]
    src = pl.read_parquet(world / SOURCE)
    pl.concat([src, src.head(1)]).write_parquet(world / SOURCE)
    assert "two rows" in go(world, card())["why"]


def test_a_season_with_no_values_is_refused(world):
    src = pl.read_parquet(world / SOURCE)
    src.filter(pl.col("season") > 2019).write_parquet(world / SOURCE)
    row = go(world, card())
    assert row["verdict"] == "refused" and "2019" in row["why"]


def test_a_real_column_passes_and_noise_does_not(world):
    row = go(world, card())
    assert row["verdict"] == "pass" and row["beaten"] == 19 and row["power"] >= kit.SEEN
    assert set(row["by_season"]) == {"2020", "2021"}  # the exam season stayed out
    assert "It helps" in (world / "reports" / "T1.md").read_text(encoding="utf-8")
    noise = go(world, card(id="T2", add=[{"name": "junk"}]))
    assert noise["verdict"] == "fail" and noise["lo"] <= 0


def test_stops_before_the_real_answer_when_it_cannot_see(world):
    row = go(world, card(effect=0.0005))
    assert row["verdict"] == "cannot_see" and row["power"] < kit.SEEN
    assert "gain" not in row and "by_season" not in row


def test_exam_needs_a_pass_and_is_read_once(world):
    assert "after this exact card passed" in go(world, card(), exam=True)["why"]
    assert go(world, card())["verdict"] == "pass"
    edited = card(effect=0.04)
    assert "after this exact card passed" in go(world, edited, exam=True)["why"]
    first = go(world, card(), exam=True)
    assert first["verdict"] == "pass" and set(first["by_season"]) == {"2022"}
    assert "already read" in go(world, card(), exam=True)["why"]


def test_every_try_is_logged(world):
    go(world, card(odds={}))
    go(world, card(id="T2", add=[{"name": "junk"}], effect=0.0005))
    go(world, card())
    log = [json.loads(x) for x in (world / "log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["verdict"] for r in log] == ["refused", "cannot_see", "pass"]


def test_one_fit_per_group(world):
    d = pl.read_parquet(world / TABLE).with_columns(
        pos=pl.when(pl.col("team") < "T2").then(pl.lit("a")).otherwise(pl.lit("b")),
        _unit=pl.col("team"),
    )
    out = kit.walk(d, ["base"], [2020], "y", {"by": "pos", "side_dummy": False})
    assert out["team"].equals(d["team"])  # row order kept
    one = kit.walk(
        d.filter(pl.col("pos") == "a"), ["base"], [2020], "y", {"by": None, "side_dummy": False}
    )
    assert np.allclose(
        out.filter(pl.col("pos") == "a")["pred"].drop_nulls(), one["pred"].drop_nulls()
    )


def test_effect_must_be_the_middle_of_the_odds(world):
    bad = card(odds={"claude": 0.5, "middle": 0.02, "range": [0.0, 0.1]})
    assert "is not the size of odds.middle" in go(world, bad)["why"]


def test_a_card_that_could_not_see_is_closed_under_any_id(world):
    assert go(world, card(effect=0.0005))["verdict"] == "cannot_see"
    again = go(world, card(id="T9", effect=0.03))
    assert again["verdict"] == "refused" and "closed" in again["why"]
    other = go(world, card(id="T10", add=[{"name": "junk"}]))
    assert other["verdict"] != "refused"


def test_a_card_that_ran_before_the_rule_may_run_again(world):
    old = card(odds={"claude": 0.5, "middle": 0.02, "range": [0.0, 0.1]})
    log = world / "log.jsonl"
    line = {
        "id": "T1",
        "hash": kit.card_hash(yaml.safe_load(yaml.safe_dump(old))),
        "verdict": "pass",
    }
    log.write_text(json.dumps(line) + "\n", encoding="utf-8")
    assert go(world, old)["verdict"] == "pass"


# ---- on/off cards

PLAYS = "outputs/p/0123456789abcdef/table.parquet"
MEN = "outputs/m/fedcba9876543210/table.parquet"


@pytest.fixture
def field(tmp_path):
    """Ten defenses of six men, each sitting a fifth of plays; pressure drops when men 0-19 sit."""
    rng = np.random.default_rng(5)
    teams, per, plays, games = 10, 6, 40, 30
    rows = []
    for g in range(games):
        for t in range(teams):
            off = rng.random((plays, per)) < 0.2
            drop = 0.15 * (off & (np.arange(t * per, (t + 1) * per) < 20)).sum(1)
            press = (rng.random(plays) < 0.35 - drop).astype(float)
            for i in range(plays):
                on = ";".join(f"m{t * per + j}" for j in range(per) if not off[i, j])
                rows.append((2020, f"g{g}-{t}", i, f"T{t}", on, press[i]))
    cols = ["season", "game_id", "play_id", "defteam", "defense_players", "press"]
    table = pl.DataFrame(rows, schema=cols, orient="row").with_columns(
        dropback=pl.lit(1.0),
        rush=pl.lit(0.0),
        p11=pl.lit(0.0),
        p12=pl.lit(0.0),
        p2=pl.lit(0.0),
        p10=pl.lit(0.0),
    )
    ids = np.arange(teams * per)
    men = pl.DataFrame(
        {"season": 2020, "from_season": 2019, "gsis_id": [f"m{i}" for i in ids], "group": "edge",
         "prod": (ids < 20).astype(float), "junk": rng.random(len(ids))}
    )  # fmt: skip
    for rel, frame in ((PLAYS, table), (MEN, men)):
        (tmp_path / rel).parent.mkdir(parents=True)
        frame.write_parquet(tmp_path / rel)
    return tmp_path


def onoff(**over):
    out = {
        "id": "O1", "question": "does pressure drop?", "kind": "on_off", "plays": PLAYS, "men": MEN,
        "side": "d", "groups": ["edge"], "label": {"column": "prod", "top": 20}, "outcome": "press",
        "filter": "pass", "hold": ["offense"], "seasons": {"test": [2020]}, "effect": 0.1,
        "odds": {"claude": 0.5, "middle": -0.1, "range": [-0.2, 0.0]},
    }  # fmt: skip
    out.update(over)
    return out


def test_onoff_finds_the_planted_men_and_not_random_ones(field):
    row = go(field, onoff())
    assert row["verdict"] == "pass" and row["gain"] < -0.05 and row["beaten"] == 19
    assert row["power"] >= kit.SEEN and row["by_season"].keys() == {"2020"}
    wrong_way = go(field, onoff(id="O2", odds={"claude": 0.5, "middle": 0.1, "range": [0.0, 0.2]}))
    assert wrong_way["verdict"] == "fail"
    noise = go(field, onoff(id="O3", label={"column": "junk", "top": 20}))
    assert noise["verdict"] == "fail"


def test_near_copies_of_a_stopped_onoff_card_are_closed(field):
    assert (
        go(
            field, onoff(effect=0.001, odds={"claude": 0.5, "middle": -0.001, "range": [-0.2, 0.1]})
        )["verdict"]
        == "cannot_see"
    )
    again = go(field, onoff(id="O9", label={"column": "prod", "top": 10}, seasons={"test": [2020]}))
    assert again["verdict"] == "refused" and "closed" in again["why"]
    assert go(field, onoff(id="O10", label={"column": "junk", "top": 20}))["verdict"] != "refused"


def test_random_labels_centre_on_zero_when_groups_differ(field):
    """Group b has the bigger gap: comparing within group must not read that as the label."""
    men = pl.read_parquet(field / MEN)
    ids = np.arange(men.height)
    men.with_columns(group=pl.Series(np.where(ids % 2 == 0, "edge", "interior"))).write_parquet(
        field / MEN
    )
    plays = pl.read_parquet(field / PLAYS)
    odd = [f"m{i}" for i in ids if i % 2]
    rng = np.random.default_rng(1)
    out = plays["defense_players"].str.split(";").to_list()
    extra = np.array(
        [
            sum(
                f"m{6 * int(t[1:]) + j}" in odd and f"m{6 * int(t[1:]) + j}" not in set(x)
                for j in range(6)
            )
            for t, x in zip(plays["defteam"], out, strict=True)
        ]
    )
    plays.with_columns(
        press=pl.Series(
            (plays["press"].to_numpy() + 0.3 * extra + 0 * rng.random(len(extra))).astype(float)
        )
    ).write_parquet(field / PLAYS)
    card = kit.check_card(onoff(groups=["edge", "interior"], label={"column": "junk", "top": 8}))
    d = on_off.build(card, field, [2020], kit.need)
    got = np.array([on_off.fit(d, on_off.draw(d, i))["gain"] for i in range(200)])
    assert abs(got.mean()) < got.std() / 4


def test_onoff_refuses_a_label_from_the_same_season(field):
    men = pl.read_parquet(field / MEN)
    men.with_columns(from_season=pl.lit(2020)).write_parquet(field / MEN)
    row = go(field, onoff())
    assert row["verdict"] == "refused" and "earlier seasons" in row["why"]


@pytest.fixture
def careers(tmp_path):
    """Player-seasons whose next value follows today's value and, for real, `x`."""
    rng = np.random.default_rng(5)
    rows = [(s, p) for s in SEASONS for p in range(300)]
    n = len(rows)
    value, x = rng.standard_normal(n), rng.standard_normal(n)
    table = pl.DataFrame(
        {
            "season": [r[0] for r in rows],
            "gsis_id": [f"P{r[1]}" for r in rows],
            "position": ["a" if r[1] % 2 else "b" for r in rows],
            "value": value,
            "x": x,
            "next_value": value + 0.4 * x + rng.standard_normal(n),
            "chances": [10 if r[1] < 20 else 200 for r in rows],
            "moved": [int(r[1] % 5 == 0) for r in rows],
            "as_of": [datetime(r[0] + 1, 1, 8, tzinfo=UTC) for r in rows],
            "kickoff": [datetime(r[0] + 1, 9, 8, tzinfo=UTC) for r in rows],
        }
    )
    (tmp_path / TABLE).parent.mkdir(parents=True)
    table.write_parquet(tmp_path / TABLE)
    return tmp_path


def next_card(**over):
    out = {
        "kind": "next_season",
        "target": {"table": TABLE, "key": ["season", "gsis_id"], "y": "next_value"},
        "baseline": ["value"],
        "add": ["x"],
        "min_chances": {"chances": 100},
        "position": "position",
        "movers": "moved",
        **over,
    }
    return card(**{k: v for k, v in out.items() if k != "unit"}) | {"unit": "gsis_id"}


def test_next_season_passes_a_real_column_and_reports_movers(careers):
    row = go(careers, next_card())
    assert row["verdict"] == "pass"
    assert row["rows"] == 280 * 3  # 2019-2021 (2022 is the exam); the 20 under the minimum left out
    assert row["movers"]["rows"] + row["stayers"]["rows"] == 280 * 2


def test_next_season_shuffles_within_season_and_position(careers):
    out = kit.check_card(next_card())
    assert out["shuffle_within"] == ["season", "position"]
    assert out["unit"] == "gsis_id"


def test_next_season_never_reads_a_closed_season(careers):
    row = go(careers, next_card(seasons={"train_from": 2019, "test": [kit.MAX_SEASON], "exam": []}))
    assert row["verdict"] == "refused" and "stays closed" in row["why"]


def test_next_season_needs_a_minimum(careers):
    spec = next_card()
    del spec["min_chances"]
    assert go(careers, spec)["verdict"] == "refused"


# ---- two saved forecasts, and the audit log


def _forecast_table(world, gain_true=True):
    """`ref` misses a real signal that `new` carries; `copy_*` carry a random one."""
    rng = np.random.default_rng(5)
    t = pl.read_parquet(world / TABLE)
    n = t.height
    x = rng.standard_normal(n)
    y = t["base"].to_numpy() + (0.4 * x if gain_true else 0) + rng.standard_normal(n)
    t = t.with_columns(
        y=pl.Series(y),
        ref=pl.col("base"),
        new=pl.col("base") + pl.Series(0.4 * x),
        **{
            f"copy_{i:02d}": pl.col("base") + pl.Series(0.4 * rng.standard_normal(n))
            for i in range(19)
        },
    )
    rel = "outputs/f/abcdef0123456789/table.parquet"
    (world / rel).parent.mkdir(parents=True, exist_ok=True)
    t.write_parquet(world / rel)
    return rel


def forecast_card(rel, **over):
    out = {
        "id": "F1",
        "question": "is new better than ref?",
        "kind": "forecasts",
        "target": {"table": rel, "key": ["season", "week", "team"], "y": "y"},
        "ref": "ref",
        "new": "new",
        "copies": "copy_",
        "unit": ["season", "week"],
        "seasons": {"test": [2020, 2021, 2022], "context": [2019]},
        "effect": 0.05,
        "odds": {"claude": 0.5, "middle": 0.05, "range": [-0.05, 0.15]},
    }
    out.update(over)
    return out


def test_forecasts_gain_rule(world):
    rel = _forecast_table(world)
    row = go(world, forecast_card(rel))
    assert row["verdict"] == "pass" and row["beaten"] == 19
    assert set(row["season_ranges"]) == {"2019", "2020", "2021", "2022"}
    assert set(row["by_season"]) == {"2020", "2021", "2022"}  # context never decides
    assert row["v"] == 2 and row["inputs"][0]["sha"] and row["stage"] == "score"
    assert row["tokens"] is None and row["code"]["kit_version"] == "2"


def test_forecasts_no_worse_rule(world):
    rel = _forecast_table(world, gain_true=False)  # `new` only adds noise: it is worse
    rule = dict(rule="no_worse", margin=0.005, effect=0.01, copies=None)
    worse = forecast_card(rel, id="F2", **rule)
    row = go(world, worse)
    assert row["verdict"] == "cannot_see" or row["verdict"] == "fail"
    same = forecast_card(rel, id="F3", new="ref2", **rule)
    t = pl.read_parquet(world / rel).with_columns(ref2=pl.col("ref") + 0.001)
    t.write_parquet(world / rel)
    row = go(world, same)
    assert row["verdict"] == "pass" and row["see"]["tie_called_tie"] >= kit.SEEN


def test_audit_catches_a_card_changed_after_its_commit(world):
    def git(*args):
        subprocess.run(["git", "-C", str(world), *args], check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "t@example.test")
    git("config", "user.name", "t")
    cards = world / "cards"
    cards.mkdir()
    path = cards / "T1.yaml"
    path.write_text(yaml.safe_dump(card()), encoding="utf-8")
    log = world / "log.jsonl"
    row = kit.run(path, log, root=world, plants=8, require_commit=True)
    assert row["verdict"] == "refused" and "not committed" in row["why"]
    git("add", "cards/T1.yaml")
    git("commit", "-qm", "card")
    row = kit.run(path, log, root=world, plants=8, require_commit=True, why="now committed")
    assert row["verdict"] == "pass" and row["card_commit"]["clean"]
    home_flags = audit.check(audit.read_log(log), [], world)
    assert not any("changed after" in why for _, why in home_flags)
    path.write_text(yaml.safe_dump(card(effect=0.05)), encoding="utf-8")
    flags = audit.check(audit.read_log(log), [], world)
    assert any("card changed after it ran" in why for _, why in flags)
    assert any("no rebuild" in why for _, why in flags)
    git("commit", "-qam", "edited after the answer")
    flags = audit.check(audit.read_log(log), [], world)
    assert any("card changed after it ran" in why for _, why in flags)


def test_reruns_tries_events_and_old_lines(world):
    log = world / "log.jsonl"
    log.write_text(
        json.dumps(
            {
                "time": "2026-12-26T00:00:00+00:00",
                "id": "OLD",
                "hash": "x",
                "verdict": "fail",
                "gate": True,
                "seconds": 1.0,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    go(world, card())
    row = go(world, card())
    assert row["tries_before"]["in_log"] == 1
    audit.event(log, "step_in", id="T1", kind="judgment", why="picked the rule")
    audit.main(
        ["followup", "--log", str(log), "--id", "T1", "--kind", "rebuild", "--result", "matched"]
    )
    audit.main(["report", "--log", str(log), "--out", str(world / "AUDIT.md")])
    text = (world / "AUDIT.md").read_text(encoding="utf-8")
    assert "rerun with no reason given" in text and "picked the rule" in text
    assert "`code` on 1" in text and "rebuild: matched" in text
    assert not any(
        "no rebuild" in why
        for _, why in audit.check(
            audit.read_log(log), audit.read_log(world / "events.jsonl"), world
        )
    )


def test_see_reads_no_answer_and_logs_itself(world):
    log = world / "log.jsonl"
    r = see.can_see(TABLE, "y", ["base"], [2020, 2021], 0.05, 2019, world, log, plants=8)
    assert r["power"] >= kit.SEEN and "gain" not in r
    assert audit.read_log(world / "events.jsonl")[0]["type"] == "see"
    assert not log.is_file()
