"""Test 2 (RULES.md): team-games and drives, and the two-way-held regression they share."""

import numpy as np
import pandas as pd
from common import Z90, charting, participation, pbp

YEARS = tuple(range(2016, 2025))


def plays() -> pd.DataFrame:
    d = pbp(
        YEARS,
        [
            "play_type", "qb_scramble", "qb_kneel", "qb_spike", "aborted_play", "two_point_attempt",
            "qb_dropback", "epa", "first_down", "pass_touchdown", "rush_touchdown", "yards_gained",
            "posteam", "defteam", "home_team", "game_half", "down", "ydstogo", "fixed_drive",
            "score_differential",
        ],
    )
    d = d[d.play_type.isin(["run", "pass"]) & (d.two_point_attempt == 0) & d.epa.notna()]
    d = d[d.game_half.isin(["Half1", "Half2"])].copy()
    d["half"] = np.where(d.game_half == "Half1", 1, 2)
    d["run"] = (
        (d.play_type == "run") & (d.qb_scramble == 0) & (d.qb_kneel == 0) & (d.aborted_play == 0)
    )
    d["drop"] = (d.qb_dropback == 1) & (d.qb_spike == 0)
    scored = (d.pass_touchdown == 1) | (d.rush_touchdown == 1)
    d["moved"] = ((d.first_down == 1) | scored).astype(float)
    d["big_epa"] = np.where(d.yards_gained >= 20, d.epa, 0.0)
    part = participation(YEARS, ["defenders_in_box"])
    d = d.merge(part, on=["game_id", "play_id"], how="left")
    d.loc[d.defenders_in_box <= 0, "defenders_in_box"] = np.nan
    ftn = charting((2022, 2023, 2024))[["game_id", "play_id", "is_play_action"]]
    return d.merge(ftn, on=["game_id", "play_id"], how="left")


def team_games(d: pd.DataFrame) -> pd.DataFrame:
    keys = ["season", "game_id", "posteam", "defteam", "home_team"]
    runs = d[d.run].groupby([*keys, "half"]).agg(
        run=("epa", "mean"), big=("big_epa", "mean"), n_run=("epa", "size")
    )
    drops = d[d["drop"]].groupby([*keys, "half"]).agg(
        fd=("moved", "mean"), epa=("epa", "mean"), n_drop=("epa", "size")
    )
    t = runs.join(drops, how="inner")
    t = t[(t.n_run >= 5) & (t.n_drop >= 5)].unstack("half").dropna()
    t.columns = [f"{a}{b}" for a, b in t.columns]
    two = d[d.half == 2]
    t = t.join(two[two.down == 3].groupby(keys).ydstogo.mean().rename("third2"))
    t = t.join(two.groupby(keys).defenders_in_box.mean().rename("box2"))
    # play action (2022-2024): how often, and what it adds over the season's plain dropbacks
    pa = two[two["drop"] & (two.season >= 2022) & two.is_play_action.notna()].copy()
    pa["flag"] = pa.is_play_action.astype(float)
    base = pa[pa.flag == 0].groupby(["season", "posteam"]).moved.mean().rename("base")
    pa = pa.join(base, on=["season", "posteam"])
    pa["gain"] = pa.flag * (pa.moved - pa.base)
    t = t.join(pa.groupby(keys).agg(pa_rate=("flag", "mean"), pa_gain=("gain", "mean")))
    # halftime score, from the offense's side: the first second-half play's score
    first = two.sort_values(["game_id", "play_id"]).groupby(keys).score_differential.first()
    t = t.join(first.rename("margin")).reset_index()
    t["home"] = (t.posteam == t.home_team).astype(float)
    t["big_part1"], t["rest1"] = t.big1, t.run1 - t.big1
    t["off"] = pd.factorize(t.season.astype(str) + t.posteam)[0]
    t["def_"] = pd.factorize(t.season.astype(str) + t.defteam)[0]
    t["g"] = pd.factorize(t.game_id)[0]
    return t


def drives(d: pd.DataFrame) -> pd.DataFrame:
    """One row per drive that has a dropback and runs both before and after it."""
    keys = ["game_id", "posteam"]
    per = d.groupby([*keys, "fixed_drive"]).apply(
        lambda x: pd.Series(
            {
                "run_sum": x.epa[x.run].sum(),
                "n_run": x.run.sum(),
                "moved": x.moved[x["drop"]].sum(),
                "n_drop": x["drop"].sum(),
            }
        ),
        include_groups=False,
    )
    per = per.reset_index().sort_values([*keys, "fixed_drive"])
    g = per.groupby(keys)
    for col in ("run_sum", "n_run"):
        before = g[col].cumsum() - per[col]
        per[f"{col}_before"] = before
        per[f"{col}_after"] = g[col].transform("sum") - before - per[col]
    per = per[(per.n_drop > 0) & (per.n_run_before > 0) & (per.n_run_after > 0)].copy()
    per["earlier"] = per.run_sum_before / per.n_run_before
    per["later"] = per.run_sum_after / per.n_run_after
    per["fd"] = per.moved / per.n_drop
    per["tg"] = pd.factorize(per.game_id + per.posteam)[0]
    per["g"] = pd.factorize(per.game_id)[0]
    per["season"] = per.game_id.str[:4]
    per["ts"] = pd.factorize(per.season + per.posteam)[0]
    return per.reset_index(drop=True)


def within(x: np.ndarray, groups: list[np.ndarray], w: np.ndarray, iters: int = 12) -> np.ndarray:
    """Weighted removal of one or two sets of group means (alternating)."""
    x = x.copy()
    n = iters if len(groups) > 1 else 1
    totals = [np.maximum(np.bincount(g, w), 1e-12) for g in groups]
    for _ in range(n):
        for g, tot in zip(groups, totals, strict=True):
            for j in range(x.shape[1]):
                x[:, j] -= (np.bincount(g, w * x[:, j]) / tot)[g]
    return x


def slopes(y, xs, groups, w) -> np.ndarray:
    """Coefficients of y on the columns of xs with the groups held."""
    z = within(np.column_stack([xs, y]), groups, w)
    a = z[:, :-1] * w[:, None]
    return np.linalg.lstsq(a.T @ z[:, :-1], a.T @ z[:, -1], rcond=None)[0]


def weights(game: np.ndarray, rng) -> np.ndarray:
    ng = game.max() + 1
    return np.bincount(rng.integers(0, ng, ng), minlength=ng).astype(float)[game]


def interval(stat, game: np.ndarray, rows_w: np.ndarray, draws=400, seed=1):
    """A statistic of the row weights, with its spread over resampled games."""
    rng = np.random.default_rng(seed)
    point = np.asarray(stat(rows_w))
    boots = np.array([stat(rows_w * weights(game, rng)) for _ in range(draws)])
    return point, boots


def unit(x: np.ndarray, groups) -> float:
    """The SD of x once the groups are held."""
    return float(within(x[:, None], groups, np.ones(len(x)))[:, 0].std())


def clear(point, boots) -> bool:
    return abs(point) > Z90 * np.std(boots)
