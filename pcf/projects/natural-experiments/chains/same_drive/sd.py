"""H416 on the same drive (RULES.md): the rows for each reading and the regression they share."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import Z90, charting, demean, participation, pbp  # noqa: E402

YEARS = tuple(range(2016, 2025))
DRAWS = 400
TARGETS = ["moved", "dist", "box_x", "pa_x", "epa", "box_raw", "pa_raw"]


def plays() -> pd.DataFrame:
    d = pbp(
        YEARS,
        [
            "play_type", "qb_scramble", "qb_kneel", "qb_spike", "aborted_play", "two_point_attempt",
            "qb_dropback", "epa", "first_down_rush", "first_down_pass", "pass_touchdown",
            "rush_touchdown", "yards_gained", "posteam", "defteam", "home_team", "down", "ydstogo",
            "yardline_100", "score_differential", "qtr", "shotgun", "series", "fixed_drive",
            "week",
        ],
    )
    d = d[
        d.play_type.isin(["run", "pass"]) & (d.two_point_attempt == 0) & d.down.notna()
        & d.posteam.notna() & d.epa.notna() & d.series.notna()
    ].copy()
    d = d.merge(participation(YEARS, ["defenders_in_box"]), on=["game_id", "play_id"], how="left")
    d.loc[d.defenders_in_box <= 0, "defenders_in_box"] = np.nan
    ftn = charting((2022, 2023, 2024))[["game_id", "play_id", "is_play_action"]]
    d = d.merge(ftn, on=["game_id", "play_id"], how="left")
    d = d.sort_values(["game_id", "play_id"]).reset_index(drop=True)
    d["run"] = (
        (d.play_type == "run") & (d.qb_dropback == 0) & (d.qb_scramble == 0) & (d.qb_kneel == 0)
        & (d.aborted_play == 0) & d.yards_gained.notna()
    )
    d["drop"] = (d.qb_dropback == 1) & (d.qb_spike == 0)
    d["td"] = (d.pass_touchdown == 1) | (d.rush_touchdown == 1)
    d["moved"] = ((d.first_down_rush == 1) | (d.first_down_pass == 1) | d.td).astype(float)
    d["zone"] = np.digitize(d.yardline_100, [11, 21, 51, 81])
    d["cell"] = d.down.astype(int) * 100 + d.ydstogo.clip(upper=20).astype(int)
    d["game"] = pd.factorize(d.game_id)[0]

    drop = d["drop"]
    d["dist"] = d.cell.map(d[drop].groupby("cell").moved.mean())
    for col, raw, excess in (
        ("defenders_in_box", "box_raw", "box_x"), ("is_play_action", "pa_raw", "pa_x")
    ):
        d[raw] = d[col].astype(float)
        usual = d[drop].groupby(["season", "cell"])[raw].mean().rename("usual")
        d[excess] = d[raw] - d[["season", "cell"]].join(usual, on=["season", "cell"]).usual
        d[raw] = d[raw] - d.season.map(d[drop].groupby("season")[raw].mean())

    # how far a designed run beat the league's usual from that spot
    runs = d[d.run]
    usual = runs.groupby([runs.season, runs.down, runs.ydstogo.clip(upper=15), runs.zone])
    d.loc[d.run, "over"] = runs.yards_gained - usual.yards_gained.transform("mean")
    return d


def anchors(d: pd.DataFrame) -> pd.DataFrame:
    """The first designed run on first or second down of each series."""
    a = d[d.run & d.down.isin([1, 2])]
    a = a.drop_duplicates(["game_id", "posteam", "series"], keep="first").copy()
    a["x"] = a.over / a.over.std()
    a["run_moved"] = a.moved
    return a


def pairs(d: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Each same-drive reading: one row an anchor, with the dropback it is read against."""
    a = anchors(d)
    keep = [
        "game_id", "game", "season", "posteam", "series", "fixed_drive", "play_id", "down",
        "ydstogo", "zone", "score_differential", "qtr", "shotgun", "defenders_in_box", "x",
        "run_moved", "td",
    ]
    a = a[keep]
    drops = d[d["drop"]][
        ["game_id", "posteam", "series", "fixed_drive", "play_id", "down", "zone", *TARGETS]
    ]
    drops = drops.rename(
        columns={"play_id": "p2", "down": "down2", "zone": "zone2", "series": "series2"}
    )
    key = ["game_id", "posteam"]

    # (a) the same series
    j = a.merge(drops.drop(columns="fixed_drive"), left_on=[*key, "series"],
                right_on=[*key, "series2"])
    j = j[j.p2 > j.play_id].sort_values(["game_id", "p2"])
    first = j.drop_duplicates([*key, "series"])
    same = first[first.run_moved == 0]

    # (b) the next series of the same drive
    order = d[[*key, "fixed_drive", "series"]].drop_duplicates().sort_values([*key, "series"])
    order["next"] = order.groupby([*key, "fixed_drive"]).series.shift(-1)
    n = a.merge(order, on=[*key, "fixed_drive", "series"])
    n = n[n["next"].notna() & ~n.td].merge(
        drops, left_on=[*key, "fixed_drive", "next"], right_on=[*key, "fixed_drive", "series2"]
    )
    n = n.sort_values(["game_id", "p2"]).drop_duplicates([*key, "series"])

    # zero check: the last dropback of an earlier series of the same drive
    z = a.merge(drops, on=[*key, "fixed_drive"])
    z = z[z.series2 < z.series].sort_values(["game_id", "p2"])
    z = z.drop_duplicates([*key, "series"], keep="last")

    return {
        "same": same,
        "next": n[n.run_moved == 1],
        "next_any": n,
        "earlier": z,
        "earlier_for_next": z[z.run_moved == 1],
        "first_all": first,
    }


