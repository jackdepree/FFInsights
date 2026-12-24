"""player-opportunity's round three: the carry and position-mix pies."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from pcf.composites.player_opportunity import frame as F
from pcf.composites.player_opportunity import pies as P
from pcf.validation import live as live_run
from pcf.validation.adapters import player_opportunity as A

c = pl.col
ROSTER = ["RB", "RB", "WR", "WR", "WR", "TE"]


def _frame(
    seasons=range(2016, 2021), weeks: int = 6, teams: int = 4, seed: int = 0
) -> pl.DataFrame:
    """The build's rows, small: every team's six backs and receivers in every week, with states."""
    rng = np.random.default_rng(seed)
    rows = []
    for s in seasons:
        for w in range(1, weeks + 1):
            for t in range(teams):
                volume_t, volume_c = rng.uniform(25, 40), rng.uniform(18, 32)
                for i, pos in enumerate(ROSTER):
                    snap = float(rng.uniform(0.2, 1.0))
                    t_sh = float(rng.uniform(0.05, 0.3))
                    c_sh = float(rng.uniform(0.2, 0.7)) if pos == "RB" else 0.0
                    rows.append(
                        {
                            "gsis_id": f"p{t}_{i}", "game_id": f"{s}_{w}_{t}", "season": s,
                            "gw": (s - 2016) * weeks + w, "team": f"T{t}", "pos": pos,
                            "played": bool(rng.random() > 0.1),
                            "targets": int(rng.poisson(t_sh * volume_t)),
                            "carries": int(rng.poisson(c_sh * volume_c)),
                            "t_sh": t_sh, "c_sh": c_sh, "snap_share": snap,
                            "snap_hat": snap, "snap_r8": snap, "t_sh_r8": t_sh, "c_sh_r8": c_sh,
                            "p_snap": float(rng.uniform(0.6, 1.0)), "p_si": 0.8, "p_active": 0.9,
                            "nohist": 0.0, "years_exp": 2,
                            "team_targets_sat": volume_t, "team_carries_sat": volume_c,
                        }
                    )  # fmt: skip
    d = pl.DataFrame(rows).with_columns(opps=c("targets") + c("carries"))
    return d.with_columns(
        c(share).alias(f"{share}_w{a:g}")
        for a in F.ALPHAS
        for share in ("t_sh", "c_sh", "snap_share")
    )


def _with_pies(d):
    return P.with_columns(d, d, sorted(s for s in d["season"].unique() if s >= P.TRAIN_FROM))


def test_the_pies_add_up_to_the_teams_volume():
    d, base, _ = _with_pies(_frame())
    j = d.filter(c("season") >= 2018).join(
        base.select("gsis_id", "game_id", "carries_pred"), on=["gsis_id", "game_id"]
    )
    by_game = j.group_by("game_id", "team").agg(
        ours=(c("carries_pred") * c("p_snap")).sum(),
        t_pos=c("t_pos").sum(),
        c_pie=(c("c_pie") * c("p_snap")).sum(),
        t_pie=(c("t_pie") * c("p_snap")).sum(),
        ft=c("team_targets_sat").first(),
        fc=c("team_carries_sat").first(),
    )
    assert np.allclose(by_game["t_pos"], by_game["ft"])
    full = by_game.filter(c("ours") > 1)
    assert full.height > 0
    assert np.allclose(full["c_pie"], full["fc"])


def test_the_position_mix_reads_only_the_weeks_before():
    d = _frame()
    before = P.position_mix(d, [20])
    after = d.with_columns(targets=pl.when(c("gw") >= 20).then(99).otherwise(c("targets")))
    assert P.position_mix(after, [20]).sort("team", "pos").equals(before.sort("team", "pos"))
    share = before.group_by("team").agg(c("mix").sum())
    assert np.allclose(share["mix"], 1.0)


def test_room_rank_marks_one_player_a_place():
    d, _, _ = _with_pies(_frame())
    j = d.filter(c("season") >= 2017)
    tops = j.group_by("game_id", "team", "pos").agg(n=(c("t_top") > 0).sum())
    assert tops["n"].to_list() == [1] * tops.height
    assert j.filter((c("pos") != "RB") & ((c("c_top") > 0) | (c("c_sec") > 0))).height == 0


def test_no_training_season_has_an_empty_input(monkeypatch):
    d, _, picks = _with_pies(_frame())
    seen = []
    check = P.check_inputs

    def spy(train, feats):
        seen.append((sorted(train["season"].unique()), list(feats)))
        check(train, feats)

    monkeypatch.setattr(P, "check_inputs", spy)
    P.walk(d, picks, P.beside(P.SHIPPED, P.RANK), [2017, 2018, 2019, 2020])
    assert min(s[0] for s, _ in seen) == 2017  # never 2016, where the columns don't exist
    assert any("t_pos" in feats for _, feats in seen)
    for x in ("t_pos", "c_pie", "t_top"):
        assert d.filter(c("season") >= 2017)[x].null_count() == 0
        assert d.filter(c("season") == 2016)[x].null_count() > 0


def test_an_empty_input_is_refused():
    train = pl.DataFrame({"season": [2016, 2017], "c_pie": [None, 3.0]})
    with pytest.raises(ValueError, match="2016"):
        P.check_inputs(train, ["c_pie"])


def test_a_seasons_forecast_doesnt_read_it_or_later():
    full = _frame()
    d, _, picks = _with_pies(full)
    out = P.walk(d, picks, P.SHIPPED, [2019])
    changed = d.with_columns(
        targets=pl.when(c("season") >= 2019).then(50).otherwise(c("targets")),
        carries=pl.when(c("season") >= 2019).then(50).otherwise(c("carries")),
    )
    again = P.walk(changed, picks, P.SHIPPED, [2019])
    key = ["gsis_id", "game_id"]
    assert np.allclose(out.sort(key)["opps_pred"], again.sort(key)["opps_pred"])


def test_next_rows_give_every_row_a_range():
    d, _, picks = _with_pies(_frame())
    seasons = [2017, 2018, 2019, 2020]
    preds = P.walk(d, picks, P.SHIPPED, seasons)
    who = pl.DataFrame({"gsis_id": d["gsis_id"].unique(), "draft_number": 10.0})
    due = d.filter((c("season") == 2020) & (c("gw") == 30)).select("game_id").unique()
    out = P.next_rows(d, preds, who, [2020], due=due)
    for y in ("targets", "carries", "opps"):
        assert out[y].height == due.height * len(ROSTER)
        assert out[y].filter(c("q10") > c("q90")).height == 0


def test_the_live_adapter_and_the_saved_history_make_the_same_rows(monkeypatch):
    d = _frame()
    who = pl.DataFrame({"gsis_id": d["gsis_id"].unique(), "draft_number": 10.0})
    monkeypatch.setattr(A.B, "WALK", [2017, 2018, 2019])
    monkeypatch.setattr(A.N, "draft_numbers", lambda seasons, at=None: who)
    history = P.next_forecast(d, d, who, [2017, 2018, 2019, 2020], [2020])
    due = d.filter((c("season") == 2020) & (c("gw") == 27)).select("game_id").unique()
    # at the run's moment: nothing after the games due, and theirs not played
    known = d.filter(c("gw") <= 27).with_columns(
        pl.when(c("gw") == 27).then(0).otherwise(c(x)).alias(x)
        for x in ("targets", "carries", "opps")
    )
    known = known.with_columns(played=c("played") & (c("gw") < 27))
    live = A.next_game(known, 2020, due, None)
    keys = ["gsis_id", "game_id"]
    for target in ("targets", "carries", "opps"):
        mine = live.filter(c("quantity") == target).sort(keys)
        theirs = history[target].join(due, on="game_id", how="semi").sort(keys)
        assert mine.height == theirs.height == due.height * len(ROSTER)
        for n in ("mean", "q10", "q50", "q90"):
            assert np.allclose(mine[n], theirs[n])


def test_the_live_run_reads_participations_chance_of_being_active(monkeypatch):
    assert "participation/active" in live_run.NEEDS["player-opportunity/next"]
    saved = pl.DataFrame(
        schema={"gsis_id": pl.String, "game_id": pl.String, "p_active": pl.Float64}
    )
    monkeypatch.setattr(A.B, "participation", lambda: saved)
    keys = {"gsis_id": ["a"], "game_id": ["g"]}
    snaps = pl.DataFrame(
        {**keys, "as_of": [1], "train_end": [0], "if_nonzero_mean": [0.5], "p_nonzero": [0.9],
         "mean": [0.45]}
    )  # fmt: skip
    active = pl.DataFrame({**keys, "mean": [0.7]})
    out = A.participation_rows(snaps, active)
    assert out["p_active"].to_list() == [0.7]
    assert out["share_hat"].to_list() == [0.45]
