"""Grading fourth-down decisions, not results (I750; decision 0097, call 4).

Each option (go, field goal, punt) branches into league-average outcomes, and each resulting state
is scored by a league win-chance model. Every model is fit on the up to 4 seasons before.

A call's **decision value** is its win chance minus the league's usual call's (the options
weighted by how often the league picks each in that spot). `left` is its win chance minus the
best option's (never above 0). Units: win chance, 0 to 1."""

from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

from pcf.experts.coaching_choices.situation import MAX_PRIOR, MIN_PRIOR, expit, logit

c = pl.col
STATE = ["diff", "seconds", "half_seconds", "yardline", "down", "togo", "to_off", "to_def"]
PLAY_SECONDS = 7.0
QUANTILES = (0.1, 0.3, 0.5, 0.7, 0.9)  # five equally likely outcomes per branch
MAX_KICK = 64
WP_TREES = {"max_iter": 100, "learning_rate": 0.05, "max_leaf_nodes": 15, "min_samples_leaf": 2000,
            "random_state": 0}  # fmt: skip


def _states(d: pl.DataFrame) -> dict[str, np.ndarray]:
    cols = {
        "diff": "score_differential", "seconds": "game_seconds_remaining",
        "half_seconds": "half_seconds_remaining", "yardline": "yardline_100", "down": "down",
        "togo": "ydstogo", "to_off": "posteam_timeouts_remaining",
        "to_def": "defteam_timeouts_remaining",
    }  # fmt: skip
    return {k: np.nan_to_num(d[v].to_numpy().astype(float)) for k, v in cols.items()}


def _fg_x(yardline: np.ndarray) -> np.ndarray:
    d = yardline + 17.0
    return np.column_stack([d, d**2 / 100.0])


def fit(p: pl.DataFrame) -> dict:
    """League outcome models from the training seasons' plays (`data.plays` columns, sorted)."""
    snaps = p.filter(
        c("play_type").is_in(["pass", "run", "punt", "field_goal", "qb_kneel", "qb_spike"])
        & (c("two_point_attempt").fill_null(0) == 0)
        & c("posteam").is_not_null()
        & c("home_score").is_not_null()
        & (c("home_score") != c("away_score"))
    )
    won = snaps.select(
        w=pl.when(c("posteam") == c("home_team"))
        .then(c("home_score") > c("away_score"))
        .otherwise(c("away_score") > c("home_score"))
    )["w"].to_numpy()
    st = _states(snaps)
    wp = HistGradientBoostingClassifier(**WP_TREES).fit(
        np.column_stack([st[k] for k in STATE]), won
    )

    down34 = p.filter(
        c("down").is_in([3.0, 4.0])
        & c("play_type").is_in(["pass", "run"])
        & (c("two_point_attempt").fill_null(0) == 0)
        & c("yards_gained").is_not_null()
    )
    togo, yl = down34["ydstogo"].to_numpy(), down34["yardline_100"].to_numpy()
    gain = down34["yards_gained"].to_numpy().astype(float)
    ok = gain >= togo
    conv = LogisticRegression(C=10, max_iter=1000).fit(_conv_x(togo, yl), ok)
    gains = {}
    for success in (True, False):
        for b in range(4):
            m = (ok == success) & (_togo_bin(togo) == b)
            extra = gain[m] - togo[m] if success else gain[m]
            gains[success, b] = np.quantile(extra, QUANTILES)

    fgs = p.filter((c("play_type") == "field_goal") & c("field_goal_result").is_not_null())
    fg = LogisticRegression(C=10, max_iter=2000).fit(
        _fg_x(fgs["yardline_100"].to_numpy()), fgs["field_goal_result"].to_numpy() == "made"
    )

    # where the other team starts after a punt
    nxt = p.filter(
        c("play_type").is_in(["pass", "run", "punt", "field_goal", "qb_kneel", "qb_spike"])
        & c("posteam").is_not_null()
    ).with_columns(
        next_pos=c("posteam").shift(-1).over("game_id"),
        next_yl=c("yardline_100").shift(-1).over("game_id"),
    )
    punts = nxt.filter(
        (c("play_type") == "punt") & (c("next_pos") != c("posteam")) & c("next_yl").is_not_null()
    )
    py, pn = punts["yardline_100"].to_numpy(), punts["next_yl"].to_numpy()
    table = {}
    for b in range(10):
        m = _punt_bin(py) == b
        table[b] = np.quantile(pn[m], QUANTILES) if m.sum() >= 30 else None
    filled = [b for b in table if table[b] is not None]
    for b in table:
        if table[b] is None:
            table[b] = table[min(filled, key=lambda x: abs(x - b))]
    punt = np.stack([table[b] for b in range(10)])

    kicks = p.filter((c("down") == 4) & c("play_type").is_in(["punt", "field_goal"]))
    pick = HistGradientBoostingClassifier(max_iter=100, min_samples_leaf=100, random_state=0).fit(
        kicks.select("yardline_100", "ydstogo", "score_differential",
                     "game_seconds_remaining").to_numpy(),
        (kicks["play_type"] == "field_goal").to_numpy(),
    )  # fmt: skip
    return {"wp": wp, "conv": conv, "gains": gains, "fg": fg, "punt": punt, "pick": pick}


