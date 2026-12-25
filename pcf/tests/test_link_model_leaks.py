"""The link grid (projects/maps/chains/link_model): no column built from a sealed link reaches a
model, and the link arithmetic is what METHOD.md says. Uses made-up numbers and the committed
files; never opens a sealed value."""
from __future__ import annotations

import inspect
import sys
from pathlib import Path

import numpy as np
import polars as pl
import pytest

LINK = Path(__file__).resolve().parents[1] / "projects" / "maps" / "chains" / "link_model"
sys.path.insert(0, str(LINK))

import link_core as core  # noqa: E402
import link_spec  # noqa: E402

INPUT_COLUMNS = ["position", "a", "b", "part", "ceo", "family_a", "family_b", "excluded",
                 "within_a", "next_a", "within_b", "next_b", "r_ab", "n"]
MODEL_FILES = ["link_models.py", "link_tune.py", "link_freeze.py"]


def fake(seasons: int = 4, players: int = 80, stats: int = 3, seed: int = 0):
    rng = np.random.default_rng(seed)

    def table():
        x = rng.standard_normal((players, stats))
        x[rng.random((players, stats)) < 0.2] = np.nan
        return x

    return ([table() for _ in range(seasons)] for _ in range(3))


def brute(xs, zs, ys, i: int, j: int) -> float:
    """The partial correlation by regression: residuals on season dummies and B this season."""
    x, z, y, s = [], [], [], []
    for k, (a, b, nxt) in enumerate(zip(xs, zs, ys)):
        ok = np.isfinite(a[:, i]) & np.isfinite(b[:, j]) & np.isfinite(nxt[:, j])
        x += list(a[ok, i])
        z += list(b[ok, j])
        y += list(nxt[ok, j])
        s += [k] * int(ok.sum())
    design = np.column_stack([np.eye(len(xs))[s], z])
    resid = lambda v: v - design @ np.linalg.lstsq(design, np.array(v), rcond=None)[0]
    return float(np.corrcoef(resid(x), resid(y))[0, 1])


def test_link_matches_regression():
    xs, zs, ys = fake()
    got = core.link(xs, zs, ys)["r"]
    for i in range(3):
        for j in range(3):
            assert got[i, j] == pytest.approx(brute(xs, zs, ys, i, j), abs=1e-10)


def test_inputs_never_receive_next_season_values():
    """The same-season moments take only who has a next value, and agree with the link's own."""
    assert list(inspect.signature(core.same_season).parameters) == ["xs", "zs", "has_next"]
    xs, zs, ys = fake()
    has = [np.isfinite(y).astype(float) for y in ys]
    m = core.same_season(xs, zs, has)
    r_ab = m["cxz"] / np.sqrt(m["cxx"] * m["czz"])
    other = [np.where(np.isfinite(y), 1e6 * np.nan_to_num(y)[::-1], np.nan) for y in ys]
    np.testing.assert_allclose(r_ab, core.link(xs, zs, ys)["r_ab"])
    np.testing.assert_allclose(r_ab, core.link(xs, zs, other)["r_ab"])
    np.testing.assert_array_equal(m["n"], core.link(xs, zs, ys)["n"])
    source = (LINK / "link_inputs.py").read_text(encoding="utf-8")
    assert "core.link(" not in source and "bootstrap_se" not in source


def test_split_keeps_both_ends():
    links = link_spec.read(LINK / "links_planned.csv")
    fams = {f["family"]: f["part"] for f in link_spec.read(LINK / "families.csv")}
    for x in links:
        if x["ceo"] == "claim":
            assert x["part"] == "ceo"
        else:
            assert x["part"] == link_spec.part_of(fams[x["family_a"]], fams[x["family_b"]])


def test_overlap_marks():
    ss = {s["stat"]: s for s in link_spec.stats()}
    mark = lambda a, b: link_spec.overlaps(ss[a], ss[b])
    assert mark("tackles per snap", "sacks per snap (defender)")
    assert mark("target share", "catch rate")
    assert not mark("separation", "catch rate")
    assert not mark("offensive snap share", "catch rate")
    assert link_spec.near_copy("DL", "pressures per snap (defender)", "sacks per snap (defender)")


def test_inputs_hold_only_allowed_columns():
    assert pl.read_csv(LINK / "inputs.csv", n_rows=5).columns == INPUT_COLUMNS


def test_open_file_holds_only_train_and_tune():
    path = LINK / "links_open.csv"
    if not path.exists():
        pytest.skip("links not measured yet")
    opened = pl.read_csv(path)
    assert set(opened["part"]) <= {"train", "tune"}
    keys = ["position", "a", "b"]
    planned = pl.read_csv(LINK / "links_planned.csv")
    allowed = planned.filter(pl.col("part").is_in(["train", "tune"]) & pl.col("ceo").is_null())
    assert opened.join(allowed, on=keys, how="anti").height == 0
    assert opened.select(keys).is_unique().all()


@pytest.mark.parametrize("name", MODEL_FILES)
def test_model_code_cannot_name_a_sealed_file(name):
    path = LINK / name
    if not path.exists():
        pytest.skip("not written yet")
    source = path.read_text(encoding="utf-8").lower()
    for word in ("sealed", "_values", "check_values", "link_measure", "players.parquet",
                 "load_players"):
        assert word not in source, word