def team_games(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(c): the run game in earlier games against passing in this one; and the opponent's."""
    key = ["season", "game_id", "game", "week", "posteam", "defteam", "home_team"]
    g = d[d["drop"]].groupby(key)[TARGETS].mean().reset_index()
    runs = d[d.run].groupby(key).agg(run_sum=("epa", "sum"), run_n=("epa", "size")).reset_index()
    drops = d[d["drop"]].groupby(key).agg(m_sum=("moved", "sum"), m_n=("moved", "size"))
    t = g.merge(runs, on=key, how="left").merge(drops.reset_index(), on=key)
    t[["run_sum", "run_n"]] = t[["run_sum", "run_n"]].fillna(0)
    t = t.sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    for side, pre in (("posteam", "off"), ("defteam", "def")):
        by = t.groupby(["season", side])
        for col in ("run_sum", "run_n", "m_sum", "m_n"):
            t[f"{pre}_{col}"] = by[col].cumsum() - t[col]
        t[f"{pre}_games"] = by.cumcount()
    league = d[d.run].groupby("season").epa.mean()
    base = t.season.map(league)
    n = t.off_run_n
    t["x"] = (t.off_run_sum / n.clip(lower=1) - base) * n / (n + 100)
    t["off_moved"] = t.off_m_sum / t.off_m_n.clip(lower=1)
    t["def_run"] = t.def_run_sum / t.def_run_n.clip(lower=1) - base
    t["def_moved"] = t.def_m_sum / t.def_m_n.clip(lower=1)
    t["home"] = (t.posteam == t.home_team).astype(float)
    t = t[(t.off_games >= 3) & (t.def_games >= 1)].copy()
    t["x"] = t.x / t.x.std()
    other = t.merge(
        g[["game_id", "posteam", "moved"]].rename(
            columns={"posteam": "defteam", "moved": "theirs"}
        ),
        on=["game_id", "defteam"],
    )
    other = other.drop(columns="moved").rename(columns={"theirs": "moved"})
    return t, other


def controls(rows: pd.DataFrame, next_series: bool = False) -> np.ndarray:
    """Dummies for the situation the run was called in."""

    def cut(col, edges):
        return pd.Series(np.digitize(col, edges), rows.index)

    dist = rows.ydstogo.clip(upper=16).astype(int)
    dist = dist.where(dist <= 10, np.where(dist <= 15, 11, 16))
    parts = [
        rows.down.astype(int) * 100 + dist,
        rows.zone,
        cut(rows.score_differential.fillna(0), [-16, -8, -3, 0, 1, 4, 9, 17]),
        rows.qtr.astype(int),
        rows.shotgun.astype(int),
        rows.defenders_in_box.fillna(-1).clip(lower=-1, upper=9).replace({0: 5, 1: 5}).astype(int),
    ]
    if next_series:
        parts.append(rows.zone2)
    return np.hstack([pd.get_dummies(s, drop_first=True).to_numpy(float) for s in parts])


def game_grams(z: np.ndarray, game: np.ndarray, ng: int) -> np.ndarray:
    out = np.zeros((ng, z.shape[1], z.shape[1]))
    order = np.argsort(game, kind="stable")
    ends = np.searchsorted(game[order], np.arange(ng + 1))
    z = z[order]
    for g in range(ng):
        zz = z[ends[g] : ends[g + 1]]
        if len(zz):
            out[g] = zz.T @ zz
    return out


class Reading:
    """Slopes of each target on x, controls (and a group, if given) held."""

    def __init__(self, rows: pd.DataFrame, ctrl: np.ndarray, group_cols, ng: int):
        self.n = len(rows)
        self.ctrl = ctrl
        self.group = None
        if group_cols:
            self.group = pd.factorize(rows[group_cols].astype(str).agg("|".join, axis=1))[0]
        self.game = rows.game.to_numpy()
        self.ng = ng
        self.x = rows.x.to_numpy(float)
        self.y = rows[TARGETS].to_numpy(float)
        self.y = np.where(np.isfinite(self.y), self.y, 0.0)  # play action before 2022

    def held(self, m: np.ndarray) -> np.ndarray:
        if self.group is None:
            return m - m.mean(axis=0)
        return demean(m, self.group)

    def residual_x(self, x: np.ndarray) -> np.ndarray:
        z = self.held(np.column_stack([x, self.ctrl]))
        return z[:, 0] - z[:, 1:] @ np.linalg.lstsq(z[:, 1:], z[:, 0], rcond=None)[0]

    def slopes(self, w: np.ndarray, x=None, y=None) -> np.ndarray:
        """(draws, targets) for a (draws, games) set of weights."""
        x = self.x if x is None else x
        y = self.y if y is None else y
        nx = 1 + self.ctrl.shape[1]
        grams = game_grams(self.held(np.column_stack([x, self.ctrl, y])), self.game, self.ng)
        tot = np.tensordot(w, grams, 1)
        out = np.empty((len(w), y.shape[1]))
        for i, g in enumerate(tot):
            out[i] = np.linalg.lstsq(g[:nx, :nx], g[:nx, nx:], rcond=None)[0][0]
        return out


def weights(ng: int, draws: int = DRAWS, seed: int = 1) -> np.ndarray:
    """Row 0 is the data as it is; the rest are resamples of whole games."""
    rng = np.random.default_rng(seed)
    w = [np.ones(ng)]
    for _ in range(draws):
        w.append(np.bincount(rng.integers(0, ng, ng), minlength=ng).astype(float))
    return np.array(w)


def effects(d: pd.DataFrame, w: np.ndarray) -> dict[str, np.ndarray]:
    """What one more man in the box, or a fake, is worth on a dropback, down and distance held."""
    out = {}
    for name, seasons, cols in (
        ("long", YEARS, ["defenders_in_box"]),
        ("short", (2022, 2023, 2024), ["defenders_in_box", "is_play_action"]),
    ):
        r = d[d["drop"] & d.season.isin(seasons)].dropna(subset=cols)
        group = pd.factorize(r.game_id + "|" + r.posteam)[0]
        cells = pd.get_dummies(r.cell, drop_first=True).to_numpy(float)
        z = demean(np.column_stack([r[cols].to_numpy(float), cells, r.moved]), group)
        tot = np.tensordot(w, game_grams(z, r.game.to_numpy(), w.shape[1]), 1)
        b = np.array([np.linalg.lstsq(g[:-1, :-1], g[:-1, -1], rcond=None)[0] for g in tot])
        out[name] = b[:, : len(cols)]
    return out


def subset(rows: pd.DataFrame, span: str) -> pd.DataFrame:
    """Rows where the dropback's box is charted (long), or box and play action 2022+ (short)."""
    r = rows[rows.box_x.notna()]
    if span == "short":
        r = r[(r.season >= 2022) & r.pa_x.notna()]
    return r.reset_index(drop=True)


def paths(s: np.ndarray, b: np.ndarray, span: str) -> dict[str, np.ndarray]:
    """The split from the slopes (draws, TARGETS) and the box and fake effects (draws, k)."""
    col = {t: s[:, i] for i, t in enumerate(TARGETS)}
    out = {"total": col["moved"], "distance": col["dist"], "box": col["box_x"] * b[:, 0]}
    if span == "short":
        out["play action"] = col["pa_x"] * b[:, 1]
        out["rest"] = out["total"] - out["distance"] - out["box"] - out["play action"]
        out["distance less box"] = out["distance"] - out["box"]
        out["distance less play action"] = out["distance"] - out["play action"]
        out["play action, down not held"] = col["pa_raw"] * b[:, 1]
    else:
        out["rest but play action"] = out["total"] - out["distance"] - out["box"]
    out["box, down not held"] = col["box_raw"] * b[:, 0]
    out["epa"] = col["epa"]
    return out


def build(d: pd.DataFrame) -> dict[tuple[str, str], Reading]:
    ng = int(d.game.max()) + 1
    same = pairs(d)
    out = {}
    for span in ("short", "long"):
        for name in ("same", "next", "next_any", "earlier", "earlier_for_next"):
            r = subset(same[name], span)
            out[name, span] = Reading(
                r, controls(r, name.startswith("next")), ["game_id", "posteam"], ng
            )
        t, other = team_games(d)
        for name, rows in (("before", t), ("before_opp", other)):
            r = subset(rows, span)
            ctrl = np.column_stack(
                [
                    pd.get_dummies(r.season, drop_first=True).to_numpy(float),
                    r[["home", "off_moved", "def_run", "def_moved"]].to_numpy(float),
                ]
            )
            out[name, span] = Reading(r, ctrl, None, ng)
    return out


def table(values: dict[str, np.ndarray]) -> pd.DataFrame:
    """Point (row 0) and the 90% interval from the resamples."""
    rows = []
    for name, v in values.items():
        sd = v[1:].std()
        rows.append({"what": name, "point": v[0], "lo": v[0] - Z90 * sd, "hi": v[0] + Z90 * sd})
    return pd.DataFrame(rows)