def _togo_bin(togo):
    return np.digitize(togo, [2.5, 5.5, 9.5])


def _punt_bin(yardline):
    return np.clip(np.asarray(yardline, dtype=float) // 10, 0, 9).astype(int)


def _conv_x(togo, yl):
    t = np.minimum(np.asarray(togo, dtype=float), 25)
    yl = np.asarray(yl, dtype=float)
    return np.column_stack([t, np.log(np.maximum(t, 1)), yl / 100, (yl <= 5).astype(float)])


def _wp(m: dict, st: dict[str, np.ndarray]) -> np.ndarray:
    """The win chance of the team with the ball; a finished game is decided by the score."""
    out = m["wp"].predict_proba(np.column_stack([st[k] for k in STATE]))[:, 1]
    over = st["seconds"] <= 0
    return np.where(over, np.where(st["diff"] > 0, 1.0, np.where(st["diff"] < 0, 0.0, 0.5)), out)


def _after(st: dict, *, keep: bool, yardline, points=0.0) -> dict:
    """The state after the play: `keep` the ball (first down) or hand it over at `yardline` (the
    new offense's distance to go to the end zone)."""
    s = {k: v.copy() for k, v in st.items()}
    s["seconds"] = np.maximum(st["seconds"] - PLAY_SECONDS, 0)
    s["half_seconds"] = np.maximum(st["half_seconds"] - PLAY_SECONDS, 0)
    s["diff"] = st["diff"] + points
    s["yardline"] = np.clip(np.broadcast_to(yardline, st["diff"].shape).astype(float), 1, 99)
    s["down"] = np.ones_like(st["diff"])
    s["togo"] = np.minimum(10.0, s["yardline"])
    if not keep:
        s["diff"] = -s["diff"]
        s["to_off"], s["to_def"] = st["to_def"].copy(), st["to_off"].copy()
    return s


def _theirs(m, st, yardline, points=0.0) -> np.ndarray:
    return 1.0 - _wp(m, _after(st, keep=False, yardline=yardline, points=points))


def values(m: dict, d: pl.DataFrame, conv_shift: np.ndarray | None = None) -> np.ndarray:
    """(rows, 3): the win chance of going, kicking a field goal and punting from each fourth
    down. An option not on the table is NaN. `conv_shift` moves the conversion chance on the
    logit scale (the offense's own execution)."""
    st = _states(d)
    togo, yl = st["togo"], st["yardline"]
    p = m["conv"].predict_proba(_conv_x(togo, yl))[:, 1]
    if conv_shift is not None:
        p = expit(logit(np.clip(p, 1e-6, 1 - 1e-6)) + conv_shift)
    b = _togo_bin(togo)
    won, lost = np.zeros(len(yl)), np.zeros(len(yl))
    for q in range(len(QUANTILES)):
        extra = np.array([m["gains"][True, i][q] for i in range(4)])[b]
        gain = togo + extra
        td = gain >= yl
        score = _theirs(m, st, 75.0, points=7.0)
        first = _wp(m, _after(st, keep=True, yardline=yl - gain))
        won += np.where(td, score, first) / len(QUANTILES)
        short = np.array([m["gains"][False, i][q] for i in range(4)])[b]
        short = np.minimum(short, togo - 1)
        lost += _theirs(m, st, 100 - (yl - short)) / len(QUANTILES)
    go = p * won + (1 - p) * lost

    make = m["fg"].predict_proba(_fg_x(yl))[:, 1]
    miss_at = np.where(yl + 7 < 20, 80.0, 100 - (yl + 7))
    fg = make * _theirs(m, st, 75.0, points=3.0) + (1 - make) * _theirs(m, st, miss_at)
    fg = np.where(yl + 17 <= MAX_KICK, fg, np.nan)

    punt = np.zeros(len(yl))
    spot = m["punt"][_punt_bin(yl)]
    for q in range(len(QUANTILES)):
        punt += _theirs(m, st, spot[:, q]) / len(QUANTILES)
    punt = np.where(yl >= 33, punt, np.nan)
    return np.column_stack([go, fg, punt])


def grade(m: dict, d: pl.DataFrame, v: np.ndarray) -> pl.DataFrame:
    """Each call of `d` (with `p`, the league's go chance) graded against the options' `v`."""
    kinds = d["play_type"].to_numpy()
    chosen = np.where(kinds == "field_goal", 1, np.where(kinds == "punt", 2, 0))
    rows = np.arange(len(d))
    have = ~np.isnan(v)
    share_fg = m["pick"].predict_proba(
        d.select("yardline_100", "ydstogo", "score_differential",
                 "game_seconds_remaining").to_numpy()
    )[:, 1]  # fmt: skip
    share_fg = np.where(~have[:, 1], 0.0, np.where(~have[:, 2], 1.0, share_fg))
    go = d["p"].to_numpy()
    go = np.where(have[:, 1] | have[:, 2], go, 1.0)
    w = np.column_stack([go, (1 - go) * share_fg, (1 - go) * (1 - share_fg)])
    filled = np.nan_to_num(v)
    usual = (w * filled).sum(1)
    value = v[rows, chosen]
    # a kick from outside the modelled range (very rare) isn't graded
    best = np.nanmax(v, axis=1)
    return d.select("game_id", "play_id").with_columns(
        dv=pl.Series(value - usual).fill_nan(None),
        left=pl.Series(value - best).fill_nan(None),
        dv_go=pl.Series(v[:, 0] - usual),
        v_go=pl.Series(v[:, 0]),
        v_fg=pl.Series(v[:, 1]).fill_nan(None),
        v_punt=pl.Series(v[:, 2]).fill_nan(None),
        usual=pl.Series(usual),
        share_fg=pl.Series(share_fg),
    )


def own_execution(p: pl.DataFrame, m: dict, season: int, k: float = 50.0) -> dict[str, float]:
    """Each offense's conversion on 3rd and 4th down that season against the league model, as a
    shrunk shift on the logit scale."""
    d = p.filter(
        (c("season") == season)
        & c("down").is_in([3.0, 4.0])
        & c("play_type").is_in(["pass", "run"])
        & (c("two_point_attempt").fill_null(0) == 0)
        & c("yards_gained").is_not_null()
    )
    exp = m["conv"].predict_proba(_conv_x(d["ydstogo"].to_numpy(), d["yardline_100"].to_numpy()))
    d = d.with_columns(
        e=pl.Series(exp[:, 1]), o=(c("yards_gained") >= c("ydstogo")).cast(pl.Float64)
    )
    g = d.group_by("team").agg(o=(c("o") - c("e")).sum(), v=(c("e") * (1 - c("e"))).sum())
    return {t: o / (v + k * 0.23) for t, o, v in g.select("team", "o", "v").iter_rows()}


def walk(p: pl.DataFrame, f4: pl.DataFrame) -> pl.DataFrame:
    """Every fourth down graded with models from earlier seasons, league-average and with the
    offense's own conversion rate."""
    have = sorted(p["season"].unique().to_list())
    out = []
    for s in sorted(f4["season"].unique().to_list()):
        train = [t for t in have if t < s][-MAX_PRIOR:]
        if len(train) < MIN_PRIOR:
            continue
        m = fit(p.filter(c("season").is_in(train)))
        d = f4.filter(c("season") == s)
        g = grade(m, d, values(m, d))
        own = own_execution(p, m, s)
        shift = np.array([own.get(t, 0.0) for t in d["team"].to_list()])
        o = grade(m, d, values(m, d, shift))
        out.append(g.with_columns(dv_own=o["dv"]))
    return pl.concat(out)
